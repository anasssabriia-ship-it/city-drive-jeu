"""Retrace edge paint on the four authored Corniche road chunks only.

Keeps the authored lane courses, special roundabout paint, road and sidewalk
geometry. Updates the same paint geometry in the compressed variants.
"""
import hashlib
import json
from pathlib import Path
import shutil
import numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
from build import ROOT, OUT, Glb, parts, fingerprint, replace, paint_triangles, smooth

files=[ROOT/f'assets/corniche_elargie/route_{i}.glb' for i in range(4)]
sources=[];roads=[];white=[]
for file in files:
    backup=OUT/'before'/file.relative_to(ROOT)
    backup.parent.mkdir(parents=True,exist_ok=True)
    if not backup.exists():shutil.copy2(file,backup)
    g=Glb(backup);local=[]
    for mi,_,tri in g.triangles(lambda n:'roads_' in n or n.startswith('markings_white')):
        target=white if g.json['meshes'][mi]['name'].startswith('markings_white') else local
        target.extend(Polygon(t[:,[0,2]]) for t in tri)
    road=unary_union(local);roads.append(road);sources.append(g)
road=unary_union(roads);oldwhite=unary_union(white)
# All chunks together: no artificial transverse stripe at a chunk boundary.
outline=unary_union([smooth(line,spacing=.5,sigma=2.5)
                     for line in parts(road.buffer(-.35,join_style=1,quad_segs=6).boundary,'LineString')])
edges=outline.simplify(.02).buffer(.06,cap_style=2,join_style=2)
edges=edges.intersection(oldwhite.buffer(.6,join_style=2))
interior=oldwhite.difference(road.boundary.buffer(.9))
newwhite=unary_union([edges,interior]).intersection(road.buffer(-.05))
report=[]
meta=ROOT/'assets/ktx2_sources.json'
manifest=json.loads(meta.read_text())
if not (OUT/'ktx2_sources.before.json').exists():shutil.copy2(meta,OUT/'ktx2_sources.before.json')
for file,g,chunk in zip(files,sources,roads):
    before=fingerprint(g)
    count_before=sum(len(t) for _,_,t in g.triangles(lambda n:n.startswith('markings_')))
    old_mats=g.json['materials'].copy()
    tris=paint_triangles(newwhite.intersection(chunk.buffer(.001)))
    replace(g,'markings_white',tris)
    assert fingerprint(g)==before
    candidate=OUT/'candidate'/file.relative_to(ROOT)
    candidate.parent.mkdir(parents=True,exist_ok=True)
    g.save(candidate)
    patched=Glb(candidate);assert fingerprint(patched)==before
    # Preserve authored height of any yellow auxiliary paint, just replace white edge/lanes.
    assert patched.json['materials']==old_mats
    variant=file.with_suffix('.k.glb')
    if variant.exists():
        b=OUT/'before'/variant.relative_to(ROOT)
        if not b.exists():shutil.copy2(variant,b)
        kg=Glb(b);kbefore=fingerprint(kg)
        replace(kg,'markings_white',tris)
        assert fingerprint(kg)==kbefore
        kc=OUT/'candidate'/variant.relative_to(ROOT);kg.save(kc)
        assert fingerprint(Glb(kc))==kbefore
        # Compare the generated source/variant paint, independently of texture encoding.
        a=np.concatenate([t for _,_,t in patched.triangles(lambda n:n.startswith('markings_white'))])
        b=np.concatenate([t for _,_,t in Glb(kc).triangles(lambda n:n.startswith('markings_white'))])
        np.testing.assert_array_equal(a,b)
        shutil.copyfile(kc,variant)
    shutil.copyfile(candidate,file)
    manifest[str(file.relative_to(ROOT))]=hashlib.sha1(file.read_bytes()).hexdigest()
    count_after=sum(len(t) for _,_,t in patched.triangles(lambda n:n.startswith('markings_')))
    report.append({'file':str(file.relative_to(ROOT)),'before_triangles':count_before,
                   'after_triangles':count_after,'non_paint_sha256':before,
                   'bytes_before':(OUT/'before'/file.relative_to(ROOT)).stat().st_size,
                   'bytes_after':file.stat().st_size})
    print(report[-1],flush=True)
meta.write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'corniche.json').write_text(json.dumps(report,indent=2)+'\n')
