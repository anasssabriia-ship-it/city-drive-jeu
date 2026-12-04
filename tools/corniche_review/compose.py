from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
P=Path(__file__).resolve().parents[2]/'render-backups/corniche_review_20261109'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',16)
names=[('detail_banc','Banc en pierre'),('detail_poubelle','Poubelle'),('detail_borne_lumineuse','Borne lumineuse'),('detail_banc_deplace','Banc remis sur la promenade')]
im=Image.new('RGB',(1200,4*455+80),(29,32,35));d=ImageDraw.Draw(im);d.text((15,10),'Avant',font=font,fill='white');d.text((615,10),'Après — matières et végétation demandées',font=font,fill='white')
for row,(name,label)in enumerate(names):
 for col,mode in enumerate(['before','after']):im.paste(Image.open(P/mode/(name+'.png')).convert('RGB').resize((600,420)),(col*600,45+row*455))
 d.text((15,45+row*455+423),label,font=small,fill='white')
d.text((15,im.height-27),'Contrôle Blender des vrais modèles — éclairage et rendu du jeu non reproduits',font=small,fill=(220,220,220));im.save(P/'mobilier_avant_apres.jpg',quality=92)
files=sorted((P/'after').glob('parcours_*.png'));grid=Image.new('RGB',(1600,90+4*310),(29,32,35));d=ImageDraw.Draw(grid);d.text((15,10),'Mégarama → Corniche d’Aïn Diab → Val d’Anfa',font=font,fill='white');d.text((15,42),'PALMLOW3 installé aux positions existantes ; vues de contrôle des assets dans Blender',font=small,fill=(220,220,220))
for i,file in enumerate(files):
 x=(i%4)*400;y=80+(i//4)*310;grid.paste(Image.open(file).convert('RGB').resize((400,280)),(x,y));label='Rond-point Mégarama'if i==0 else 'Val d’Anfa'if i==len(files)-1 else file.stem.split('_')[-1].lstrip('0');d.text((x+10,y+284),label,font=small,fill='white')
grid.save(P/'parcours_controle.jpg',quality=92)
print(P/'mobilier_avant_apres.jpg');print(P/'parcours_controle.jpg')
