# Changes of January 2027 (and how to undo them)

Rows from January 2027. Format and categories: [README.md](README.md). Index: [INDEX.md](INDEX.md). Earlier months: [changes-2026-12.md](changes-2026-12.md) and the other files in this folder.

| Change | Where | Undo |
|---|---|---|
| <a id="2027-01-01-1"></a>[node] `k3s-worker-03` has 20 GB of memory instead of 8 (2027-01-01 to 2027-01-02, Cédric asked and swapped the sticks): one Samsung M471A2K43BB1-CPB 16 GB (DDR4-2133) next to one old 4 GB stick. Drained from 22:30 to 01:55, apps ran on the other workers meanwhile, all volumes healthy after. All four new 16 GB sticks were tested on this node, two at a time, one `memtester` pass over 28 GB each: 0 errors. `memtester` stays installed on the node; test logs in `/var/tmp`. After the last memory change the node stayed off the network for about 10 minutes, probably waiting for a key press at the HP memory message: use a screen for the first start. Workers 02, 04 and 01 still have 8 GB and follow one at a time | hardware of `k3s-worker-03`; nothing in git | drain the node, put the second old 4 GB stick back, `kubectl uncordon k3s-worker-03` |
