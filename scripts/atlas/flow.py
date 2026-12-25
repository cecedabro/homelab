# Part of build.py: the traffic view. Adds what was seen live, then works out ways in, ways out, inside traffic and the routes.
CONN = raw('connections'); FL = yaml.safe_load(open(HERE + '/flow.yaml')); fbad = []
SEEN = {}                                                    # (a, b) -> ports; only connections that were really open
hm = CONN['at'][11:16] + ' UTC on ' + CONN['at'][:10]
def saw(pod, other, port):
    ns, p = pod.split('/'); return src('seen', f"kubectl exec -n {ns} {p} -c {CONN['container'][pod]} -- cat /proc/net/tcp  →  {other}" + (f', port {port}' if port else '') + f', at {hm}')
def wl_of(kind, to):
    ns, nm = to.split('/')
    if kind == 'pod': return [POD_WL[(ns, nm)]] if (ns, nm) in POD_WL and POD_WL[(ns, nm)] in WL else []
    t = [x for x in svc_targets(ns, nm) if x in WL]; return t if len(t) == 1 else []
TRF = wid('Deployment', 'kube-system', 'traefik'); CFD = wid('Deployment', 'cloudflare', 'cloudflared'); NETOUT = {}
for r in CONN['rows']:
    me = POD_WL.get(tuple(r['pod'].split('/')))
    if me not in WL or r['type'] in ('tailnet',) and r['dir'] == 'in': continue
    if r['type'] == 'internet':
        if r['dir'] == 'out': NETOUT.setdefault(me, []).append((r['tunnel'], r['port'], r['n'], saw(r['pod'], f"{r['n']} connections to the internet" + (' from the VPN address' if r['tunnel'] else ''), r['port'])))
        continue
    if r['type'] == 'service' and r['to'] == 'default/kubernetes' and r['dir'] == 'out':
        edge(me, 'k3s/api', 'control', 'asks the Kubernetes API', saw(r['pod'], 'connected to the Kubernetes API', r['port'])); SEEN[(me, 'k3s/api')] = {r['port']}; continue
    if r['type'] not in ('service', 'pod'): continue
    for o in wl_of(r['type'], r['to']):
        a, b = (me, o) if r['dir'] == 'out' else (o, me)
        if a == b or 'longhorn-system' in (WL[a]['ns'], WL[b]['ns']): continue
        s = saw(r['pod'], ('connected to ' if r['dir'] == 'out' else 'has a visitor: ') + r['to'], r['port']); SEEN.setdefault((a, b), set()).add(r['port'])
        ex = [e for (x, y, k), e in EDGES.items() if x == a and y == b and k in ('call', 'web', 'watch', 'deploy')]
        if ex:
            for e in ex: e['src'].append(s) if s not in e['src'] and len(e['src']) < 6 else None
        elif WL[a]['ns'] == 'monitoring' and WL[b]['ns'] != 'monitoring' or WL[a]['name'] == 'homepage': edge(a, b, 'watch', 'checks', s)
        elif a in (TRF, CFD): edge(a, b, 'web', 'passes visitors to', s, dep=None)
        else: edge(a, b, 'call', 'connects to', s)
for (a, b) in SEEN:                                          # the firewall model must agree with what really happens
    if a in WL and b in WL and allowed(a, b)[0] == 'blocked': print('CHECK: seen, but the firewall rules say blocked:', a, b, allowed(a, b)[1])

# ----- what an app may do towards the internet, from the firewall rules -----
def reach(i):
    if WL[i]['ps'].get('hostNetwork'): return 'open', [live(PLAIN[WL[i]['kind']], WL[i]['ns'], WL[i]['name'], 'hostNetwork: rules do not count')]
    ps_ = pol(i, 'Egress')
    if not ps_: return 'open', [live('networkpolicy', WL[i]['ns'], '(no rule for outgoing traffic)')]
    ports = set(); used = []
    for p in ps_:
        for r in p['spec'].get('egress') or []:
            if not r.get('to') or any((x.get('ipBlock') or {}).get('cidr') == '0.0.0.0/0' for x in r['to']):
                ports |= {str(x.get('port', 'all')) for x in r.get('ports') or [{}]}; used.append(p)
    f = used or ps_; s = [gitsrc('NetworkPolicy', ns_of(p), p['metadata']['name']) or live('networkpolicy', ns_of(p), p['metadata']['name']) for p in f[:3]]
    return ('blocked' if not used else 'open' if 'all' in ports else 'ports ' + ', '.join(sorted(ports, key=int))), s
