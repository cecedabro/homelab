# Part of build.py: live objects -> components and connections.
# ----- hardware and nodes -----
nodes = items('nodes'); IP = {}
dmi = {m['node']: m for m, _ in prom('dmi')}; mem = {m['node']: v for m, v in prom('mem')}
uname = {m['node']: m for m, _ in prom('uname')}; speed = collections.defaultdict(dict)
for m, v in prom('netspeed'):
    if v > 0: speed[m['node']][m['device']] = v * 8 / 1e9
lhn = {n['metadata']['name']: n for n in items('nodes.longhorn')}
HOST = {}
for n in nodes:
    nm = n['metadata']['name']; IP[nm] = next(a['address'] for a in n['status']['addresses'] if a['type'] == 'InternalIP')
    p = f'{RAW}/host-{nm}.txt'; sec = collections.defaultdict(list)
    if os.path.exists(p):
        cur = None
        for l in open(p):
            if l.startswith('#') and l[1:].strip() in ('lscpu','lsblk','exports','services','usb'): cur = l[1:].strip()
            elif l.strip(): sec[cur].append(l.strip())
    HOST[nm] = sec
def disk_id(nd, dev): return f'disk/{nd}/{dev}'
ROOTDISK = {}
for n in nodes:
    nm = n['metadata']['name']; d = dmi.get(nm, {}); h = HOST[nm]; mid, kid = f'machine/{nm}', f'node/{nm}'
    node(mid, 'machine', 'hardware', 'Machines', d.get('product_name', nm), sub=nm)
    S = metric('node_dmi_info'); fact(mid, 'Model', d.get('product_name'), S); fact(mid, 'Maker', d.get('system_vendor') or d.get('board_vendor'), S)
    fact(mid, 'BIOS', f"{d.get('bios_version','')} ({d.get('bios_date','')})", S)
    cpu = dict(x.split(':', 1) for x in h['lscpu']) if h['lscpu'] else {}
    fact(mid, 'Processor', cpu.get('Model name', '').strip(), ssh(nm, 'lscpu'))
    if cpu: fact(mid, 'Cores / threads', f"{int(cpu['Core(s) per socket'])*int(cpu['Socket(s)'])} / {cpu['CPU(s)'].strip()}", ssh(nm, 'lscpu'))
    fact(mid, 'Memory', gib(mem[nm]), metric('node_memory_MemTotal_bytes')) if nm in mem else None
    for dv, sp in speed[nm].items(): fact(mid, f'Network card {dv}', f'{sp:g} Gbit/s', metric('node_network_speed_bytes'))
    for l in h['lsblk']:
        b = dict(re.findall(r'(\w+)="([^"]*)"', l)); 
        if b['TYPE'] != 'disk' or int(b['SIZE']) == 0: continue
        did = disk_id(nm, b['NAME']); usb = b['TRAN'] == 'usb'
        node(did, 'disk', 'hardware', 'USB drive caddy' if usb and nm == 'k3s-cp-01' else 'Disks', f"{nm.replace('k3s-','')} {b['NAME']}", sub=f"{int(b['SIZE'])/1e9:.0f} GB {'hard drive' if b['ROTA']=='1' else 'SSD'}")
        s = ssh(nm, 'lsblk'); fact(did, 'Model', b['MODEL'], s); fact(did, 'Size', f"{int(b['SIZE'])/1e9:.0f} GB", s); fact(did, 'Type', 'spinning hard drive' if b['ROTA'] == '1' else 'SSD', s); fact(did, 'Connected by', b['TRAN'], s); fact(did, 'Content', b['FSTYPE'], s)
        edge(did, mid, 'hardware', 'connected by ' + b['TRAN'], s, dep='b' if not usb else None)
        if not usb: ROOTDISK[nm] = did
    # the k3s node on top of the machine
    info = n['status']['nodeInfo']; cp = 'node-role.kubernetes.io/control-plane' in lab(n)
    node(kid, 'node', 'cluster', 'k3s nodes', nm, sub='control plane' if cp else 'worker')
    L = live('node', '', nm); fact(kid, 'Address', IP[nm], L); fact(kid, 'Role', 'control plane (server)' if cp else 'worker (agent)', L)
    fact(kid, 'k3s', info['kubeletVersion'], L); fact(kid, 'System', info['osImage'], L); fact(kid, 'Kernel', info['kernelVersion'], L); fact(kid, 'Container runtime', info['containerRuntimeVersion'], L)
    fact(kid, 'Pod network', n['spec'].get('podCIDR'), L); fact(kid, 'Joined', n['metadata']['creationTimestamp'][:10], L)
    fact(kid, 'Taints', [f"{t['key']}={t.get('value','')}:{t['effect']}" for t in n['spec'].get('taints', [])] or 'none', L)
    fact(kid, 'Max pods', n['status']['allocatable'].get('pods'), L); fact(kid, 'Usable memory', gib(qty(n['status']['allocatable']['memory'])), L)
    fact(kid, 'GPU offered to pods', n['status']['allocatable'].get('nvidia.com/gpu'), L)
    sv = [x for x in ' '.join(h['services']).split() if re.match(r'(k3s|tailscaled|netbird|nfs-mountd|iscsid|bolt|nvidia|smartmontools|unattended|ssh)', x)]
    fact(kid, 'Services on the machine', [x.replace('.service', '') for x in sv], ssh(nm, 'systemctl list-units --type=service --state=running'))
    edge(mid, kid, 'hardware', 'runs k3s on', L, dep='b')
    if nm in lhn:
        for ds in (lhn[nm]['status'].get('diskStatus') or {}).values():
            s = live('nodes.longhorn.io', 'longhorn-system', nm); fact(kid, 'Longhorn disk', f"{ds['storageMaximum']/1e9:.0f} GB, {ds['storageAvailable']/1e9:.0f} GB free, {ds['storageScheduled']/1e9:.0f} GB promised to volumes", s)
g = [m for m, _ in prom('gpu') if m['__name__'].endswith('gpu_info')]
for m in g:
    node('gpu/' + m['node'], 'gpu', 'hardware', 'Machines', m['name'].replace('NVIDIA ', ''), sub='graphics card'); s = metric('nvidia_smi_gpu_info')
    fact('gpu/' + m['node'], 'Driver', m['driver_version'], s); tot = [v for q, v in prom('gpu') if q['__name__'] == 'nvidia_smi_memory_total_bytes']
    if tot: fact('gpu/' + m['node'], 'Memory', gib(tot[0]), metric('nvidia_smi_memory_total_bytes'))
    edge('gpu/' + m['node'], 'machine/' + m['node'], 'hardware', 'built into', s)
# the NAS volume: which disks, and what it is mounted as
nas = [dict(re.findall(r'(\w+)="([^"]*)"', l)) for l in HOST['k3s-cp-01']['lsblk'] if '/mnt/media-storage' in l]
node('nas', 'nas', 'storage', 'NAS (on k3s-cp-01)', '/mnt/media-storage', sub='shared folder over NFS')
if nas:
    s = ssh('k3s-cp-01', 'lsblk'); fact('nas', 'Size', f"{int(nas[0]['SIZE'])/1e12:.1f} TB", s); fact('nas', 'Filesystem', nas[0]['FSTYPE'], s); fact('nas', 'Built from', f'{len(nas)} drives joined with LVM', s)
    for b in nas: edge(disk_id('k3s-cp-01', b['PKNAME']), 'nas', 'storage', 'part of the pool', s, dep='b')
for l in HOST['k3s-cp-01']['exports']: fact('nas', 'Shared with', re.sub(r'\(.*?\)', '', l), ssh('k3s-cp-01', '/etc/exports'))
edge('node/k3s-cp-01', 'nas', 'storage', 'serves', ssh('k3s-cp-01', '/etc/exports'), dep='b')
cpn = 'node/k3s-cp-01'
ver = raw('version'); node('k3s/api', 'control', 'cluster', 'Control plane', 'Kubernetes API', sub=ver['gitVersion'])
fact('k3s/api', 'Version', ver['gitVersion'], src('live', 'kubectl get --raw /version'))
edge(cpn, 'k3s/api', 'hardware', 'runs', live('node', '', 'k3s-cp-01', 'role control-plane'), dep='b')
for nm in IP:
    if nm != 'k3s-cp-01': edge('k3s/api', 'node/' + nm, 'control', 'tells it what to run', live('node', '', nm))

