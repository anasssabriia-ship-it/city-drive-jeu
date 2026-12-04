"""Patch missing UVs and surface maps, preserving source geometry and material colours."""
from pathlib import Path
import json,struct,copy,shutil,hashlib,sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'tools'))
from glb_reader import _accessor
OUT=ROOT/'render-backups/corniche_review_20261109';BACKUP=OUT/'before';TEX=ROOT/'assets/textures/mobilier'
PROFILES={'cad_banc':('stone',.94,.25,.6),'cad_noir':('coat',.78,.18,.35),'cad_blanc_lampe':('coat',.56,.10,.35),'cad_montant':('stone',.90,.22,.6),'cad_inox':('metal',.52,.12,.35),'cad_lampadaire':('coat',.78,.18,.35),'cad_poubelle':('coat',.80,.18,.35)}
FILES=['assets/corniche_ain_diab.glb','assets/corniche_ain_diab_sud.glb']
def read(path):
 b=path.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n]),bytearray(b[28+n:28+n+struct.unpack_from('<I',b,20+n)[0]])
def write(path,j,b):
 j['buffers'][0]['byteLength']=len(b);s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4);b=bytes(b)+b'\0'*(-len(b)%4);path.write_bytes(struct.pack('<III',0x46546c67,2,28+len(s)+len(b))+struct.pack('<II',len(s),0x4e4f534a)+s+struct.pack('<II',len(b),0x004e4942)+b)
def backup(file):
 dst=BACKUP/file;dst.parent.mkdir(parents=True,exist_ok=True)
 if not dst.exists():shutil.copy2(ROOT/file,dst)
 return dst

def patch(file,source_materials=None):
 src=backup(file);j,b=read(src);before=len(b);mats=source_materials or j['materials'];textures={};changed=[]
 def append(raw,**props):
  b.extend(b'\0'*(-len(b)%4));i=len(j['bufferViews']);j['bufferViews'].append({'buffer':0,'byteOffset':len(b),'byteLength':len(raw),**props});b.extend(raw);return i
 def image(profile,kind):
  key=(profile,kind)
  if key not in textures:
   j.setdefault('samplers',[]);j.setdefault('images',[]);j.setdefault('textures',[])
   if not any(s.get('name')=='FurnitureRepeat'for s in j['samplers']):j['samplers'].append({'name':'FurnitureRepeat','magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497})
   sampler=next(i for i,s in enumerate(j['samplers'])if s.get('name')=='FurnitureRepeat');image_id=len(j['images']);j['images'].append({'name':f'furniture_{profile}_{kind}','bufferView':append((TEX/f'{profile}_{kind}.png').read_bytes()),'mimeType':'image/png'});textures[key]=len(j['textures']);j['textures'].append({'source':image_id,'sampler':sampler})
  return textures[key]
 active={}
 for mi,material in enumerate(j['materials']):
  original=mats[material['extras']['lodSourceMaterialIndex']] if source_materials else material
  name=original.get('name','');spec=PROFILES.get(name)
  if not spec:continue
  active[mi]=spec
  if source_materials:continue
  profile,rough,strength,size=spec;pbr=material.setdefault('pbrMetallicRoughness',{})
  if 'baseColorTexture'not in pbr:pbr['baseColorTexture']={'index':image(profile,'color')}
  pbr['roughnessFactor']=max(pbr.get('roughnessFactor',1),rough);pbr['metallicRoughnessTexture']={'index':image(profile,'orm')};material['normalTexture']={'index':image(profile,'normal'),'scale':strength}
 for mesh in j['meshes']:
  for primitive in mesh['primitives']:
   mi=primitive.get('material');spec=active.get(mi)
   if not spec:continue
   attrs=primitive['attributes'];position=_accessor(j,b,attrs['POSITION']).astype(float)
   # The audit found one foot over the opening in the promenade. Move its
   # complete bench, including the same bench in the distant geometry.
   support=json.loads((OUT/'bench-support.json').read_text()) if (OUT/'bench-support.json').exists() else {'repairs':[]}
   if file in [support.get('file'), 'assets/building_lods/corniche_ain_diab_sud.glb'] and mesh.get('name','').split('.')[0]=='cad_bancs':
    for repair in support['repairs']:
     center=np.array(repair['center_world']);mask=np.linalg.norm(position[:,[0,2]]-center[[0,2]],axis=1)<.97;position[mask]+=repair['translation_world']
    a=j['accessors'][attrs['POSITION']];v=j['bufferViews'][a['bufferView']];start=v.get('byteOffset',0)+a.get('byteOffset',0);raw=position.astype('<f4').tobytes();assert not v.get('byteStride');b[start:start+len(raw)]=raw;a['min']=position.astype('<f4').min(0).astype(float).tolist();a['max']=position.astype('<f4').max(0).astype(float).tolist()
   normals=_accessor(j,b,attrs['NORMAL']).astype(float);axis=np.abs(normals).argmax(1);uv=np.empty((len(position),2),dtype='<f4')
   # Box projection in physical metres. Existing textured stone did not have
   # UVs at all; all selected pieces use the same fine isotropic grain.
   for a,cols in [(0,[2,1]),(1,[0,2]),(2,[0,1])]:uv[axis==a]=position[axis==a][:,cols]/spec[3]
   vi=append(uv.tobytes(),target=34962);ai=len(j['accessors']);j['accessors'].append({'bufferView':vi,'componentType':5126,'count':len(uv),'type':'VEC2','min':uv.min(0).astype(float).tolist(),'max':uv.max(0).astype(float).tolist()});attrs['TEXCOORD_0']=ai
   changed.append({'mesh':mesh.get('name'),'vertices':len(position),'profile':spec[0]})
 write(ROOT/file,j,b)
 return {'file':file,'before_bytes':src.stat().st_size,'after_bytes':(ROOT/file).stat().st_size,'uv_bytes':sum(x['vertices']*8 for x in changed),'meshes':changed,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'installed_sha256':hashlib.sha256((ROOT/file).read_bytes()).hexdigest()}
def main():
 for f in ['src/props.js','assets/ktx2_index.json','assets/ktx2_sources.json','assets/building_lods/index.json']+[f[:-4]+'.k.glb'for f in FILES]:backup(f)
 lods=json.loads((ROOT/'assets/building_lods/index.json').read_text());report=[]
 for file in FILES:
  report.append(patch(file));j,_=read(ROOT/file);lod=lods[file]['url'];report.append(patch(lod,j['materials']));lods[file]['sourceSha256']=hashlib.sha256((ROOT/file).read_bytes()).hexdigest()
 (ROOT/'assets/building_lods/index.json').write_text(json.dumps(lods,indent=2)+'\n');(OUT/'materials-report.json').write_text(json.dumps(report,indent=2)+'\n');print([(x['file'],x['after_bytes']-x['before_bytes'])for x in report])
if __name__=='__main__':main()
