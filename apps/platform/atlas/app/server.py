"""The front door of the atlas: Face ID (a passkey) or the dashboard password, then the page.

Without a session only the sign-in page, the icons and /healthz are served. The page itself comes from ConfigMap
`atlas-page` (scripts/atlas/publish.sh). Based on the sign-in of the homelab terminal (cecedabro/local-ai-agent).
"""
import base64, crypt, gzip, hashlib, hmac, json, logging, os, re, secrets, sqlite3, time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse, RedirectResponse, Response
from webauthn import (generate_authentication_options, generate_registration_options, options_to_json,
                      verify_authentication_response, verify_registration_response)
from webauthn.helpers import base64url_to_bytes
from webauthn.helpers.structs import (AuthenticatorSelectionCriteria, PublicKeyCredentialDescriptor,
                                      ResidentKeyRequirement, UserVerificationRequirement)

HERE = Path(__file__).parent
ORIGIN = os.environ["ORIGIN"]                       # https://atlas.home.cedricschippers.dev
HOST = ORIGIN.split("://")[1]
RP_ID = HOST.split(":")[0]
PAGE = Path(os.environ.get("PAGE", "/page/index.html.gz"))
USERS = Path(os.environ.get("USERS", "/login/users"))   # "name:bcrypt-hash", the login of the other dashboards
IDLE, LONGEST, FRESH = 2 * 3600, 24 * 3600, 15 * 60
TRIES, WINDOW = 8, 600                              # wrong passwords per ten minutes, all visitors together
COOKIE = "__Host-atlas"
MUST = UserVerificationRequirement.REQUIRED
log = logging.getLogger("uvicorn.error")
digest = lambda v: hashlib.sha256(v if isinstance(v, bytes) else v.encode()).hexdigest()

db = sqlite3.connect(os.environ.get("DB", "/data/atlas.db"), isolation_level=None, check_same_thread=False, timeout=5)
db.executescript("""PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS passkeys (id BLOB PRIMARY KEY, public_key BLOB NOT NULL, sign_count INTEGER NOT NULL,
  name TEXT NOT NULL, created REAL NOT NULL, last_used REAL);
CREATE TABLE IF NOT EXISTS challenges (hash TEXT PRIMARY KEY, kind TEXT NOT NULL, expires REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (hash TEXT PRIMARY KEY, passkey BLOB, created REAL NOT NULL, seen REAL NOT NULL);
CREATE TABLE IF NOT EXISTS wrong (at REAL NOT NULL);""")

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
PUBLIC = {"/door.js": "text/javascript", "/door.css": "text/css", "/manifest.webmanifest": "application/manifest+json",
          "/icon-180.png": "image/png", "/icon-192.png": "image/png", "/icon-512.png": "image/png"}
_page = {"at": None}


def page() -> tuple[bytes, str]:
    """The compressed page and the hash of its one script, read again when publish.sh put a new one."""
    at = PAGE.stat().st_mtime_ns
    if _page["at"] != at:
        body = PAGE.read_bytes()
        script = re.findall(rb"<script>(.*?)</script>", gzip.decompress(body), re.S)
        assert len(script) == 1, "the page must have exactly one script"
        _page.update(at=at, body=body, sha=base64.b64encode(hashlib.sha256(script[0]).digest()).decode())
    return _page["body"], _page["sha"]


def session(request: Request, touch: bool = False) -> tuple | None:
    now = time.time()
    db.execute("DELETE FROM sessions WHERE seen<=? OR created<=?", (now - IDLE, now - LONGEST))
    sid = request.cookies.get(COOKIE)
    row = db.execute("SELECT hash, created FROM sessions WHERE hash=?", (digest(sid),)).fetchone() if sid else None
    if row and touch:
        db.execute("UPDATE sessions SET seen=? WHERE hash=?", (now, row[0]))
    return row


def need(request: Request, fresh: bool = False) -> tuple:
    row = session(request, True)
    if not row:
        raise HTTPException(401, "Sign in first.")
    if fresh and row[1] < time.time() - FRESH:
        raise HTTPException(403, "For this, lock the atlas and sign in again.")
    return row


