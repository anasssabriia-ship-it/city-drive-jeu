"""Rebuild the two distant geometries, refresh three KTX2 files and update only their registry entries."""
from pathlib import Path
import sys,json,subprocess,hashlib,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_corners_20261109';B=OUT/'before_assets';files=['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb','assets/corniche_elargie/route_2.glb']
def backup(f):
 p=B/f;p.parent.mkdir(parents=True,exist_ok=True)
 if not p.exists():shutil.copy2(ROOT/f,p)
for f in ['assets/building_lods/index.json','assets/ktx2_index.json','assets/ktx2_sources.json']+[f[:-4]+'.k.glb'for f in files]:backup(f)
lods=json.loads((ROOT/'assets/building_lods/index.json').read_text());candidates=[]
for source in files:
 if source not in lods:continue
 if lods[source].get('sourceSha256')==hashlib.sha256((ROOT/source).read_bytes()).hexdigest() and (ROOT/lods[source]['url']).exists():continue
 destination=lods[source]['url'];backup(destination);temp=OUT/'lods'/Path(destination).name;temp.parent.mkdir(exist_ok=True)
 if temp.exists():temp.unlink()
 candidates.append({'url':source,'output':str(temp)})
cp=OUT/'lod-candidates.json';rp=OUT/'lod-report.json';cp.write_text(json.dumps(candidates))
if candidates:
 subprocess.run([str(ROOT/'blender-5.0.0-linux-x64/blender'),'-b','-t','4','--python','tools/build_building_lods.py','--',str(cp),str(rp)],cwd=ROOT,check=True)
 rows=json.loads(rp.read_text())
else:rows=[]
assert all(r['status']=='ok'for r in rows),rows
# Re-read shared registries after the work, preserving unrelated changes.
lods=json.loads((ROOT/'assets/building_lods/index.json').read_text())
for row in rows:
 shutil.copy2(row['output'],ROOT/lods[row['url']]['url']);lods[row['url']].update(sourceSha256=row['sourceSha256'],before=row['before'],after=row['after'])
(ROOT/'assets/building_lods/index.json').write_text(json.dumps(lods,indent=2)+'\n')
updates=[]
for source in files:
 destination=source[:-4]+'.k.glb';digest=hashlib.sha1((ROOT/source).read_bytes()).hexdigest();known=json.loads((ROOT/'assets/ktx2_sources.json').read_text())
 if known.get(source)!=digest or not (ROOT/destination).exists():subprocess.run([sys.executable,'tools/glb_to_ktx2.py',source,destination],cwd=ROOT,check=True)
 updates.append({'source':source,'sha1':digest})
index=set(json.loads((ROOT/'assets/ktx2_index.json').read_text()));sources=json.loads((ROOT/'assets/ktx2_sources.json').read_text())
for row in updates:index.add(row['source']);sources[row['source']]=row['sha1']
(ROOT/'assets/ktx2_index.json').write_text(json.dumps(sorted(index)));(ROOT/'assets/ktx2_sources.json').write_text(json.dumps(sources,sort_keys=True,indent=0));(OUT/'compressed-report.json').write_text(json.dumps(updates,indent=2)+'\n')