# ----- workloads, pods -----
WL = {}; PODS = items('pods'); saw_img = {}
allw = [('Deployment', x) for x in items('deployments')] + [('StatefulSet', x) for x in items('statefulsets')] + [('DaemonSet', x) for x in items('daemonsets')]
crons = [x for x in items('cronjobs')]
def wid(k, ns, n): return f'{k}/{ns}/{n}'
PLAIN = {'Deployment': 'deployment', 'StatefulSet': 'statefulset', 'DaemonSet': 'daemonset', 'CronJob': 'cronjob'}
podmem = {(m['namespace'], m['pod']): v for m, v in prom('podmem') if 'pod' in m}
rel_values = {}   # helm release -> values file
kz = yaml.safe_load(text('apps/kustomization.yaml'))
for g_ in kz['configMapGenerator']:
    for f in g_['files']:
        if f.startswith('values.yaml='): rel_values[g_['name']] = 'apps/' + f.split('=')[1]
hrs = {(ns_of(h), h['metadata']['name']): h for h in items('helmreleases')}
def owner_of(w):
    l, a = lab(w), ann(w)
    if l.get('helm.toolkit.fluxcd.io/name'): return ('flux-helm', l['helm.toolkit.fluxcd.io/name'])
    if l.get('kustomize.toolkit.fluxcd.io/name'): return ('flux', l['kustomize.toolkit.fluxcd.io/name'])
    if a.get('objectset.rio.cattle.io/owner-gvk', '').startswith('k3s') or l.get('objectset.rio.cattle.io/hash') and ns_of(w) == 'kube-system': return ('k3s', '')
    if a.get('meta.helm.sh/release-name'):
        return ('k3s', 'helm ' + a['meta.helm.sh/release-name']) if ns_of(w) == 'kube-system' and a['meta.helm.sh/release-name'].startswith('traefik') else ('helm-hand', a['meta.helm.sh/release-name'])
    if w['metadata'].get('ownerReferences') or (ns_of(w) == 'longhorn-system'): return ('longhorn', '')
    return ('hand', '')
OWNTXT = {'flux-helm': 'Flux, as a Helm release', 'flux': 'Flux, from plain manifests', 'k3s': 'k3s itself', 'helm-hand': 'by hand with Helm (not Flux)', 'longhorn': 'Longhorn itself', 'hand': 'by hand or from its own repo (not Flux)'}
def containers(ps): return [(c, 'init') for c in ps.get('initContainers') or []] + [(c, 'main') for c in ps['containers']]
for kind, w in allw + [('CronJob', c) for c in crons]:
    ns, nm = ns_of(w), w['metadata']['name']; id = wid(kind, ns, nm)
    tpl = w['spec']['jobTemplate']['spec']['template'] if kind == 'CronJob' else w['spec']['template']; ps = tpl['spec']
    if kind == 'CronJob' and ns == 'longhorn-system': layer, grp = 'storage', 'Backup and upkeep jobs'
    elif kind == 'CronJob' and ns == 'kube-system': layer, grp = ('storage', 'Backup and upkeep jobs') if 'backup' in nm else ('platform', ns)
    else: layer, grp = ('platform' if ns in PLATFORM else 'apps'), ns
    node(id, 'job' if kind == 'CronJob' else 'workload', layer, grp, nm, sub={'Deployment': 'app', 'StatefulSet': 'app with fixed storage', 'DaemonSet': 'one per node', 'CronJob': 'scheduled job'}[kind], ns=ns, wkind=kind)
    L = live(PLAIN[kind], ns, nm); own = owner_of(w); WL[id] = dict(o=w, tpl=tpl, ps=ps, ns=ns, name=nm, kind=kind, own=own, labels=(tpl['metadata'].get('labels') or {}), pods=[])
    fact(id, 'Kubernetes kind', kind, L); fact(id, 'Namespace', ns, L)
    if kind == 'CronJob':
        fact(id, 'Schedule', w['spec']['schedule'] + ' (' + (w['spec'].get('timeZone') or 'UTC') + ')', L); fact(id, 'Last success', (w['status'].get('lastSuccessfulTime') or 'none recorded'), L); fact(id, 'Paused', w['spec'].get('suspend', False), L)
    elif kind != 'DaemonSet': fact(id, 'Copies', w['spec'].get('replicas'), L)
    fact(id, 'Deployed by', OWNTXT[own[0]] + (f' ({own[1]})' if own[1] and own[0] != 'flux' else ''), L, 'Where it comes from')
    if ps.get('nodeSelector'): fact(id, 'Only on nodes with', [f'{k.split("/")[-1]}={v}' for k, v in ps['nodeSelector'].items()], L)
    if ps.get('tolerations'): fact(id, 'Accepts reserved nodes', sorted({t.get('key', 'any') for t in ps['tolerations'] if not t.get('key', '').startswith('node.kubernetes.io')}), L)
    if ps.get('hostNetwork'): fact(id, "Uses the node's own network", True, L, 'Rights')
    hp = [v['hostPath']['path'] for v in ps.get('volumes') or [] if v.get('hostPath')]
    if hp: fact(id, 'Reads node folders', hp, L, 'Rights')
    if ps.get('runtimeClassName'): fact(id, 'Runtime', ps['runtimeClassName'], L)
    psc = ps.get('securityContext') or {}
    fact(id, 'Pod security of namespace', NSL.get(ns, {}).get('pod-security.kubernetes.io/enforce', 'not set'), live('namespace', '', ns), 'Rights')
    s = addgit(id, kind, ns, nm); git_range = GITDOC.get((kind, ns, nm))
    N[id]['containers'] = []; N[id]['pin'] = next((v for k, v in (ps.get('nodeSelector') or {}).items() if k.endswith('hostname')), None)
    for c, role in containers(ps):
        r = c.get('resources') or {}; sc = c.get('securityContext') or {}; side = role == 'init' and c.get('restartPolicy') == 'Always'
        imgsrc = [L]
        if git_range:
            h_ = find_in(git_range[0], re.escape(c['image'].split('@')[0]), *git_range[1:]); imgsrc = [fline(git_range[0], h_[0][0])] if h_ else [L]
        caps = (sc.get('capabilities') or {}).get('add') or []
        N[id]['containers'].append(dict(name=c['name'], role='sidecar' if side else 'runs first' if role == 'init' else 'main', image=c['image'], src=imgsrc[0], live=L,
            ports=[f"{p['containerPort']}/{p.get('protocol','TCP')}" for p in c.get('ports') or []], req=r.get('requests') or {}, lim=r.get('limits') or {},
            ready=bool(c.get('readinessProbe')), alive=bool(c.get('livenessProbe') or c.get('startupProbe')), nonroot=sc.get('runAsNonRoot', psc.get('runAsNonRoot')), user=sc.get('runAsUser', psc.get('runAsUser')),
            priv=bool(sc.get('privileged')), caps=caps, ro=bool(sc.get('readOnlyRootFilesystem')), gpu=bool((r.get('limits') or {}).get('nvidia.com/gpu')),
            mounts=[dict(at=m['mountPath'], vol=m['name'], sub=m.get('subPath', ''), ro=bool(m.get('readOnly'))) for m in c.get('volumeMounts') or [] if 'serviceaccount' not in m['mountPath']]))
        saw_img.setdefault(c['image'], []).append((id, c['name'], imgsrc[0]))
        if (r.get('limits') or {}).get('nvidia.com/gpu') or ps.get('runtimeClassName') == 'nvidia':
            edge('gpu/k3s-gpu-01', id, 'hardware', 'computes for', L, dep='b')

