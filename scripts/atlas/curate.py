# Part of build.py: things only the docs know, each checked against its quote.
CUR = yaml.safe_load(open(HERE + '/curated.yaml')); bad = []
def cites(c):
    out = []
    for x in ([c] if isinstance(c, str) else c):
        try: out.append(cite(x))
        except CiteError as e: bad.append(str(e))
    return out
for n in CUR['nodes']:
    cs = cites(n['cite']); node(n['id'], n['kind'], n['layer'], n['group'], n['name'], sub=n.get('sub', ''))
    for i, c in enumerate(cs): fact(n['id'], 'About' if i == 0 else 'See also', n.get('text') or n.get('sub'), c)
def expand(p):
    if p.endswith('/*'): return [i for i in N if i.startswith(p[:-1])]
    if p not in N: bad.append(f'unknown component {p}'); return []
    return [p]
for e in CUR['edges']:
    cs = cites(e['cite'])
    for a in expand(e['a']):
        for b in expand(e['b']):
            for c in cs: edge(a, b, e['kind'], e['label'], c, dep=e.get('need') or None, hard=e['kind'] != 'call' or b == 'ext/mullvad')
PUBW = {'cedricschippers.dev': 'portfolio/portfolio-site', 'hva-portfolio': 'hva/portfolio-web', 'jellyfin': 'media/jellyfin', 'scopeo': 'scopeo/scopeo', 'dewdrop': 'dewdrop/dewdrop', 'scrum': 'scrum-agent/scrum-agent', 'ruilingen.app': 'ruilingen/ruilingen', 'test.ruilingen.app': 'ruilingen-test/ruilingen-test'}
for e in list(EDGES.values()):   # public name -> the app it ends at, same citation as the tunnel edge
    if e['a'] == wid('Deployment', 'cloudflare', 'cloudflared') and e['label'] in PUBW:
        p = next(i for i in N if i.startswith('pub/') and (i[4:] == e['label'] or i[4:] == e['label'] + '.cedricschippers.dev')); assert e['b'] == 'Deployment/' + PUBW[e['label']]
        edge(p, e['b'], 'web', 'ends at', e['src'][0], dep='a')
for id, w in WL.items():
    for nm, s in w.get('pc', []):
        edge(id, 'ext/pc', 'call', 'calls' if nm.startswith('from') else f'calls (setting {nm})', s, dep='a', hard=False)
LAYERS = []
for l in CUR['layers']:
    LAYERS.append(dict(id=l['id'], name=l['name'], short=l['short'], body=[dict(t=p['t'], src=cites(p['cite']) if 'cite' in p else []) for p in l['body']]))
# what each app is for: first line of its README, and its row in the docs
for id, w in WL.items():
    f = N[id].get('git') or N[id].get('values') or ''; d = os.path.dirname(f); rd = d + '/README.md'
    if rd in FILES:
        N[id]['readme'] = rd
        for i, l in enumerate(text(rd).splitlines(), 1):
            if l.strip() and not l.startswith(('#', '|', '>', '-', '`', '!')):
                fact(id, 'README of its folder', re.sub(r'\[([^\]]*)\]\([^)]*\)|\*\*|`', lambda m: m[1] or '', l.strip()), fline(rd, i), 'About'); break
AP = 'docs/architecture/apps.md'
plain = lambda t: re.sub(r'\[([^\]]*)\]\([^)]*\)|\*\*|`', lambda m: m[1] or '', t); tab = None; ROWS = 0
for i, l in enumerate(text(AP).splitlines(), 1):
    if not l.startswith('|'): tab = None; continue
    cells = [c.strip() for c in l.strip().strip('|').split('|')]
    if tab is None: tab = cells[0]; continue
    if set(l) <= set('|-: '): continue
    assert tab in ('App', 'Namespace', 'Part'), ('unknown table in apps.md', tab)
    why = plain(cells[-1]); who = plain(cells[1]) if len(cells) > 2 else ''; only_link = re.fullmatch(r'[\w.-]+\.md', why); used = 0
    keys = re.findall(r'`([^`]+)`', cells[0]) if tab != 'App' else [x.strip().lower() for x in re.split(r',| and |\(|\+', plain(cells[0]))]
    for id, w in WL.items():
        if tab == 'Namespace' and w['ns'] in keys: fact(id, 'What its namespace holds', who if only_link else f'{who}: {why}', fline(AP, i), 'About'); used += 1
        elif tab == 'Part' and w['ns'] == 'assistant' and w['name'] in keys: fact(id, 'Why it is here', why, fline(AP, i), 'About'); used += 1
        elif tab == 'App' and w['ns'] in ('media', 'scopeo') and w['name'] in keys: fact(id, 'Why it is here', why, fline(AP, i), 'About'); used += 1
    if not used: print('apps.md row matches no app:', l[:90])
if bad: sys.exit('CURATED TEXT IS OUT OF DATE:\n  ' + '\n  '.join(sorted(set(bad))))
for n in N.values(): assert n['kind'] in CUR['glossary'], n['kind']
