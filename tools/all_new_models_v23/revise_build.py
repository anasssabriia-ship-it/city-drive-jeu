"""Revise measured local surfaces of an architectural GLB, preserving its volume.

Native openings keep their existing holes. Hi3D windows are locally planarized,
then receive glazing and actual dimensional frames; signs can carry extruded
reference glyph contours. The original files are never overwritten.
"""
from pathlib import Path
import json,sys,argparse,math,hashlib
import bpy,bmesh,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[2];OUT=R/'assets/all_new_models_v23';ap=argparse.ArgumentParser();ap.add_argument('--key',required=True);args=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []);d=OUT/args.key;s=json.load(open(d/'facade_annotations.json'));assert hashlib.sha256((R/s['source']).read_bytes()).hexdigest()==s['source_sha256'];bpy.ops.wm.read_factory_settings(use_empty=True)
source=R/s['source']
if args.key=='commercial_orange':source=d/'base/commercial_orange/commercial_orange_3d_v3.glb'
bpy.ops.import_scene.gltf(filepath=str(source));bpy.context.view_layer.update()
for o in list(bpy.context.scene.objects):
 if o.type!='MESH':bpy.data.objects.remove(o,do_unlink=True);continue
 world=o.matrix_world.copy();o.parent=None;o.data.transform(world);o.matrix_world=Matrix.Identity(4)
bpy.context.view_layer.update();original={o.name:(len(o.data.vertices),len(o.data.polygons)) for o in bpy.context.scene.objects if o.type=='MESH'};report=[];checks=[]
def photo(p):
 m=bpy.data.materials.new('V23 '+p['name']);m.use_nodes=True;nt=m.node_tree;bs=nt.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(1,1,1,1);bs.inputs['Roughness'].default_value=.58 if p.get('kind','glass')=='glass' else .74;bs.inputs['Specular IOR Level'].default_value=.12;node=nt.nodes.new('ShaderNodeTexImage');node.image=bpy.data.images.load(str(d/p['texture']),check_existing=True);node.image.pack();node.extension='EXTEND';nt.links.new(node.outputs['Color'],bs.inputs['Base Color'])
 if p.get('glyph_only'):nt.links.new(node.outputs['Alpha'],bs.inputs['Alpha']);m.surface_render_method='DITHERED'
 return m
if args.key=='villa_tropicale':
 o=bpy.data.objects['Vitrages'];bm=bmesh.new();bm.from_mesh(o.data)
 for x in (15,17.2,19.4,21.6,23.8):bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-6,plane_co=(x,0,0),plane_no=(1,0,0),clear_inner=False,clear_outer=False)
 bm.to_mesh(o.data);bm.free();o.data.update()
for p in s['patches']:
 o=bpy.data.objects.get(p['group']);assert o,p['group'];vs=[v.co.copy() for v in o.data.vertices];a,b,z0,z1=p['bounds'];u=p['axis'];f=1-u;mat=photo(p);idx=len(o.data.materials);o.data.materials.append(mat);uv=o.data.uv_layers.active or o.data.uv_layers.new(name='UVMap');count=0
 for face in o.data.polygons:
  pts=[vs[i] for i in face.vertices];c=sum(pts,Vector())/len(pts)
  if not (a-1e-3<=c[u]<=b+1e-3 and z0-1e-3<=c.z<=z1+1e-3):continue
  if p['fixed'] is not None and abs(c[f]-p['fixed'])>.055:continue
  if p.get('secondary_bounds') and not p['secondary_bounds'][0]<=c[f]<=p['secondary_bounds'][1]:continue
  if abs(face.normal[f])<p.get('normal_limit',.85):continue
  if max(v.z for v in pts)-min(v.z for v in pts)<.15:continue
  face.material_index=idx;count+=1
  for li in face.loop_indices:
   v=vs[o.data.loops[li].vertex_index];uv.data[li].uv=((v[u]-a)/(b-a),(v.z-z0)/(z1-z0))
 assert count>0,('Unmatched measured patch',args.key,p['name'],p['bounds']);report.append(dict(name=p['name'],faces=count,method='UV_sur_vitrage_existant',group=o.name))
 checks.append(dict(group=o.name,point=[(a+b)/2,p['fixed'] or 0,(z0+z1)/2] if u==0 else [p['fixed'] or 0,(a+b)/2,(z0+z1)/2],axis=f,check='native_material'))
# The native dome had 49-metre diagonal consoles through the site. Replace
# that single defective detail group with 1-metre canopy brackets.
def plain(name,color,metal=.2):
 m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.5;return m
black=plain('V23 aluminium anthracite',(.026,.031,.033));gold=plain('V23 lettres dorees',(.61,.40,.12),.65);white=plain('V23 lettres blanches',(.88,.88,.83),.1)
def bar(name,a,b,r,mat):
 a,b=Vector(a),Vector(b);v=b-a;bpy.ops.mesh.primitive_cube_add(size=1,location=(a+b)/2);o=bpy.context.object;o.name=name;o.dimensions=(r,r,v.length);o.rotation_euler=v.to_track_quat('Z','Y').to_euler();bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat);be=o.modifiers.new('Aretes adoucies','BEVEL');be.width=min(.01,r*.15);be.segments=2;bpy.ops.object.modifier_apply(modifier=be.name);return o
