"""Vérifie le GLB, la conservation des images/hauteurs et l'emprise par rapport aux chaussées."""
import json,struct,hashlib
from pathlib import Path
import numpy as np,cv2
ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/val_anfa_emprise_verte'
def glb(path):
 f=open(path,'rb');assert f.read(4)==b'glTF';f.seek(12);n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n));n,t=struct.unpack('<II',f.read(8));return d,f.read(n)
def accessor(d,buf,i):
 a=d['accessors'][i];v=d['bufferViews'][a['bufferView']];width={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']];dtype={5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']];return np.frombuffer(buf,dtype=dtype,count=a['count']*width,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,width)
def images(d,buf):
 result={}
 for image in d.get('images',[]):
  v=d['bufferViews'][image['bufferView']];a=v.get('byteOffset',0);result[image['name']]=hashlib.sha256(buf[a:a+v['byteLength']]).hexdigest()
 return result
source,sbuf=glb(OUT/'sauvegarde_avant/hotel_val_anfa_3d_v2.glb');d,buf=glb(OUT/'hotel_val_anfa_emprise_verte.glb');assert images(source,sbuf)==images(d,buf),'Textures modifiées'
# Les nœuds du modèle existant sont conservés, sans modification de leur placement local.
newnodes={n.get('name'):n for n in d['nodes']}
for node in source['nodes']:
 name=node.get('name');assert name in newnodes,name
 for key in ('translation','rotation','scale','matrix'):
  assert np.allclose(node.get(key,{'translation':[0,0,0],'rotation':[0,0,0,1],'scale':[1,1,1],'matrix':np.eye(4).ravel().tolist()}[key]),newnodes[name].get(key,{'translation':[0,0,0],'rotation':[0,0,0,1],'scale':[1,1,1],'matrix':np.eye(4).ravel().tolist()}[key]),atol=1e-5),(name,key)
# Hauteur des positions exportées, normales de la nouvelle toiture, sommets finis.
hi=[];sourcehi=[];triangles=0
for document,binary,heights in [(source,sbuf,sourcehi),(d,buf,hi)]:
 for mesh in document['meshes']:
  for p in mesh['primitives']:
   P=accessor(document,binary,p['attributes']['POSITION']);assert np.isfinite(P).all();heights.append(float(P[:,1].max()))
   if document is d:
    triangles+=document['accessors'][p['indices']]['count']//3
    if 'Dalle des nouvelles' in mesh.get('name',''):
     N=accessor(document,binary,p['attributes']['NORMAL']);assert np.any(N[:,1]>.99) and not np.any(N[np.isclose(P[:,1],17.25),1]<-.99),'Toiture inversée'