REACH = {i: reach(i) for i in WL if 'longhorn-job' not in N[i]['flags']}
for i, (v, s) in REACH.items():
    fact(i, 'May reach the internet', {'blocked': 'no, a firewall rule blocks it', 'open': 'yes, no rule stops it'}.get(v, 'only on ' + v), s[0], 'Traffic')

# ----- measured totals -----
def perwl(n):
    t = collections.Counter()
    for m, v in prom(n):
        o = POD_WL.get((m.get('namespace'), m.get('pod')))
        if o in WL and not WL[o]['ps'].get('hostNetwork'): t[o] += v
    return t
def size(b): return f'{b/1e9:.1f} GB' if b >= 1e8 else f'{b/1e6:.0f} MB' if b >= 1e6 else 'less than 1 MB'
TOT = {}
for nm, lb in (('netout', 'Sent in one day'), ('netin', 'Received in one day')):
    for i, v in perwl(nm).items(): fact(i, lb, f'{size(v)}, inside and outside traffic together', metric(f"container_network_{'transmit' if nm == 'netout' else 'receive'}_bytes_total" + '{interface="eth0"}, last 24 hours, pods that run now'), 'Traffic'); TOT.setdefault(i, {})[nm] = size(v)
for m, v in prom('webreq'):
    sv = m.get('service', '').split('@')[0]
    for (ns, nm) in SVC:
        if re.fullmatch(re.escape(f'{ns}-{nm}-') + r'\w+', sv):
            for t in svc_targets(ns, nm):
                if t in WL: fact(t, 'Requests through Traefik in one day', f'{v:.0f}', metric('traefik_service_requests_total, last 24 hours'), 'Traffic')

# ----- live checks that fill in the "who sees what" texts -----
rd = lambda f: [l.split('\t') for l in open(f'{RAW}/{f}').read().splitlines() if l.strip()]
DNSN = collections.defaultdict(list)
for n, ip in rd('dns-servers.tsv'): DNSN[n].append(ip)
cdn = next(p['spec']['nodeName'] for p in PODS if lab(p).get('k8s-app') == 'kube-dns')
KNOWN = {'1.1.1.1': 'Cloudflare', '1.0.0.1': 'Cloudflare', '8.8.8.8': 'Google', '8.8.4.4': 'Google', '9.9.9.9': 'Quad9', '192.168.50.1': 'your router'}
dsrc = live('pod', 'kube-system', '-l k8s-app=kube-dns', 'nodeName ' + cdn); d2 = src('live', f'kubectl exec -n monitoring <node-exporter on {cdn}> -- cat /etc/resolv.conf'); d3 = src('live', 'kubectl get configmap coredns -n kube-system  →  Corefile: forward . /etc/resolv.conf')
assert 'forward . /etc/resolv.conf' in open(f'{RAW}/corefile.txt').read(), 'CoreDNS works differently now: check the DNS text'
vpn = open(f'{RAW}/vpn.txt').read(); vm = re.search(r'Public IP address is <address> \((.+?)\)', vpn); assert not re.search(r'\d+\.\d+\.\d+\.\d+', vpn)
PUBD = rd('public-dns.tsv'); cfnet = [__import__('ipaddress').ip_network(x) for x in ('104.16.0.0/13', '104.24.0.0/14', '172.64.0.0/13', '188.114.96.0/20', '162.158.0.0/15')]
isc = lambda ip: any(__import__('ipaddress').ip_address(ip) in x for x in cfnet)
pubn = sorted({h for h, _ in PUBD if '.home.' not in h}); notcf = sorted({h for h, ip in PUBD if '.home.' not in h and not isc(ip)})
if notcf: print('CHECK: public names that do not lead to Cloudflare:', notcf)
seen_vpn = [x for x in NETOUT.get(wid('Deployment', 'media', 'qbittorrent'), [])]; leak = [x for x in seen_vpn if not x[0]]
LIVE = {
    'publicdns': [src('live', f'dig +short {h}  →  an address of Cloudflare') for h in pubn if h not in notcf][:3],
    'homedns': [src('live', f'dig +short {h}  →  {ip}') for h, ip in PUBD if '.home.' in h],
    'vpn': ([src('live', 'kubectl logs deploy/qbittorrent -n media -c gluetun  →  Public IP address is … ' + f'({vm[1]})')] if vm else []) + [x[3] for x in seen_vpn if x[0]][:1],
    'vpndns': [src('live', 'kubectl logs deploy/qbittorrent -n media -c gluetun  →  ready and using DNS server with dot upstream resolvers')] if 'dot upstream' in vpn else []}
