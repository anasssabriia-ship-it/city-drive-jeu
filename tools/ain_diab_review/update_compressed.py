"""Refresh only the eight changed Corniche KTX2 models and their registry."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
results={}
known=json.loads((ROOT/'assets/ktx2_sources.json').read_text())
for kind in ('route','mur'):
    for k in range(4):
        src=f'assets/corniche_elargie/{kind}_{k}.glb'
        dst=src[:-4]+'.k.glb'
        digest=hashlib.sha1((ROOT/src).read_bytes()).hexdigest()
        if known.get(src)==digest and (ROOT/dst).exists():
            results[src]=digest
            continue
        result=subprocess.run([sys.executable,'tools/glb_to_ktx2.py',src,dst],cwd=ROOT)
        results[src]=hashlib.sha1((ROOT/src).read_bytes()).hexdigest() if result.returncode==0 else None
index_path=ROOT/'assets/ktx2_index.json'
sources_path=ROOT/'assets/ktx2_sources.json'
index=set(json.loads(index_path.read_text()));sources=json.loads(sources_path.read_text())
for src,digest in results.items():
    if digest:
        index.add(src);sources[src]=digest
    else:
        index.discard(src);sources.pop(src,None)
sources_path.write_text(json.dumps(sources,indent=0,sort_keys=True))
index_path.write_text(json.dumps(sorted(index)))
if not all(results.values()):raise SystemExit('Some KTX2 conversions failed; those models use the original GLB.')
print('Updated 8 Corniche KTX2 variants and their source hashes.')
