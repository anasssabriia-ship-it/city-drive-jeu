from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/west_la_complex';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Images/500_ckpt/result5/final/Planche architecturale du complexe West L.A.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p));im=cv2.resize(im,(1672,941))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('restaurant_vitrines',[(190,339),(690,343),(690,414),(190,412)],2048,512)
q('restaurant_etage',[(425,159),(515,163),(515,194),(425,193)],768,512)
q('showroom_vitrines',[(1056,379),(1538,375),(1538,459),(1056,474)],2048,512)
q('showroom_haut',[(1077,233),(1521,239),(1521,298),(1077,306)],2048,512)
rng=np.random.default_rng(7)
# Source-matched brick palette, staggered courses with subtle surface grain.
a=np.zeros((1024,1024,3),np.float32);a[:]=[83,91,99]
for row in range(32):
 for col in range(-1,9):
  x=col*128+(64 if row%2 else 0);color=np.array([49,76,109])+rng.normal(0,5,3)
  cv2.rectangle(a,(x+3,row*32+2),(x+125,row*32+29),tuple(float(v) for v in color),-1)
a=np.clip(a+rng.normal(0,3,(1024,1024,1)),0,255).astype('uint8');cv2.imwrite(str(T/'briques.jpg'),a)
for name,rgb in [('metal',(187,189,186)),('beton',(193,187,174)),('toiture',(155,153,144)),('bois',(92,66,43))]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,1.4,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
