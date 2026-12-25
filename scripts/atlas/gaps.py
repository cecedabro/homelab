# Part of build.py: compares what runs, what git says and what the docs say. Every finding lists its evidence.
GAPS = []
def gap(sev, area, title, why, next_, its, how):
    its = [dict(id=i if i in N else None, t=mask(t), src=s) for i, t, s in its]
    if its: GAPS.append(dict(sev=sev, area=area, title=title, why=why, next=next_, items=its, how=how))
def Lw(id, f=''): w = WL[id]; return live(PLAIN[w['kind']], w['ns'], w['name'], f)
WI = [i for i in WL if 'longhorn-job' not in N[i]['flags']]; MINE = [i for i in WI if WL[i]['own'][0] not in ('k3s', 'longhorn') and WL[i]['ns'] != 'flux-system']
def dq(f, q):
    try: return cite(f'{f} :: {q}')
    except CiteError: return None
DOCS = {f: text(f) for f in FILES if f.endswith('.md') and (f.startswith('docs/architecture') or f in ('README.md', 'AGENTS.md') or f.startswith('apps/') or f == 'docs/open-followups.md')}
ALLDOC = '\n'.join(DOCS.values())

# --- hardware and cluster ---
if sum('control plane' == N[f'node/{n}']['sub'] for n in IP) == 1:
    gap('high', 'Cluster', 'One machine carries the control plane and the NAS', 'If k3s-cp-01 stops, nothing can be moved or changed, and films, music and the backups on the NAS are gone until it is back.', 'Planned: three control planes after the new memory and worker-05. The NAS stays on this machine, so it needs its own plan.', [('node/k3s-cp-01', 'the only control plane', live('nodes', '', '-l node-role.kubernetes.io/control-plane')), ('nas', 'served by the same machine', ssh('k3s-cp-01', '/etc/exports'))], 'counts nodes with the control-plane role')
if len(nas) > 1:
    gap('high', 'Storage', 'The NAS has no spare drive', f'{len(nas)} drives are joined into one filesystem. One broken drive can take all of it, and media has no backup.', 'Two larger drives as a mirror. The hardware chat has this open.', [(disk_id('k3s-cp-01', b['PKNAME']), 'part of the joined volume', ssh('k3s-cp-01', 'lsblk')) for b in nas] + [('nas', 'media is not backed up', dq('docs/architecture/storage.md', '**media is not backed up**'))], 'counts the drives under one LVM volume')
und = []
for n in IP:
    for x in ' '.join(HOST[n]['services']).split():
        b = x.replace('.service', '')
        if b in ('netbird', 'wg-quick', 'zerotier-one', 'docker', 'smbd', 'cockpit', 'openvpn') and not re.search(rf'\b{b}\b', ALLDOC, re.I): und.append((f'node/{n}', f'{b} runs on {n}, but no doc mentions it', ssh(n, 'systemctl list-units --type=service --state=running')))
gap('medium', 'Network', 'A remote-access program that no doc mentions', 'NetBird is a private network program like Tailscale. If it is still connected, it is a second way into this machine that nobody checks.', 'Check if you still use it. If not, remove it. If you do, write it down in docs/architecture/network.md.', und, 'compares running services with every doc')
md = []
for n in IP:
    m_ = (dmi.get(n) or {}).get('product_name', ''); key = ' '.join(m_.split()[:4])
    for f in ('README.md', 'docs/architecture.md', 'AGENTS.md'):
        for i, l in enumerate(text(f).splitlines(), 1):
            if n in l and 'mini PC' in l and key: md.append((f'machine/{n}', f'{f} says “mini PC”, the machine says “{m_}”', fline(f, i)))
gap('low', 'Docs', 'Two machines are described too vaguely', 'worker-03 and worker-04 are the same model as worker-01 and worker-02. That matters when you buy parts.', 'Write the real model in the node tables.', md, 'compares the model reported by the machine with the node tables')

