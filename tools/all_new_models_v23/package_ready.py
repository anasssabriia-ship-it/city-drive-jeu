from pathlib import Path
import json,html,zipfile
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23';manifest=json.loads((OUT/'inventaire.json').read_text());items=[i for i in manifest['items'] if i['status'] in ('v23_reconstruit_valide','v23_revise_valide')];cards=[];sheet=Image.new('RGB',(1500,650*((len(items)+1)//2)),'white');draw=ImageDraw.Draw(sheet)
for n,i in enumerate(items):
 key=i['key'];folder=OUT/key;preview=folder/'facade.png';ref=folder/'reference.png';rel=Path(i['output']).relative_to(OUT.relative_to(ROOT));name=html.escape(key)
 cards.append(f'<article><h2>{name}</h2><div><img src="{key}/reference.png" alt="Référence"><img src="{key}/facade.png" alt="Rendu GLB"></div><p><a href="{rel}">GLB</a> · <a href="{key}/releve_ouvertures.jpg">Relevé</a> · <a href="{key}/hauteur.png">Vue aérienne</a></p><p>{html.escape(i["note"])}</p></article>')
 im=Image.open(preview).convert('RGB');im.thumbnail((750,590));x=n%2*750;y=n//2*650;sheet.paste(im,(x+(750-im.width)//2,y+35));draw.text((x+15,y+12),key,fill='black')
sheet.save(OUT/'apercus_valides.jpg',quality=94)
(OUT/'index.html').write_text('<!doctype html><html lang="fr"><meta charset="utf-8"><title>Lot V2.3</title><style>body{font:16px system-ui;background:#eee;margin:24px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:20px}article{background:white;padding:16px;border-radius:10px}h2{font-size:18px}article div{display:flex}img{width:50%;object-fit:contain}a{color:#155a90}</style><h1>Lot V2.3 : '+str(manifest['progress']['completed_groups'])+'/'+str(manifest['progress']['target_groups'])+' ensembles validés</h1><p>Référence à gauche, rendu du GLB à droite. Catalogue des villas et îlot résidentiel exclus. Originaux conservés ; détails et limites dans chaque model_info.json.</p><main>'+''.join(cards)+'</main></html>')
with zipfile.ZipFile(OUT/'lot_valide_v23.zip','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
 for i in items:z.write(ROOT/i['output'],i['key']+'/'+Path(i['output']).name)
 for i in items:
  for v in json.load(open(ROOT/'tools/all_new_models_v23/jobs.json')):
   if v['key']!=i['key']:continue
   for rel in v.get('variant_outputs',[]):z.write(ROOT/rel,str(Path(rel).relative_to(OUT.relative_to(ROOT))))
 z.write(OUT/'SUIVI.md','SUIVI.md')
print(len(items),'modèles empaquetés')