# pods -> workload by owner
def pod_owner(p):
    ns = ns_of(p)
    for o in p['metadata'].get('ownerReferences') or []:
        if o['kind'] == 'ReplicaSet': return wid('Deployment', ns, o['name'].rsplit('-', 1)[0])
        if o['kind'] in ('StatefulSet', 'DaemonSet'): return wid(o['kind'], ns, o['name'])
        if o['kind'] == 'Job': return wid('CronJob', ns, re.sub(r'-\d+$', '', o['name']))
POD_WL = {}
for p in PODS:
    ns, nm = ns_of(p), p['metadata']['name']; o = pod_owner(p); nd = p['spec'].get('nodeName'); ph = p['status']['phase']
    if ph != 'Running': continue
    pid = f'pod/{ns}/{nm}'; node(pid, 'pod', 'pods', nd or 'not placed', nm, sub=ns, ns=ns); L = live('pod', ns, nm)
    fact(pid, 'Namespace', ns, L); fact(pid, 'Address', p['status'].get('podIP'), L); fact(pid, 'Started', p['status'].get('startTime', '')[:16].replace('T', ' '), L)
    cs = p['status'].get('containerStatuses') or []; fact(pid, 'Restarts', sum(c['restartCount'] for c in cs), L); fact(pid, 'Containers ready', f"{sum(c['ready'] for c in cs)} of {len(cs)}", L)
    if (ns, nm) in podmem: fact(pid, 'Memory in use', gib(podmem[(ns, nm)]), metric('container_memory_working_set_bytes'))
    if o in WL: edge(o, pid, 'run', 'runs as', L, dep='b'); WL[o]['pods'].append((nm, nd)); POD_WL[(ns, nm)] = o
    else: N[pid]['flags'].append('no owner found')
    if nd: edge('node/' + nd, pid, 'run', 'hosts', L, dep='b')
for id, w in WL.items():
    if w['pods']: fact(id, 'Running on', sorted({n.replace('k3s-', '') for _, n in w['pods']}), live('pods', w['ns'], '-l …', 'spec.nodeName'))
# longhorn's own helper pods
for i in list(N.values()):
    if i['kind'] == 'pod' and 'no owner found' in i['flags'] and i['ns'] == 'longhorn-system':
        i['flags'].remove('no owner found'); edge(wid('DaemonSet', 'longhorn-system', 'longhorn-manager'), i['id'], 'run', 'starts', live('pod', 'longhorn-system', i['name']), dep='b')

# ----- storage -----
node('sc/longhorn', 'storageclass', 'storage', 'Storage types', 'longhorn', sub='three copies'); node('sc/local-path', 'storageclass', 'storage', 'Storage types', 'local-path', sub='one node only')
for sc in items('storageclasses'):
    nm = sc['metadata']['name']; id = 'sc/' + nm
    if id not in N: node(id, 'storageclass', 'storage', 'Storage types', nm, sub=sc['provisioner'])
    L = live('storageclass', '', nm); fact(id, 'Made by', sc['provisioner'], L); fact(id, 'Default', ann(sc).get('storageclass.kubernetes.io/is-default-class') == 'true', L); fact(id, 'After deleting the claim', sc.get('reclaimPolicy'), L)
    for k, v in (sc.get('parameters') or {}).items():
        if k in ('numberOfReplicas', 'dataLocality'): fact(id, k, v, L)
LV = {v['metadata']['name']: v for v in items('volumes.longhorn')}; REPL = collections.defaultdict(list)
for r in items('replicas.longhorn'): REPL[r['spec']['volumeName']].append(r)
PVS = {p['metadata']['name']: p for p in items('persistentvolumes')}; PVC = {}
for c in items('persistentvolumeclaims'):
    ns, nm = ns_of(c), c['metadata']['name']; id = f'vol/{ns}/{nm}'; pv = PVS.get(c['spec'].get('volumeName'), {}); cls = c['spec'].get('storageClassName') or ''
    node(id, 'volume', 'storage', 'NAS (on k3s-cp-01)' if (pv.get('spec') or {}).get('nfs') else f'Volumes: {ns}', nm, sub=c['status']['capacity']['storage'], ns=ns); PVC[(ns, nm)] = id
    L = live('pvc', ns, nm); fact(id, 'Size', c['status']['capacity']['storage'], L); fact(id, 'Namespace', ns, L); fact(id, 'Storage type', cls or 'NFS folder', L)
    fact(id, 'If the claim is deleted', (pv.get('spec') or {}).get('persistentVolumeReclaimPolicy'), live('pv', '', c['spec']['volumeName']))
    addgit(id, 'PersistentVolumeClaim', ns, nm)
    if 'sc/' + cls in N: edge('sc/' + cls, id, 'storage', 'made this', L)
    if (pv.get('spec') or {}).get('nfs'): edge('nas', id, 'storage', 'is the folder behind', live('pv', '', c['spec']['volumeName'], 'spec.nfs'), dep='b')
    v = LV.get(c['spec'].get('volumeName'))
    if v:
        s = live('volumes.longhorn.io', 'longhorn-system', v['metadata']['name']); st = v['status']; groups = [k.split('/')[1] for k in lab(v) if k.startswith('recurring-job')]
        fact(id, 'Copies', v['spec']['numberOfReplicas'], s); fact(id, 'Health', st['robustness'] + ', ' + st['state'], s); fact(id, 'Really in use', gib(st.get('actualSize', 0)), s)
        fact(id, 'Last backup', st.get('lastBackupAt') or 'none recorded', s, 'Backup'); fact(id, 'Backup groups', groups or 'none', s, 'Backup'); N[id]['groups'] = groups; N[id]['last'] = st.get('lastBackupAt') or ''; N[id]['copies'] = []
        for r in REPL[c['spec']['volumeName']]:
            nd = r['spec']['nodeID']
            if nd and not r['spec'].get('failedAt'):
                N[id]['copies'].append(nd); edge(ROOTDISK.get(nd) or 'node/' + nd, id, 'storage', 'holds a copy', live('replicas.longhorn.io', 'longhorn-system', r['metadata']['name']), dep='b', hard=False)
    elif (pv.get('spec') or {}).get('local') or (pv.get('spec') or {}).get('hostPath'):
        nd = pv['spec']['nodeAffinity']['required']['nodeSelectorTerms'][0]['matchExpressions'][0]['values'][0]; N[id]['copies'] = [nd]
        s = live('pv', '', c['spec']['volumeName'], 'spec.nodeAffinity'); fact(id, 'Copies', f'1, only on {nd}', s); edge(ROOTDISK.get(nd) or 'node/' + nd, id, 'storage', 'holds the only copy', s, dep='b')
edge(wid('DaemonSet', 'longhorn-system', 'longhorn-manager'), 'sc/longhorn', 'storage', 'is the program behind', live('storageclass', '', 'longhorn', 'provisioner'), dep='b')
for j in items('recurringjobs'):
    nm = j['metadata']['name']; id = wid('CronJob', 'longhorn-system', nm); s = live('recurringjobs.longhorn.io', 'longhorn-system', nm)
    fact(id, 'Task', j['spec']['task'], s); fact(id, 'Volume groups', j['spec'].get('groups'), s); fact(id, 'Kept', j['spec'].get('retain'), s); addgit(id, 'RecurringJob', 'longhorn-system', nm); N[id]['flags'].append('longhorn-job'); WL[id]['own'] = ('flux', 'apps') if ('RecurringJob', 'longhorn-system', nm) in GITOBJ else ('longhorn', '')
    for (ns, pn), vid in PVC.items():
        g_ = N[vid].get('groups') or []
        if set(g_) & set(j['spec'].get('groups') or []) or nm in g_:
            edge(vid, id, 'backup', 'copied by' if j['spec']['task'] == 'backup' else 'trimmed by', s)
bt = items('backuptargets')[0]; s = live('backuptargets.longhorn.io', 'longhorn-system', bt['metadata']['name'])
fact('nas', 'Longhorn backup target', bt['spec']['backupTargetURL'], s); edge(wid('CronJob', 'longhorn-system', 'daily-backup'), 'nas', 'backup', 'writes backups to', s, dep='a')

