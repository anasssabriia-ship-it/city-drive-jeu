"""Refresh the registered far geometries and fingerprints after building repair.

KTX2 geometry is patched alongside the sources, reusing its exact image payloads.
"""
from pathlib import Path
import sys,json,hashlib,shutil,subprocess
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools/corniche_buildings'))
from repair import OUT,backup,read,geometry_equal

def main():
    repairs=json.loads((OUT/'repair-report.json').read_text())
    for url in ['assets/building_lods/index.json','assets/ktx2_sources.json','assets/ktx2_index.json']:backup(url)
    lods=json.loads((ROOT/'assets/building_lods/index.json').read_text());jobs=[]
    for row in repairs:
        url=row['file']
        if url not in lods:continue
        if lods[url].get('sourceSha256')==hashlib.sha256((ROOT/url).read_bytes()).hexdigest():continue
        backup(lods[url]['url']);target=OUT/'lods'/Path(lods[url]['url']).name;target.parent.mkdir(exist_ok=True)
        if target.exists():target.unlink()
        jobs.append({'url':url,'output':str(target)})
    candidates=OUT/'lod-candidates.json';report=OUT/'lod-report.json';candidates.write_text(json.dumps(jobs))
    if jobs:
        subprocess.run([str(ROOT/'blender-5.0.0-linux-x64/blender'),'-b','-t','4','--python','tools/build_building_lods.py','--',str(candidates),str(report)],cwd=ROOT,check=True)
        rows=json.loads(report.read_text());assert len(rows)==len(jobs)and all(r['status']=='ok'for r in rows),rows
    else:rows=[]
    lods=json.loads((ROOT/'assets/building_lods/index.json').read_text())
    for row in rows:
        shutil.copy2(row['output'],ROOT/lods[row['url']]['url'])
        lods[row['url']].update(sourceSha256=row['sourceSha256'],before=row['before'],after=row['after'])
    (ROOT/'assets/building_lods/index.json').write_text(json.dumps(lods,indent=2)+'\n')
    sources=json.loads((ROOT/'assets/ktx2_sources.json').read_text());index=set(json.loads((ROOT/'assets/ktx2_index.json').read_text()))
    for row in repairs:
        url=row['file']
        if not row['compressed_geometry_updated']:continue
        assert geometry_equal(*read(ROOT/url),*read(ROOT/(url[:-4]+'.k.glb')))
        index.add(url);sources[url]=hashlib.sha1((ROOT/url).read_bytes()).hexdigest()
    (ROOT/'assets/ktx2_sources.json').write_text(json.dumps(sources,sort_keys=True,indent=0))
    (ROOT/'assets/ktx2_index.json').write_text(json.dumps(sorted(index)))

if __name__=='__main__':main()
