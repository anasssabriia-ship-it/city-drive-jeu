import sys
from PIL import Image,ImageDraw,ImageFont
ref,bef,aft,out=sys.argv[1:5]
H=620
def fit(p):
    im=Image.open(p)
    if im.mode=='RGBA':
        bg=Image.new('RGBA',im.size,(250,250,250,255)); bg.alpha_composite(im); im=bg
    im=im.convert('RGB'); w=int(im.width*H/im.height); return im.resize((w,H),Image.LANCZOS)
ims=[fit(ref),fit(bef),fit(aft)]; titles=['Référence','Avant (Codex)','Après (Claude)']
W=sum(i.width for i in ims)+20*4; canvas=Image.new('RGB',(W,H+70),(245,245,245)); d=ImageDraw.Draw(canvas)
try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30)
except Exception: font=ImageFont.load_default()
x=20
for im,t in zip(ims,titles):
    canvas.paste(im,(x,60)); d.text((x+10,15),t,fill=(20,20,20),font=font); x+=im.width+20
canvas.save(out,quality=88); print('saved',out,canvas.size)