# ----- config, secrets, identities used by workloads -----
SEC = {}; CM = {}
for l in open(f'{RAW}/secrets.tsv'):
    ns, nm, ty, keys, own, lb = (l.rstrip('\n').split('\t') + [''] * 6)[:6]
    if ty.startswith('helm.sh/release') or ty.endswith('node-password'): continue
    SEC[(ns, nm)] = dict(type=ty, keys=[k for k in keys.split(',') if k], own=own.strip(','), labels=lb)
for l in open(f'{RAW}/configmaps.tsv'):
    ns, nm, ty, keys, own, lb = (l.rstrip('\n').split('\t') + [''] * 6)[:6]; CM[(ns, nm)] = dict(keys=[k for k in keys.split(',') if k], own=own, labels=lb)
def need_secret(ns, nm):
    id = f'secret/{ns}/{nm}'
    if id not in N:
        node(id, 'secret', 'access', 'Secrets', nm, sub=ns, ns=ns); x = SEC.get((ns, nm)); L = live('secret', ns, nm, 'names only')
        if x: fact(id, 'Contains (names only)', x['keys'], L); fact(id, 'Type', x['type'], L); fact(id, 'Namespace', ns, L)
        else: N[id]['flags'].append('missing')
    return id
def need_cm(ns, nm):
    id = f'config/{ns}/{nm}'
    if id not in N:
        node(id, 'config', 'delivery', 'Settings (ConfigMaps)', nm, sub=ns, ns=ns); x = CM.get((ns, nm)); L = live('configmap', ns, nm)
        if x: fact(id, 'Files / keys', x['keys'][:14] + (['…'] if len(x['keys']) > 14 else []), L); fact(id, 'Namespace', ns, L)
        else: N[id]['flags'].append('missing')
        addgit(id, 'ConfigMap', ns, nm)
    return id
for (ns, nm), x in SEC.items(): need_secret(ns, nm)
SAUSE = collections.defaultdict(list)
for id, w in WL.items():
    ns, ps = w['ns'], w['ps']; L = live(PLAIN[w['kind']], ns, w['name']); vols = {v['name']: v for v in ps.get('volumes') or []}
    for t in (w['o']['spec'].get('volumeClaimTemplates') or []):
        for o in range(w['o']['spec'].get('replicas') or 1):
            pn = f"{t['metadata']['name']}-{w['name']}-{o}"
            if (ns, pn) in PVC: vols[t['metadata']['name']] = dict(persistentVolumeClaim=dict(claimName=pn))
    def sec(n_, how, opt=False):
        if opt and (ns, n_) not in SEC: return
        edge(need_secret(ns, n_), id, 'secret', how, L, dep='b')
    for v in vols.values():
        if v.get('persistentVolumeClaim'):
            c = v['persistentVolumeClaim']['claimName']
            ms = [f"{m['at']}{' ← '+m['sub'] if m['sub'] else ''}{' (read-only)' if m['ro'] else ''}" for ct in N[id]['containers'] for m in ct['mounts'] if vols.get(m['vol']) is v or m['vol'] == next((k for k, y in vols.items() if y is v), None)]
            if (ns, c) in PVC: edge(PVC[(ns, c)], id, 'storage', 'as ' + ', '.join(sorted(set(ms))) if ms else 'mounted', L, dep='b')
        if v.get('nfs'): edge('nas', id, 'storage', 'mounts ' + v['nfs']['path'], L, dep='b')
        if v.get('hostPath') and v['hostPath']['path'].startswith('/mnt/media-storage'): edge('nas', id, 'storage', 'reads ' + v['hostPath']['path'], L, dep='b')
        if v.get('secret'): sec(v['secret']['secretName'], 'mounted as files', v['secret'].get('optional'))
        if v.get('configMap'): 
            if (ns, v['configMap']['name']) in CM: edge(need_cm(ns, v['configMap']['name']), id, 'deploy', 'settings', L, dep='b')
        for q in (v.get('projected') or {}).get('sources') or []:
            if q.get('secret'): sec(q['secret']['name'], 'mounted as files', True)
            if q.get('configMap') and (ns, q['configMap']['name']) in CM and q['configMap']['name'] != 'kube-root-ca.crt': edge(need_cm(ns, q['configMap']['name']), id, 'deploy', 'settings', L, dep='b')
    for c, _ in containers(ps):
        for e in c.get('env') or []:
            f = e.get('valueFrom') or {}
            if f.get('secretKeyRef'): sec(f['secretKeyRef']['name'], 'gives ' + e['name'], f['secretKeyRef'].get('optional'))
            if f.get('configMapKeyRef') and (ns, f['configMapKeyRef']['name']) in CM: edge(need_cm(ns, f['configMapKeyRef']['name']), id, 'deploy', 'gives ' + e['name'], L, dep='b')
        for e in c.get('envFrom') or []:
            if e.get('secretRef'): sec(e['secretRef']['name'], 'all keys as variables', e['secretRef'].get('optional'))
            if e.get('configMapRef') and (ns, e['configMapRef']['name']) in CM: edge(need_cm(ns, e['configMapRef']['name']), id, 'deploy', 'all keys as variables', L, dep='b')
    for i in ps.get('imagePullSecrets') or []: sec(i['name'], 'login for the image registry', True)
    SAUSE[(ns, ps.get('serviceAccountName') or 'default')].append(id)

# service accounts and their rights
BIND = collections.defaultdict(list)
def role_rules(kind, ns, nm):
    o = next((r for r in ROLES if r[0] == kind and r[1] == ns and r[2] == nm), None); return o[3] if o else []
ROLES = [('ClusterRole', '', r['metadata']['name'], r.get('rules') or []) for r in items('clusterroles')] + [('Role', ns_of(r), r['metadata']['name'], r.get('rules') or []) for r in items('roles')]
for b in items('clusterrolebindings') + items('rolebindings'):
    for s_ in b.get('subjects') or []:
        if s_['kind'] == 'ServiceAccount': BIND[(s_.get('namespace') or ns_of(b), s_['name'])].append(b)
def rtxt(rules):
    out = []
    for r in rules: out.append(f"{'/'.join(r.get('verbs', []))} on {', '.join(r.get('resources') or r.get('nonResourceURLs') or [])}" + (f" in {', '.join(g or 'core' for g in r['apiGroups'])}" if '*' in (r.get('resources') or []) and r.get('apiGroups') else '') + (f" (only {', '.join(r['resourceNames'])})" if r.get('resourceNames') else ''))
    return out
for (ns, sa), users in sorted(SAUSE.items()):
    bs = BIND.get((ns, sa), [])
    if not bs and sa == 'default': continue
    id = f'sa/{ns}/{sa}'; node(id, 'identity', 'access', 'Accounts apps use', sa, sub=ns, ns=ns); L = live('serviceaccount', ns, sa); fact(id, 'Namespace', ns, L); addgit(id, 'ServiceAccount', ns, sa)
    if not bs: fact(id, 'Rights in the cluster', 'none', rule('no RoleBinding or ClusterRoleBinding names this account'))
    for u in users: edge(id, u, 'identity', 'is who it runs as', live(PLAIN[WL[u]['kind']], ns, WL[u]['name'], 'serviceAccountName'))
    for b in bs:
        rk, rn = b['roleRef']['kind'], b['roleRef']['name']; bns = ns_of(b); rns = bns if rk == 'Role' else ''; rid = f'role/{rns}/{rn}'
        if rid not in N:
            node(rid, 'role', 'access', 'Roles (what is allowed)', rn, sub=rns or 'whole cluster'); rr = role_rules(rk, rns, rn); R_ = live(rk.lower(), rns, rn)
            tx = rtxt(rr)
            if not tx: fact(rid, 'Allows', 'nothing: this role is empty', R_)
            for i, t in enumerate(tx[:12]): fact(rid, 'Allows' if i == 0 else '', t, R_)
            if len(tx) > 12: fact(rid, '', f'and {len(tx)-12} more rules', R_)
            N[rid]['admin'] = rn == 'cluster-admin' or any('*' in r.get('verbs', []) and '*' in (r.get('resources') or []) and '*' in (r.get('apiGroups') or []) for r in rr); addgit(rid, rk, rns, rn)
            N[rid]['readsecrets'] = any('secrets' in (r.get('resources') or []) or '*' in (r.get('resources') or []) for r in rr if set(r.get('verbs', [])) & {'get', 'list', 'watch', '*'})
        bk = 'clusterrolebinding' if b['metadata'].get('namespace') is None else 'rolebinding'
        edge(rid, id, 'identity', 'in the whole cluster' if bk == 'clusterrolebinding' else f'in {bns}', live(bk, bns, b['metadata']['name']))

