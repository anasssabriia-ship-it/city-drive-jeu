from pathlib import Path
import json,hashlib,struct
ROOT=Path(__file__).resolve().parents[2];SRC=ROOT/'assets/all_new_models';OUT=ROOT/'assets/all_new_models_v23';OUT.mkdir(exist_ok=True)
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gltf(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];return json.loads(b[20:20+n])
items=[];excluded=[]
for d in sorted(SRC.iterdir()):
 if not d.is_dir():continue
 if d.name.startswith('ilot_residentiel') or d.name=='villas_catalogue_v2':
  excluded += [dict(path=str(p.relative_to(ROOT)),sha256=digest(p)) for p in sorted(d.rglob('*')) if p.is_file()];continue
 groups=sorted(d.glob('villa_*')) if d.name=='villas_catalogue_v2' else [d]
 for directory in groups:
  candidates=list(directory.rglob('*.glb'));usable=[p for p in candidates if not gltf(p).get('extensionsRequired')]
  info={}
  for p in directory.rglob('model_info.json'):
   try:info=json.loads(p.read_text());break
   except ValueError:pass
  preferred=next((p for p in usable if p.name==info.get('glb')),None)
  if not preferred:
   preferred=next((p for p in usable if p.stem==info.get('model','')+'_3d_v2'),None)
  if not preferred:
   preferred=next((p for p in usable if 'affin' in p.stem),None) or next((p for p in usable if 'complex_3d' in p.stem),None) or (usable[0] if usable else candidates[0])
  ref=next((p for p in directory.iterdir() if p.stem in ('reference','reference_hotel_suisse','photo_reference') and p.suffix.lower() in ('.png','.jpeg','.jpg')),None)
  if ref is None:
   p=Path(info.get('reference_image',info.get('source_image',info.get('source',''))))
   if p.is_file() and p.suffix.lower() in ('.png','.jpeg','.jpg'):ref=p
  key=d.name if directory==d else 'villas_catalogue_v2/'+directory.name
  if key=='hotel_suisse_v3':ref=ROOT/'tools/reality/sources/models8/hotel_suisse.jpeg'
  if key=='pershing_hi3d_affine':ref=ROOT/'assets/image_models_20261026/pershing_vues_reference/vue_face.png'
  items.append(dict(key=key,primary=str(preferred.relative_to(ROOT)),variants=[str(p.relative_to(ROOT)) for p in candidates if p!=preferred],sha256=digest(preferred),reference=str(ref) if ref and ref.is_file() else None,status='a_relever',note='Relevé V2.3 requis avant génération ; aucune conversion automatique annoncée.'))
if (OUT/'inventaire.json').exists():raise SystemExit('Inventaire existant : utiliser update_progress.py pour conserver le suivi.')
(OUT/'inventaire.json').write_text(json.dumps(dict(items=items,excluded=excluded),indent=2,ensure_ascii=False)+'\n')
print('Bâtiments principaux :',len(items),' ; variantes associées :',sum(len(x['variants']) for x in items),' ; références retrouvées :',sum(bool(x['reference']) for x in items))
print('Références manquantes :',[x['key'] for x in items if not x['reference']])
