"""Inventory the actual placed buildings on the current Megarama–Val d'Anfa corridor."""
from pathlib import Path
import json,sys,struct
import numpy as np
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_buildings_20261109';sys.path.insert(0,str(ROOT/'tools'));from glb_reader import read_meshes

def matrix(values):return np.array(values).reshape(4,4).T

def build():
 edits=json.loads((ROOT/'assets/godot/edits.json').read_text());moves=json.loads((ROOT/'assets/corniche_elargie/moves.json').read_text())['moves'];bellevue=json.loads((ROOT/'assets/bellevue_extension/zone.json').read_text());rows=[]
 for entry in edits['added']:
  m=list(entry['matrix']);url=entry['url']
  if not(-4400<m[12]<-3200 and 700<m[14]<1530):continue
  if url==bellevue['hotel']['url']and np.linalg.norm(np.array(bellevue['hotel']['at'])-np.array([m[12],m[14]]))<.5:m=list(bellevue['hotel']['matrix'])
  for move in bellevue.get('moves',[])+moves:
   if url==move['url']and np.linalg.norm(np.array(move['at'])-np.array([m[12],m[14]]))<1:m[12]+=move['by'][0];m[14]+=move['by'][1]
  rows.append({'name':entry['name'],'url':url,'matrix':m})
 for file in ['assets/immeuble_angle_courbe.glb','assets/villa_corniche/villa.glb','assets/villa_corniche/maison_opera.glb','assets/villa_corniche/villa_kosakura.glb','assets/cafe_vagues/cafe.glb','assets/cafe_vagues/tio_paco.glb','assets/maison_blanche/maison.glb','assets/azur_quartier/azur_quartier.glb','assets/cafe_corniche/comblement.glb']:
  rows.append({'name':Path(file).stem,'url':file,'matrix':np.eye(4).T.ravel().tolist()})
 for f in ['assets/cafe_corniche/place.json']:
  j=json.loads((ROOT/f).read_text());rows.append({'name':Path(j['url']).stem,'url':j['url'],'matrix':j['matrix']})
 nassa=json.loads((ROOT/'assets/custom_buildings/hotel_nassa_v3/place.json').read_text());rows.append({'name':'hotel_nassa','url':'assets/custom_buildings/hotel_nassa_v3/hotel_nassa_v3_3d_v2.glb','matrix':nassa['matrix']})
 opera=json.loads((ROOT/'assets/opera_val_anfa/zone.json').read_text())['hall'];rows.append({'name':'halle','url':opera['url'],'matrix':opera['matrix']})
 (OUT/'placements.json').write_text(json.dumps(rows,indent=2)+'\n');return rows

def audit(rows):
 results=[]
 for file in sorted(set(r['url']for r in rows)):
  raw=(ROOT/file).read_bytes();n=struct.unpack_from('<I',raw,12)[0];j=json.loads(raw[20:20+n]);meshes=read_meshes(ROOT/file);lo=np.full(3,np.inf);hi=-lo;triangles=0;degens=0;dups=0;parts=[]
  for name,primitives in meshes.items():
   for mat,p,idx in primitives:
    lo=np.minimum(lo,p.min(0));hi=np.maximum(hi,p.max(0));t=p[idx];area=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2;bad=int((area<1e-10).sum());triangles+=len(idx);degens+=bad
    # Exact geometric duplicates with the same orientation and material.
    keys=[]
    for tri in np.round(t,5):
     q=[tuple(v)for v in tri];k=min(range(3),key=lambda k:q[k]);keys.append(tuple(q[k:]+q[:k]))
    duplicates=len(keys)-len(set(keys));dups+=duplicates
    if bad or duplicates:parts.append({'mesh':name,'material':mat,'zero_area':bad,'duplicate_triangles':duplicates,'triangles':len(idx)})
  missing=[]
  for mesh in j['meshes']:
   for p in mesh['primitives']:
    material=j.get('materials',[{}])[p.get('material',0)]
    if material.get('pbrMetallicRoughness',{}).get('baseColorTexture')and 'TEXCOORD_0'not in p['attributes']:missing.append({'mesh':mesh.get('name'),'material':material.get('name')})
  result={'file':file,'bytes':len(raw),'triangles':triangles,'bounds':[lo.tolist(),hi.tolist()],'zero_area':degens,'duplicate_triangles':dups,'missing_uv':missing,'parts':parts};results.append(result);print(file,triangles,'zero',degens,'duplicate',dups,'UV missing',len(missing),flush=True)
 (OUT/'audit-before.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':audit(build())