# --- limits, probes, pinning ---
nl = [(i, f"{', '.join(c['name'] for c in N[i]['containers'] if 'memory' not in c['lim'] and c['role'] != 'runs first')}", Lw(i, 'resources.limits')) for i in MINE if any('memory' not in c['lim'] for c in N[i]['containers'] if c['role'] != 'runs first')]
gap('medium', 'Containers', 'Containers without a memory limit', 'One of these can eat all memory of its node and push other apps out.', 'Look at the real use in Grafana, then set a limit a bit above it.', nl, 'checks resources.limits.memory of every container, leaving out k3s, Flux, what Longhorn starts itself, and containers that only run at the start')
np_ = [(i, 'no health check', Lw(i, 'containers')) for i in MINE if WL[i]['kind'] != 'CronJob' and not any(c['ready'] or c['alive'] for c in N[i]['containers'])]
gap('low', 'Containers', 'Apps without any health check', 'Kubernetes only notices when the program stops, not when it hangs.', 'Add a readiness check, and a liveness check where a restart helps.', np_, 'looks for a readiness or liveness probe on any container')
lt = [(i, f"{c['name']}: {c['image']}", c['src']) for i in MINE for c in N[i]['containers'] if '@' not in c['image'] and (c['image'].endswith(':latest') or ':' not in c['image'].split('/')[-1])]
gap('medium', 'Updates', 'Images on “latest” without a lock', 'You cannot see which version runs, and a restart can change it.', 'Use a version number or a digest.', lt, 'looks for :latest or no tag, without a digest')
pin = [(i, 'only on ' + next(iter(v for k, v in WL[i]['ps']['nodeSelector'].items() if 'hostname' in k)), Lw(i, 'nodeSelector')) for i in WI if any('hostname' in k for k in (WL[i]['ps'].get('nodeSelector') or {}))]
gap('info', 'Cluster', 'Apps that can run on one node only', 'If that node is down, they stay down. Some have a good reason, such as the GPU.', 'Check now and then if the reason still holds.', pin, 'looks for a nodeSelector on hostname')

# --- storage ---
bg = {g for j in items('recurringjobs') if j['spec']['task'] == 'backup' for g in j['spec'].get('groups') or []}
planned = text('docs/architecture/storage.md')
nb = []
for i, n in N.items():
    if n['kind'] == 'volume' and not (n.get('groups') and set(n['groups']) & bg) and N[i]['group'].startswith('Volumes'):
        known = n['ns'] in ('assistant', 'ruilingen-test') or n['name'] in ('home-devbox-0',) or n['name'].startswith('storage-prometheus-alertmanager') or n['name'] == 'portainer'
        nb.append((i, 'on purpose, see docs' if known else 'not explained in the docs', dq('docs/architecture/storage.md', '| Not backed up | Why |') if known else live('volumes.longhorn.io', 'longhorn-system', '…', 'labels recurring-job-group')))
gap('info' if all('purpose' in t for _, t, _ in nb) else 'medium', 'Backups', 'Volumes that are not in the nightly backup', 'If these are lost, their data is gone.', 'Read the list once. If one matters to you after all, add it to the default group.', nb, 'compares each volume’s backup group with the groups of the backup job')
stale = [(i, 'last backup: ' + (n['last'][:10] or 'none yet'), live('volumes.longhorn.io', 'longhorn-system', '…', 'status.lastBackupAt')) for i, n in N.items() if n['kind'] == 'volume' and set(n.get('groups') or []) & bg and n.get('last', '')[:10] < COLLECTED[:10]]
gap('medium', 'Backups', 'Volumes that should have a backup from last night, but do not', 'The backup group is set, but there is no backup of today.', 'For the Ruilingen dumps this is expected to be fixed on 2026-12-25. Check again after that night.', stale, 'compares the last backup with the date of this atlas')
unused = [(i, f"{n['sub']}, no app mounts it", live('pvc', n['ns'], n['name'])) for i, n in N.items() if n['kind'] == 'volume' and not any(e['a'] == i and e['kind'] == 'storage' for e in EDGES.values())]
gap('low', 'Storage', 'Volumes that no app uses', 'They cost space in three places and in every backup.', 'Delete them when you are sure. For ruilingen-data that is planned for about 2027-01-03.', unused, 'looks for a workload or job that mounts the volume')
df = [(i, 'marked as default', live('storageclass', '', n['name'])) for i, n in N.items() if n['kind'] == 'storageclass' and ['Facts', 'Default', 'yes'] == n['facts'][1][:3]]
if len(df) > 1: gap('low', 'Storage', 'Two default storage types', 'A volume without a named type may land on local-path: one copy, no backup.', 'Make only longhorn the default.', df, 'counts default storage classes')

