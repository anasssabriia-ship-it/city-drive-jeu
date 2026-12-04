from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[2]/'render-backups/corniche_corners_20261109';font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',23);small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
canvas=Image.new('RGB',(1200,1650),(29,32,35));d=ImageDraw.Draw(canvas);d.text((16,10),'Avant',font=font,fill='white');d.text((616,10),'Après correction',font=font,fill='white')
for row,(name,label)in enumerate([('promenade','Raccord de promenade : replis et triangles noirs'),('trottoir','Nez de trottoir : arrondi de la pointe'),('muret_sud','Fin de muret : suppression du retour en diagonale')]):
 y=45+row*525
 for col,mode in enumerate(['before','after']):canvas.paste(Image.open(P/mode/(name+'.png')).convert('RGB').resize((600,480)),(col*600,y))
 d.text((16,y+485),label,font=small,fill='white')
d.text((16,1622),'Contrôle des vrais modèles dans Blender — pas une capture de la scène Electron',font=small,fill=(220,220,220));canvas.save(P/'angles_avant_apres.jpg',quality=92)
print(P/'angles_avant_apres.jpg')