names = [KNOWN.get(x, x) for x in DNSN[cdn]]
def fill(x):
    if x['who'] == 'dns': return dict(who=' and '.join(names), t='Every site name your apps look up, because your cluster asks them directly. These lookups are not encrypted, so your internet provider can read them too.', src=[d2, d3, dsrc], g=False)
    s = list(LIVE[x['live']]) if x.get('live') else []; assert s or not x.get('live'), ('no live proof for', x)
    for c in [x['cite']] if x.get('cite') else []:
        try: s.append(cite(c))
        except CiteError as e: fbad.append(str(e))
    return dict(who=x.get('who'), t=x['t'].replace('{vpn}', f"A Mullvad address in {vm[1].split(', ')[-1]}, {vm[1].split(', ')[0]}. Not your home address." if vm else ''), src=s, g=bool(x.get('general')))
SEES = {k: [fill(x) for x in v] for k, v in FL['sees'].items()}; LOOKUP = [fill({**x, 'who': None}) for x in FL['lookup']]
if leak: print('CHECK: qBittorrent has connections outside the VPN:', leak)

# ----- groups -----
NSG = {n: g['id'] for g in FL['groups'] for n in g['ns']}; lost = sorted({w['ns'] for w in WL.values()} - set(NSG))
if lost: FL['groups'].append(dict(id='other', name='Not sorted yet', icon='cube', ns=lost)); NSG.update({n: 'other' for n in lost}); print('NOTE: add these namespaces to a group in flow.yaml:', lost)
SHOW = [i for i in WL if 'longhorn-job' not in N[i]['flags'] and not (WL[i]['ns'] == 'longhorn-system' and i in N and 'engine-image' in i)]
WAYOF = {t: w['id'] for w in FL['ways'] for t in w.get('to', [])}
def e_of(a, b): return [e for (x, y, k), e in EDGES.items() if x == a and y == b]
def srcs_(es): out = []; [out.append(s) for e in es for s in e['src'] if s not in out]; return out

# ----- ways in: who -> door -> app -----
INL = []   # [door, app, label, sources, seen]
for i in SHOW:
    for (a, b, k), e in list(EDGES.items()):
        if b != i: continue
        if a.startswith('pub/') and k == 'web': INL.append(['tunnel', i, N[a]['name'], e['src'], (CFD, i) in SEEN])
        if a.startswith('svc/'):
            for (h, s, k2), e2 in list(EDGES.items()):
                if s != a or k2 != 'web': continue
                if h.startswith('host/'): INL.append(['traefik', i, N[h]['name'], e2['src'] + e['src'], (TRF, i) in SEEN])
                if h.startswith('ip/') and i != TRF: INL.append(['address', i, N[h]['name'], e2['src'] + e['src'], False])
        if a == 'ext/tailscale': INL.append(['tailscale', i, 'its own Tailscale device', e['src'], False])
