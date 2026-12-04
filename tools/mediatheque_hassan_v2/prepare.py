from pathlib import Path
import cv2,numpy as np,shutil
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/buildings_3d_v2/mediatheque_hassan_ii';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
p=Path('/home/videtics/Téléchargements/Médiathèque Hassan II en perspectives architecturales.png');shutil.copy2(p,OUT/'reference.png');im=cv2.imread(str(p))
def q(name,pts,w,h):
 M=cv2.getPerspectiveTransform(np.float32(pts),np.float32([(0,0),(w,0),(w,h),(0,h)]));a=cv2.warpPerspective(im,M,(w,h));cv2.imwrite(str(T/(name+'.jpg')),a,[cv2.IMWRITE_JPEG_QUALITY,94])
q('verre_tour',[(173,86),(197,86),(197,143),(173,143)],384,768)
q('decoration_fenetre',[(153,46),(232,52),(232,174),(153,166)],768,1024)
q('inscription_arabe',[(222,168),(291,173),(291,201),(222,197)],768,320)
q('mosaique_parvis',[(1264,208),(1383,224),(1445,311),(1313,325)],1024,1024)
q('frise_zellige',[(57,283),(99,283),(99,297),(57,297)],512,160)
rng=np.random.default_rng(31)
for name,rgb,noise in [('enduit',(230,222,201),1.3),('pierre_sculptee',(190,165,116),2),('sol',(197,183,155),2),('toit',(180,174,155),2)]:
 a=np.clip(np.array(rgb[::-1])+rng.normal(0,noise,(512,512,1)),0,255).astype('uint8');cv2.imwrite(str(T/(name+'.jpg')),a)
# Repeating limestone paving with small dark star inserts.
N=1024;a=np.zeros((N,N,3),np.uint8);colors=[(176,192,210),(168,186,206),(162,180,201),(184,200,216)]
for j in range(16):
 for i in range(16):
  c=colors[(i*3+j*7)%4];cv2.rectangle(a,(i*64+1,j*64+1),((i+1)*64-1,(j+1)*64-1),c,-1)
for x,y in [(256,256),(768,768)]:
 pts=[]
 for k in range(16):
  ang=k*np.pi/8;r=50 if k%2==0 else 24;pts.append((int(x+r*np.cos(ang)),int(y+r*np.sin(ang))))
 cv2.fillPoly(a,[np.array(pts)],(119,124,128));cv2.polylines(a,[np.array(pts)],True,(191,203,216),3)
cv2.imwrite(str(T/'dallage_etoile.jpg'),a)
# Blue-grey gridded roof glazing, with visible aluminium cross bars.
a=np.full((512,512,3),(119,112,97),np.uint8)
for j in range(12):
 for i in range(10):cv2.rectangle(a,(i*51+3,j*42+3),((i+1)*51-3,(j+1)*42-3),(131+(j%2)*8,123+(i%2)*5,104),-1)
cv2.imwrite(str(T/'verriere_quadrillee.jpg'),a)

# Keep only the dark Arabic inscription, without its photographed wall patch.
a=cv2.imread(str(T/'inscription_arabe.jpg'));g=cv2.cvtColor(a,cv2.COLOR_BGR2GRAY);alpha=np.clip((170-g.astype(float))/70*255,0,255).astype('uint8');rgba=np.empty((a.shape[0],a.shape[1],4),np.uint8);rgba[:,:,:3]=[44,46,48];rgba[:,:,3]=alpha;cv2.imwrite(str(T/'inscription_arabe.png'),rgba)