# --- network ---
haspol = {ns_of(p) for p in NP}; nsw = sorted({WL[i]['ns'] for i in WI} - haspol)
gap('medium', 'Network', 'Namespaces without firewall rules', 'Every pod in the cluster can connect to the apps in here.', 'Start with namespaces that hold data or passwords. Some, like metallb, use the node network and gain little.', [(next(i for i in WI if WL[i]['ns'] == n), n, live('networkpolicy', n, '(none)')) for n in nsw], 'lists namespaces with apps but no NetworkPolicy')
cidr = {n['metadata']['name']: n['spec'].get('podCIDR', '').rsplit('.', 1)[0] for n in nodes}; miss = []
for p in NP:
    bl = {x['ipBlock']['cidr'] for r in p['spec'].get('ingress') or [] for x in r.get('from') or [] if x.get('ipBlock')}
    if sum(f'{c}.0/32' in bl for c in cidr.values()) >= 2:
        m_ = [n for n, c in cidr.items() if f'{c}.0/32' not in bl]
        if m_: miss.append((f"policy/{ns_of(p)}/{p['metadata']['name']}", 'misses ' + ', '.join(x.replace('k3s-', '') for x in m_), gitsrc('NetworkPolicy', ns_of(p), p['metadata']['name']) or live('networkpolicy', ns_of(p), p['metadata']['name'])))
gap('medium', 'Network', 'Firewall rules that miss some nodes', 'These rules list the nodes one by one, and the newer ones are not in the list. Health checks and traffic through those nodes can be refused.', 'Add the addresses of the missing nodes. Do it for all in one go.', miss, 'compares the node addresses in each rule with the nodes in the cluster')
old = [(f"policy/{ns_of(p)}/{p['metadata']['name']}", ', '.join(sorted({c.rsplit('.', 1)[0] + '.x' for c in o})), live('networkpolicy', ns_of(p), p['metadata']['name'])) for p in NP for o in [{x['ipBlock']['cidr'] for r in p['spec'].get('ingress') or [] for x in r.get('from') or [] if x.get('ipBlock') and re.match(r'10\.42\.\d+\.[01]/32', x['ipBlock']['cidr']) and x['ipBlock']['cidr'].rsplit('.', 1)[0] not in cidr.values()}] if o]
gap('low', 'Network', 'Firewall rules that still list removed nodes', 'Those pod networks belong to no node now. They do no harm today, but a new node could get the same range.', 'Remove them while adding the missing nodes.', old, 'looks for node addresses that no node has')
dbl = [('ip/' + ip, f"{N['ip/' + ip]['sub']} also has an https name", gitsrc('Service', *N['ip/' + ip]['sub'].split('/')) or live('service', *N['ip/' + ip]['sub'].split('/'))) for ip in [x['name'] for x in N.values() if x['kind'] == 'address'] if any(b == ip2 for ip2 in [N['ip/' + ip]['sub']] for b in {f'{ns}/{t}' for _, ns, t in ING}) and 'jellyfin' not in N['ip/' + ip]['sub']]
gap('medium', 'Network', 'Apps with a second, unencrypted address', 'These have an https name, and also their own address on the LAN without https. Passwords typed there travel in plain text.', 'The docs already plan to phase these out. Do it app by app, and check that nothing still uses the old address.', dbl, 'matches LAN addresses with services that also have an https name')
wall = [(HOSTN[h], 'no login step in Traefik', live('ingress', ns, '…')) for h, ns, t in ING if not N[HOSTN[h]].get('wall') and t in ('longhorn-frontend', 'prometheus-server', 'prometheus-alertmanager')]
gap('high', 'Access', 'Pages without a login', 'These programs have no login of their own.', 'Put basic auth in front.', wall, 'checks the three programs without their own login')
blk = [(e['a'], f"{WL[e['a']]['name']} → {WL[e['b']]['name']}: {e['label']}", e['src'][0]) for e in EDGES.values() if e['kind'] == 'call' and e['a'] in WL and e['b'] in WL and allowed(e['a'], e['b'])[0] == 'blocked']
gap('high', 'Network', 'Connections an app needs, but a rule blocks', 'The app is set up to call this, and the firewall rules do not allow it.', 'Check if the connection is still needed, then fix the rule.', blk, 'runs each known connection through the firewall rules')

