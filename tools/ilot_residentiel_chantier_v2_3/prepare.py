from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier_v2_3';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Téléchargements/Gemini_Generated_Image_btac4fbtac4fbtac.jpeg');shutil.copy2(p,OUT/'reference.jpeg');im=cv2.resize(cv2.imread(str(p)),(2048,1143),interpolation=cv2.INTER_AREA)
def crop(name,box,w=512,h=512):
 x0,y0,x1,y1=box;a=cv2.resize(im[y0:y1,x0:x1],(w,h),interpolation=cv2.INTER_CUBIC);cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,95])
for name,box,w,h in [('enduit_blanc',(556,355,582,398),512,512),('enduit_beige',(281,406,303,447),512,512),('enduit_use',(1045,584,1078,630),512,768),('vitre_sombre',(1260,173,1357,215),768,384),('vitre_rideau',(817,626,929,674),768,512),('vitre_bleue',(1257,523,1360,564),768,384),('rideau_blanc',(604,649,642,682),384,512),('magasin',(1180,1027,1310,1085),768,512),('porte_commerce',(83,1008,152,1081),384,768),('enseigne_emoi',(1263,940,1418,978),1024,256),('panneau_chantier',(1424,900,1529,1118),512,1024),('palissade',(1540,1000,2014,1124),2048,512),('petit_panneau',(1635,460,1718,501),512,256),('store',(807,999,884,1009),512,256)]:crop(name,box,w,h)
rng=np.random.default_rng(61)
for name,rgb,noise in [('beton',(157,155,144),5),('dallage',(165,161,150),2),('toit',(161,158,147),4),('volet',(94,92,85),1.5),('brique',(170,101,75),4)]:
 a=np.clip(np.array(rgb[::-1])[None,None,:]+rng.normal(0,noise,(512,512,1)),0,255).astype('uint8')
 if name=='brique':
  for row,yy in enumerate(range(0,512,43)):
   a[yy:yy+3]=[117,126,131]
   for xx in range((-31 if row%2 else 0),512,86):a[yy:yy+43,max(0,xx):max(0,xx)+3]=[117,126,131]
 cv2.imwrite(str(T/(name+'.jpg')),a)
print(im.shape)

# Neutral aged plaster: retain fine source grain, remove baked window shadows.
for name,rgb in [('enduit_blanc',(220,219,212)),('enduit_beige',(210,204,188)),('enduit_use',(213,211,201))]:
 grain=cv2.resize(cv2.imread(str(T/(name+'.jpg'))),(512,512)).astype(np.float32);grain=grain-cv2.GaussianBlur(grain,(0,0),10);grain=np.clip(grain,-6,6)
 cloud=cv2.resize(rng.normal(0,1,(24,24)).astype('float32'),(512,512),interpolation=cv2.INTER_CUBIC)[:,:,None]*3
 a=np.array(rgb[::-1],dtype=np.float32)[None,None,:]+grain+cloud+rng.normal(0,1.5,(512,512,1))
 for j in range(25):
  x=int(rng.integers(0,510));length=int(rng.integers(30,280));width=int(rng.integers(1,4));dark=float(rng.uniform(2,11))
  for y in range(length):a[y,x:x+width]-=dark*(1-y/length)
 cv2.imwrite(str(T/(name+'.jpg')),np.clip(a,0,255).astype('uint8'))

# Each measured opening gets its own source texture, preserving curtain/shutter variety.
import json
data=json.loads((OUT/'facade_annotations.json').read_text())
for item in data['openings']:
 x0,y0,x1,y1=item['rect'];patch=im[y0+2:y1-2,x0+2:x1-2];cv2.imwrite(str(T/(item['id']+'.jpg')),cv2.resize(patch,(256,256)),[cv2.IMWRITE_JPEG_QUALITY,95])
# Reference overlay makes the measurements reviewable before any rebuild.
overlay=im.copy()
for item in data['openings']:
 x0,y0,x1,y1=item['rect'];cv2.rectangle(overlay,(x0,y0),(x1,y1),(40,180,30),1)
cv2.imwrite(str(OUT/'releve_ouvertures.jpg'),overlay)

# Procedural stain mask: only dirt, no baked openings or architectural shadows.
rgba=np.zeros((256,512,4),np.uint8);rgba[:,:,:3]=[113,118,120]
for j in range(110):
 x=int(rng.integers(0,510));length=int(rng.integers(15,245));width=int(rng.integers(1,5))
 for dy in range(length):
  y=dy;alpha=int(rng.uniform(12,38)*(1-dy/length));rgba[y,x:x+width,3]=np.maximum(rgba[y,x:x+width,3],alpha)
rgba[:,:,3]=cv2.GaussianBlur(rgba[:,:,3],(5,5),0);cv2.imwrite(str(T/'coulures.png'),rgba)

# Source masonry grain from clean wall-only patches. Never project whole-facade edges.
patches=[im[407:443,280:300],im[260:275,540:570],im[592:625,1170:1230],im[110:155,1150:1220]]
atlas=np.full_like(im,216);panelatlas=np.full_like(im,224)
for block,(rgb,span) in enumerate([((210,204,188),(50,430)),((197,198,193),(430,994)),((213,211,201),(994,1450))]):
 l,r=span
 for yy in range(0,1143,96):
  for xx in range(l,r,96):
   sample=patches[block if block<2 else 2+int(rng.integers(0,2))].astype('float32')
   detail=sample-np.median(sample.reshape(-1,3),axis=0);detail=np.clip(detail,-15,12)
   if rng.random()<.5:detail=detail[:,::-1]
   grain=cv2.resize(detail,(96,96),interpolation=cv2.INTER_CUBIC)*.65
   h,w=min(96,1143-yy),min(96,r-xx)
   atlas[yy:yy+h,xx:xx+w]=np.clip(np.array(rgb[::-1])[None,None,:]+grain[:h,:w],0,255)
   panelrgb=(224,224,218) if block==1 else rgb
   panelatlas[yy:yy+h,xx:xx+w]=np.clip(np.array(panelrgb[::-1])[None,None,:]+grain[:h,:w],0,255)
cv2.imwrite(str(T/'patine_maconnerie.jpg'),atlas,[cv2.IMWRITE_JPEG_QUALITY,96]);cv2.imwrite(str(T/'patine_panneaux.jpg'),panelatlas,[cv2.IMWRITE_JPEG_QUALITY,96])
# Measurement overlay includes roof silhouette, panel contours and scaffold/slab levels.
for points in data['panel_polygons']:cv2.polylines(overlay,[np.int32(points)],True,(0,140,245),2)
for segments in data['roof_profiles']:
 for l,r,y in segments:cv2.line(overlay,(l,y),(r,y),(180,0,200),2)
for y in data['construction_slabs_pixel_y']:cv2.line(overlay,(1450,y),(1960,y),(255,150,0),2)
cv2.imwrite(str(OUT/'releve_ouvertures.jpg'),overlay)