for i, a, b in [(x[1], x[0], x) for x in INL if x[0] in ('tunnel', 'traefik') and x[4]]:   # attach the proof itself
    d = CFD if a == 'tunnel' else TRF; b[3] = b[3] + [s for e in e_of(d, i) for s in e['src'] if SRC[s][0] == 'seen' and s not in b[3]]
DOORS = [dict(id='tunnel', name='Cloudflare Tunnel', icon='cloud', sub='the only way in from the internet', node=CFD), dict(id='traefik', name='Traefik', icon='door', sub='the home names, with https', node=TRF),
         dict(id='address', name='Own address', icon='plug', sub='straight to the app, without https', node=None), dict(id='tailscale', name='Tailscale device', icon='link', sub='the terminal only', node='ext/tailscale')]
def C(*c): return [cite(x) for x in c]
WHO = [dict(id='visitors', name='People on the internet', icon='globe', node='ext/visitors'), dict(id='lan', name='You, at home', icon='house', node='ext/lan'),
       dict(id='road', name='You, on the road', icon='phone', node='ext/phone'), dict(id='players', name='Minecraft friends', icon='game', node='ext/pi')]
WHOL = [['visitors', 'tunnel', 'the public names', C('docs/architecture/network.md :: the only way in from the internet; cloudflared dials out, so no port is open at home')],
        ['lan', 'traefik', 'the home names', C('docs/architecture/network.md :: single HTTPS entry point at **192.168.50.100**, routes by hostname')],
        ['lan', 'address', 'an address on your network', C('docs/architecture/network.md :: ## LoadBalancer IPs')],
        ['road', 'traefik', 'the home names, over Tailscale', C('docs/architecture/network.md :: works only at home or over Tailscale')],
        ['road', 'tailscale', 'straight to the terminal', C('docs/architecture/network.md :: it is its own device in Tailscale, so it also works when Traefik or the LAN names do not')],
        ['players', 'address', 'through the relay, over Tailscale', C('docs/architecture.md :: Pi 2 relay ─(Tailscale, through cp-01)─► .104 / .113')]]

# ----- ways out: app -> way -> destination -----
OUTL = []   # [app, way, destination, label, sources, seen]
unk = 'ext/somewhere'
for i in SHOW:
    dest = [(b, e) for (a, b, k), e in list(EDGES.items()) if a == i and b.startswith('ext/') and b not in ('ext/pc', 'ext/phone', 'ext/tailscale', 'ext/cf-tunnel')]
    net = NETOUT.get(i, []); used = set()
    for b, e in dest:
        w = WAYOF.get(b, 'home'); pr = [x for x in net if x[0] == (w == 'mullvad')]; one = len({WAYOF.get(q, 'home') for q, _ in dest}) == len(dest)
        # an open internet connection proves the destination only when the app has one known destination on that way
        OUTL.append([i, w, b, e['label'], e['src'] + ([x[3] for x in pr] if one else []), bool(pr) and one]); used |= {x[3] for x in pr}
    left = [x for x in net if not dest]
    if left:
        if unk not in N:
            node(unk, 'service-ext', 'outside', 'Sites the apps use', 'Sites we cannot name', sub='seen, but not where'); fact(unk, 'About', 'These apps had a connection to the internet when the atlas looked. The address is not kept, and no doc says which site it is.', rule('an open connection to a public address, from an app without a known destination'))
        e = edge(i, unk, 'call', 'is connected to', left[0][3]); [e['src'].append(x[3]) for x in left[1:] if x[3] not in e['src']]
        OUTL.append([i, 'home', unk, 'is connected to', e['src'], True])
for a, cmd, line in rd('reports-home.tsv') if os.path.getsize(f'{RAW}/reports-home.tsv') else []:
    ns, nm = a.split('/'); i = next(x for x in WL if WL[x]['ns'] == ns and WL[x]['name'] == nm); s = src('live', f'{cmd}  →  "{line}"'); mk = 'ext/grafana-stats'
    if mk not in N: node(mk, 'service-ext', 'outside', 'Sites the apps use', 'Grafana Labs', sub='usage reports'); fact(mk, 'About', 'The maker of Grafana and Alloy. Both programs send it a usage report on their own.', s)
    OUTL[:] = [x for x in OUTL if not (x[0] == i and x[2] == unk)]; old = EDGES.pop((i, unk, 'call'), None)
    e = edge(i, mk, 'call', 'sends usage reports to', s); [e['src'].append(x[3]) for x in NETOUT.get(i, []) if x[3] not in e['src']]; OUTL.append([i, 'home', mk, 'sends usage reports to', e['src'], True])
