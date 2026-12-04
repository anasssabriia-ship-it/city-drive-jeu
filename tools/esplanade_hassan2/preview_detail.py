"""Texture composition proof at actual world scale, not a game screenshot."""
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'render-backups/esplanade_hassan2_sharp_20261030'
ASSETS=ROOT/'assets/textures/esplanade_hassan2'
n=1024
c,r=np.meshgrid(np.arange(n,dtype=np.float32)+.5,np.arange(n,dtype=np.float32)+.5)
x=100+(c/n-.5)*6;z=-300+(r/n-.5)*6
atlas=cv2.imread(str(ASSETS/'paving.jpg'))[:,:,::-1]
detail=cv2.imread(str(ASSETS/'detail.png'),cv2.IMREAD_GRAYSCALE)
def sample(im,u,v):
    h,w=im.shape[:2]
    # Reduce periodic coordinates before OpenCV's fixed-point sampler (large
    # negative game coordinates otherwise exceed its integer interpolation range).
    return cv2.remap(im,((u%1)*w-.5).astype(np.float32),((v%1)*h-.5).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_WRAP).astype(np.float32)/255
base=sample(atlas,x/512,1-z/512)
fine=sample(detail,x/4,1-z/4)
linear=np.where(base<=.04045,base/12.92,((base+.055)/1.055)**2.4)
linear*=1+(fine[:,:,None]-.5)*.85
after=np.where(linear<=.0031308,linear*12.92,1.055*np.maximum(linear,0)**(1/2.4)-.055)
canvas=Image.new('RGB',(1600,890),'#f4f1eb');d=ImageDraw.Draw(canvas)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',24)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
for i,(a,title) in enumerate([(base,'Avant — photo seule'),(after,'Après — détail de proximité')]):
    im=Image.fromarray(np.uint8(np.clip(a,0,1)*255)).resize((800,800),Image.Resampling.LANCZOS)
    canvas.paste(im,(i*800,42));d.text((i*800+16,8),title,fill='#252b2f',font=font)
d.text((16,856),'Échantillon de 6 × 6 m, composition des textures hors jeu. Petits motifs reconstruits ; tracé photographique conservé.',fill='#454b4f',font=small)
canvas.save(OUT/'comparaison_detail.jpg',quality=96)
print(OUT/'comparaison_detail.jpg')