if 'dome_consoles' in s['geometry_fixes']:
 ob=bpy.data.objects.get('Consoles');assert ob;bpy.data.objects.remove(ob,do_unlink=True)
 rods=[]
 for sign in (-1,1):
  for y in range(-52,53,8):rods.append(bar('Console marquise V23',(24.45*sign,y,4.55),(23.65*sign,y,5.3),.08,black))
  for x in range(-18,19,6):rods.append(bar('Console pignon V23',(x,56.12*sign,4.55),(x,56.85*sign,5.3),.08,black))
 bpy.ops.object.select_all(action='DESELECT')
 for ob in rods:ob.select_set(True)
 bpy.context.view_layer.objects.active=rods[0];bpy.ops.object.join();rods[0].name='Consoles_corrigees_V23';report.append(dict(name='consoles',method='replacement_geometry',count=len(rods)))
# Hi3D target measuring camera is intentionally separate from render cameras.
if s.get('hi_panels'):
 c=json.load(open(d/'measurement_camera.json'));loc=Vector(c['loc']);rot=Matrix(c['rot']);direction=rot@Vector((0,0,-1));ortho=c['ortho'];W,H=c['width'],c['height'];base=next(o for o in bpy.context.scene.objects if o.name.startswith('3DGenerator'));basevs=[v.co.copy() for v in base.data.vertices];tree=BVHTree.FromPolygons(basevs,[list(f.vertices) for f in base.data.polygons]);inverse=rot.transposed()
 def ray(pixel):return loc+rot@Vector(((pixel[0]/W-.5)*ortho,(.5-pixel[1]/H)*ortho*H/W,0)),direction
 def project(v):
  v=inverse@(v-loc);return Vector((W*(.5+v.x/ortho),H*(.5-v.y/(ortho*H/W))))
 pixels=[project(v) for v in basevs]
 def inside(p,q):
  signs=[]
  for i in range(4):
   a,b=Vector(q[i]),Vector(q[(i+1)%4]);v=b-a;w=p-a;signs.append(v.x*w.y-v.y*w.x)
  return min(signs)>=-1e-6 or max(signs)<=1e-6
 if s.get('clear_upper_cladding'):
  clean=plain('V23 bardage Opra nettoye',(.032,.034,.032),.08);clean_offsets=[]
  for qi,qclear in enumerate(s['clear_upper_cladding']):
   selected=[i for i,pix in enumerate(pixels) if inside(pix,qclear) and basevs[i].x>2];clean_offset=float(np.median([basevs[i].x for i in selected]))+.08;clean_offsets.append(clean_offset)
   for vi in selected:base.data.vertices[vi].co.x=clean_offset-.10
   vv=[]
   for pix in qclear:
    aa,dr=ray(pix);vv.append(aa+dr*((clean_offset-aa.x)/dr.x))
   me=bpy.data.meshes.new('Bardage plan');me.from_pydata(vv,[],[(0,3,2,1)]);me.update();ob=bpy.data.objects.new('V23 Habillage droit '+str(qi),me);bpy.context.collection.objects.link(ob);me.materials.append(clean);so=ob.modifiers.new('Panneaux aluminium','SOLIDIFY');so.thickness=.10;bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=so.name)
 for p in s['hi_panels']:
  q=p['target_quad'];hits=[]
  center=sum((Vector(x) for x in q),Vector((0,0)))/4
  for px in [*q,center]:
   px=Vector(px).lerp(center,.04);a,dr=ray(px);hit=tree.ray_cast(a,dr,3000)[0]
   if hit is not None:hits.append(hit)
  assert len(hits)>=3,(p['name'],'target missed mesh')
  origin=sum(hits,Vector())/len(hits)
  # Straight facade panes in these sources face world +X. The billboard
  # differs in plane and uses the best fit of its measured surface hits.
  normal=Vector((1,0,0))
  if p['name']=='publicite':
   _,_,vv=np.linalg.svd(np.array(hits)-np.array(origin));normal=Vector(vv[-1]).normalized()
  if normal.dot(-direction)<0:normal=-normal
  offset=normal.dot(origin)
  if p.get('kind')=='sign':offset=max(normal.dot(h) for h in hits)+.04
  if args.key=='opra' and p.get('kind')=='sign':offset=clean_offsets[0 if p['name']=='enseigne_opra' else 1]+.10
  previous={'azur_hotel_v3':{'hotel_lettres':'Panneau hotel'},'pershing_hi3d_affine':{'pershing_lettres':'Enseigne nette pershing'}}.get(args.key,{}).get(p['name'])
  if previous and bpy.data.objects.get(previous):
   old=bpy.data.objects[previous];offset=max(normal.dot(v.co) for v in old.data.vertices)+.03;bpy.data.objects.remove(old,do_unlink=True)
  verts=[]
  for px in q:
   a,dr=ray(px);t=(offset-normal.dot(a))/normal.dot(dr);verts.append(a+dr*t+normal*.055)
  flattened=0
  for vi,pix in enumerate(pixels):
   v=base.data.vertices[vi];dist=normal.dot(v.co)-offset
   if args.key!='opra' and abs(dist)<(2.5 if p.get('kind')=='sign' else 1.2) and inside(pix,q):v.co-=normal*(dist+.018);flattened+=1
  name='V23 '+p['name'];me=bpy.data.meshes.new(name);me.from_pydata(verts,[],[(0,3,2,1)]);me.update();ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(photo(p));uv=me.uv_layers.new(name='UVMap');mapping=[(0,1),(1,1),(1,0),(0,0)]
  for lp in me.loops:uv.data[lp.index].uv=mapping[lp.vertex_index]
  if p.get('kind')=='sign':
   solid=ob.modifiers.new('Epaisseur panneau','SOLIDIFY');solid.thickness=.045;bpy.context.view_layer.objects.active=ob;bpy.ops.object.modifier_apply(modifier=solid.name)
  else:
   for i in range(4):bar('V23 cadre '+p['name'],verts[i]+normal*.03,verts[(i+1)%4]+normal*.03,.055,black)
  if p.get('relief_contours'):
   # Each source contour is extruded as real closed geometric stroke. Hole
   # winding is preserved by the OpenCV contour hierarchy.
   A,B,C,D=verts;ex=(B-A).normalized();ey=normal.cross(ex).normalized()
   if ey.dot(D-A)>0:ey=-ey
   # Use 3D face local coordinates; curves fill in that plane and extrude.
   ex=(B-A).normalized();ey=normal.cross(ex).normalized();basis=Matrix((ex,ey,normal)).transposed();inv=basis.transposed();curve=bpy.data.curves.new('Lettres source '+p['name'],'CURVE');curve.dimensions='2D';curve.fill_mode='BOTH';curve.extrude=.022;curve.bevel_depth=.003;curve.bevel_resolution=1;curve.resolution_u=1
   for contour in p['relief_contours']:
    poly=contour['points'];sp=curve.splines.new('POLY');sp.points.add(len(poly)-1)
    for pt,(u,v) in zip(sp.points,poly):
     vv=(1-v)*((1-u)*D+u*C)+v*((1-u)*A+u*B);local=inv@(vv-A);pt.co=(*local[:2],0,1)
    sp.use_cyclic_u=True
   go=bpy.data.objects.new('V23 lettres en relief '+p['name'],curve);bpy.context.collection.objects.link(go);go.matrix_world=basis.to_4x4();go.location=A+normal*.012;curve.materials.append(gold if p['relief']=='gold' else white);bpy.ops.object.select_all(action='DESELECT');go.select_set(True);bpy.context.view_layer.objects.active=go;bpy.ops.object.convert(target='MESH')
  report.append(dict(name=p['name'],method='plan_mesure_cadres_3D',flattened_vertices=flattened,corners=[list(v) for v in verts],normal=list(normal),glyph_contours=len(p.get('relief_contours',[]))))
