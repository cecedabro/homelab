#!/usr/bin/env python3
"""Turns collected cluster state (collect.sh) plus this repo into one graph for the atlas page.

Rules that keep it honest:
- every fact and every connection carries a source: a live object, a metric, an SSH command, or file + line
- text from curated.yaml needs a quote; the build stops when a quote is not in the cited file
- no secret values: collect.sh never reads them. Tailscale addresses and names are masked here
Usage: build.py <collected folder> <output.html>
"""
import json, re, sys, os, subprocess, collections, datetime
import yaml
RAW, OUT = sys.argv[1], sys.argv[2]
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(HERE + '/../..')
def raw(n): return json.load(open(f'{RAW}/{n}.json'))
def items(n):
    fs = [n + '.json'] if os.path.exists(f'{RAW}/{n}.json') else [f for f in os.listdir(RAW) if f.startswith(n + '.') and f.endswith('.json')]
    assert len(fs) == 1, (n, fs); return json.load(open(f'{RAW}/{fs[0]}'))['items']
def git(*a): return subprocess.run(['git', '-C', ROOT, *a], capture_output=True, text=True, check=True).stdout.strip()
SHA = git('rev-parse', 'HEAD'); FILES = set(git('ls-files').splitlines())
# line numbers are only right when the files are the committed ones
DIRTY = [l[2:].strip() for l in git('status', '--porcelain', 'apps', 'docs', 'clusters', 'README.md').splitlines()]
COLLECTED = open(f'{RAW}/collected-at.txt').read().strip()
def mask(s):
    s = re.sub(r'\b100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\.\d+\.\d+\b(?!/)', '(Tailscale address)', str(s))
    s = re.sub(r'\b[a-z0-9-]+\.(tail[0-9a-f]+)\.ts\.net', '(Tailscale name)', s)
    return re.sub(r'(//)[^/@\s]+@', r'\1***@', s)

# ---------- sources ----------
SRC = []; _si = {}
def src(kind, ref, line=None):
    k = (kind, ref, line)
    if k not in _si: _si[k] = len(SRC); SRC.append([kind, mask(ref), line])
    return _si[k]
def live(kind, ns, name, field=''): return src('live', f"kubectl get {kind} {name}" + (f" -n {ns}" if ns else '') + (f"  →  {field}" if field else ''))
def metric(q): return src('metric', q)
HOSTDAY = dict(l.split('\t') for l in open(f'{RAW}/host-dates.tsv').read().splitlines()) if os.path.exists(f'{RAW}/host-dates.tsv') else {}
def ssh(node, cmd): return src('ssh', f'{node}: {cmd}' + (f'  (read on {HOSTDAY[node]})' if node in HOSTDAY else ''))
def rule(t): return src('rule', t)
_txt = {}
def text(f):
    if f not in _txt: _txt[f] = open(f'{ROOT}/{f}', encoding='utf-8').read()
    return _txt[f]
def fline(f, line): assert f in FILES, f; return src('git' if not f.endswith('.md') else 'doc', f, line)
class CiteError(Exception): pass
def cite(c):
    """c = 'path :: exact quote' -> source with line number"""
    f, q = [x.strip() for x in c.split(' :: ', 1)]
    t = text(f); n = re.sub(r'\s+', ' ', q)
    i = t.find(q)
    if i < 0:  # allow a quote that runs over a line break
        flat = ''; pos = []
        for j, ch in enumerate(t):
            if ch.isspace():
                if flat and flat[-1] == ' ': continue
                ch = ' '
            flat += ch; pos.append(j)
        k = flat.find(n)
        if k < 0: raise CiteError(f'quote not found in {f}: {q}')
        i = pos[k]
    return fline(f, t.count('\n', 0, i) + 1)

# ---------- graph ----------
N = {}; EDGES = {}
def node(id, kind, layer, group, name, **k):
    assert id not in N, id
    N[id] = dict(id=id, kind=kind, layer=layer, group=group, name=mask(name), facts=[], flags=[], **k); return N[id]
def fact(id, label, value, s, sect='Facts'):
    if value in (None, '', [], {}): return
    if isinstance(value, bool): value = 'yes' if value else 'no'
    if isinstance(value, (list, tuple, set)): value = ', '.join(map(str, value))
    N[id]['facts'].append([sect, label, mask(value), s])
