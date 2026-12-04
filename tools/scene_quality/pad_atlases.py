"""Pad unused UV atlas texels from nearest valid colours. Never repaint used texels.
Audit by default; --apply updates the GLBs, retaining every geometry byte.
"""
from pathlib import Path
import io,json,struct,hashlib,sys,shutil
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt,binary_dilation
R=Path(__file__).resolve().parents[2];O=R/'render-backups/scene_quality_20261109';O.mkdir(exist_ok=True)
FILES=['assets/godot/angle_cafe_light.glb','assets/godot/marocain_light.glb']
TYPES={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4};DT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32}
def load(path):
 raw=path.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);return g,raw[28+n:28+n+struct.unpack_from('<I',raw,20+n)[0]]
def accessor(g,blob,index):
 a=g['accessors'][index];v=g['bufferViews'][a['bufferView']];dtype=np.dtype(DT[a['componentType']]);s=TYPES[a['type']]
 x=np.ndarray((a['count'],s),dtype=dtype,buffer=blob,offset=v.get('byteOffset',0)+a.get('byteOffset',0),strides=(v.get('byteStride',s*dtype.itemsize),dtype.itemsize)).copy()
 if a.get('normalized'):x=x.astype(float)/np.iinfo(dtype).max
 return x
reports=[]
for file in FILES:
 src=R/file;backup=O/file;backup.parent.mkdir(parents=True,exist_ok=True)
 if not backup.exists():shutil.copy2(src,backup)
 g,blob=load(backup);replacements={};images={};roles={}
 def register(info,role):
  if not info:return
  if info.get('extensions'):raise ValueError('Texture transforms need explicit mask handling')
  im=g['textures'][info['index']]['source'];roles.setdefault(im,set()).add(role)
 for mat in g['materials']:
  p=mat.get('pbrMetallicRoughness',{});register(p.get('baseColorTexture'),'color');register(p.get('metallicRoughnessTexture'),'orm');register(mat.get('normalTexture'),'normal')
 for index,im in enumerate(g.get('images',[])):
  v=g['bufferViews'][im['bufferView']];raw=blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];image=Image.open(io.BytesIO(raw)).convert('RGB');w,h=image.size
  mask=Image.new('L',(w,h));draw=ImageDraw.Draw(mask)
  for mesh in g['meshes']:
   for p in mesh['primitives']:
    mat=g['materials'][p.get('material',0)];pbr=mat.get('pbrMetallicRoughness',{})
    infos=[pbr.get('baseColorTexture'),pbr.get('metallicRoughnessTexture'),mat.get('normalTexture')];coords={t.get('texCoord',0) for t in infos if t and g['textures'][t['index']]['source']==index}
    for channel in coords:
     uv=accessor(g,blob,p['attributes']['TEXCOORD_'+str(channel)])
     if np.min(uv)<-.001 or np.max(uv)>1.001:raise ValueError('Tiled UVs need explicit mask handling')
     ids=accessor(g,blob,p['indices']).reshape(-1) if 'indices'in p else np.arange(len(uv))
     px=uv*np.array([w-1,h-1])
     for tri in ids.reshape(-1,3):draw.polygon([tuple(p) for p in px[tri]],fill=255)
  valid=np.asarray(mask)>0
  if not valid.any():continue
  # Guard all bilinear source footprints; only unused black gutters change.
  guard=binary_dilation(valid,iterations=2)
  distance,nearest=distance_transform_edt(~valid,return_indices=True)
  padding=(distance<=24)&~guard
  old=np.asarray(image);new=old.copy();new[padding]=old[nearest[0][padding],nearest[1][padding]]
  assert np.array_equal(new[guard],old[guard])
  # Normal maps are already blue in unused regions. Extending their edge
  # values is still safe, but don't replace normal data with colour values.
  output=io.BytesIO();Image.fromarray(new).save(output,format='PNG',compress_level=7)
  if padding.any():replacements[im['bufferView']]=output.getvalue();im['mimeType']='image/png'
  metrics=[]
  if 'color' in roles.get(index,set()):
   for factor in [4,8,16]:
    shape=(max(1,w//factor),max(1,h//factor));a=np.asarray(image.resize(shape,Image.Resampling.BOX),float)/255;b=np.asarray(Image.fromarray(new).resize(shape,Image.Resampling.BOX),float)/255;weights=np.asarray(mask.resize(shape,Image.Resampling.BOX),float)/255
    mean=lambda x:float(np.sum(x.mean(axis=2)*weights)/np.sum(weights))
    metrics.append({'mip_factor':factor,'used_region_mean_before':mean(a),'used_region_mean_after':mean(b)})
   a=image.copy();a.thumbnail((900,900));a.save(O/f'{src.stem}_image{index}_before.png');b=Image.fromarray(new);b.thumbnail((900,900));b.save(O/f'{src.stem}_image{index}_after.png')
  images[str(index)]={'roles':sorted(roles.get(index,[])),'dimensions':[w,h],'used_pixels':int(valid.sum()),'padding_pixels':int(padding.sum()),'used_texels_exactly_preserved':True,'mip_diagnostic':metrics}
 # Compact all views; keep geometry/accessor bytes exactly unchanged.
 out=bytearray()
 for i,v in enumerate(g['bufferViews']):
  raw=blob[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']];chunk=replacements.get(i,raw)
  while len(out)%4:out.append(0)
  v['byteOffset']=len(out);v['byteLength']=len(chunk);out.extend(chunk)
  if i not in replacements:assert out[v['byteOffset']:v['byteOffset']+v['byteLength']]==raw
 g['buffers'][0]['byteLength']=len(out);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*((-len(js))%4);out+=bytes((-len(out))%4)
 final=struct.pack('<III',0x46546c67,2,12+8+len(js)+8+len(out))+struct.pack('<II',len(js),0x4e4f534a)+js+struct.pack('<II',len(out),0x004e4942)+out
 if '--apply' in sys.argv:src.write_bytes(final)
 reports.append({'file':file,'images':images,'geometry_buffer_views_unchanged':True,'before_bytes':backup.stat().st_size,'after_bytes':len(final),'applied':'--apply'in sys.argv,'sha256_after':hashlib.sha256(final).hexdigest()})
 print(file,len(final),flush=True)
(O/'atlas-padding-report.json').write_text(json.dumps(reports,indent=2))
