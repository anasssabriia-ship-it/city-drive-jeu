"""Audit the current source/compiled/LOD data chain without modifying it."""
from pathlib import Path
import json,struct,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/freeze_study_20261109'
catalog=json.loads((OUT/'catalog.json').read_text())['catalog'];index=set(json.loads((ROOT/'assets/ktx2_index.json').read_text()));sources=json.loads((ROOT/'assets/ktx2_sources.json').read_text());lods=json.loads((ROOT/'assets/building_lods/index.json').read_text())
docs={};hashes={}
def read(url):
    if url not in docs:
        with(ROOT/url).open('rb')as f:f.read(12);n=struct.unpack('<I',f.read(4))[0];f.read(4);docs[url]=json.loads(f.read(n))
    return docs[url]
def digest(url):
    if url not in hashes:
        b=(ROOT/url).read_bytes();hashes[url]=(hashlib.sha1(b).hexdigest(),hashlib.sha256(b).hexdigest())
    return hashes[url]
def layout(j):
    return [[(p.get('material'),j['accessors'][p['indices']]['count']if'indices'in p else None,[(k,j['accessors'][v]['count'],j['accessors'][v]['componentType'])for k,v in sorted(p['attributes'].items())])for p in m['primitives']]for m in j['meshes']]
rows=[]
for url in sorted({d['url']for d in catalog}):
    row={'url':url};j=read(url)
    if url in index:
        k=url[:-4]+'.k.glb';row['ktx_exists']=(ROOT/k).exists();row['ktx_source_fingerprint_current']=sources.get(url)==digest(url)[0]
        row['ktx_geometry_layout_matches']=row['ktx_exists']and layout(j)==layout(read(k))
    if url in lods:
        row['lod_source_fingerprint_current']=lods[url].get('sourceSha256')==digest(url)[1]
        far=lods[url]['url'];row['lod_exists']=(ROOT/far).exists()
        if row['lod_exists']:
            used={p.get('material')for m in j['meshes']for p in m['primitives']}
            row['unavailable_lod_material_indices']=sorted({m.get('extras',{}).get('lodSourceMaterialIndex')for m in read(far).get('materials',[])}-used,key=str)
    rows.append(row)
summary={'sources':len(rows),'ktx_checked':sum('ktx_exists'in r for r in rows),'ktx_missing':[r['url']for r in rows if r.get('ktx_exists')is False],'ktx_stale_source':[r['url']for r in rows if r.get('ktx_source_fingerprint_current')is False],'ktx_layout_mismatch':[r['url']for r in rows if r.get('ktx_geometry_layout_matches')is False],
 'lod_checked':sum('lod_exists'in r for r in rows),'lod_missing':[r['url']for r in rows if r.get('lod_exists')is False],'lod_stale_source':[r['url']for r in rows if r.get('lod_source_fingerprint_current')is False],
 'lod_unavailable_materials':[r for r in rows if r.get('unavailable_lod_material_indices')]}
(OUT/'variant-analysis.json').write_text(json.dumps({'summary':summary,'rows':rows,'scope':'Fingerprint mismatches show data drift, not proof of broken visuals/performance; material-index availability is only a necessary condition. KTX layout checks compare attribute/index shapes, not every byte or image pixel.'},indent=2)+'\n');print(json.dumps(summary,indent=2))
