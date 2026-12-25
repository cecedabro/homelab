# Part of build.py: writes the page. All data goes in as one JSON blob, the page needs no network.
import shutil, subprocess
FAM = {'web': 0, 'call': 0, 'secret': 1, 'identity': 1, 'guard': 1, 'storage': 2, 'backup': 2, 'deploy': 3, 'watch': 4, 'hardware': 5, 'run': 5, 'control': 5}
order = [l['id'] for l in LAYERS]; assert {n['layer'] for n in N.values()} == set(order), {n['layer'] for n in N.values()} ^ set(order)
ids = sorted(N, key=lambda i: (order.index(N[i]['layer']), N[i]['group'].lower(), N[i]['name'].lower())); IX = {i: k for k, i in enumerate(ids)}
for i in ids: assert N[i]['facts'], i                      # nothing without a source
for e in EDGES.values(): assert e['src'], e
INW = {i: [p for p in pol(i, 'Ingress')] for i in WL if 'longhorn-job' not in N[i]['flags']}
nsl = sorted({w['ns'] for i, w in WL.items() if i in INW}); MX = [[[0, 0, 0, 0] for _ in nsl] for _ in nsl]
for a in INW:
    for b in INW:
        if WL[b]['kind'] == 'CronJob' or a == b: continue
        r = allowed(a, b)[0]; c = MX[nsl.index(WL[a]['ns'])][nsl.index(WL[b]['ns'])]; c[2] += 1; c[0] += r == 'allowed'; c[1] += r == 'open (no rule)'; c[3] += r == 'unknown'
        if r == 'allowed': N[b].setdefault('may', []).append(IX[a])
for i in INW:
    if not INW[i] and WL[i]['kind'] != 'CronJob': N[i]['openin'] = True
G2N = collections.defaultdict(list)
for k, g in enumerate(GAPS):
    for x in g['items']:
        if x['id']: x['i'] = IX[x['id']]; G2N[x['id']].append(k)
        x.pop('id')
out = []
for i in ids:
    n = N[i]; o = dict(id=i, k=n['kind'], l=order.index(n['layer']), g=n['group'], n=n['name'], s=mask(n.get('sub') or ''), f=[[a, b, c, d] for a, b, c, d in n['facts']])
    if n.get('containers'): o['c'] = [{**c, 'image': c['image']} for c in n['containers']]
    for a, b in (('may', 'may'), ('openin', 'open'), ('pin', 'pin'), ('copies', 'cp'), ('ns', 'ns'), ('wkind', 'w'), ('readme', 'rd')):
        if n.get(a): o[b] = n[a]
    if G2N[i]: o['gp'] = sorted(set(G2N[i]))
    out.append(o)
el = [[IX[e['a']], IX[e['b']], FAM[e['kind']], e['label'], e['src'], {'a': 1, 'b': 2}.get(e['dep'], 0), 1 if e['hard'] else 0, e['kind']] for e in EDGES.values()]
ix = lambda l, *k: [[IX[v] if j in k else v for j, v in enumerate(x)] for x in l]
FLOW = dict(at=CONN['at'], read=len(CONN['read']), unread=[x.split('/')[0] + '/' + (POD_WL.get(tuple(x.split('/')), x).split('/')[-1]) for x in CONN['unread']], skipped=len(CONN['skipped']), secs=CONN['seconds'],
    groups=[dict(id=g['id'], name=g['name'], icon=g['icon'], p=bool(g.get('platform')), m=[IX[i] for i in sorted(SHOW) if NSG[WL[i]['ns']] == g['id']]) for g in FL['groups']],
    who=[{**w, 'node': IX[w['node']]} for w in WHO], whol=WHOL, doors=[{**d, 'node': IX[d['node']] if d['node'] else None} for d in DOORS], ways=[dict(id=w['id'], name=w['name'], icon=w['icon'], sub=w['sub']) for w in FL['ways']],
    inl=ix(INL, 1), out=ix(OUTL, 0, 2), calls=ix(CALLS, 0, 1), data=ix(DATA, 0, 1), reach={IX[i]: [v[0], v[1]] for i, v in REACH.items() if i in SHOW}, tot={IX[i]: v for i, v in TOT.items()},
    sees=SEES, lookup=LOOKUP, routes=[{**x, 'steps': [{**s, 'a': IX[s['a']], 'b': IX[s['b']]} for s in x['steps']]} for x in ROUTES])
cap = []
for n in IP:
    d = next(iter((lhn[n]['status'].get('diskStatus') or {}).values())); cap.append(dict(i=IX['node/' + n], mem=mem.get(n), pods=sum(v for (a, b), v in podmem.items() if any(x['metadata']['name'] == b and ns_of(x) == a and x['spec'].get('nodeName') == n for x in PODS)), max=d['storageMaximum'], prom=d['storageScheduled'], free=d['storageAvailable']))
data = dict(sha=SHA, at=COLLECTED, layers=LAYERS, gloss=CUR['glossary'], nodes=out, edges=el, src=SRC, gaps=GAPS, open=OPEN, ns=nsl, mx=MX, flow=FLOW, cap=cap, capsrc=[metric('container_memory_working_set_bytes'), live('nodes.longhorn.io', 'longhorn-system', '…', 'status.diskStatus')])
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
# last safety net: nothing that looks like a private address, key or token may be in the page
for pat in (r'(?<![\d.])100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+(?!/)', r'\.ts\.net', r'BEGIN [A-Z ]*PRIVATE', r'gh[pousr]_[A-Za-z0-9]{20}', r'tskey-', r'eyJ[A-Za-z0-9_-]{20}', r'hvs\.', r'ntfy\.sh/\w'):
    m_ = re.search(pat, blob); assert not m_, ('private value in page', pat, blob[max(0, m_.start()-60):m_.end()+20])
if os.environ.get('ATLAS_DUMP'): open(os.environ['ATLAS_DUMP'], 'w').write(json.dumps(data))
html = open(HERE + '/page.html').read().replace('/*FLOWCSS*/', open(HERE + '/flow.css').read()).replace('/*FLOWJS*/', open(HERE + '/flow.js').read()); assert html.count('/*DATA*/null') == 1
js = html.split('<script>')[1].split('</script>')[0].replace('/*DATA*/null', '{}')
if shutil.which('node'):   # never write a page with a typo in its script
    c = subprocess.run(['node', '--check', '-'], input=js, text=True, capture_output=True); assert c.returncode == 0, c.stderr[:600]
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True); open(OUT, 'w').write(html.replace('/*DATA*/null', blob))
kinds = collections.Counter(SRC[f[3]][0] for n in N.values() for f in n['facts'])
print(f'{len(N)} components, {len(EDGES)} connections, {sum(len(n["facts"]) for n in N.values())} facts, {len(SRC)} sources {dict(kinds)}, {len(GAPS)} findings; {len(blob)/1e6:.1f} MB -> {OUT}')
if DIRTY: print('NOTE: uncommitted files, line links may be off:', DIRTY)