# OpenBao -> ExternalSecret -> Secret
for st in items('clustersecretstores'):
    node('store/' + st['metadata']['name'], 'store', 'access', 'OpenBao', 'Secret store “openbao”', sub='read-only link'); L = live('clustersecretstore', '', st['metadata']['name']); pv_ = st['spec']['provider']['vault']
    fact('store/openbao', 'Server', pv_['server'], L); fact('store/openbao', 'Login method', 'Kubernetes account, role ' + pv_['auth']['kubernetes']['role'], L); addgit('store/openbao', 'ClusterSecretStore', '', st['metadata']['name'])
bao = wid('StatefulSet', 'openbao', 'openbao'); eso = wid('Deployment', 'external-secrets', 'external-secrets')
edge(bao, 'store/openbao', 'secret', 'is the vault behind', live('clustersecretstore', '', 'openbao', 'spec.provider.vault.server'), dep='b'); edge('store/openbao', eso, 'secret', 'read by', live('clustersecretstore', '', 'openbao'), dep='b', hard=False)
ESMAP = {}
for e in items('externalsecrets'):
    ns, nm = ns_of(e), e['metadata']['name']; tgt = (e['spec'].get('target') or {}).get('name') or nm; sid = need_secret(ns, tgt); L = live('externalsecret', ns, nm); ESMAP[(ns, tgt)] = e
    fact(sid, 'Filled by', f'ExternalSecret {nm}, every {e["spec"].get("refreshInterval","?")}', L, 'Where it comes from'); fact(sid, 'Last sync', (e['status'].get('refreshTime') or '')[:16].replace('T', ' ') + ' UTC', L, 'Where it comes from'); addgit(sid, 'ExternalSecret', ns, nm)
    paths = [d['remoteRef']['key'] for d in e['spec'].get('data') or []] + [d['extract']['key'] for d in e['spec'].get('dataFrom') or [] if d.get('extract')]
    for p in sorted(set(paths)):
        pid = 'bao/' + p
        if pid not in N: node(pid, 'baopath', 'access', 'OpenBao', p, sub='path in the vault'); edge('store/openbao', pid, 'secret', 'serves', live('clustersecretstore', '', 'openbao'), dep='b')
        props = sorted({d['remoteRef'].get('property') or '(all)' for d in e['spec'].get('data') or [] if d['remoteRef']['key'] == p}); fact(pid, f'Fields used by {ns}/{tgt}', props or 'all fields', L)
        edge(pid, sid, 'secret', 'copied by External Secrets', L, dep='b', hard=False)

# ----- network: services, ingress, addresses -----
SVC = {}; node('traefik-in', 'entry', 'ways', 'Front doors', 'Traefik', sub='the one HTTPS door')
for pool in items('ipaddresspools'):
    id = 'pool/' + pool['metadata']['name']; node(id, 'pool', 'ways', 'Front doors', 'MetalLB address pool', sub=pool['spec']['addresses'][0]); L = live('ipaddresspool', 'metallb-system', pool['metadata']['name']); fact(id, 'Addresses', pool['spec']['addresses'], L); addgit(id, 'IPAddressPool', 'metallb-system', pool['metadata']['name']); POOL = id
    edge(wid('Deployment', 'metallb-system', 'metallb-controller'), id, 'web', 'hands out', L, dep='b', hard=False); edge(wid('DaemonSet', 'metallb-system', 'metallb-speaker'), id, 'web', 'announces on the LAN', live('l2advertisement', 'metallb-system', items('l2advertisements')[0]['metadata']['name']), dep='b', hard=False)
ANNIP = 'metallb.universe.tf/loadBalancerIPs'
EPS = collections.defaultdict(list)
for e in items('endpointslices'): EPS[(ns_of(e), lab(e).get('kubernetes.io/service-name'))] += [x for x in e.get('endpoints') or []]
for s_ in items('services'):
    ns, nm = ns_of(s_), s_['metadata']['name']; id = f'svc/{ns}/{nm}'; sp = s_['spec']; L = live('service', ns, nm); lb = [i['ip'] for i in (s_['status'].get('loadBalancer') or {}).get('ingress') or []]
    node(id, 'service', 'network', 'Services: ' + ns, nm, sub=', '.join(str(p['port']) for p in sp.get('ports') or []) or 'no port', ns=ns); SVC[(ns, nm)] = s_
    fact(id, 'Name inside the cluster', f'{nm}.{ns}.svc.cluster.local', L); fact(id, 'Type', {'ClusterIP': 'inside the cluster only', 'LoadBalancer': 'own address on the LAN', 'NodePort': 'a port on every node'}.get(sp['type'], sp['type']), L); fact(id, 'Cluster address', 'none (names pods directly)' if sp.get('clusterIP') == 'None' else sp.get('clusterIP'), L)
    fact(id, 'Ports', [f"{p['port']}→{p.get('targetPort')}/{p.get('protocol')}" for p in sp.get('ports') or []], L); addgit(id, 'Service', ns, nm)
    tg = {POD_WL.get((ns, (x.get('targetRef') or {}).get('name'))) for x in EPS[(ns, nm)]} - {None}
    if sp.get('selector'): tg |= {i for i, w in WL.items() if w['ns'] == ns and w['kind'] != 'CronJob' and match({'matchLabels': sp['selector']}, w['labels'])}
    N[id]['targets'] = sorted(tg)
    for t in sorted(tg): edge(id, t, 'web', 'sends to', L, dep='a')
    if not EPS[(ns, nm)] : N[id]['flags'].append('no endpoints')
    for ip in lb:
        aid = 'ip/' + ip; node(aid, 'address', 'ways', 'Addresses on the LAN', ip, sub=f'{ns}/{nm}'); fact(aid, 'Belongs to', f'{ns}/{nm}', L); fact(aid, 'Ports', [f"{p['port']}/{p.get('protocol')}" for p in sp['ports']], L); edge(aid, id, 'web', 'opens', L, dep='a'); edge(POOL, aid, 'web', 'gave out', L, dep='b')
if 'svc/default/kubernetes' in N: edge('svc/default/kubernetes', 'k3s/api', 'web', 'leads to', live('service', 'default', 'kubernetes'))
tr = wid('Deployment', 'kube-system', 'traefik'); L = live('deployment', 'kube-system', 'traefik')
fact('traefik-in', 'Runs as', 'kube-system/traefik', L); edge('svc/kube-system/traefik', 'traefik-in', 'web', 'is', live('service', 'kube-system', 'traefik'), dep='b'); edge(tr, 'traefik-in', 'web', 'is the program behind', L, dep='b')
HOSTN = {}; ING = []
for m_ in items('middlewares'):
    ns, nm = ns_of(m_), m_['metadata']['name']; id = f'mw/{ns}/{nm}'; node(id, 'middleware', 'access', 'Login walls', nm, sub=ns); L = live('middleware.traefik.io', ns, nm); fact(id, 'Kind', ', '.join(m_['spec']), L); addgit(id, 'Middleware', ns, nm)
    if 'basicAuth' in m_['spec']: edge(need_secret(ns, m_['spec']['basicAuth']['secret']), id, 'secret', 'holds the login', L, dep='b')
