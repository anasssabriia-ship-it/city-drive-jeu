from pathlib import Path
import json,cv2,numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261027/calypso_v3';tex=OUT/'textures';tex.mkdir(exist_ok=True,parents=True)
im=cv2.imread(str(OUT/'reference.jpeg'));H,W=im.shape[:2];k=W/2048
# Local planar extracts; streets, cars and palms are outside these regions.
def crop(name,q,size):
 dst=np.float32([(0,0),(size[0]-1,0),(size[0]-1,size[1]-1),(0,size[1]-1)])
 out=cv2.warpPerspective(im,cv2.getPerspectiveTransform(np.float32(q)*k,dst),size,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
 cv2.imwrite(str(tex/name),out,[cv2.IMWRITE_JPEG_QUALITY,95])
crop('mural_front.jpg',[(38,473),(1010,435),(1010,681),(40,629)],(2560,640))
crop('mural_side.jpg',[(1074,443),(1505,482),(1505,615),(1074,681)],(1536,768))
crop('lower_front.jpg',[(170,745),(934,833),(934,884),(170,800)],(2048,256))
crop('canopy_metal.jpg',[(243,660),(484,670),(426,745),(176,715)],(1024,512))
crop('retail_wall.jpg',[(1220,340),(1350,335),(1350,416),(1220,415)],(512,512))
# Camera fit uses only the known club corners, never decorative scene items.
xyz=np.array([(0,0,7.9),(27.2,0,7.9),(28,18,7.9),(2,-4,2.84),(27.2,-4,2.84),(32,18,2.84)],float)
pix=np.array([(29,460),(1013,423),(1512,473),(110,709),(942,811),(1607,697)],float)
w,h=2048,1143
loc=np.array([62.,-48.,24.]);target=np.array([17.,10.,5.]);fw=(target-loc);fw/=np.linalg.norm(fw);right=np.cross(fw,[0,0,1.]);right/=np.linalg.norm(right);up=np.cross(right,fw);R=np.stack([right,up,-fw],axis=1)
p0=np.r_[loc,Rotation.from_matrix(R).as_rotvec(),1800.,h/2]
def proj(p):
 q=(xyz-p[:3])@Rotation.from_rotvec(p[3:6]).as_matrix();return np.stack([w/2+p[6]*q[:,0]/-q[:,2],p[7]-p[6]*q[:,1]/-q[:,2]],axis=1)
fit=least_squares(lambda p:(proj(p)-pix).ravel(),p0,bounds=([32,-300,8,-np.inf,-np.inf,-np.inf,800,100],[300,-15,100,np.inf,np.inf,np.inf,7000,1000]),loss='soft_l1',f_scale=25,max_nfev=5000)
cam={'loc':fit.x[:3].tolist(),'rot':Rotation.from_rotvec(fit.x[3:6]).as_matrix().tolist(),'f':fit.x[6],'principal_y':fit.x[7],'width':w,'height':h,'landmark_rms_pixels':float(np.sqrt(np.mean(np.sum((proj(fit.x)-pix)**2,axis=1))))}
(OUT/'camera.json').write_text(json.dumps(cam,indent=2));print(cam)
crop('restaurant_letters.jpg',[(1631,430),(1713,449),(1713,499),(1631,480)],(640,400))
crop('blue_shop_sign.jpg',[(1782,559),(1819,556),(1819,611),(1782,617)],(256,384))
# Subtle neutral material maps, no painted-in shadows or perspective ribs.
rng=np.random.default_rng(37)
for name,color in [('roof_sheet.jpg',(166,161,151)),('white_plaster.jpg',(228,225,216)),('dark_glass.jpg',(21,28,32))]:
 noise=rng.normal(0,1.0,(512,512,1));arr=np.clip(np.array(color)[None,None,:]+noise,0,255).astype(np.uint8)
 cv2.imwrite(str(tex/name),cv2.cvtColor(arr,cv2.COLOR_RGB2BGR),[cv2.IMWRITE_JPEG_QUALITY,92])
