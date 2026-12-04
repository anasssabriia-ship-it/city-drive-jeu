"""Calibrate Pershing's reference camera and rectify local photo textures."""
import json, shutil
from pathlib import Path
import cv2, numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'assets/image_models_20261026/pershing_v3'
OUT=BASE/'pershing';SOURCE=BASE/'reference/pershing.png'

def prepare():
    OUT.mkdir(parents=True,exist_ok=True);tex=OUT/'textures';tex.mkdir(exist_ok=True)
    shutil.copy2(SOURCE,OUT/'reference_pershing.png')
    im=cv2.imread(str(SOURCE));h,w=im.shape[:2]
    marks=[
      ('main_front_left_base',(0,0,0),(379,1000)),
      ('main_front_mid_base',(12,0,0),(675,1000)),
      ('main_front_right_base',(24,0,0),(974,1000)),
      ('main_front_left_roof',(0,0,14),(380,414)),
      ('main_front_right_roof',(24,0,14),(974,426)),]
    xyz=np.array([m[1] for m in marks],float);pix=np.array([m[2] for m in marks],float)
    loc=np.array([-12.,-80.,7.]);target=np.array([12.,0.,7.]);forward=target-loc;forward/=np.linalg.norm(forward)
    right=np.cross(forward,[0.,0.,1.]);right/=np.linalg.norm(right);up=np.cross(right,forward)
    rot=np.stack([right,up,-forward],axis=1)
    def project(p,points):
        r=Rotation.from_rotvec(p[3:6]).as_matrix();q=(points-p[:3])@r
        return np.stack([w/2+p[6]*q[:,0]/-q[:,2],p[7]-p[6]*q[:,1]/-q[:,2]],axis=1)
    p0=np.r_[loc,Rotation.from_matrix(rot).as_rotvec(),2800.,h/2]
    fit=least_squares(lambda p:(project(p,xyz)-pix).ravel(),p0,
      bounds=([-180,-250,-10,-np.inf,-np.inf,-np.inf,500,300],[100,-5,70,np.inf,np.inf,np.inf,7000,750]),
      loss='soft_l1',f_scale=15,max_nfev=5000)
    residual=np.linalg.norm(project(fit.x,xyz)-pix,axis=1)
    camera={'width':w,'height':h,'loc':fit.x[:3].tolist(),'rot':Rotation.from_rotvec(fit.x[3:6]).as_matrix().tolist(),
      'f':float(fit.x[6]),'principal_y':float(fit.x[7]),'side_depth':8.5,
      'rms_pixels':float(np.sqrt(np.mean(residual**2))),
      'landmarks':[{'name':n,'world':list(x),'pixel':list(px),'error_pixels':float(e)} for (n,x,px),e in zip(marks,residual)]}
    (OUT/'camera_reference.json').write_text(json.dumps(camera,indent=2)+'\n')
    print('CAMERA_RMS',camera['rms_pixels'],'LOC',camera['loc'],'F',camera['f'])
    def crop(name,corners,size):
       dst=np.float32([(0,0),(size[0]-1,0),(size[0]-1,size[1]-1),(0,size[1]-1)])
       warp=cv2.getPerspectiveTransform(np.float32(corners),dst)
       out=cv2.warpPerspective(im,warp,size,flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE)
       cv2.imwrite(str(tex/name),out,[cv2.IMWRITE_JPEG_QUALITY,94])
    crop('billboard_main.jpg',[(194,152),(501,17),(502,261),(194,258)],(1024,600))
    crop('billboard_tower.jpg',[(63,438),(185,350),(185,811),(16,867)],(420,800))
    crop('pershing_sign.jpg',[(584,394),(884,434),(884,469),(584,450)],(900,210))
    crop('medallion.jpg',[(654,587),(794,581),(796,641),(652,646)],(512,240))
    crop('exchange.jpg',[(395,703),(559,713),(559,779),(395,769)],(512,220))
    crop('ellys.jpg',[(559,707),(739,709),(739,778),(559,776)],(512,220))
    crop('oliver.jpg',[(739,705),(968,727),(968,792),(739,776)],(512,220))
    crop('croisette.jpg',[(1305,832),(1487,828),(1492,887),(1304,896)],(512,220))
    # Subtle local plaster grain, removing shadows and signage before tiling.
    patch=im[680:730,1370:1420].astype(np.float32)/255
    avg=cv2.GaussianBlur(patch,(0,0),6.0).mean(axis=(0,1),keepdims=True)
    grain=patch-cv2.GaussianBlur(patch,(0,0),2.5)
    neutral=np.array([.79,.77,.73],dtype=np.float32).reshape((1,1,3))
    plaster=np.clip(neutral+np.clip(grain,-.012,.012)*.35+(avg-neutral)*.20,0,1)
    plaster=cv2.resize(np.uint8(plaster*255),(256,256),interpolation=cv2.INTER_CUBIC)
    cv2.imwrite(str(tex/'plaster.jpg'),plaster,[cv2.IMWRITE_JPEG_QUALITY,91])
if __name__=='__main__':prepare()
