#!/usr/bin/env python3
"""Repo checks that need more than grep: READMEs, unlisted manifests, incident index, rule block, links, change rows.
Used by scripts/check.sh (local and GitHub Actions). Prints one line per problem, exits 1 if any."""
import os, re, sys, glob
import yaml

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(root)
errs = []
def err(m): errs.append(m)

# 1. every apps/<name> folder has a README.md
GROUPS = {'platform', 'media', 'monitoring', 'projects', 'ruilingen'}   # grouping folders under apps/ (see apps/README.md)
app_dirs = []
for d in sorted(os.listdir('apps')):
    p = os.path.join('apps', d)
    if not os.path.isdir(p): continue
    if d in GROUPS: app_dirs += [os.path.join(p, x) for x in sorted(os.listdir(p)) if os.path.isdir(os.path.join(p, x))]
    else: app_dirs.append(p)
for p in app_dirs:
    if not os.path.exists(os.path.join(p, 'README.md')):
        err(f'{p}: missing README.md (template: apps/README-TEMPLATE.md)')

# 2. manifests that look applicable but are not referenced by any kustomization (allowlist: scripts/unlisted-manifests.txt)
def kust_refs(kfile):
    refs = set(); base = os.path.dirname(kfile)
    doc = yaml.safe_load(open(kfile)) or {}
    for r in doc.get('resources', []) or []:
        t = os.path.normpath(os.path.join(base, r))
        if os.path.isdir(t):
            sub = os.path.join(t, 'kustomization.yaml')
            if os.path.exists(sub): refs.add(os.path.normpath(sub)); refs |= kust_refs(sub)
        else: refs.add(t)
    return refs
listed = kust_refs('apps/kustomization.yaml') | {'apps/kustomization.yaml'}
allow = set()
if os.path.exists('scripts/unlisted-manifests.txt'):
    allow = {l.split('#')[0].strip() for l in open('scripts/unlisted-manifests.txt') if l.split('#')[0].strip()}
unlisted = set()
for f in sorted(glob.glob('apps/**/*.y*ml', recursive=True)):
    if f in listed or os.path.basename(f).startswith('values') or os.path.basename(f) == 'kustomization.yaml': continue
    if '/dashboards/' in f or '/pwa/' in f: continue
    try: docs = [d for d in yaml.safe_load_all(open(f)) if d]
    except Exception as e: err(f'{f}: YAML parse error: {e}'); continue
    if any(isinstance(d, dict) and 'kind' in d and 'apiVersion' in d for d in docs): unlisted.add(f)
for f in sorted(unlisted - allow): err(f'{f}: manifest not listed in apps/kustomization.yaml (list it, or add it to scripts/unlisted-manifests.txt with a reason)')
for f in sorted(allow - unlisted): err(f'scripts/unlisted-manifests.txt: {f} is no longer unlisted or missing; remove the line')

# 2b. Flux leaves image and archive files out of its copy of the repo. A generator that needs one breaks the build of ALL apps
for f in sorted(x for x in listed if x.endswith('kustomization.yaml')):
    for g in (yaml.safe_load(open(f)) or {}).get('configMapGenerator', []) or []:
        for x in g.get('files', []) or []:
            if re.search(r'\.(jpe?g|gif|png|wmv|flv|zip|tar\.gz)$', x.split('=')[-1]): err(f'{f}: Flux ignores {x}; store it without that extension')

# 3. YAML parses everywhere
for f in sorted(glob.glob('**/*.y*ml', recursive=True)):
    if f.startswith(('.git/', 'clusters/homelab/flux-system/gotk-components')): continue
    try: list(yaml.safe_load_all(open(f)))
    except Exception as e: err(f'{f}: YAML parse error: {str(e).splitlines()[0]}')

# 4. incident index matches files
inc_dir = 'docs/incidents'
idx = open(f'{inc_dir}/README.md').read()
files = {f for f in os.listdir(inc_dir) if re.match(r'\d{4}-\d\d-\d\d-.*\.md$', f)}
linked = set(re.findall(r'\]\(([\d-]+[^)]*\.md)\)', idx))
for f in sorted(files - linked): err(f'{inc_dir}/{f}: not in the incident index')
for f in sorted(linked - files): err(f'{inc_dir}/README.md: links to missing {f}')

# 5. hard-rule block identical in AGENTS.md and CLAUDE.md
def block(p):
    m = re.search(r'<!-- hard-rules:start -->.*?<!-- hard-rules:end -->', open(p).read(), re.S)
    return m.group(0) if m else None
a, c = block('AGENTS.md'), block('CLAUDE.md')
if not a or not c: err('AGENTS.md/CLAUDE.md: hard-rules block markers missing')
elif a != c: err('AGENTS.md and CLAUDE.md: hard-rules blocks differ')

# 6. change rows have anchor + tag, anchors unique
TAGS = 'app-new app-change incident node storage network secret monitoring backup ruilingen docs'.split()
for f in sorted(glob.glob('docs/changes/changes-*.md')):
    ids = set()
    for n, l in enumerate(open(f), 1):
        if l.startswith('|') and not l.startswith('| Change |') and not l.startswith('|---'):
            m = re.match(r'\| <a id="(\d{4}-\d\d-\d\d-\d+)"></a>\[([a-z-]+)\] ', l)
            if not m: err(f'{f}:{n}: row lacks `<a id="YYYY-MM-DD-N"></a>[tag]` prefix'); continue
            if m.group(2) not in TAGS: err(f'{f}:{n}: unknown tag [{m.group(2)}]')
            if m.group(1) in ids: err(f'{f}:{n}: duplicate anchor {m.group(1)}')
            if not m.group(1).startswith(os.path.basename(f)[8:15]): err(f'{f}:{n}: anchor date is not in this month')
            ids.add(m.group(1))

# 7. relative markdown links resolve (files only; anchors in other files are not checked)
def mdfiles():
    for dp, dn, fn in os.walk('.'):
        dn[:] = [d for d in dn if d not in ('.git', 'node_modules')]
        for x in fn:
            if x.endswith('.md'): yield os.path.join(dp, x)
for f in sorted(mdfiles()):
    text = re.sub(r'```.*?```', '', open(f).read(), flags=re.S)
    text = re.sub(r'`[^`\n]*`', '', text)
    for m in re.finditer(r'\]\(([^)\s]+)\)', text):
        t = m.group(1)
        if re.match(r'(https?:|mailto:|#)', t): continue
        path = t.split('#')[0]
        if path and not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(f), path))):
            err(f'{f}: broken link {t}')

for e in errs: print('FAIL', e)
print(f'check_repo: {len(errs)} problem(s)')
sys.exit(1 if errs else 0)
