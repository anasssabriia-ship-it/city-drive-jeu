"""Package the validated GLB and contact sheet without touching the live Godot project."""
from pathlib import Path
import hashlib,json,shutil
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier';p=OUT/'ilot_residentiel_chantier_3d_v2.glb';v=json.loads((OUT/'validation.json').read_text());assert all(v['checks'].values());assert hashlib.sha256(p.read_bytes()).hexdigest()==v['sha256']
names=['facade','perspective','hauteur','arriere','detail_chantier','geometrie'];labels=['Façade principale','Perspective','Vue aérienne','Arrière estimé','Détail du chantier','Contrôle des volumes'];sheet=Image.new('RGB',(2200,2100),'white');draw=ImageDraw.Draw(sheet)
for i,(name,label) in enumerate(zip(names,labels)):
 assert (OUT/(name+'.png')).stat().st_mtime>p.stat().st_mtime
 im=Image.open(OUT/(name+'.png')).convert('RGB');im.thumbnail((1100,650));x=i%2*1100;y=i//2*700;sheet.paste(im,(x+(1100-im.width)//2,y+30+(650-im.height)//2));draw.text((x+20,y+12),label,fill='black')
sheet.save(OUT/'planche_rendus.jpg',quality=95)
dest=ROOT/'assets/godot/ilot_residentiel_chantier_v2.glb';shutil.copy2(p,dest);assert hashlib.sha256(dest.read_bytes()).hexdigest()==v['sha256'];print(json.dumps(v,indent=2))