bdns = [('node/' + n, f'asks {ip}, which is no known DNS server', src('live', f'kubectl exec -n monitoring <node-exporter on {n}> -- cat /etc/resolv.conf')) for n, l in sorted(DNSN.items()) for ip in l if ip not in KNOWN]
gap('medium', 'Network', 'A DNS server that does not exist', 'Programs on this machine first wait for an answer that never comes. That makes downloading images slow. If CoreDNS ever moves here, every app gets slow lookups.', 'Correct the address in the network settings of the machine (netplan). See docs/incidents/2026-12-25-worker-01-dns-typo.md.', bdns, 'compares the DNS servers of every node with a list of known ones')
if len({tuple(sorted(l)) for l in DNSN.values()}) > 1: gap('low', 'Network', 'Machines use different DNS servers', 'Which companies see your lookups depends on the machine. A problem with one server shows up on some machines only.', 'Choose one setting for all nodes, for example the router or an encrypted DNS service.', [('node/' + n, ' and '.join(KNOWN.get(x, x) for x in l), src('live', f'kubectl exec -n monitoring <node-exporter on {n}> -- cat /etc/resolv.conf')) for n, l in sorted(DNSN.items())], 'compares /etc/resolv.conf of all nodes')
gap('low', 'Network', 'Programs that report usage to their maker', 'They send anonymous usage numbers on their own. No secrets, but it is traffic you did not ask for.', 'Turn it off in the Helm values: analytics.reporting_enabled for Grafana, and alloy.enableReporting for Alloy.', [(x[0], 'sends usage reports to Grafana Labs', x[4][0]) for x in OUTL if x[2] == 'ext/grafana-stats'], 'looks in the logs of the programs themselves')
gap('medium', 'Network', 'Apps that may go anywhere on the internet', 'No rule limits their outgoing traffic. If one is broken into, it can send data anywhere.', 'Start with apps that hold personal data or passwords and have no known reason to go out.', [(i, 'known: ' + ', '.join(N[x[2]]['name'] for x in OUTL if x[0] == i) if any(x[0] == i for x in OUTL) else 'nothing known or seen', s[0]) for i, (v, s) in sorted(REACH.items()) if v == 'open' and i in SHOW and WL[i]['kind'] != 'CronJob' and WL[i]['own'][0] not in ('k3s', 'longhorn') and WL[i]['ns'] not in ('metallb-system', 'kube-system')], 'looks for a rule on outgoing traffic for every app')
# --- secrets and rights ---
sysm = ('webhook', '-ca', 'serving', 'chart-values', 'memberlist', 'admission', 'wildcard-tls', 'letsencrypt', 'node-password')
hand = [(f'secret/{a}/{b}', 'made by hand', live('secret', a, b, 'no ExternalSecret owns it')) for (a, b), x in SEC.items() if (a, b) not in ESMAP and not any(s in b for s in sysm)]
gap('medium', 'Secrets', 'Secrets made by hand', 'They are not in OpenBao and not in git. After a rebuild you have to make them again.', 'Move them into OpenBao one app at a time. homelab-git-write stays by hand on purpose.', hand, 'lists secrets that no ExternalSecret fills, leaving out certificates the system makes itself')
docsec = text('docs/architecture/secrets.md'); nd_ = [(f'secret/{a}/{b}', 'not in the list of the docs', live('secret', a, b)) for (a, b) in [(x[0].split('/')[1], x[0].split('/')[2]) for x in hand] if b not in docsec]
gap('low', 'Docs', 'Hand-made secrets that the docs do not list', 'The docs are the list you would use after a rebuild.', 'Add them to docs/architecture/secrets.md.', nd_, 'compares hand-made secrets with docs/architecture/secrets.md')
bp = [(i, 'path not in the docs', n['facts'][0][3]) for i, n in N.items() if n['kind'] == 'baopath' and n['name'] not in docsec]
gap('low', 'Docs', 'OpenBao paths that the docs do not list', 'They are used, but the table does not show them.', 'Add them to docs/architecture/secrets.md.', bp, 'compares paths in use with docs/architecture/secrets.md')
us = [(i, 'nothing in the cluster refers to it', live('secret', n['ns'], n['name'])) for i, n in N.items() if n['kind'] == 'secret' and (n['ns'], n['name']) in SEC and not any(e['a'] == i for e in EDGES.values()) and not any(s in n['name'] for s in sysm)]
gap('low', 'Secrets', 'Secrets that nothing seems to use', 'A password that nobody needs is only a risk. An app can also read a secret in a way this check does not see.', 'Check each one before deleting.', us, 'looks for a workload, login wall or other object that refers to it')
adm = [(e['b'], 'may do everything', e['src'][0]) for e in EDGES.values() if e['kind'] == 'identity' and e['a'].startswith('role/') and N[e['a']].get('admin')]
gap('info', 'Access', 'Accounts that may do everything', 'Whoever takes over one of these apps has the whole cluster.', 'Flux needs this. Portainer and the terminal are the two to guard: a strong password, and Tailscale only.', adm, 'looks for cluster-admin, or a role with every action on everything')
pv_ = [(i, ', '.join(filter(None, ['privileged' if any(c['priv'] for c in N[i]['containers']) else '', "node's own network" if WL[i]['ps'].get('hostNetwork') else '', 'extra rights ' + '/'.join(sorted({x for c in N[i]['containers'] for x in c['caps']})) if any(c['caps'] for c in N[i]['containers']) else ''])), Lw(i, 'securityContext')) for i in WI if any(c['priv'] or c['caps'] for c in N[i]['containers']) or WL[i]['ps'].get('hostNetwork')]
gap('info', 'Access', 'Apps with special rights on their node', 'They can reach more of the machine than a normal app.', 'Keep this list short. Each one needs a reason.', pv_, 'looks for privileged, added capabilities and hostNetwork')

