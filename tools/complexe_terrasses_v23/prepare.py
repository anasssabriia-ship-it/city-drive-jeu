from pathlib import Path
import cv2,numpy as np,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23/complexe_terrasses';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=ROOT/'assets/all_new_models/complexe_terrasses/reference.png';im=Image.open(p).convert('RGB');im.save(OUT/'reference.png');a=np.array(im)
def rect(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([[0,0],[w,0],[w,h],[0,h]]));Image.fromarray(cv2.warpPerspective(a,M,(w,h))).save(T/(name+'.jpg'),quality=95)
rect('baie',[(183,253),(306,270),(306,335),(183,317)],640,512)
rect('baie_etage',[(208,137),(372,158),(371,207),(208,182)],960,350)
rect('pierre_sombre',[(1480,692),(1533,700),(1533,732),(1480,725)],512,384)
rect('pierre_claire',[(225,47),(257,51),(257,66),(225,62)],512,256)
# Circular sign from the main view, projected onto a circular mesh in Blender.
logo=im.crop((910,241,973,311)).resize((504,560));mask=Image.new('L',logo.size,0)
from PIL import ImageDraw
ImageDraw.Draw(mask).ellipse((4,4,500,556),fill=255);logo.putalpha(mask);logo.save(T/'logo.png')
rng=np.random.default_rng(8)
for name,rgb in [('dallage',(186,178,161)),('bois',(159,100,46)),('toiture',(172,165,146)),('feuillage',(80,103,39))]:
 h,w=512,512;noise=rng.normal(0,2,(h,w,1));arr=np.clip(np.array(rgb)[None,None,:]+noise,0,255).astype('uint8')
 if name=='bois':arr=np.clip(arr.astype(float)+np.sin(np.arange(w)[None,:,None]*.31)*5,0,255).astype('uint8')
 Image.fromarray(arr).save(T/(name+'.jpg'),quality=94)
print(im.size)

# Recompose neutral stone from source colours to avoid baked windows/railings on masonry.
for name,region,base in [('pierre_claire',(240,47,254,54),(184,162,131)),('pierre_sombre',(1490,712,1510,722),(73,73,66))]:
 patch=np.array(im.crop(region));median=np.median(patch.reshape(-1,3),axis=0);rgb=np.array(base)*.85+median*.15
 arr=np.clip(rgb[None,None,:]+rng.normal(0,2,(512,512,1)),0,255).astype('uint8')
 for yy in (0,170,340):arr[yy:yy+2]=np.clip(rgb*.78,0,255)
 for xx in (0,255):arr[:,xx:xx+2]=np.clip(rgb*.82,0,255)
 Image.fromarray(arr).save(T/(name+'.jpg'),quality=95)

ann=json.loads((OUT/'facade_annotations.json').read_text());overlay=np.array(im).copy()
for level,cfg in ann['levels'].items():
 lo,hi=cfg['world_x'];M=cv2.getPerspectiveTransform(np.float32(cfg['plane']),np.float32([[lo,1],[hi,1],[hi,0],[lo,0]]));ranges=[]
 for i,quad in enumerate(cfg['windows']):
  rect('baie_mesuree_'+level+'_'+str(i),quad,768,384);uv=cv2.perspectiveTransform(np.float32([quad]),M)[0];ranges.append([max(lo+.15,float(uv[:,0].min())),min(hi-.15,float(uv[:,0].max()))]);cv2.polylines(overlay,[np.int32(quad)],True,(40,180,30),2)
 cfg['world_ranges']=ranges
(OUT/'facade_annotations.json').write_text(json.dumps(ann,indent=2)+'\n');Image.fromarray(overlay).save(OUT/'releve_ouvertures.jpg')
