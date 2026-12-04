from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/villa_louvers';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Images/500_ckpt/result5/final/Planche architecturale d’une villa moderne.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p));im=cv2.resize(im,(1672,941))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('rideaux',[(526,255),(641,270),(641,320),(526,339)],768,768)
q('vitre_etroite',[(850,229),(872,224),(872,321),(850,325)],256,768)
q('porte_basse',[(730,423),(843,439),(843,467),(730,450)],768,384)
rng=np.random.default_rng(41)
for name,rgb,noise in [('enduit',(225,221,207),1.6),('pierre',(139,139,129),3),('toiture',(188,185,173),1.3),('dallage',(180,175,160),1.6)]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,noise,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
# Fine longitudinal grain, repeated on actual timber beams.
grain=cv2.resize(rng.normal(0,1,(512,32)).astype('float32'),(512,512));a=np.clip(np.array([66,84,103])+grain[:,:,None]*5,0,255).astype('uint8');cv2.imwrite(str(T/'bois.jpg'),a)