if unk in N and not any(x[2] == unk for x in OUTL): N.pop(unk)
OUTL.append([CFD, 'tunnel', 'ext/cf-tunnel', 'keeps the tunnel open to', srcs_(e_of('ext/cf-tunnel', CFD)), False])

# ----- inside: app -> app, and app -> data -----
CALLS = [[a, b, e['label'], e['src'], (a, b) in SEEN] for (a, b, k), e in EDGES.items() if k == 'call' and a in WL and b in WL or k == 'watch' and a in WL and b in WL and (a, b) in SEEN and WL[a]['ns'] == WL[b]['ns'] == 'monitoring']
CALLS += [[a, 'ext/pc', e['label'], e['src'], False] for (a, b, k), e in EDGES.items() if k == 'call' and a in WL and b == 'ext/pc']
DATA = []
for (a, b, k), e in EDGES.items():
    if k != 'storage' and not (k == 'backup' and ('nasdir/' in a or 'nasdir/' in b)): continue
    i, t = (a, b) if a in WL else (b, a)
    if i in SHOW and (t.startswith(('vol/', 'nasdir/')) or t == 'nas'): DATA.append([i, t, e['label'], e['src'], 'w' if i == a else 'r'])

# ----- routes: every step must be a connection of the atlas -----
HOPS = {'service', 'host', 'address', 'entry'}; ADJ = collections.defaultdict(list)
for (a, b, k), e in EDGES.items():
    if k in ('web', 'call', 'storage', 'backup', 'deploy', 'control', 'watch', 'secret'): ADJ[a].append((b, e)); ADJ[b].append((a, e))
def find_link(a, b):
    q = [(a, [])]; done = {a}
    while q:
        x, p = q.pop(0)
        for y, e in ADJ[x]:
            if y == b: return p + [e]
            if y not in done and N[y]['kind'] in HOPS and len(p) < 3: done.add(y); q.append((y, p + [e]))
ROUTES = []
for r in FL['routes']:
    st = []
    for s in r['steps']:
        for x in (s['from'], s['to']):
            if x not in N: fbad.append(f"route {r['id']}: unknown component {x}")
        if any(x not in N for x in (s['from'], s['to'])): continue
        l = e_of(s['from'], s['to']) or find_link(s['from'], s['to']); sr = srcs_(l) if l else []
        o = next((x for x in OUTL if x[0] == s['from'] and x[2] == s['to'] and x[5]), None)   # proof of the way out itself
        if o: sr = [x for x in o[4] if SRC[x][0] == 'seen'] + sr
        if s.get('cite'):
            try: sr.append(cite(s['cite']))
            except CiteError as e: fbad.append(str(e))
        if not sr: fbad.append(f"route {r['id']}: no connection in the atlas from {s['from']} to {s['to']}")
        sn = [x for x in sr if SRC[x][0] == 'seen'] or ([x[3] for x in NETOUT.get(s['from'], [])][:1] if s.get('way') == 'mullvad' else [])
        st.append(dict(a=s['from'], b=s['to'], t=s['t'], w=s.get('way'), src=(sn[:1] + [x for x in sr if x not in sn])[:4], seen=bool(sn)))
    ROUTES.append(dict(id=r['id'], name=r['name'], icon=r['icon'], steps=st))
if fbad: sys.exit('TRAFFIC MODEL IS OUT OF DATE:\n  ' + '\n  '.join(sorted(set(fbad))))
print(f"traffic: {len(SEEN)} connections seen live, {len(INL)} ways in, {len(OUTL)} ways out, {len(CALLS)} calls inside ({sum(c[4] for c in CALLS)} seen), {len(ROUTES)} routes")