for i in items('ingresses'):
    ns, nm = ns_of(i), i['metadata']['name']; L = live('ingress', ns, nm); g_ = gitsrc('Ingress', ns, nm)
    for r in i['spec']['rules']:
        h = r['host']; id = 'host/' + h; node(id, 'host', 'ways', 'Names at home', h, sub='https, LAN and Tailscale'); HOSTN[h] = id; fact(id, 'Ingress', f'{ns}/{nm}', L)
        if g_ is not None:
            f, a, b = GITDOC[('Ingress', ns, nm)]; ln = find_in(f, re.escape(h), a, b); fact(id, 'Defined in', f, fline(f, ln[0][0]) if ln else g_, 'Where it comes from'); N[id]['git'] = f
        edge('traefik-in', id, 'web', 'answers for', L, dep='b')
        for p in r['http']['paths']:
            t = p['backend']['service']['name']; edge(id, f'svc/{ns}/{t}', 'web', 'goes to', L, dep='a'); ING.append((h, ns, t))
        for m_ in filter(None, (ann(i).get('traefik.ingress.kubernetes.io/router.middlewares') or '').split(',')):
            x = m_.split('@')[0]; mid = next((q for q in N if q.startswith('mw/') and q[3:].replace('/', '-') == x), None)
            if mid: edge(mid, id, 'identity', 'asks for a login first', L); N[id]['wall'] = mid
for c in items('certificates'):
    ns, nm = ns_of(c), c['metadata']['name']; id = f'cert/{nm}'; node(id, 'cert', 'access', 'Certificates', nm, sub=', '.join(c['spec']['dnsNames'])); L = live('certificate', ns, nm)
    fact(id, 'Names', c['spec']['dnsNames'], L); fact(id, 'Valid until', (c['status'].get('notAfter') or '')[:10], L); fact(id, 'Renews', (c['status'].get('renewalTime') or '')[:10], L); addgit(id, 'Certificate', ns, nm)
    edge(id, need_secret(ns, c['spec']['secretName']), 'secret', 'is kept in', L, dep='b'); edge(need_secret(ns, c['spec']['secretName']), 'traefik-in', 'secret', 'gives the https lock', gitsrc('TLSStore', 'kube-system', 'default') or L, dep='b')
    ISS = c['spec']['issuerRef']['name']
for c in items('clusterissuers'):
    nm = c['metadata']['name']; id = 'issuer/' + nm; node(id, 'issuer', 'access', 'Certificates', nm, sub='certificate authority account'); L = live('clusterissuer', '', nm); fact(id, 'Server', c['spec']['acme']['server'], L); addgit(id, 'ClusterIssuer', '', nm)
    fact(id, 'Proof of ownership', 'DNS record at Cloudflare (DNS-01)', L); edge(wid('Deployment', 'cert-manager', 'cert-manager'), id, 'secret', 'uses', L, dep='b'); edge(need_secret('cert-manager', c['spec']['acme']['solvers'][0]['dns01']['cloudflare']['apiTokenSecretRef']['name']), id, 'secret', 'edits DNS with', L, dep='b')
    pk = c['spec']['acme'].get('privateKeySecretRef', {}).get('name')
    if pk: edge(need_secret('cert-manager', pk), id, 'secret', 'is the account key of', L, dep='b')
    if nm == ISS: edge(id, 'cert/' + items('certificates')[0]['metadata']['name'], 'secret', 'issued', live('certificate', 'kube-system', items('certificates')[0]['metadata']['name']))

# ----- network policies: who may talk to whom -----
NP = items('networkpolicies'); RUN = {i: w for i, w in WL.items()}
def sel_wl(ns, sel): return [i for i, w in RUN.items() if w['ns'] == ns and match(sel, w['labels'])]
for p in NP:
    ns, nm = ns_of(p), p['metadata']['name']; id = f'policy/{ns}/{nm}'; node(id, 'policy', 'network', 'Firewall rules: ' + ns, nm, sub='/'.join(p['spec'].get('policyTypes', ['Ingress'])).lower(), ns=ns); L = live('networkpolicy', ns, nm); addgit(id, 'NetworkPolicy', ns, nm)
    fact(id, 'Direction', [{'Ingress': 'into the app', 'Egress': 'out of the app'}[t] for t in p['spec'].get('policyTypes', ['Ingress'])], L)
    for t in sel_wl(ns, p['spec'].get('podSelector')): edge(id, t, 'guard', 'guards', L)
    def peer(x):
        if x.get('ipBlock'): return x['ipBlock']['cidr'] + (' except private ranges' if len(x['ipBlock'].get('except') or []) > 2 else '')
        n_ = x.get('namespaceSelector'); q = x.get('podSelector'); f = lambda s: ', '.join(f"{k.split('/')[-1]}={v}" for k, v in (s.get('matchLabels') or {}).items()) or 'all'
        return ('namespace ' + (f(n_).replace('metadata.name=', '')) if n_ is not None else 'this namespace') + (f', pods {f(q)}' if q is not None and (q.get('matchLabels')) else '')
    for d, key in (('ingress', 'from'), ('egress', 'to')):
        for r in p['spec'].get(d) or []:
            po = ', '.join(str(q.get('port', 'any')) for q in r.get('ports') or []) or 'any port'; prs = [peer(x) for x in r.get(key) or []] or ['anyone']
            nodesn = [x for x in prs if re.match(r'10\.42\.\d+\.[01]/32', x)]; prs = [x for x in prs if x not in nodesn] + ([f'{len(nodesn)} node addresses'] if nodesn else [])
            fact(id, 'Lets in' if d == 'ingress' else 'Lets out to', f"{'; '.join(prs)} — {po}", L)
def pol(i, d):
    w = RUN[i]; return [p for p in NP if ns_of(p) == w['ns'] and d in p['spec'].get('policyTypes', ['Ingress']) and match(p['spec'].get('podSelector'), w['labels'])]
def peer_ok(x, pns, other):
    o = RUN[other]
    if x.get('ipBlock'): return False
    if x.get('namespaceSelector') is not None:
        if not match(x['namespaceSelector'], {**NSL.get(o['ns'], {}), 'kubernetes.io/metadata.name': o['ns']}): return False
    elif o['ns'] != pns: return False
    return match(x.get('podSelector'), o['labels'])
def allowed(a, b):
    """may workload a open a connection to workload b? -> (answer, policies that decided)"""
    if RUN[b]['ps'].get('hostNetwork'): return ('open (no rule)', [])   # policies do not guard pods on the node's own network
    if RUN[a]['ps'].get('hostNetwork'): return ('unknown', []) if pol(b, 'Ingress') else ('open (no rule)', [])   # rules see the node, not the app
    used = []
    for me, other, d, key in ((b, a, 'Ingress', 'from'), (a, b, 'Egress', 'to')):
        ps_ = pol(me, d)
        if not ps_: continue
        hit = [p for p in ps_ for r in p['spec'].get(d.lower()) or [] if not r.get(key) or any(peer_ok(x, ns_of(p), other) for x in r[key])]
        # a rule for a whole pod range also counts
        hit += [p for p in ps_ for r in p['spec'].get(d.lower()) or [] for x in r.get(key) or [] if x.get('ipBlock') and x['ipBlock']['cidr'] in ('10.42.0.0/16',)]
        if not hit: return ('blocked', [f"{ns_of(p)}/{p['metadata']['name']}" for p in ps_])
        used += [f"{ns_of(p)}/{p['metadata']['name']}" for p in hit]
    return ('allowed' if used else 'open (no rule)', sorted(set(used)))

# ----- app to app calls found in git and in live settings -----
def svc_targets(ns, nm): return N.get(f'svc/{ns}/{nm}', {}).get('targets', [])
LBIP = {x['name']: x['id'] for x in N.values() if x['kind'] == 'address'}
def owner_wl(f, line):
    b = os.path.basename(f)
    if 'values' in b:
        rel = next((k for k, v in rel_values.items() if v == f), None)
        if rel:
            hr = next((h for h in hrs.values() if any(v.get('name') == rel for v in h['spec'].get('valuesFrom') or [])), None); nm = hr['metadata']['name'] if hr else rel.replace('-values', '')
            c = [i for i, w in WL.items() if w['own'] == ('flux-helm', nm)]
            ex = [i for i in c if WL[i]['name'] in (nm, nm + '-server')]; return ex or c[:1]
        return []
    for (k, ns, nm), (gf, a, e) in GITDOC.items():
        if gf == f and a <= line <= e:
            if wid(k, ns, nm) in WL: return [wid(k, ns, nm)]
            if k == 'ConfigMap': return [e_['b'] for e_ in EDGES.values() if e_['a'] == f'config/{ns}/{nm}']
    return []
