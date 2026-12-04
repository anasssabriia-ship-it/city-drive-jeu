from pathlib import Path
import cv2,numpy as np,shutil,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/showroom_byd';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Téléchargements/Planche architecturale d’un showroom BYD moderne.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p));im=cv2.resize(im,(1774,887))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));out=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),out,[cv2.IMWRITE_JPEG_QUALITY,94]);return out
# Use the large perspective view for sharper windows, rectified per facade.
q('vitrage_avant_haut',[(172,199),(685,292),(685,390),(172,325)],2048,512)
q('vitrage_avant_bas',[(172,413),(685,445),(685,520),(172,523)],2048,512)
q('vitrage_cote_haut',[(158,200),(50,259),(50,366),(158,326)],1024,512)
q('vitrage_cote_bas',[(158,421),(50,434),(50,522),(158,525)],1024,512)
# Rectify the largest source logo before tracing its curved contours.
logo=q('logo_reference',[(181,45),(329,77),(329,106),(181,80)],1024,240)
gray=cv2.cvtColor(logo,cv2.COLOR_BGR2GRAY);gray=cv2.GaussianBlur(gray,(3,3),.8);mask=cv2.threshold(gray,172,255,cv2.THRESH_BINARY)[1]
contours,_=cv2.findContours(mask,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE);loops=[]
for c in contours:
 if cv2.contourArea(c)<30:continue
 c=cv2.approxPolyDP(c,.65,True);loops.append([[float(pt[0][0])/1024,1-float(pt[0][1])/240] for pt in c])
(OUT/'logo.json').write_text(json.dumps(loops))
rng=np.random.default_rng(44)
for name,rgb in [('anthracite',(67,69,72)),('toit',(149,144,135)),('dallage',(176,170,157))]:
 color=np.array(rgb[::-1]);a=np.clip(color+rng.normal(0,1.1,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
