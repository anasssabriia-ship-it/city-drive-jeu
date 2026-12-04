from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json
P=Path(__file__).parent/'deformation_fix';indices=[18,24,32,38,42,46,50,53]
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',21)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
data=json.loads((P.parent/'poses.json').read_text())['frames']
frames=[]
for i in indices:
    im=Image.new('RGB',(960,620),(30,32,34));d=ImageDraw.Draw(im)
    for x,folder,label in [(0,'before','Avant'),(480,'after','Après correction')]:
        actor=Image.open(P/folder/f'frame_{i:03d}.png').convert('RGB').resize((480,560));im.paste(actor,(x,30));d.text((x+16,5),label,font=font,fill='white')
    d.text((16,595),'Maillage réel et poses Three.js — rendu de contrôle Blender sans la voiture',font=small,fill=(220,220,220));frames.append(im)
strip=Image.new('RGB',(240,155*len(frames)))
for i,im in enumerate(frames):strip.paste(im.resize((240,155)),(0,155*i))
palette=strip.quantize(colors=256);gif=[im.quantize(palette=palette,dither=Image.Dither.NONE)for im in frames]
durations=[round((data[indices[j+1]]['time']-data[i]['time'])*1000)if j<len(indices)-1 else 1200 for j,i in enumerate(indices)]
gif[0].save(P/'correction_corps.gif',save_all=True,append_images=gif[1:],duration=durations,loop=0,disposal=2,optimize=True)
summary=Image.new('RGB',(1440,924),(30,32,34));d=ImageDraw.Draw(summary)
for col,index in enumerate([24,38,42,50]):
    for row,folder,label in [(0,'before','Avant'),(1,'after','Après correction')]:
        x=col*360;y=row*452;im=Image.open(P/folder/f'frame_{index:03d}.png').convert('RGB').resize((360,420));summary.paste(im,(x,y+30));d.text((x+12,y+4),label,font=font,fill='white')
d.text((16,907),'Personnage du jeu, contrôlé hors scène dans Blender — mêmes textures et couleurs',font=small,fill=(220,220,220))
summary.save(P/'comparaison.jpg',quality=92)
print(P/'comparaison.jpg')
