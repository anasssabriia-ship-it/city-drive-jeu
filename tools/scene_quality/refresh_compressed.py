from pathlib import Path
import hashlib,json,subprocess,sys,shutil
R=Path(__file__).resolve().parents[2];O=R/'render-backups/scene_quality_20261109'
files=['assets/godot/angle_cafe_light.glb','assets/godot/marocain_light.glb']
metadata=['assets/ktx2_index.json','assets/ktx2_sources.json','assets/building_lods/index.json']
for f in metadata+[s[:-4]+'.k.glb' for s in files]:
 p=R/f;backup=O/f
 if p.exists() and not backup.exists():backup.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,backup)
index=set(json.loads((R/metadata[0]).read_text()));sources=json.loads((R/metadata[1]).read_text());lods=json.loads((R/metadata[2]).read_text());report=[]
for src in files:
 dst=src[:-4]+'.k.glb';before=(R/dst).stat().st_size if (R/dst).exists()else None
 digest=hashlib.sha1((R/src).read_bytes()).hexdigest()
 result=subprocess.CompletedProcess([],0) if sources.get(src)==digest and (R/dst).exists() else subprocess.run([sys.executable,'tools/glb_to_ktx2.py',src,dst],cwd=R)
 if result.returncode:
  index.discard(src);sources.pop(src,None)
 else:
  index.add(src);sources[src]=hashlib.sha1((R/src).read_bytes()).hexdigest()
 if src in lods:lods[src]['sourceSha256']=hashlib.sha256((R/src).read_bytes()).hexdigest()
 report.append({'source':src,'success':result.returncode==0,'compressed_before_bytes':before,'compressed_after_bytes':(R/dst).stat().st_size if result.returncode==0 else None})
(R/metadata[0]).write_text(json.dumps(sorted(index)));(R/metadata[1]).write_text(json.dumps(sources,indent=0,sort_keys=True));(R/metadata[2]).write_text(json.dumps(lods,indent=2))
(O/'compressed-report.json').write_text(json.dumps(report,indent=2));assert all(x['success']for x in report),report
