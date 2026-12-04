from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent;data=json.loads((P/'poses.json').read_text())['frames']
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
labels={'approach':'Approche de la porte','open':'Poignée et ouverture','enter':'Installation au siège','close':'Fermeture','complete':'Prêt à conduire'}
indices=list(range(0,len(data),2))
if indices[-1]!=len(data)-1:indices.append(len(data)-1)
frames=[]
for i in indices:
    im=Image.open(P/'preview'/f'frame_{i:03d}.png').convert('RGB').resize((768,512))
    canvas=Image.new('RGB',(768,566),(27,29,31));canvas.paste(im,(0,30));d=ImageDraw.Draw(canvas)
    d.text((14,6),labels[data[i]['stage']],font=font,fill='white')
    d.text((14,541),'Poses du contrôleur Three.js — rendu Blender hors du jeu',font=small,fill=(205,205,205));frames.append(canvas)
strip=Image.new('RGB',(192,142*len(frames)))
for i,im in enumerate(frames):strip.paste(im.resize((192,142)),(0,i*142))
palette=strip.quantize(colors=256);gif=[im.quantize(palette=palette,dither=Image.Dither.NONE)for im in frames]
durations=[max(20,round((data[indices[min(i+1,len(indices)-1)]]['time']-data[index]['time'])*1000/10)*10)for i,index in enumerate(indices)];durations[-1]=900
gif[0].save(P/'entree_voiture.gif',save_all=True,append_images=gif[1:],loop=0,duration=durations,disposal=2,optimize=True)
chosen=[]
for stage in ['approach','open','enter','close','complete']:
    possible=[i for i in indices if data[i]['stage']==stage]
    if possible:chosen.append(possible[len(possible)//2])
sheet=Image.new('RGB',(1280,1080),(27,29,31));d=ImageDraw.Draw(sheet)
for i,index in enumerate(chosen):
    x=(i%2)*640;y=(i//2)*350
    im=Image.open(P/'preview'/f'frame_{index:03d}.png').convert('RGB').resize((640,320));sheet.paste(im,(x,y+28));d.text((x+12,y+5),labels[data[index]['stage']],font=font,fill='white')
d.text((12,1055),'Contrôle Blender du personnage et de la BMW utilisés par le jeu',font=small,fill=(205,205,205));sheet.save(P/'etapes.jpg',quality=93)
print(P/'entree_voiture.gif')
