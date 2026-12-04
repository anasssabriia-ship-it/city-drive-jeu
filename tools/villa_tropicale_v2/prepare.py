from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/villa_tropicale';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Téléchargements/Collage architectural d’une villa tropicale moderne (1).png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('pierre_grise',[(505,133),(560,132),(560,151),(505,152)],1536,256)
q('vitrage_villa',[(518,196),(679,195),(679,231),(518,233)],1024,384)
q('haie',[(674,282),(724,282),(724,313),(674,313)],512,384)
rng=np.random.default_rng(73)
for name,rgb,noise in [('enduit',(224,220,204),1.6),('toiture',(185,181,165),2.2),('dallage',(181,178,161),3.0),('gazon',(86,111,43),4)]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,noise,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
# Bark: mottled trunk fibres with irregular leaf-scar rings.
a=np.zeros((1024,512,3),np.float32);a[:]=[77,94,109];a+=rng.normal(0,9,(1024,512,1))
for y in range(0,1024,74):
 cv2.line(a,(0,y),(511,y+int(rng.integers(-5,6))),(50,66,80),4)
for i in range(250):
 x=int(rng.integers(0,512));y=int(rng.integers(0,1024));cv2.line(a,(x,y),(x+int(rng.integers(-3,4)),y+int(rng.integers(6,35))),(70,84,95),1)
cv2.imwrite(str(T/'ecorce.jpg'),np.clip(a,0,255).astype('uint8'))
