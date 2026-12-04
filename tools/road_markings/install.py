"""Validate and install staged tile paint, removing small clipping remnants first."""
import hashlib
import json
from pathlib import Path
import shutil
import numpy as np
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from build import BASE, OUT, Glb, parts, fingerprint, replace, paint_triangles

infos={t['file']:t for t in json.loads((BASE/'tiles.json').read_text())['tiles']}
report=[]
for file in sorted((OUT/'candidate').glob('*.glb')):
    original=OUT/'before'/file.name
    before=Glb(original);g=Glb(file)
    assert fingerprint(before)==fingerprint(g)
    original_triangles=sum(len(t) for _,_,t in before.triangles(lambda n:n.startswith('markings_')))
    if not original_triangles:
        continue
    info=infos[file.name];core=box(info['minX'],info['minZ'],info['maxX'],info['maxZ'])
    seam=core.boundary.buffer(.005)
    polygons=[Polygon(t[:,[0,2]]) for _,_,tri in g.triangles(lambda n:n.startswith('markings_yellow')) for t in tri]
    paint=unary_union(polygons)
    clean=unary_union([p for p in parts(paint,'Polygon') if p.area >= .16 or p.intersects(seam)])
    replace(g,'markings_yellow',paint_triangles(clean))
    # Recheck after float32 export, including the edge stripes from staging.
    masks={};empty=set()
    for mi,pi,tri in g.triangles(lambda n:n.startswith('markings_')):
        area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
        keep=area>1e-7
        if not keep.any():empty.add(id(g.json['meshes'][mi]['primitives'][pi]))
        elif not keep.all():masks[(mi,pi)]=keep
    if masks:g.keep_triangles(masks)
    for m in g.json['meshes']:m['primitives']=[p for p in m['primitives'] if id(p) not in empty]
    remap={};kept=[]
    for i,m in enumerate(g.json['meshes']):
        if m['primitives']:remap[i]=len(kept);kept.append(m)
    for node in g.json['nodes']:
        if 'mesh' in node:
            old=node.pop('mesh')
            if old in remap:node['mesh']=remap[old]
    g.json['meshes']=kept
    assert fingerprint(before)==fingerprint(g)
    assert before.json['materials']==g.json['materials']
    g.save(file)
    loaded=Glb(file)
    assert fingerprint(before)==fingerprint(loaded)
    count=0
    for _,_,tri in loaded.triangles(lambda n:n.startswith('markings_')):
        assert np.isfinite(tri).all()
        area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
        assert np.all(area>1e-8),(file,float(area.min()))
        count+=len(tri)
    # Refuse overwriting unrelated tile changes made since this pass's snapshot.
    current=BASE/file.name
    assert current.read_bytes()==original.read_bytes() or current.read_bytes()==file.read_bytes(),file.name
    shutil.copyfile(file,current)
    report.append({'file':file.name,'before_triangles':original_triangles,'after_triangles':count,
                   'before_bytes':original.stat().st_size,'after_bytes':file.stat().st_size,
                   'non_paint_sha256':fingerprint(loaded),
                   'sha256':hashlib.sha256(file.read_bytes()).hexdigest()})
(OUT/'installed.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'tiles':len(report),'paint_triangles_before':sum(r['before_triangles'] for r in report),
                  'paint_triangles_after':sum(r['after_triangles'] for r in report),
                  'bytes_delta':sum(r['after_bytes']-r['before_bytes'] for r in report)},indent=2))