URL = re.compile(r'https?://([A-Za-z0-9.-]+)(?::(\d+))?'); SVCN = re.compile(r'\b([a-z0-9-]+)\.([a-z0-9-]+)\.svc(?:\.cluster\.local)?')
def link_call(a, host, lbl, s, status=False):
    m = SVCN.match(host); t = None; ns = WL[a]['ns']
    if m: t = (m[2], m[1])
    elif host in LBIP and lbl: t = tuple(N[LBIP[host]]['sub'].split('/'))
    elif (ns, host) in SVC: t = (ns, host)
    elif re.fullmatch(r'[a-z0-9-]+\.[a-z0-9-]+', host) and (host.split('.')[1], host.split('.')[0]) in SVC: t = (host.split('.')[1], host.split('.')[0])
    if t and f'svc/{t[0]}/{t[1]}' in N:
        for b in svc_targets(*t):
            if b != a: e = edge(a, b, 'watch' if status else 'call', lbl or 'calls', s, dep=None if status else 'a', hard=False); e['via'] = f'svc/{t[0]}/{t[1]}'
        return True
for f in sorted(FILES):
    if not f.startswith('apps/') or not f.endswith('.yaml') or '/flux/' in f or 'crd' in f: continue
    for i, l in enumerate(text(f).splitlines(), 1):
        if l.lstrip().startswith('#'): continue
        for h in set(URL.findall(l)) | {(m.group(0), '') for m in SVCN.finditer(l)}:
            for a in owner_wl(f, i):
                mon = WL[a]['name'] in ('homepage', 'prometheus-server', 'exportarr', 'jellyfin-exporter')
                if h[0] == '192.168.50.17': WL[a].setdefault('pc', []).append(('from its settings file', fline(f, i)))
                if h == ('192.168.50.11', '9009') and a != wid('Deployment', 'ai-waker', 'waker'): edge(a, wid('Deployment', 'ai-waker', 'waker'), 'call', 'calls', fline(f, i), dep='a', hard=False)
                link_call(a, h[0], 'checks if it works' if WL[a]['name'] == 'homepage' else 'collects numbers from' if mon else 'calls', fline(f, i), mon)
for id, w in WL.items():
    for c, _ in containers(w['ps']):
        for e in c.get('env') or []:
            v = e.get('value') or ''
            for h in URL.findall(v):
                mon = w['name'] in ('homepage', 'exportarr', 'jellyfin-exporter')
                link_call(id, h[0], 'collects numbers from' if mon else f'calls (setting {e["name"]})', live(PLAIN[w['kind']], w['ns'], w['name'], f'env {e["name"]}'), mon)
                if h[0] == '192.168.50.17' or (w['name'] == 'open-webui' and h[1] == '11434'): w.setdefault('pc', []).append((e['name'], live(PLAIN[w['kind']], w['ns'], w['name'], f'env {e["name"]}')))
                if h[0] == IP['k3s-worker-01'] and h[1] == '9009': edge(id, wid('Deployment', 'ai-waker', 'waker'), 'call', f'calls (setting {e["name"]})', live(PLAIN[w['kind']], w['ns'], w['name'], f'env {e["name"]}'), dep='a', hard=False)
for id in WL:   # databases reached through a secret: same namespace, name ends in -db
    nm = WL[id]['name']
    for e in list(EDGES.values()):
        if e['b'] == id and e['kind'] == 'secret' and 'DATABASE_URL' in (SEC.get((WL[id]['ns'], N[e['a']]['name']), {}).get('keys') or []):
            for j in WL:
                if WL[j]['ns'] == WL[id]['ns'] and WL[j]['name'].endswith('-db') and WL[j]['kind'] == 'StatefulSet' and j != id: edge(id, j, 'call', 'stores its data in', rule('uses a secret with DATABASE_URL, and this is the only database in the same namespace'), dep='a')

# ----- delivery: git, flux, helm, images -----
node('repo', 'repo', 'delivery', 'Source', 'cecedabro/homelab', sub='this git repo, public'); gs = items('gitrepositories')
for g_ in gs: fact('repo', f'Flux source “{g_["metadata"]["name"]}”', f"{g_['spec']['url']}, checked every {g_['spec']['interval']}", live('gitrepository', 'flux-system', g_['metadata']['name']))
fact('repo', 'Commit used for this atlas', SHA[:10], src('rule', 'git rev-parse HEAD'))
sc_ = wid('Deployment', 'flux-system', 'source-controller')
for g_ in gs:
    if g_['spec'].get('secretRef'): edge(need_secret('flux-system', g_['spec']['secretRef']['name']), wid('Deployment', 'flux-system', 'image-automation-controller'), 'secret', 'lets it write to git', live('gitrepository', 'flux-system', g_['metadata']['name'], 'spec.secretRef'), dep='b')
kc = wid('Deployment', 'flux-system', 'kustomize-controller'); hc = wid('Deployment', 'flux-system', 'helm-controller')
edge('repo', sc_, 'deploy', 'is downloaded by', live('gitrepository', 'flux-system', 'flux-system'), dep='b', hard=False)
for k in items('kustomizations'):
    nm = k['metadata']['name']; id = 'kz/' + nm; node(id, 'flux', 'delivery', 'Flux', nm, sub='applies ' + k['spec']['path']); L = live('kustomization', 'flux-system', nm); fact(id, 'Folder', k['spec']['path'], L); fact(id, 'Checks every', k['spec']['interval'], L); fact(id, 'Deletes what is gone from git', k['spec'].get('prune', False), L); fact(id, 'Applied commit', (k['status'].get('lastAppliedRevision') or '')[-40:][:10], L)
    addgit(id, 'Kustomization', 'flux-system', nm); edge(sc_, id, 'deploy', 'gives it the files', L, dep='b', hard=False); edge(kc, id, 'deploy', 'carries out', L, dep='b', hard=False)
for r in items('helmrepositories'):
    nm = r['metadata']['name']; id = 'helmrepo/' + nm; node(id, 'helmrepo', 'delivery', 'Chart sources', nm, sub=re.sub(r'^\w+://', '', r['spec']['url']).strip('/')); fact(id, 'Address', r['spec']['url'], live('helmrepository', 'flux-system', nm)); addgit(id, 'HelmRepository', 'flux-system', nm)
for (ns, nm), h in hrs.items():
    id = 'hr/' + nm; c = h['spec']['chart']['spec']; L = live('helmrelease', ns, nm); node(id, 'helmrelease', 'delivery', 'Helm releases', nm, sub=f"{c['chart']} {c.get('version','')}"); s = addgit(id, 'HelmRelease', ns, nm)
    fact(id, 'Chart', c['chart'], L); fact(id, 'Version', c.get('version'), L); fact(id, 'Installed in', h['spec'].get('targetNamespace') or ns, L); fact(id, 'Healthy', next((x['status'] for x in h['status'].get('conditions', []) if x['type'] == 'Ready'), '?'), L)
    edge('helmrepo/' + c['sourceRef']['name'], id, 'deploy', 'delivers the chart', L, dep='b', hard=False); edge('kz/apps', id, 'deploy', 'creates', L); edge(id, hc, 'deploy', 'is carried out by', L)
    for v in h['spec'].get('valuesFrom') or []:
        f = rel_values.get(v['name'])
        if f: fact(id, 'Settings file', f, fline(f, 1), 'Where it comes from'); N[id]['values'] = f
