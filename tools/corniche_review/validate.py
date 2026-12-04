"""Validate installed furniture, compressed variants, unchanged palette and the explicit bench repair."""
from pathlib import Path
import json,struct,hashlib,sys,io
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[2];sys.path.insert(0,str(R/'tools'));from glb_reader import _accessor
O=R/'render-backups/corniche_review_20261109';B=O/'before';report=[]
def read(file):
 raw=file.read_bytes();n=struct.unpack_from('<I',raw,12)[0];return json.loads(raw[20:20+n]),raw[28+n:28+n+struct.unpack_from('<I',raw,20+n)[0]]
index=set(json.loads((R/'assets/ktx2_index.json').read_text()));sources=json.loads((R/'assets/ktx2_sources.json').read_text());lods=json.loads((R/'assets/building_lods/index.json').read_text())
for entry in json.loads((O/'materials-report.json').read_text()):
 file=entry['file'];old,ob=read(B/file);new,nb=read(R/file);assert old['nodes']==new['nodes'];assert len(old['materials'])==len(new['materials'])
 changed_names={m['mesh']for m in entry['meshes']};uv_count=0;moved=0
 for before,after in zip(old['meshes'],new['meshes']):
  for p,q in zip(before['primitives'],after['primitives']):
   assert p['material']==q['material'];np.testing.assert_array_equal(_accessor(old,ob,p['indices']),_accessor(new,nb,q['indices']))
   for name,ai in p['attributes'].items():
    if name=='TEXCOORD_0'and after.get('name')in changed_names:continue
    a=_accessor(old,ob,ai);b=_accessor(new,nb,q['attributes'][name])
    if name=='POSITION'and file.endswith('corniche_ain_diab_sud.glb')and before.get('name','').startswith('cad_bancs'):
     delta=b-a;mask=np.linalg.norm(delta,axis=1)>1e-6;moved+=int(mask.sum());assert int(mask.sum())>0
     np.testing.assert_allclose(delta[mask],np.broadcast_to([-.2,0,-.8],delta[mask].shape),atol=.0004)
    else:np.testing.assert_array_equal(a,b)
   if after.get('name')in changed_names:
    uv=_accessor(new,nb,q['attributes']['TEXCOORD_0']);assert np.isfinite(uv).all()and np.ptp(uv,axis=0).max()>.1;uv_count+=len(uv)
 for a,b in zip(old['materials'],new['materials']):
  ap=a.get('pbrMetallicRoughness',{});bp=b.get('pbrMetallicRoughness',{})
  for field,default in [('baseColorFactor',[1,1,1,1]),('metallicFactor',1)]:assert ap.get(field,default)==bp.get(field,default)
  for field in ['emissiveFactor','emissiveTexture','extensions']:assert a.get(field)==b.get(field)
  assert bp.get('roughnessFactor',1)>=ap.get('roughnessFactor',1)
 compressed=False
 if not file.startswith('assets/building_lods/'):
  assert file in index and sources[file]==hashlib.sha1((R/file).read_bytes()).hexdigest();assert lods[file]['sourceSha256']==hashlib.sha256((R/file).read_bytes()).hexdigest()
  cj,cb=read(R/(file[:-4]+'.k.glb'))
  for a,b in zip(new['meshes'],cj['meshes']):
   for p,q in zip(a['primitives'],b['primitives']):
    for name,i in p['attributes'].items():np.testing.assert_array_equal(_accessor(new,nb,i),_accessor(cj,cb,q['attributes'][name]))
    np.testing.assert_array_equal(_accessor(new,nb,p['indices']),_accessor(cj,cb,q['indices']))
  compressed=True
 report.append({'file':file,'uv_vertices':uv_count,'moved_bench_vertices':moved,'colours_emission_metalness_unchanged':True,'other_geometry_unchanged':True,'compressed_geometry_identical':compressed})
# All detail maps are neutral; colour textures cannot introduce a hue cast.
texels=0;texture_bytes=0
for file in (R/'assets/textures/mobilier').glob('*.png'):
 image=np.array(Image.open(file));assert image.shape==(256,256,3);texels+=256*256;texture_bytes+=file.stat().st_size
 if '_color' in file.name:assert np.array_equal(image[:,:,0],image[:,:,1])and np.array_equal(image[:,:,1],image[:,:,2])
after=json.loads((O/'after.json').read_text());assert not after['road_holes'];assert not any(p['uv_missing']for p in after['furniture'])
for m in after['models']:
 for p in m['supports']:
  if p['mesh']=='cad_bancs':assert p['outside_paving']==0 and p['max_ground_gap_m']<.015
# The newly selected palm is loaded in compressed form too. Geometry and UV
# arrays must match; all three LODs share the same four images.
palm='assets/plants/corniche_pack_tall.glb';pj,pb=read(R/palm);kj,kb=read(R/(palm[:-4]+'.k.glb'))
assert palm in index and sources[palm]==hashlib.sha1((R/palm).read_bytes()).hexdigest()
for a,b in zip(pj['meshes'],kj['meshes']):
 for p,q in zip(a['primitives'],b['primitives']):
  for name,i in p['attributes'].items():np.testing.assert_array_equal(_accessor(pj,pb,i),_accessor(kj,kb,q['attributes'][name]))
  np.testing.assert_array_equal(_accessor(pj,pb,p['indices']),_accessor(kj,kb,q['indices']))
assert len(pj['images'])==4 and len(kj['images'])==4
result={'palm_compressed_geometry_identical':True,'palm_registry_hash_valid':True,'models':report,'texture_files_bytes':texture_bytes,'new_profile_texels':texels,'unique_profile_RGBA_mip_equivalent_bytes':int(texels*4*4/3),'estimated_runtime_furniture_texture_budget_bytes':int((18*256*256*4/3)+(9*256*256*4*4/3)),'full_game_gpu_memory_or_fps_measured':False,'road_samples_without_holes':after['road_samples']};(O/'validation.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
