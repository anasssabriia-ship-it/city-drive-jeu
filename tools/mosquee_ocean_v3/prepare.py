"""Local reference measurements and texture patches. No generated substitute image."""
from pathlib import Path
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/image_models_20261030/mosquee_ocean_v3'
TEX=OUT/'textures';TEX.mkdir(exist_ok=True)
im=Image.open(OUT/'reference.png').convert('RGB')
patches={
 'front':(200,580,1245,783),
 'min_front':(669,194,778,649),
 'lantern':(689,103,757,195),
 'stone':(679,652,744,685),
 'roof_tiles':(401,547,498,567),
 'lattice':(689,482,755,598),
 'mosaic':(673,199,774,250),
}

def normal(rgb,strength=2.0):
 a=np.asarray(rgb,dtype=np.float32)/255
 l=a@np.array([.2126,.7152,.0722]);h=l-gaussian_filter(l,6)
 h=gaussian_filter(h,1);h/=max(float(h.std())*4,.02)
 gy,gx=np.gradient(h)
 v=np.stack((-gx*strength,gy*strength,np.ones_like(h)),axis=2)
 v/=np.linalg.norm(v,axis=2,keepdims=True)
 return Image.fromarray(np.uint8(np.clip((v*.5+.5)*255,0,255)))

def seamless(image):
 a=np.asarray(image,dtype=np.float32)
 # Crossfade a reflected continuation; keep the photographed grain rather
 # than borrowing windows/shadows from unrelated parts of the building.
 for axis in [0,1]:
  a=np.concatenate((a,np.flip(a,axis=axis)),axis=axis)
 return Image.fromarray(np.uint8(np.clip(a,0,255)))

for name,box in patches.items():
 image=im.crop(box)
 if name in ['stone','roof_tiles','lattice','mosaic']:
  image=seamless(image)
  image=image.resize((512,256 if name in ['stone','roof_tiles','mosaic'] else 1024),Image.Resampling.LANCZOS)
 else:
  scale=2 if name=='front' else 4
  image=image.resize((image.width*scale,image.height*scale),Image.Resampling.LANCZOS)
 if name=='roof_tiles':
  # Compensate the daylight material response to retain the deep green
  # observed in the source, rather than a washed-out turquoise roof.
  image=Image.fromarray(np.uint8(np.asarray(image,dtype=np.float32)*np.array([.65,.68,.62])))
 image.save(TEX/(name+'.jpg'),quality=95)
 normal(image,1.6 if name=='front' else 2.3).save(TEX/(name+'_n.jpg'),quality=95)

# Photograph-only patches on each door, each large portal and the two
# ornamental pavilions are also kept separately for inspection/reuse.
for i,x in enumerate([291.5,419,551,854,1000,1155],1):
 im.crop((int(x-43),649,int(x+43),781)).save(TEX/f'portail_{i:02d}.jpg',quality=96)
 im.crop((int(x-13),727,int(x+13),781)).save(TEX/f'porte_{i:02d}.jpg',quality=96)
annotated=im.copy();draw=ImageDraw.Draw(annotated)
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',15)
data=json.loads((OUT/'silhouette.json').read_text())
for entry in data['points']:
 if 'pixels' in entry:
  b=entry['pixels'];draw.rectangle(b,outline='#ff3c52',width=2)
  draw.text((b[0]+3,b[1]+3),entry['id'],font=font,fill='#ff2546',stroke_width=1,stroke_fill='white')
for i,x in enumerate([291.5,419,551,854,1000,1155],1):
 draw.rectangle((x-40,651,x+40,781),outline='#05dcf5',width=2)
 draw.text((x-30,665),str(i),font=font,fill='#00d6fa',stroke_width=1,stroke_fill='black')
annotated.save(OUT/'releves.png')
(TEX/'patches.json').write_text(json.dumps(patches,indent=2)+'\n')
print('Prepared local source patches and annotated reference:',OUT)
