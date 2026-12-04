from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/aksal_mall';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Images/500_ckpt/result5/final/Complexe commercial Aksal Mall.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('atrium',[(826,226),(1002,229),(1002,342),(826,339)],1024,768)
q('portes',[(566,350),(816,350),(816,385),(566,385)],1536,256)
q('tour_enseigne',[(392,289),(440,291),(444,325),(391,324)],384,256)
rng=np.random.default_rng(33)
for name,rgb in [('pierre',(213,207,190)),('toiture',(159,155,143)),('tour',(60,62,62)),('metal',(190,182,161)),('sol',(167,162,150))]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,1.35,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