def edge(a, b, kind, label, s, dep=None, hard=True):
    """a -> b is the direction things flow. dep: 'a' = a needs b, 'b' = b needs a."""
    assert a in N and b in N, (a, b)
    k = (a, b, kind)
    if k in EDGES:
        e = EDGES[k]
        if s not in e['src']: e['src'].append(s)
        if label and label not in e['label'].split(' · '): e['label'] = (e['label'] + ' · ' + label).strip(' ·')
        return e
    EDGES[k] = dict(a=a, b=b, kind=kind, label=mask(label), src=[s], dep=dep, hard=hard); return EDGES[k]

# ---------- git index: which file and line defines an object ----------
GITOBJ = {}; GITDOC = {}
def mark(n):
    if isinstance(n, yaml.MappingNode): return {k.value: (v, k.start_mark.line + 1) for k, v in n.value}
    return {}
CLUSTER_SCOPED = {'Namespace','PersistentVolume','ClusterRole','ClusterRoleBinding','StorageClass','ClusterSecretStore','ClusterIssuer','CustomResourceDefinition','PriorityClass'}
kust_ns = {}
for f in sorted(FILES):
    if f.endswith('kustomization.yaml'):
        d = yaml.safe_load(text(f)) or {}
        if d.get('namespace'): kust_ns[os.path.dirname(f)] = d['namespace']
for f in sorted(FILES):
    if not f.endswith(('.yaml', '.yml')) or not f.startswith(('apps/', 'clusters/')) or os.path.basename(f).startswith('values') or f.endswith('-values.yaml'): continue
    for doc in yaml.compose_all(text(f), Loader=yaml.SafeLoader):
        m = mark(doc) if doc else {}
        if 'kind' not in m or 'metadata' not in m: continue
        kind = m['kind'][0].value; md = mark(m['metadata'][0])
        if 'name' not in md: continue
        ns = md['namespace'][0].value if 'namespace' in md else kust_ns.get(os.path.dirname(f), '')
        if kind in CLUSTER_SCOPED: ns = ''
        name = md['name'][0].value; line = m['kind'][1]
        GITOBJ[(kind, ns, name)] = (f, line); GITDOC[(kind, ns, name)] = (f, doc.start_mark.line + 1, doc.end_mark.line + 1)
def gitsrc(kind, ns, name):
    r = GITOBJ.get((kind, ns, name)); return fline(*r) if r else None
def addgit(id, kind, ns, name):
    s = gitsrc(kind, ns, name)
    if s is not None: fact(id, 'Defined in', GITOBJ[(kind, ns, name)][0], s, 'Where it comes from'); N[id]['git'] = GITOBJ[(kind, ns, name)][0]
    return s
def find_in(f, pat, a=1, b=10**9):
    return [(i, l) for i, l in enumerate(text(f).splitlines(), 1) if a <= i <= b and re.search(pat, l) and not l.lstrip().startswith('#')]

def gib(b): b = float(b); return f'{b/2**30:.0f} GiB' if b >= 10*2**30 else f'{b/2**30:.1f} GiB' if b >= 2**30 else f'{b/2**20:.0f} MiB'
def qty(q):
    m = re.fullmatch(r'([\d.]+)([A-Za-z]*)', str(q)); u = {'': 1, 'Ki': 2**10, 'Mi': 2**20, 'Gi': 2**30, 'Ti': 2**40, 'k': 1e3, 'M': 1e6, 'G': 1e9, 'm': 1e-3}
    return float(m[1]) * u[m[2]]
def lab(o): return o['metadata'].get('labels') or {}
def ann(o): return o['metadata'].get('annotations') or {}
def ns_of(o): return o['metadata'].get('namespace', '')
def match(sel, labels):
    sel = sel or {}
    if any(labels.get(k) != v for k, v in (sel.get('matchLabels') or {}).items()): return False
    for e in sel.get('matchExpressions') or []:
        v = labels.get(e['key']); op = e['operator']
        if op == 'In' and v not in e['values']: return False
        if op == 'NotIn' and v in e['values']: return False
        if op == 'Exists' and v is None: return False
        if op == 'DoesNotExist' and v is not None: return False
    return True
def prom(n): return [(r['metric'], float(r['value'][1])) for r in raw('prom-' + n)['data']['result']]

# groups of namespaces: platform or apps
PLATFORM = {'kube-system','flux-system','openbao','external-secrets','cert-manager','metallb-system','cloudflare','longhorn-system','system-upgrade','homepage','portainer','monitoring'}
nss = items('namespaces'); NSL = {n['metadata']['name']: lab(n) for n in nss}
exec(open(HERE + '/extract.py').read())
exec(open(HERE + '/curate.py').read())
exec(open(HERE + '/flow.py').read())
exec(open(HERE + '/gaps.py').read())
exec(open(HERE + '/render.py').read())
