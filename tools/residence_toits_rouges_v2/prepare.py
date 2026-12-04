from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/residence_toits_rouges';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Téléchargements/812fa568-ec51-4143-98e8-3038def86744.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p));im=cv2.resize(im,(1774,887))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));out=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),out,[cv2.IMWRITE_JPEG_QUALITY,94])
q('baie_fleurie',[(452,198),(564,199),(564,295),(452,295)],512,512)
q('baie_fleurie_etroite',[(1441,211),(1502,211),(1502,299),(1441,299)],384,512)
q('baie_etage',[(376,122),(436,122),(436,151),(376,151)],512,320)
q('porte_entree',[(747,248),(849,248),(849,300),(747,300)],512,512)
# Uniform neutral plaster sampled from a clear wall, with no baked shadows.
patch=im[201:282,120:134];col=np.median(patch.reshape(-1,3),axis=0)
rng=np.random.default_rng(17);grain=rng.normal(0,1.4,(512,512,1));out=np.clip(col.reshape(1,1,3)+grain,0,255).astype('uint8');cv2.imwrite(str(T/'enduit.jpg'),out)
