#!/usr/bin/env python3
"""Which connections do the pods have open right now? Reads /proc/net/tcp in every pod that has `cat` (read-only),
a few times, and writes connections.json. No agent, no extra rights. Usage: connections.py <folder>

- closed connections stay listed for about a minute, so each round also catches short ones
- Ruilingen's pods are left out (other people use them); their side is still visible from the pods that connect to them
- addresses on the internet are never written down, only how many there are and which port
"""
import collections, concurrent.futures as cf, datetime, ipaddress, json, subprocess, sys, time
OUT = sys.argv[1]; ROUNDS, PAUSE = 4, 9; SKIP = ('ruilingen',)
TAILNET = ipaddress.ip_network('100.64.0.0/10'); PODNET = ipaddress.ip_network('10.42.0.0/16')
def get(*a): return json.loads(subprocess.run(['kubectl', 'get', *a, '-o', 'json'], capture_output=True, text=True, check=True, timeout=60).stdout)['items']
def addr(h):
    a, p = h.split(':'); b = bytes.fromhex(a); b = b''.join(b[i:i+4][::-1] for i in range(0, len(b), 4)); i = ipaddress.ip_address(b)
    return getattr(i, 'ipv4_mapped', None) or i, int(p, 16)
pods = [p for p in get('pods', '-A') if p['status'].get('phase') == 'Running' and not p['spec'].get('hostNetwork')]
podip = {p['status'].get('podIP'): f"{p['metadata']['namespace']}/{p['metadata']['name']}" for p in pods}
svcs = get('services', '-A'); svcip = {}
for s in svcs:
    k = f"{s['metadata']['namespace']}/{s['metadata']['name']}"
    for ip in [s['spec'].get('clusterIP')] + [x.get('ip') for x in (s['status'].get('loadBalancer') or {}).get('ingress') or []]:
        if ip and ip != 'None': svcip.setdefault(ip, {}).update({pt['port']: k for pt in s['spec'].get('ports') or []})
todo = [p for p in pods if not p['metadata']['namespace'].startswith(SKIP)]; how = {}
def read(p):
    m = p['metadata']; key = f"{m['namespace']}/{m['name']}"
    for c in ([how[key]] if key in how else [c['name'] for c in p['spec']['containers']]):
        if c is None: return p, ''
        try: r = subprocess.run(['kubectl', 'exec', '-n', m['namespace'], m['name'], '-c', c, '--', 'cat', '/proc/net/tcp', '/proc/net/tcp6'], capture_output=True, text=True, timeout=20)
        except subprocess.TimeoutExpired: continue
        if 'local_address' in r.stdout: how[key] = c; return p, r.stdout
    how[key] = None; return p, ''
rows = collections.defaultdict(lambda: [0, set()])
for n in range(ROUNDS):
    if n: time.sleep(PAUSE)
    with cf.ThreadPoolExecutor(12) as ex: got = list(ex.map(read, todo))
    for p, o in got:
        key = f"{p['metadata']['namespace']}/{p['metadata']['name']}"; L = [x.split() for x in o.splitlines() if ':' in x and 'local_address' not in x]
        listen = {addr(l[1])[1] for l in L if l[3] == '0A'}
        for l in L:
            if l[3] not in ('01', '06'): continue           # open, or closed less than a minute ago
            (a, ap), (b, bp) = addr(l[1]), addr(l[2])
            if b.is_loopback: continue
            inbound = ap in listen; port = ap if inbound else bp; s = str(b)
            if s in svcip and not inbound: to = ('service', svcip[s].get(bp) or next(iter(svcip[s].values())))
            elif s in podip: to = ('pod', podip[s])
            elif b in PODNET: continue                       # a node's own address: cannot tell who it was
            elif b in TAILNET: to = ('tailnet', '')
            elif b.is_global: to = ('internet', '')
            else: to = ('lan', s)
            if to[1] == key: continue
            tunnel = to[0] == 'internet' and str(a) != p['status'].get('podIP')
            if to[0] == 'internet' and port not in (22, 53, 80, 443, 587, 853, 7844): port = 0   # 0 = other ports
            r = rows[(key, 'in' if inbound else 'out', *to, port, tunnel)]; r[0] = max(r[0], 1); r[1].add((s, bp, ap))
at = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
json.dump(dict(at=at, seconds=ROUNDS * PAUSE + 60, read=[k for k, c in how.items() if c], unread=sorted(k for k, c in how.items() if not c),
    skipped=sorted(f"{p['metadata']['namespace']}/{p['metadata']['name']}" for p in pods if p not in todo),
    container={k: c for k, c in how.items() if c},
    rows=[dict(pod=k[0], dir=k[1], type=k[2], to=k[3], port=k[4], tunnel=k[5], n=len(v[1])) for k, v in sorted(rows.items())]), open(f'{OUT}/connections.json', 'w'))
print(f'connections: {len(rows)} kinds from {sum(1 for c in how.values() if c)} pods, {sum(1 for c in how.values() if not c)} pods have no way to look')
