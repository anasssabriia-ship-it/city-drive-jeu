"""Compose the actual runtime skeleton preview; this is not an Electron capture."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'render-backups/vehicle_entry_video_20261110'
P=OUT/'after'
data=json.loads((P/'poses.json').read_text())['frames']
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',14)
labels={'approach':'Approche','open':'Poignée et ouverture','enter':'Passage des jambes et assise','close':'Fermeture depuis le siège','complete':'Entrée terminée'}
frames=[]; durations=[]; indices=[]
for f in sorted((P/'preview').glob('frame_*.png')):
 i=int(f.stem.split('_')[-1]); row=data[i]
 picture=Image.open(f).convert('RGB'); picture.thumbnail((672,448))
 card=Image.new('RGB',(672,496),'#23272b');card.paste(picture,((672-picture.width)//2,30))
 draw=ImageDraw.Draw(card)
 draw.text((12,7),'Prévisualisation technique des poses — hors du jeu',font=font,fill='white')
 draw.text((12,475),f"{row['time']:.2f} s — {labels[row['stage']]}",font=font,fill='white')
 frames.append(card);indices.append(i)
for j,i in enumerate(indices):
 durations.append(round(1000*(data[indices[j+1]]['time']-data[i]['time'])) if j+1<len(indices) else 700)
frames[0].save(OUT/'apercu_entree_voiture.gif',save_all=True,append_images=frames[1:],duration=durations,loop=0,optimize=True)
# Twelve evenly spaced poses give a compact, inspectable storyboard.
selected=[round(j*(len(frames)-1)/11)for j in range(12)]
sheet=Image.new('RGB',(4*336,3*248),'white')
for j,i in enumerate(selected):sheet.paste(frames[i].resize((336,248)),((j%4)*336,(j//4)*248))
sheet.save(OUT/'poses_entree_voiture.jpg',quality=93)
print(OUT/'apercu_entree_voiture.gif')