# --- git, flux, docs ---
hm = [(i, OWNTXT[WL[i]['own'][0]], Lw(i, 'labels')) for i in WI if WL[i]['own'][0] in ('hand', 'helm-hand')]
gap('medium', 'Updates', 'Apps that Flux does not manage', 'A rebuild from this repo does not bring them back, and changes to them are not in git here.', 'Survival and creative can follow the way survival 2 is done. The portfolio sites have their own repos.', hm, 'looks for Flux labels on every workload')
SK = {'Deployment', 'StatefulSet', 'DaemonSet', 'Service', 'Ingress', 'NetworkPolicy', 'PersistentVolumeClaim', 'ExternalSecret', 'CronJob'}
LIVEK = {('Deployment' if k == 'Deployment' else k, ns_of(o), o['metadata']['name']) for k, o in allw} | {('CronJob', ns_of(o), o['metadata']['name']) for o in crons} | {('Service', *k) for k in SVC} | {('Ingress', ns_of(o), o['metadata']['name']) for o in items('ingresses')} | {('NetworkPolicy', ns_of(o), o['metadata']['name']) for o in NP} | {('PersistentVolumeClaim', *k) for k in PVC} | {('ExternalSecret', ns_of(o), o['metadata']['name']) for o in items('externalsecrets')}
gl = [(None, f'{k} {ns}/{n} is in git, but not in the cluster', fline(*v)) for (k, ns, n), v in GITOBJ.items() if k in SK and (k, ns, n) not in LIVEK and ns]
gap('low', 'Updates', 'In git, but not running', 'The file is there, the object is not.', 'Remove the file, or find out why it was not applied.', gl, 'compares manifests in git with live objects')
lg = [(f'svc/{k[1]}/{k[2]}' if k[0] == 'Service' else f'policy/{k[1]}/{k[2]}' if k[0] == 'NetworkPolicy' else PVC.get(k[1:]) , f'{k[0]} {k[1]}/{k[2]}', live(k[0].lower(), k[1], k[2])) for k in sorted(LIVEK) if k[0] in ('Ingress', 'NetworkPolicy') and k not in GITOBJ and k[1] not in ('kube-system', 'flux-system')]
lg = [x for x in lg if not any(lab(o).get('helm.toolkit.fluxcd.io/name') or lab(o).get('app.kubernetes.io/managed-by') == 'Helm' for o in NP + items('ingresses') if f"{ns_of(o)}/{o['metadata']['name']}" in x[1])]
gap('low', 'Updates', 'Rules and names that exist only in the cluster', 'Somebody made them by hand, so a rebuild loses them.', 'Put them in git, or delete them.', lg, 'compares live web names and firewall rules with git')
wild = [(i, n['name'], n['facts'][0][3]) for i, n in N.items() if n['kind'] == 'host' and n['name'] not in PROBED and n['name'].split('.')[0] not in ('homepage',)]
wild += [(i, n['name'], n['facts'][0][3]) for i, n in N.items() if n['kind'] == 'public' and n['name'] not in PROBED]
gap('medium', 'Monitoring', 'Web names that nothing checks', 'If one of these stops, you hear it from a user.', 'Add them to the blackbox targets in the Prometheus values.', wild, 'compares web names with the addresses the blackbox exporter opens')
dc = []
m_ = re.search(r'## Alerts \((\d+) rules', text('docs/architecture/maintenance-and-monitoring.md'))
if m_ and int(m_[1]) != len(ALERTS): dc.append((pw, f'docs say {m_[1]} alert rules, Prometheus has {len(ALERTS)}', dq('docs/architecture/maintenance-and-monitoring.md', m_[0])))
rs = re.search(r'retentionSize:\s*"?(\d+)\s*GB', text(PV)); q_ = 'drops the oldest when it reaches 8 GB'
if rs and rs[1] != '8' and q_ in text('docs/architecture/maintenance-and-monitoring.md'): dc.append((pw, f'docs say Prometheus keeps 8 GB, the setting is {rs[1]} GB', dq('docs/architecture/maintenance-and-monitoring.md', q_)))
AM_ = text('docs/architecture/maintenance-and-monitoring.md')
for a in sorted(set(ALERTS)):
    if a not in AM_: dc.append(('alert/' + a, f'alert {a} is not in the docs', dq('docs/architecture/maintenance-and-monitoring.md', '| About | Alerts (**bold** = critical) |')))
