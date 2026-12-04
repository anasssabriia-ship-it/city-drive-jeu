"""comparaison.jpg : Référence | Avant (Codex) | Après (Claude).  python3 compose.py <old.png> <new.png> <out.jpg>"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[3]
ref=Image.open(ROOT/'assets/all_new_models_v23/complexe_terrasses/reference.png').convert('RGB').crop((0,0,1095,560))
old,new=(Image.open(p).convert('RGB') for p in sys.argv[1:3])
H=620;panels=[im.resize((round(im.width*H/im.height),H),Image.LANCZOS) for im in (ref,old,new)]
W=sum(p.width for p in panels)+40;out=Image.new('RGB',(W,H+70),(248,248,246));d=ImageDraw.Draw(out)
try:font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',34)
except OSError:font=ImageFont.load_default()
x=10
for p,t in zip(panels,('Référence','Avant (Codex)','Après (Claude)')):
 out.paste(p,(x,60));w=d.textlength(t,font=font);d.text((x+(p.width-w)/2,12),t,fill=(30,30,30),font=font);x+=p.width+10
out.save(sys.argv[3],quality=90);print(out.size)
