"""Compose the real render comparison, publish the standalone GLB and manifest."""
from pathlib import Path
import hashlib,json,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageFont

ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261030/mosquee_ocean_v3'
font_path='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
font=ImageFont.truetype(font_path,32);small=ImageFont.truetype(font_path,21)
report=json.loads((OUT/'validation.json').read_text())
glb=OUT/'mosquee_ocean_v3.glb'
assert hashlib.sha256(glb.read_bytes()).hexdigest()==report['sha256']
for name,sha in json.loads((OUT/'protected_existing.json').read_text()).items():
 assert hashlib.sha256((ROOT/name).read_bytes()).hexdigest()==sha,name

def background(size,gray=False):
 w,h=size
 top=np.array((238,239,240) if gray else (122,176,222));bottom=np.array((216,220,223) if gray else (210,232,247))
 rows=top[None,:]+(bottom-top)[None,:]*np.linspace(0,1,h)[:,None]
 return Image.fromarray(np.broadcast_to(rows[:,None,:],(h,w,3)).astype(np.uint8)).convert('RGBA')

def composite(name,gray=False):
 im=Image.open(OUT/(name+'.png')).convert('RGBA')
 return Image.alpha_composite(background(im.size,gray),im).convert('RGB')

reference=Image.open(OUT/'reference.png').convert('RGB')
panels=[reference,composite('gris_reference',True),composite('final_reference')]
comparison=Image.new('RGB',(1448*3,960),'#f0f1f2');draw=ImageDraw.Draw(comparison)
for i,(title,im) in enumerate(zip(['RÉFÉRENCE','GRIS — VOLUMES SEULS','FINAL — GLB RECONSTRUIT'],panels)):
 draw.text((i*1448+22,12),title,font=font,fill='#202329')
 comparison.paste(im.crop((0,0,1448,900)),(i*1448,57))
comparison.save(OUT/'comparaison.jpg',quality=95)
shutil.copy2(OUT/'comparaison.jpg',ROOT/'comparaison_mosquee_ocean_v3.jpg')

for name in ['final_reference','trois_quarts','arriere','detail_portails','detail_minaret']:
 composite(name,gray=name!='final_reference').save(OUT/(name+'.jpg'),quality=95)
if (OUT/'apercu_ocean.png').exists():
 composite('apercu_ocean').save(OUT/'apercu_ocean.jpg',quality=95)
 shutil.copy2(OUT/'apercu_ocean.jpg',ROOT/'apercu_mosquee_ocean_v3.jpg')

views=[('final_reference','Façade alignée'),('trois_quarts','Trois quarts — profondeur réelle'),
       ('arriere','Arrière — interprétation'),('detail_portails','Détail des portails'),
       ('detail_minaret','Détail du minaret'),('apercu_ocean','Contexte maritime — eau hors GLB')]
sheet=Image.new('RGB',(2172,1734),'#eeeeee');d=ImageDraw.Draw(sheet)
for i,(name,title) in enumerate(views):
 if not (OUT/(name+'.png')).exists():continue
 x=(i%3)*724;y=(i//3)*867
 d.text((x+12,y+8),title,font=small,fill='#25282c')
 im=composite(name,gray=name not in ['final_reference','apercu_ocean'])
 im.thumbnail((724,815),Image.Resampling.LANCZOS)
 sheet.paste(im,(x+(724-im.width)//2,y+46+(815-im.height)//2))
sheet.save(OUT/'planche_rendus.jpg',quality=94)
dest=ROOT/'assets/godot/mosquee_ocean_v3.glb';dest.parent.mkdir(exist_ok=True);shutil.copy2(glb,dest)
assert hashlib.sha256(dest.read_bytes()).hexdigest()==report['sha256']
manifest={'asset':str(dest.relative_to(ROOT)),'bytes':dest.stat().st_size,'sha256':report['sha256'],
          'triangles':report['triangles'],'images_embedded':report['images_embedded'],
          'bounds_blender':report['bounds_blender'],'map_integrated':False,
          'reference':'reference.png','pipeline':'tools/mosquee_ocean_v3',
          'limits':'Profondeurs et faces masquées estimées ; sculpture fine photographique sur vrais volumes ; océan réservé au rendu.'}
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(manifest,ensure_ascii=False,indent=2))