for c in crons:
    if c['metadata']['name'] not in AM_: dc.append((wid('CronJob', ns_of(c), c['metadata']['name']), f"job {ns_of(c)}/{c['metadata']['name']} is not in the schedule table", dq('docs/architecture/maintenance-and-monitoring.md', '| When | Job | What |')))
for i in MINE:
    if WL[i]['ns'] == 'assistant' and not re.search(rf"\| `{WL[i]['name']}` \|", text(AP)): dc.append((i, f"assistant/{WL[i]['name']} is not in the table of the docs", dq(AP, '### The homelab assistant (`assistant`)')))
for i, l in enumerate(text('apps/monitoring/prometheus/README.md').splitlines(), 1):
    m_ = re.search(r'(\d+) alert rules', l)
    if m_ and int(m_[1]) != len(ALERTS): dc.append((pw, f'the monitoring README says {m_[1]} alert rules, Prometheus has {len(ALERTS)}', fline('apps/monitoring/prometheus/README.md', i)))
for i, l in enumerate(text(PV).splitlines(), 1):
    if l.startswith('#') and '192.168.50.113/alerts' in l: dc.append(('ip/192.168.50.113', 'a comment still sends you to .113 for Prometheus; that address is Minecraft now', fline(PV, i)))
gap('low', 'Docs', 'Docs that are behind on reality', 'Small differences, but they are how docs stop being trusted.', 'Fix the lines listed here.', dc, 'compares numbers and names in the docs with the live cluster')
lone = [(i, n['kind'], n['facts'][0][3]) for i, n in N.items() if not any(i in (e['a'], e['b']) for e in EDGES.values())]
gap('info', 'Atlas', 'Components with no known connection', 'Mostly certificates and helpers that a program makes for itself. The atlas found nothing that refers to them.', 'Nothing to do. Listed so you know they are not forgotten.', lone, 'lists components without any connection')
# what the docs already call open
OPEN = []; sect = ''
for i, l in enumerate(text('docs/open-followups.md').splitlines(), 1):
    if l.startswith('## '): sect = l[3:]
    elif l.startswith('- ') and sect in ('Needs a decision from the owner', 'Open projects'): OPEN.append(dict(sect=sect, t=l[2:], src=fline('docs/open-followups.md', i)))
    elif l.startswith('  ') and OPEN and sect in ('Needs a decision from the owner', 'Open projects'): OPEN[-1]['t'] += ' ' + l.strip()
for o in OPEN: o['t'] = mask(re.sub(r'\[([^\]]*)\]\([^)]*\)|\*\*|`', lambda m: m[1] or '', o['t']))
GAPS.sort(key=lambda g: ['high', 'medium', 'low', 'info'].index(g['sev']))