def start(passkey: bytes | None) -> Response:
    sid, now = secrets.token_urlsafe(32), time.time()
    db.execute("INSERT INTO sessions VALUES (?,?,?,?)", (digest(sid), passkey, now, now))
    r = JSONResponse({"ok": True})
    r.set_cookie(COOKIE, sid, max_age=LONGEST, path="/", secure=True, httponly=True, samesite="strict")
    return r


def add_challenge(challenge: bytes, kind: str) -> None:
    now = time.time()
    db.execute("DELETE FROM challenges WHERE expires<=?", (now,))
    db.execute("DELETE FROM challenges WHERE hash IN (SELECT hash FROM challenges ORDER BY expires DESC LIMIT -1 OFFSET 50)")
    db.execute("INSERT INTO challenges VALUES (?,?,?)", (digest(challenge), kind, now + 300))


def use_challenge(credential: dict, kind: str) -> bytes:
    data = json.loads(base64url_to_bytes(credential["response"]["clientDataJSON"]))
    challenge = base64url_to_bytes(data["challenge"])
    if db.execute("DELETE FROM challenges WHERE hash=? AND kind=? AND expires>?",
                  (digest(challenge), kind, time.time())).rowcount != 1:
        raise ValueError("unknown challenge")
    return challenge


async def body(request: Request) -> dict:
    try:
        data = await request.json()
        assert isinstance(data, dict)
        return data
    except Exception as exc:
        raise HTTPException(422, "That was not understood.") from exc


@app.middleware("http")
async def guard(request: Request, call_next) -> Response:
    if request.url.path == "/healthz":              # for the health checks: says nothing about the page
        return PlainTextResponse("ok\n")
    if request.headers.get("host") != HOST:
        r: Response = PlainTextResponse("not here", 403)
    elif request.method not in ("GET", "HEAD") and request.headers.get("origin") != ORIGIN:
        r = PlainTextResponse("wrong origin", 403)
    elif int(request.headers.get("content-length") or 0) > 65536 or "transfer-encoding" in request.headers:
        r = PlainTextResponse("too large", 413)
    else:
        r = await call_next(request)
    script = f"'sha256-{r.headers['x-script']}'" if "x-script" in r.headers else "'self'"
    if "x-script" in r.headers:
        del r.headers["x-script"]
    r.headers.update({
        "Content-Security-Policy": f"default-src 'none'; script-src {script}; style-src 'self' 'unsafe-inline'; img-src 'self'; "
                                   "manifest-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'",
        "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
        "Cross-Origin-Opener-Policy": "same-origin", "Cross-Origin-Resource-Policy": "same-origin",
        "X-Robots-Tag": "noindex", "Cache-Control": "no-store"})
    return r


@app.get("/")
async def home(request: Request) -> Response:
    if not session(request, True):
        return Response((HERE / "door.html").read_bytes(), media_type="text/html")
    data, sha = page()
    head = {"X-Script": sha, "Vary": "Accept-Encoding"}
    if "gzip" in request.headers.get("accept-encoding", ""):
        return Response(data, media_type="text/html", headers={**head, "Content-Encoding": "gzip"})
    return Response(gzip.decompress(data), media_type="text/html", headers=head)


@app.get("/account")
async def account(request: Request) -> Response:
    if not session(request, True):
        return RedirectResponse("/", 303)
    return Response((HERE / "door.html").read_bytes(), media_type="text/html")


@app.get("/api/me")
async def me(request: Request) -> dict:
    need(request)
    return {"passkeys": [{"id": digest(p[0]), "name": p[1], "created": p[2], "used": p[3]} for p in
                         db.execute("SELECT id, name, created, last_used FROM passkeys ORDER BY created")]}


@app.post("/api/password")
async def password(request: Request) -> Response:
    data, now = await body(request), time.time()
    db.execute("DELETE FROM wrong WHERE at<=?", (now - WINDOW,))
    if db.execute("SELECT count(*) FROM wrong").fetchone()[0] >= TRIES:
        raise HTTPException(429, "Too many wrong passwords. Wait ten minutes, or use Face ID.")
    name, _, known = USERS.read_text().strip().partition(":")
    given = crypt.crypt(str(data.get("password", ""))[:200], known) or ""
    if not (known.startswith("$2") and hmac.compare_digest(given, known)
            and hmac.compare_digest(str(data.get("username", "")).encode(), name.encode())):
        db.execute("INSERT INTO wrong VALUES (?)", (now,))
        log.warning("password refused")
        raise HTTPException(401, "That name or password is wrong.")
    log.warning("signed in with the password")
    return start(None)


