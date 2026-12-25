"""Tests of the front door, against a running server. Run with tests/run.sh (needs Docker, nothing else)."""
import crypt, gzip, http.client, json, os, sqlite3, subprocess, sys, tempfile, time
sys.path.insert(0, os.path.dirname(__file__))
from soft_authenticator import SoftAuthenticator
O = "https://atlas.test"; T = tempfile.mkdtemp(); DB = T + "/a.db"
open(T + "/users", "w").write("me:" + crypt.crypt("right", crypt.mksalt(crypt.METHOD_BLOWFISH, rounds=2**5)).replace("$2b$", "$2a$") + "\n")
def put(text): open(T + "/p.gz", "wb").write(gzip.compress(f"<html>MAP-CONTENT<script>{text}</script></html>".encode()))
put("one()")
srv = subprocess.Popen([sys.executable, "-W", "ignore", "-m", "uvicorn", "server:app", "--app-dir", os.environ.get("APP", "/app"), "--port", "8099", "--log-level", "error"],
                       env={**os.environ, "ORIGIN": O, "DB": DB, "PAGE": T + "/p.gz", "USERS": T + "/users"})
def call(m, path, data=None, cookie=None, host="atlas.test", origin=O, **h):
    c = http.client.HTTPConnection("127.0.0.1", 8099, timeout=10); hd = {"Host": host, **h}
    if m == "POST" and origin: hd["Origin"] = origin
    if cookie: hd["Cookie"] = "__Host-atlas=" + cookie
    c.request(m, path, json.dumps(data or {}) if m == "POST" else None, hd); r = c.getresponse(); r.text = r.read(); return r
def sid(r): v = r.getheader("Set-Cookie"); assert all(x in v for x in ("Secure", "HttpOnly", "SameSite=strict", "Path=/")), v; return v.split("=", 1)[1].split(";")[0]
def sql(q, *a): d = sqlite3.connect(DB, isolation_level=None); d.execute(q, a); d.close()
n = 0
def ok(x, what):
    global n; n += 1
    if not x: raise SystemExit("FAILED: " + what)
