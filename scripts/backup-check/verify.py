#!/usr/bin/env python3
# Usage: verify.py <longhorn-backups folder>. Read-only. Needs python3 and lz4 (alpine: py3-lz4). 30 volumes took 25 min.
# verify the newest backup of every volume: all blocks present, readable, right checksum
import os,json,hashlib,lz4.frame,time,sys
R=sys.argv[1]+"/backupstore/volumes"; t0=time.time(); tot=bad=n=0
for a in sorted(os.listdir(R)):
  for b in sorted(os.listdir(f"{R}/{a}")):
    for v in sorted(os.listdir(f"{R}/{a}/{b}")):
      d=f"{R}/{a}/{b}/{v}"; c=[]
      if not os.path.isdir(d+"/backups"): print("NO BACKUPS",v); continue
      for f in os.listdir(d+"/backups"):
        if f.endswith(".cfg"):
          j=json.load(open(f"{d}/backups/{f}"))
          if j.get("CreatedTime"): c.append((j["CreatedTime"],j))
      if not c: print("NO COMPLETE BACKUP",v); bad+=1; continue
      ts,j=max(c,key=lambda x:x[0]); e=0; bl=j.get("Blocks") or []
      for x in bl:
        k=x["BlockChecksum"]; p=f"{d}/blocks/{k[:2]}/{k[2:4]}/{k}.blk"
        try:
          raw=open(p,"rb").read(); tot+=len(raw); data=lz4.frame.decompress(raw)
          if hashlib.sha512(data).hexdigest()[:len(k)]!=k: e+=1
        except Exception as ex: e+=1; print("  ERR",type(ex).__name__,k[:12])
      n+=1; bad+=e>0; print(("OK " if not e else f"BAD({e}) ")+v,ts,"blocks",len(bl),flush=True)
print(f"DONE volumes={n} bad={bad} read={tot/2**30:.1f}GiB seconds={time.time()-t0:.0f}")
