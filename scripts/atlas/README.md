# Homelab atlas

Builds one offline web page that shows every component of the homelab and how they connect: hardware, cluster,
storage, network, secrets, delivery, monitoring, apps and the ways in. It also lists gaps.

```bash
scripts/atlas/update.sh
```

This reads the live cluster (read-only, about 70 seconds) and writes `atlas/index.html`, then puts it on
https://atlas.home.cedricschippers.dev (home network and Tailscale, with a login; see
[apps/platform/atlas](../../apps/platform/atlas/README.md)). The page is git-ignored on purpose: it is a full map of the
homelab and this repo is public. Do not commit it or put it on the internet. The machine facts come over SSH: unlock
Bitwarden first. If it is locked, the last machine facts are used, with their date.

| File | Does |
|---|---|
| `collect.sh` | reads kubectl, Prometheus and the nodes over SSH. Of Secrets only the names and key names, never values |
| `build.py` | keeps the list of sources and runs the parts below |
| `extract.py` | turns the live data and the manifests into components and connections |
| `curated.yaml`, `curate.py` | what only the docs know, and the text per layer. Each entry quotes a line from a doc |
| `connections.py` | reads the open connections inside the pods (`/proc/net/tcp`), a few times. Internet addresses are only counted, never kept. Ruilingen's pods are left alone |
| `flow.yaml`, `flow.py` | the traffic view: groups, ways in and out, who sees what, and the routes. Every step must be a connection that exists |
| `gaps.py` | compares live, git and docs |
| `render.py`, `page.html`, `flow.js`, `flow.css` | checks and writes the page |
| `publish.sh` | puts the finished page in the cluster |

Rules the build enforces:

- Every component, fact and connection has a source. Without one the build stops.
- A quote in `curated.yaml` that is no longer in the doc stops the build: update the entry.
- Tailscale addresses and names are masked, and the build stops if something looks like a key or token.

- A solid line in the traffic view was seen live. A dashed line comes from settings or docs and was not seen at that moment.
- Text that explains how the internet works in general is labelled as such.
- `CHECK:` in the output means that live and the model disagree. Look at it before you publish.

New namespace? Add it to a group in `flow.yaml`; until then it shows under "Not sorted yet".

"What if it breaks?" is worked out from the connections. It is not a test.
