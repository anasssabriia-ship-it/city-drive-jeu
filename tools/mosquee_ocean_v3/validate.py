"""Reimport the delivered GLB, inspect true vertices, and probe modeled recesses."""
from pathlib import Path
import bpy,json,math,struct,hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261030/mosquee_ocean_v3'
data=json.loads((OUT/'silhouette.json').read_text());k=data['frame']['metres_per_pixel']
fx=lambda p:(p-724)*k;fz=lambda p:(781.5-p)*k
file=OUT/'mosquee_ocean_v3.glb';raw=file.read_bytes()
assert raw[:4]==b'glTF' and struct.unpack_from('<I',raw,4)[0]==2
gltf=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]])
assert not gltf.get('extensionsRequired'),gltf.get('extensionsRequired')
assert all('bufferView' in i and 'uri' not in i for i in gltf.get('images',[]))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(file))
objects=[o for o in bpy.context.scene.objects if o.type=='MESH']
bpy.context.view_layer.update()

def bounds(obs):
    points=[o.matrix_world@v.co for o in obs for v in o.data.vertices]
    assert all(math.isfinite(a) for p in points for a in p)
    return {'min':[min(p[a] for p in points) for a in range(3)],'max':[max(p[a] for p in points) for a in range(3)]}

def bvh(prefix):
    vertices=[];faces=[]
    for o in objects:
        if not o.name.startswith(prefix):continue
        base=len(vertices);vertices.extend(o.matrix_world@v.co for v in o.data.vertices)
        faces.extend(tuple(base+i for i in p.vertices) for p in o.data.polygons)
    assert vertices,prefix
    return BVHTree.FromPolygons(vertices,faces)

def cast(tree,x,y,z):
    point,normal,index,distance=tree.ray_cast(Vector((x,y,z)),Vector((0,1,0)),400)
    return None if point is None else {'point':list(point),'normal':list(normal),'distance':distance}

report={'scope':'GLB réimporté dans Blender ; vrais sommets et rayons sur la géométrie exportée, pas une validation exhaustive de chaque triangle.',
        'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'images_embedded':len(gltf.get('images',[])),
        'extensions_required':gltf.get('extensionsRequired',[]),'bounds_blender':bounds(objects),'probes':[]}
count=degenerate=0
for o in objects:
    o.data.calc_loop_triangles()
    for t in o.data.loop_triangles:
        a,b,c=[o.matrix_world@o.data.vertices[i].co for i in t.vertices]
        if (b-a).cross(c-a).length<1e-9:degenerate+=1
        count+=1
report.update(triangles=count,degenerate_triangles=degenerate,mesh_objects=len(objects))
assert degenerate==0,degenerate
assert abs(report['bounds_blender']['max'][2]-210)<.02
assert report['bounds_blender']['max'][1]-report['bounds_blender']['min'][1]>150

tree=bvh('Salle_portails')
portals=next(p for p in data['points'] if p['id']=='grands_portails')
for i,(px,width) in enumerate(zip(portals['centres_px'],portals['width_px']),1):
    door=cast(tree,fx(px),-20,5)
    niche=cast(tree,fx(px)+5.2,-20,10)
    assert door and abs(door['point'][1]-(-3.4))<.03,(i,'door',door)
    assert niche and abs(niche['point'][1]-(-4.8))<.03,(i,'niche',niche)
    assert door['normal'][1]<-.9 and niche['normal'][1]<-.9
    report['probes'].append({'id':f'portail_{i}','door_back':door,'niche_back':niche,'door_extra_depth':door['point'][1]-niche['point'][1]})

tree=bvh('Galerie_avant_ouverte')
for a,centres in [(476,[497,532,566]),(663,[686,722,759]),(858,[877,911,946])]:
    for i,px in enumerate(centres):
        x=fx(px);hit=cast(tree,x,-35,5)
        assert hit is None,(a,i,hit)
        report['probes'].append({'id':f'galerie_{a}_{i}','open_ray':True})

tree=bvh('Fondations_sur_piles');x0,x1=fx(36),fx(1411);bay=(x1-x0)/76
for i in [12,25,38,51,64]:
    hit=cast(tree,x0+(i+.5)*bay,-45,fz(870)+8)
    assert hit is None or hit['distance']>100,(i,hit)
    pier=cast(tree,x0+(i+1)*bay,-45,fz(870)+8)
    assert pier and pier['distance']<10,(i,pier)
    report['probes'].append({'id':f'pile_{i}','gap_open':True,'pier_hit':pier['distance']})

tree=bvh('Minaret_panneaux_et_baies');half=(778-669)*k/2
for px in [709,739]:
    hit=cast(tree,fx(px),-30,fz(435))
    assert hit and abs(hit['point'][1]-(-half+.7+1.1))<.03,(px,hit)
    report['probes'].append({'id':f'baie_minaret_{px}','recess':1.1,'hit':hit})

tree=bvh('Couronnement_minaret');openings=bars=0
for i in range(17):
    hit=cast(tree,fx(708.7+i*1.8),-30,fz(136.3))
    assert hit
    if abs(hit['point'][1]-(-6.5))<.03:openings+=1
    else:bars+=1
assert openings>=3 and bars>=3,(openings,bars)
report['lantern_grille']={'samples':17,'rays_through_holes':openings,'rays_hitting_bars':bars,'back_recess_m':2}

# Compare actual old/new vertices, not glTF accessor bounds. This is a new
# standalone interpretation, so the substantial footprint change is explicit.
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(ROOT/'assets/mosquee_hassan2.glb'))
bpy.context.view_layer.update()
report['placed_hybrid_bounds_blender']=bounds([o for o in bpy.context.scene.objects if o.type=='MESH'])
report['integration']='Non intégrée : emprise de la nouvelle référence plus large et socle plus profond ; placement et zone de remplacement à réétudier avant intégration.'
(OUT/'validation.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('VALIDATION_OK',json.dumps(report,ensure_ascii=False),flush=True)