# Normalized ground origin for two Hi3D assets delivered below Z=0.
translation=0
if 'ground_origin' in s['geometry_fixes']:
 bpy.context.view_layer.update();translation=-min((o.matrix_world@v.co).z for o in bpy.context.scene.objects if o.type=='MESH' for v in o.data.vertices)
 for o in bpy.context.scene.objects:o.location.z+=translation
# Tiny bevel on native metal frames, preserving all existing walls/openings.
bevelled=[]
for name in ['Huisseries','Encadrements_fenetres','Portiques_bois','R_Huisseries','S_Ossature']:
 ob=bpy.data.objects.get(name)
 if not ob or len(ob.data.polygons)>60000:continue
 bpy.context.view_layer.objects.active=ob;mod=ob.modifiers.new('V23 micro chanfrein','BEVEL');mod.width=.008;mod.segments=2;mod.limit_method='ANGLE';mod.angle_limit=.52
 try:bpy.ops.object.modifier_apply(modifier=mod.name);bevelled.append(name)
 except RuntimeError:ob.modifiers.remove(mod)
bpy.ops.object.select_all(action='SELECT');path=d/s['glb'];bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_apply=True,export_yup=True,export_image_format='AUTO');bpy.ops.wm.save_as_mainfile(filepath=str(d/(path.stem+'.blend')))
info=dict(key=args.key,method='reconstruction_native' if args.key=='commercial_orange' else 'revision_locale_reference',source=s['source'],source_sha256=s['source_sha256'],glb=path.name,reference=s['reference'],patches=report,bevelled_groups=bevelled,ground_translation=translation,preserved_source_groups=list(original),note=s['note'],limits='Les volumes cachés restent estimés. Les vitrages photographiques sont opaques ; les cadres, ouvertures et volumes conservent leur relief réel. Fidélité non garantie pixel pour pixel.')
(d/'model_info.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n');print('REVISED',args.key,len(report),path.stat().st_size,flush=True)