@app.post("/api/passkey/options")
async def login_options() -> Response:
    if not db.execute("SELECT 1 FROM passkeys").fetchone():
        raise HTTPException(404, "Face ID is not set up yet. Use the password once, then turn it on.")
    opts = generate_authentication_options(rp_id=RP_ID, user_verification=MUST)
    add_challenge(opts.challenge, "login")
    return Response(options_to_json(opts), media_type="application/json")


@app.post("/api/passkey/verify")
async def login_verify(request: Request) -> Response:
    data = await body(request)
    try:
        cred = data["credential"]
        challenge, pid = use_challenge(cred, "login"), base64url_to_bytes(cred["rawId"])
        key, count = db.execute("SELECT public_key, sign_count FROM passkeys WHERE id=?", (pid,)).fetchone()
        v = verify_authentication_response(credential=cred, expected_challenge=challenge, expected_rp_id=RP_ID,
                                           expected_origin=ORIGIN, credential_public_key=key,
                                           credential_current_sign_count=count, require_user_verification=True)
    except Exception as exc:
        log.warning("passkey refused: %s", type(exc).__name__)
        raise HTTPException(401, "That did not work. Try again, or use the password.") from exc
    db.execute("UPDATE passkeys SET sign_count=?, last_used=? WHERE id=?", (v.new_sign_count, time.time(), pid))
    log.warning("signed in with a passkey")
    return start(pid)


@app.post("/api/passkey/new")
async def new_options(request: Request) -> Response:
    need(request, fresh=True)
    opts = generate_registration_options(
        rp_id=RP_ID, rp_name="Homelab atlas", user_id=b"atlas-owner", user_name="Homelab atlas",
        exclude_credentials=[PublicKeyCredentialDescriptor(id=p[0]) for p in db.execute("SELECT id FROM passkeys")],
        authenticator_selection=AuthenticatorSelectionCriteria(resident_key=ResidentKeyRequirement.REQUIRED, user_verification=MUST))
    add_challenge(opts.challenge, "new")
    return Response(options_to_json(opts), media_type="application/json")


@app.post("/api/passkey/add")
async def add(request: Request) -> dict:
    need(request, fresh=True)
    data = await body(request)
    try:
        v = verify_registration_response(credential=data["credential"], expected_challenge=use_challenge(data["credential"], "new"),
                                         expected_rp_id=RP_ID, expected_origin=ORIGIN, require_user_verification=True)
        db.execute("INSERT INTO passkeys VALUES (?,?,?,?,?,NULL)", (v.credential_id, v.credential_public_key, v.sign_count,
                                                                    str(data.get("name", ""))[:40] or "passkey", time.time()))
    except Exception as exc:
        log.warning("new passkey refused: %s", type(exc).__name__)
        raise HTTPException(400, "This device was not accepted. Try again.") from exc
    log.warning("passkey added")
    return {"ok": True}


@app.post("/api/passkey/remove")
async def remove(request: Request) -> dict:
    need(request, fresh=True)
    wanted = str((await body(request)).get("id", ""))
    for (pid,) in db.execute("SELECT id FROM passkeys").fetchall():
        if digest(pid) == wanted:
            db.execute("DELETE FROM sessions WHERE passkey=?", (pid,))
            db.execute("DELETE FROM passkeys WHERE id=?", (pid,))
            log.warning("passkey removed")
            return {"ok": True}
    raise HTTPException(404, "That one is already gone.")


@app.post("/api/lock")
async def lock(request: Request) -> Response:
    row = session(request)
    if row and (await body(request)).get("all") is True:
        db.execute("DELETE FROM sessions")
    elif row:
        db.execute("DELETE FROM sessions WHERE hash=?", (row[0],))
    r = JSONResponse({"ok": True})
    r.delete_cookie(COOKIE, path="/", secure=True, httponly=True, samesite="strict")
    return r


@app.get("/{name}")
async def public(name: str) -> Response:
    kind = PUBLIC.get("/" + name)
    if not kind:
        raise HTTPException(404, "Nothing here.")
    return Response((HERE / name.removesuffix(".png")).read_bytes(), media_type=kind)
