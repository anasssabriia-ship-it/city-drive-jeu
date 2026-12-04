from pathlib import Path
from PIL import Image,ImageDraw
import json,hashlib,zipfile,html
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/villas_catalogue_v2';DEST=ROOT/'assets/godot/villas_catalogue_v2'
manifest=[];sheet=Image.new('RGB',(1500,2100),'white');draw=ImageDraw.Draw(sheet);cards=[]
for n in range(1,51):
 key=f'villa_{n:02d}';d=OUT/key;p=DEST/(key+'.glb');raw=p.read_bytes();v=json.loads((d/'validation.json').read_text());assert hashlib.sha256(raw).hexdigest()==v['sha256'];assert all(v['reimport_checks'].values())
 info=json.loads((d/'model_info.json').read_text());entry=dict(id=n,file=p.name,bytes=len(raw),triangles=info['triangles'],sha256=v['sha256'],reference=f'{key}/reference.jpg');manifest.append(entry)
 im=Image.open(d/'facade.png').convert('RGB');im.thumbnail((300,190));x=((n-1)%5)*300;y=((n-1)//5)*210;sheet.paste(im,(x+(300-im.width)//2,y+20));draw.text((x+12,y+5),f'Villa {n:02d}',fill='black')
 cards.append(f'<article><h2>Villa {n:02d}</h2><div><img src="{key}/reference.jpg" alt="Référence"><img src="{key}/facade.png" alt="Rendu GLB"></div><p><a href="../../godot/villas_catalogue_v2/{key}.glb">GLB · {len(raw)/1e6:.1f} Mo</a> · <a href="{key}/hauteur.png">Vue aérienne</a> · <a href="{key}/arriere.png">Arrière</a></p></article>')
assert len(set(e['sha256'] for e in manifest))==50
sheet.save(OUT/'planche_50_villas.jpg',quality=94)
(DEST/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(OUT/'index.html').write_text('<!doctype html><html lang="fr"><meta charset="utf-8"><title>50 villas tropicales V2</title><style>body{font:16px system-ui;background:#eee;margin:24px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(450px,1fr));gap:20px}article{background:white;padding:16px;border-radius:10px}h2{font-size:18px}article div{display:flex}img{width:50%;object-fit:contain}a{color:#155a90}</style><h1>50 villas tropicales V2</h1><p>Référence à gauche, rendu réel du GLB à droite. Numérotation par ligne, de gauche à droite. Interprétations architecturales : dimensions et faces cachées estimées, jardin partagé et ajusté, vitrages opaques avec texture photographique, sans intérieur complet.</p><main>'+''.join(cards)+'</main></html>')
archive=DEST.parent/'villas_catalogue_v2_50_glb.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for p in sorted(DEST.glob('*.glb')):z.write(p,'villas_catalogue_v2/'+p.name)
 z.write(DEST/'manifest.json','villas_catalogue_v2/manifest.json')
print(json.dumps(dict(models=50,total_bytes=sum(e['bytes'] for e in manifest),archive_bytes=archive.stat().st_size,triangles=sum(e['triangles'] for e in manifest)),indent=2))
