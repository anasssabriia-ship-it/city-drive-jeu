"""Refresh only the two changed source models, preserving unrelated registry entries."""
from pathlib import Path
import hashlib,json,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_review_20261109';results=[]
for source in ['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb','assets/plants/corniche_pack_tall.glb']:
 destination=source[:-4]+'.k.glb';digest=hashlib.sha1((ROOT/source).read_bytes()).hexdigest()
 known=json.loads((ROOT/'assets/ktx2_sources.json').read_text())
 if known.get(source)!=digest or not (ROOT/destination).exists():subprocess.run([sys.executable,'tools/glb_to_ktx2.py',source,destination],cwd=ROOT,check=True)
 assert digest==hashlib.sha1((ROOT/source).read_bytes()).hexdigest(),'Source changed during compression'
 results.append({'source':source,'sha1':digest,'compressed_bytes':(ROOT/destination).stat().st_size})
# Read these after compression in case another task updated unrelated assets.
index=set(json.loads((ROOT/'assets/ktx2_index.json').read_text()));sources=json.loads((ROOT/'assets/ktx2_sources.json').read_text())
for r in results:index.add(r['source']);sources[r['source']]=r['sha1']
(ROOT/'assets/ktx2_index.json').write_text(json.dumps(sorted(index)));(ROOT/'assets/ktx2_sources.json').write_text(json.dumps(sources,indent=0,sort_keys=True));(OUT/'compressed-report.json').write_text(json.dumps(results,indent=2)+'\n');print(results)
