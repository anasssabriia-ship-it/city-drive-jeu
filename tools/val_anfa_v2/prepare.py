from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/hotel_val_anfa';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Images/500_ckpt/result5/final/Vues architecturales de l’Hôtel Club Val d’Anfa.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('panneau_hotel',[(246,20),(356,18),(356,70),(246,71)],1024,480)
q('panneau_change',[(449,11),(526,11),(526,71),(449,71)],640,512)
q('panneau_arabe',[(649,16),(754,24),(754,72),(649,67)],896,512)
q('baie_bleue',[(213,136),(243,136),(243,157),(213,157)],512,384)
q('baie_large',[(444,136),(565,136),(565,155),(444,155)],1024,256)
q('baie_arc',[(1368,561),(1392,558),(1392,599),(1368,599)],384,512)
q('vitrine_basse',[(215,331),(366,330),(366,353),(215,353)],1024,256)
rng=np.random.default_rng(19)
for name,rgb in [('pierre',(219,213,197)),('toit',(183,177,162)),('gris',(127,128,122)),('socle',(171,168,156))]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,1.6,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