def actual_height(document,binary):
 from scipy.spatial.transform import Rotation
 parents={c:i for i,n in enumerate(document['nodes']) for c in n.get('children',[])};cache={}
 def world(i):
  if i in cache:return cache[i]
  node=document['nodes'][i]
  if 'matrix' in node:A=np.array(node['matrix']).reshape(4,4).T
  else:
   A=np.eye(4);A[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()@np.diag(node.get('scale',[1,1,1]));A[:3,3]=node.get('translation',[0,0,0])
  cache[i]=world(parents[i])@A if i in parents else A
  return cache[i]
 top=-1e9
 for i,node in enumerate(document['nodes']):
  if 'mesh' not in node:continue
  A=world(i)
  for pr in document['meshes'][node['mesh']]['primitives']:
   P=accessor(document,binary,pr['attributes']['POSITION']);top=max(top,float((P@A[:3,:3].T+A[:3,3])[:,1].max()))
 return top
hi=[actual_height(d,buf)];sourcehi=[actual_height(source,sbuf)]
assert abs(max(hi)-max(sourcehi))<.001,(max(hi),max(sourcehi))
v=json.load(open(OUT/'validation.json'));M=np.array(json.load(open(ROOT/'tools/touche_claude/val_anfa_emprise_verte/mesures_capture.json'))['matrix']).reshape(4,4).T
points=np.array(v['footprint_local_blender']);world=np.array([(M@np.array([x,0,-y,1]))[[0,2]] for x,y in points]);v['world_footprint_xz']=world.tolist();x0,z0=world.min(axis=0)-10;x1,z1=world.max(axis=0)+10;S=10;shape=(int((z1-z0)*S)+1,int((x1-x0)*S)+1);road=np.zeros(shape,'uint8');hotel=road.copy()
def pix(P):return np.round((P-[x0,z0])*S).astype('int32')
cv2.fillPoly(hotel,[pix(world)],1)
tile,tbuf=glb(Path('/home/videtics/mygame/tile_-5_-2.glb'))
for mesh in tile['meshes']:
 if 'roads_' not in mesh.get('name',''):continue
 for p in mesh['primitives']:
  P=accessor(tile,tbuf,p['attributes']['POSITION'])[:,[0,2]];indices=accessor(tile,tbuf,p['indices']).ravel().reshape(-1,3)
  for tri in indices:
   q=P[tri]
   if q[:,0].max()<x0 or q[:,0].min()>x1 or q[:,1].max()<z0 or q[:,1].min()>z1:continue
   cv2.fillPoly(road,[pix(q)],1)
overlap=((road>0)&(hotel>0));area=float(overlap.sum()/S**2);assert area<.1,('Emprise sur la chaussée',area)
im=np.full((*shape,3),230,'uint8');im[road>0]=(100,100,100);im[hotel>0]=(180,220,200);im[overlap]=(0,0,255);cv2.imwrite(str(OUT/'controle_chaussees.png'),im)
# Les surfaces texturées exportent des UV finies et les modules répétés partagent leur géométrie.
new_mesh_ids={n['mesh'] for n in d['nodes'] if 'mesh' in n and n.get('name','').startswith(('ValAnfa_extension_','Extension '))}
textured_primitives=0
for mi in new_mesh_ids:
 for pr in d['meshes'][mi]['primitives']:
  mat=d['materials'][pr.get('material',0)]
  if not mat.get('pbrMetallicRoughness',{}).get('baseColorTexture'):continue
  assert 'TEXCOORD_0' in pr['attributes'],(mi,'UV absentes')
  UV=accessor(d,buf,pr['attributes']['TEXCOORD_0']);assert np.isfinite(UV).all() and np.ptp(UV,axis=0).min()>1e-6,(mi,'UV effondrées');textured_primitives+=1
module_nodes=[n for n in d['nodes'] if 'mesh' in n and n.get('name','').startswith(('Extension claustra source','Extension pilastre source','Extension climatisation source','Extension edicule source'))]
assert len(module_nodes)>50 and len({n['mesh'] for n in module_nodes})<=10,'Modules source non partagés'
rendered_triangles=sum(sum(d['accessors'][pr['indices']]['count']//3 for pr in d['meshes'][n['mesh']]['primitives']) for n in d['nodes'] if 'mesh' in n)
v.update({'textured_extension_primitives_with_uv':textured_primitives,'source_module_instances':len(module_nodes),'source_module_shared_meshes':len({n['mesh'] for n in module_nodes}),'rendered_triangles':rendered_triangles,'shared_geometry_export':True})
collision,cbuf=glb(OUT/'hotel_val_anfa_emprise_verte.collision.glb');assert any('ValAnfa_collision_emprise' in n.get('name','') for n in collision['nodes'])
v.update({'textures_originales_identiques':True,'noeuds_origine_conserves':True,'hauteur_max_glb_m':max(hi),'hauteur_max_origine_glb_m':max(sourcehi),'normales_toiture_valides':True,'triangles':triangles,'road_overlap_raster_m2':area,'checks_passed':True});json.dump(v,open(OUT/'validation.json','w'),indent=2);print(json.dumps({'checks_passed':True,'triangles':triangles,'road_overlap_m2':area,'height':max(hi)}))
