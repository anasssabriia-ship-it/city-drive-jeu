from pathlib import Path
import cv2,numpy as np,shutil,json
from PIL import Image
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23/anfa_place';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
src=Path('/home/videtics/Téléchargements/Collage architectural du centre commercial Anfa Place.png');shutil.copy2(src,OUT/'reference.png');im=cv2.imread(str(src))
def rect(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([[0,0],[w,0],[w,h],[0,h]]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,95]);return a
rect('entree',[(667,322),(917,312),(917,415),(666,418)],1400,700)
rect('vitrage',[(707,79),(728,80),(728,111),(707,110)],400,600)
rect('totem',[(819,482),(860,492),(859,737),(817,735)],384,2048)
# Keep coloured logo strokes only; stone background remains real separate geometry.
a=im[298:387,505:643];hsv=cv2.cvtColor(a,cv2.COLOR_BGR2HSV);mask=((hsv[:,:,1]>100)&(hsv[:,:,2]>60)&(((hsv[:,:,0]>85)&(hsv[:,:,0]<135))|((hsv[:,:,0]>15)&(hsv[:,:,0]<85)))).astype('uint8')*255
mask=cv2.morphologyEx(mask,cv2.MORPH_OPEN,np.ones((2,2),np.uint8));bgra=cv2.cvtColor(a,cv2.COLOR_BGR2BGRA);bgra[:,:,3]=mask;cv2.imwrite(str(T/'logo.png'),bgra)
rng=np.random.default_rng(32)
for name,rgb,noise in [('pierre',(165,126,82),3),('gravier',(171,169,153),6),('dallage',(191,180,159),2.5),('enduit',(226,224,212),1.7),('granit',(84,87,81),2),('terre',(67,53,30),4)]:
 a=np.clip(np.array(rgb[::-1])[None,None,:]+rng.normal(0,noise,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
print(im.shape)

shutil.copy2(ROOT/"assets/image_models_20261027/buildings_3d_v2/villa_tropicale/textures/ecorce.jpg",T/"ecorce.jpg")

ann=json.loads((OUT/'facade_annotations.json').read_text());M=cv2.getPerspectiveTransform(np.float32(ann['reference_plane']),np.float32([[0,0],[2048,0],[2048,300],[0,300]]));plane=cv2.warpPerspective(im,M,(2048,300))
for i,(a,c) in enumerate(ann['pixel_ranges']):
 for level,(lo,hi) in enumerate([(181,282),(64,155)]):
  patch=plane[lo:hi,a:c];hsv=cv2.cvtColor(patch,cv2.COLOR_BGR2HSV);vegetation=((hsv[:,:,0]>30)&(hsv[:,:,0]<85)&(hsv[:,:,1]>90)).astype('uint8')*255
  clean=cv2.inpaint(patch,vegetation,5,cv2.INPAINT_TELEA) if np.mean(vegetation)>0 else patch
  cv2.imwrite(str(T/('baie_mesuree_'+str(i)+'_'+str(level)+'.jpg')),cv2.resize(clean,(384,512)),[cv2.IMWRITE_JPEG_QUALITY,94])
