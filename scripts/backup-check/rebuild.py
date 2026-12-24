#!/usr/bin/env python3
# Usage: rebuild.py <folder of one volume from the backup> <output.img> <size in bytes>. Then: e2fsck -fy output.img; debugfs -R "rdump / outdir" output.img
# rebuild a disk image from Longhorn backup files, without Longhorn
import os,json,sys,hashlib,lz4.frame
d,out=sys.argv[1:3]; c=[json.load(open(f"{d}/backups/{f}")) for f in os.listdir(d+"/backups") if f.endswith(".cfg")]
j=max((x for x in c if x.get("CreatedTime")),key=lambda x:x["CreatedTime"])
with open(out,"wb") as o:
  o.truncate(int(j.get("Size") or 0) if int(j.get("Size") or 0)>2**29 else int(sys.argv[3]))
  for x in j["Blocks"]:
    k=x["BlockChecksum"]; b=lz4.frame.decompress(open(f"{d}/blocks/{k[:2]}/{k[2:4]}/{k}.blk","rb").read())
    assert hashlib.sha512(b).hexdigest()[:len(k)]==k,"checksum "+k; o.seek(x["Offset"]); o.write(b)
print("rebuilt",os.path.basename(d),"backup of",j["CreatedTime"],"blocks",len(j["Blocks"]))
