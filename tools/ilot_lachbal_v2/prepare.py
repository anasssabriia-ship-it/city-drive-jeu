from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/ilot_commercial_lachbal';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Téléchargements/Vues multiples d’un îlot commercial moderne.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('israa',[(155,280),(214,277),(214,321),(155,324)],512,384)
q('logo_rouge',[(325,277),(432,277),(432,321),(325,321)],768,320)
q('plats_etage',[(328,190),(432,188),(432,242),(328,244)],1024,512)
q('plats_haut',[(395,56),(494,49),(494,118),(395,124)],1024,768)
q('vitre_cafe',[(453,357),(660,357),(660,416),(453,416)],1536,512)
q('vitre_cafe_cote',[(701,361),(858,371),(858,415),(701,418)],1024,512)
q('vitre_lounge',[(226,346),(310,346),(310,413),(226,413)],512,640)
q('vitre_rouge',[(329,344),(430,344),(430,413),(329,413)],640,640)
q('vitre_haute',[(518,43),(649,29),(649,105),(518,117)],768,640)
q('vitre_claire',[(61,216),(140,216),(140,251),(61,252)],640,384)
rng=np.random.default_rng(25)
for name,rgb,noise in [('enduit',(218,213,199),1.4),('toit',(168,164,151),2),('socle',(164,157,141),3),('store',(188,157,117),1.1),('anthracite',(47,47,44),1.0)]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,noise,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