HRID = {n['name']: n['id'] for n in N.values() if n['kind'] == 'helmrelease'}
for id, w in WL.items():
    if w['own'][0] == 'flux-helm': edge(HRID[w['own'][1]], id, 'deploy', 'installs', live(PLAIN[w['kind']], w['ns'], w['name'], 'labels')); 
    if w['own'][0] == 'flux': edge('kz/' + w['own'][1], id, 'deploy', 'applies', gitsrc(w['kind'], w['ns'], w['name']) or live(PLAIN[w['kind']], w['ns'], w['name'], 'labels'))
    if w['own'][0] == 'flux-helm' and N[HRID[w['own'][1]]].get('values'): N[id]['values'] = N[HRID[w['own'][1]]]['values']; fact(id, 'Settings file', N[id]['values'], fline(N[id]['values'], 1), 'Where it comes from')
def split_img(i):
    ref, _, dig = i.partition('@'); reg = ref.split('/')[0] if '/' in ref and ('.' in ref.split('/')[0] or ':' in ref.split('/')[0]) else 'docker.io'
    body = ref[len(reg)+1:] if ref.startswith(reg + '/') else ref; name, _, tag = body.partition(':'); return reg, name, tag, dig
IMG = {}
for im, us in sorted(saw_img.items()):
    reg, name, tag, dig = split_img(im); id = 'image/' + im; short = name.split('/')[-1]; node(id, 'image', 'delivery', 'Images', short, sub=(tag or 'no tag') + (' + digest' if dig else '')); IMG[im] = (reg, name, tag, dig)
    s = us[0][2]; fact(id, 'Full name', f'{reg}/{name}', s); fact(id, 'Version', tag or 'none', s); fact(id, 'Locked to one exact build', bool(dig), s)
    rid = 'registry/' + reg
    if rid not in N: node(rid, 'registry', 'delivery', 'Image registries', reg, sub='downloads images'); fact(rid, 'Seen in', 'image names of running workloads', rule('host part of each image name; docker.io when there is none'))
    edge(rid, id, 'deploy', 'stores', s)
    for w_, cn, s2 in us: edge(id, w_, 'deploy', 'runs in container ' + cn, s2, dep='b', hard=False)
irepos = {r['metadata']['name']: r for r in items('imagerepositories')}
for p in items('imagepolicies'):
    nm = p['metadata']['name']; r = irepos[p['spec']['imageRepositoryRef']['name']]['spec']['image']; id = 'follow/' + nm; node(id, 'follow', 'delivery', 'Follows new versions', nm, sub='updates by itself'); L = live('imagepolicy', 'flux-system', nm); fact(id, 'Watches', r, L); fact(id, 'Rule', json.dumps(p['spec']['policy']), L); fact(id, 'Newest version found', (p['status'].get('latestRef') or {}).get('tag') or p['status'].get('latestImage'), L); addgit(id, 'ImagePolicy', 'flux-system', nm)
    edge('registry/' + r.split('/')[0], id, 'deploy', 'is watched by', L); edge(id, 'repo', 'deploy', 'writes the new version into', live('imageupdateautomation', 'flux-system', items('imageupdateautomations')[0]['metadata']['name']))
    for im, (reg, name, tag, dig) in IMG.items():
        if f'{reg}/{name}' == r and (('dev' in nm or 'test' in nm) == tag.startswith('dev-')): edge(id, 'image/' + im, 'deploy', 'chooses', L)
for p in items('plans'):
    nm = p['metadata']['name']; id = 'plan/' + nm; node(id, 'plan', 'cluster', 'Upgrades', nm, sub=p['spec'].get('version', '')); L = live('plans.upgrade.cattle.io', ns_of(p), nm); fact(id, 'Version', p['spec'].get('version'), L); fact(id, 'Only nodes with', json.dumps(p['spec'].get('nodeSelector', {}).get('matchExpressions', [])), L); addgit(id, 'Plan', ns_of(p), nm)
    edge(wid('Deployment', 'system-upgrade', 'system-upgrade-controller'), id, 'control', 'carries out', L)
    for n in nodes:
        if ('node-role.kubernetes.io/control-plane' in lab(n)) == ('server' in nm): edge(id, 'node/' + n['metadata']['name'], 'control', 'upgrades when labelled', L)

# ----- monitoring -----
pw = wid('Deployment', 'monitoring', 'prometheus-server')
if pw not in WL: pw = wid('StatefulSet', 'monitoring', 'prometheus-server')
bb = wid('Deployment', 'monitoring', 'blackbox-exporter'); ne = wid('DaemonSet', 'monitoring', 'prometheus-prometheus-node-exporter')
PIP = {p['status'].get('podIP'): (ns_of(p), p['metadata']['name']) for p in PODS if not p['spec'].get('hostNetwork') and p['status']['phase'] == 'Running'}
PROBED = set(); MONS = 'kubectl get --raw …/prometheus-server/proxy/api/v1/targets'
for t in raw('targets')['data']['activeTargets']:
    j = t['labels'].get('job', '?'); id = 'scrape/' + j; S = src('live', MONS + f'  →  job {j}')
    if id not in N: node(id, 'scrape', 'monitoring', 'Measured by Prometheus', j, sub='measurement job'); edge(id, pw, 'watch', 'sends numbers to', S)
    N[id].setdefault('up', []).append(t['health'] == 'up'); host = re.sub(r':\d+$', '', t['labels'].get('instance', '')); o = POD_WL.get((t['labels'].get('namespace'), t['labels'].get('pod'))) or POD_WL.get(PIP.get(host)) or POD_WL.get(PIP.get(re.sub(r'^https?://|[:/].*$', '', t.get('scrapeUrl', '').split('://')[-1])))
    if j.startswith('probe'):
        inst = t['labels'].get('instance', ''); h = re.sub(r'^https?://|/.*$', '', inst); PROBED.add(h); edge(bb, id, 'watch', 'does the checking for', S)
        if h in HOSTN: edge(HOSTN[h], id, 'watch', 'is opened every time', S)
        N[id].setdefault('hosts', []).append((h, S))
    elif o: edge(o, id, 'watch', 'is measured by', S)
    elif host in IP.values() and '9100' in t['labels'].get('instance', ''): edge(ne, id, 'watch', 'is measured by', S)
    elif j.startswith('kubernetes-nodes'): edge('node/' + t['labels'].get('instance', ''), id, 'watch', 'is measured by', S)
    elif j == 'kubernetes-api-servers': edge('k3s/api', id, 'watch', 'is measured by', S)
    elif SVCN.match(host): [edge(b, id, 'watch', 'is measured by', S) for b in svc_targets(SVCN.match(host)[2], SVCN.match(host)[1])]
for n in list(N.values()):
    if n['kind'] == 'scrape': fact(n['id'], 'Targets', f"{sum(n['up'])} of {len(n['up'])} answer", src('live', MONS + f"  →  job {n['name']}"))
am = wid('StatefulSet', 'monitoring', 'prometheus-alertmanager'); PV = 'apps/monitoring/prometheus/values.yaml'; ALERTS = []
for g_ in raw('rules')['data']['groups']:
    for r in g_['rules']:
        if r['type'] != 'alerting': continue
        id = 'alert/' + r['name']; ALERTS.append(r['name'])
        if id in N: continue
        node(id, 'alert', 'monitoring', 'Alerts: ' + g_['name'], r['name'], sub=r['labels'].get('severity', '')); ln = find_in(PV, rf'alert:\s*{r["name"]}\b'); s = fline(PV, ln[0][0]) if ln else src('live', 'prometheus /api/v1/rules → ' + r['name'])
        fact(id, 'Says', re.sub(r'\{\{.*?\}\}', '…', (r['annotations'].get('summary') or r['annotations'].get('description') or '')), s); fact(id, 'Severity', r['labels'].get('severity'), s); fact(id, 'Waits', f"{int(r.get('duration', 0))//60} min", s); fact(id, 'Rule', r['query'], s); fact(id, 'State when collected', r['state'], src('live', 'prometheus /api/v1/rules → ' + r['name']))
        edge(pw, id, 'watch', 'checks', s, dep='b'); edge(id, am, 'watch', 'is sent to', s, dep='a')