try:
    for _ in range(80):
        try: call("GET", "/healthz"); break
        except OSError: time.sleep(.1)
    ok(call("GET", "/healthz", host="10.0.0.1").text == b"ok\n", "health check works on any host name")
    for p in ("/", "/account", "/api/me", "/index.html", "/index.html.gz", "/server.py", "/..%2fserver.py", "/x"):
        r = call("GET", p); ok(b"MAP-CONTENT" not in r.text and b"sqlite3" not in r.text, "nothing leaks on " + p)
    ok(call("GET", "/api/me").status == 401 and call("GET", "/account").status == 303, "locked without a session")
    ok(call("GET", "/", cookie="x" * 43).text.count(b"MAP-CONTENT") == 0, "made-up cookie")
    ok(call("GET", "/", host="evil.test").status == 403, "other host name")
    ok(call("POST", "/api/password", {"username": "me", "password": "right"}, origin="https://evil.test").status == 403, "other origin")
    ok(call("POST", "/api/password", {"username": "me", "password": "right"}, origin=None).status == 403, "no origin")
    ok(call("POST", "/api/password", {"username": "me", "password": "x" * 70000}).status == 413, "too large")
    for u, p in (("me", "wrong"), ("you", "right"), ("me", ""), ("", "")): ok(call("POST", "/api/password", {"username": u, "password": p}).status == 401, f"wrong login {u}")
    ok(call("POST", "/api/passkey/options").status == 404 and call("POST", "/api/passkey/new").status == 401 and call("POST", "/api/passkey/add").status == 401, "no passkey without a session")
    s = sid(call("POST", "/api/password", {"username": "me", "password": "right"}))
    r = call("GET", "/", cookie=s, **{"Accept-Encoding": "gzip"}); ok(b"MAP-CONTENT" in gzip.decompress(r.text), "page after the password")
    csp = r.getheader("Content-Security-Policy"); ok("'sha256-" in csp and "script-src 'self'" not in csp and not r.getheader("X-Script") and r.getheader("Cache-Control") == "no-store", "headers of the page")
    ok(b"MAP-CONTENT" in call("GET", "/", cookie=s).text, "page without gzip")
    time.sleep(.05); put("two()"); ok(call("GET", "/", cookie=s).getheader("Content-Security-Policy") != csp, "a new page is picked up")
    a = SoftAuthenticator(O); new = lambda: call("POST", "/api/passkey/new", cookie=s).text.decode()
    ok(call("POST", "/api/passkey/add", {"credential": a.create(new(), origin="https://evil.test")}, s).status == 400, "passkey made on another site"); a.creds.clear()
    cred = a.create(new()); ok(call("POST", "/api/passkey/add", {"credential": cred, "name": "iPhone"}, s).status == 200, "add a passkey")
    ok(call("POST", "/api/passkey/add", {"credential": cred}, s).status == 400, "same answer twice")
    opt = lambda: call("POST", "/api/passkey/options").text.decode(); ver = lambda c: call("POST", "/api/passkey/verify", {"credential": c})
    ok(ver(a.get(opt(), tamper=True)).status == 401, "changed signature"); ok(ver(a.get(opt(), origin="https://evil.test")).status == 401, "signed for another site")
    o = opt(); g = a.get(o); r = ver(g); ok(r.status == 200, "sign in with the passkey"); f = sid(r); ok(ver(g).status == 401, "replay"); ok(ver(a.get(o)).status == 401, "used challenge")
    b = SoftAuthenticator(O); b.create(new()); ok(ver(b.get(opt())).status == 401, "unknown passkey"); ok(ver({}).status == 401, "empty answer")
    ok(b"MAP-CONTENT" in call("GET", "/", cookie=f).text, "page after the passkey")
    sql("UPDATE sessions SET created=created-1000"); ok(call("POST", "/api/passkey/new", cookie=f).status == 403 and call("GET", "/api/me", cookie=f).status == 200, "an older session may look, not add")
    f2 = sid(ver(a.get(opt()))); k = json.loads(call("GET", "/api/me", cookie=f2).text)["passkeys"]; ok(len(k) == 1 and k[0]["name"] == "iPhone", "list")
    ok(call("POST", "/api/lock", cookie=s).status == 200 and call("GET", "/api/me", cookie=s).status == 401 and call("GET", "/api/me", cookie=f2).status == 200, "lock one")
    sql("UPDATE sessions SET seen=seen-7300"); ok(call("GET", "/api/me", cookie=f2).status == 401, "locks after two hours without use")
    f3 = sid(ver(a.get(opt()))); sql("UPDATE sessions SET created=created-86500"); ok(call("GET", "/api/me", cookie=f3).status == 401, "locks after a day")
    f4 = sid(ver(a.get(opt()))); ok(call("POST", "/api/passkey/remove", {"id": k[0]["id"]}, f4).status == 200 and call("GET", "/api/me", cookie=f4).status == 401, "removing a passkey ends its sessions")
    ok(ver(a.get(json.dumps({"rpId": "atlas.test", "challenge": "AAAA"}))).status == 401, "removed passkey")
    for _ in range(4): call("POST", "/api/password", {"username": "me", "password": "no"})
    ok(call("POST", "/api/password", {"username": "me", "password": "right"}).status == 429, "password stops after eight wrong tries")
    ok(b"$2" not in open(DB, "rb").read() and f4.encode() not in open(DB, "rb").read(), "no password or session id in the database")
    ok(call("GET", "/manifest.webmanifest").status == 200 and call("GET", "/icon-180.png").text[:4] == b"\x89PNG", "home-screen files are public")
    print(f"front door: {n} checks passed")
finally: srv.kill()
