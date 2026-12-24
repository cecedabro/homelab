# Homelab atlas

Builds one offline web page that shows every component of the homelab and how they connect: hardware, cluster,
storage, network, secrets, delivery, monitoring, apps and the ways in. It also lists gaps.

```bash
scripts/atlas/update.sh
```

This reads the live cluster (read-only, about 10 seconds) and writes `atlas/index.html`. That page is git-ignored
on purpose: it is a full map of the homelab and this repo is public. Do not commit or publish it.

| File | Does |
|---|---|
| `collect.sh` | reads kubectl, Prometheus and the nodes over SSH. Of Secrets only the names and key names, never values |
| `build.py` | keeps the list of sources and runs the parts below |
| `extract.py` | turns the live data and the manifests into components and connections |
| `curated.yaml`, `curate.py` | what only the docs know, and the text per layer. Each entry quotes a line from a doc |
| `gaps.py` | compares live, git and docs |
| `render.py`, `page.html` | checks and writes the page |

Rules the build enforces:

- Every component, fact and connection has a source. Without one the build stops.
- A quote in `curated.yaml` that is no longer in the doc stops the build: update the entry.
- Tailscale addresses and names are masked, and the build stops if something looks like a key or token.

"What if it breaks?" is worked out from the connections. It is not a test.
