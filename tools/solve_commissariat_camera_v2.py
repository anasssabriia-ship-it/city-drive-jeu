"""Calibrate an orthographic Blender camera for the source commissariat view."""
import json,sys,math
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation
W,H=2752,1536
POINTS={
 'front_top_left':((0,0,7.2),(464,530)),
 'front_top_right':((20,0,7.2),(1890,500)),
 'front_base_left':((0,0,0),(490,1160)),
 'front_base_right':((20,0,0),(1900,1060)),
 'right_top_back':((20,12,6.3),(2420,580)),
 'right_base_back':((20,12,0),(2490,1055)),
}
names=list(POINTS);X=np.array([POINTS[n][0] for n in names],float);U=np.array([POINTS[n][1] for n in names],float)
def project(p):
 loc,rv,scale=p[:3],p[3:6],p[6];R=Rotation.from_rotvec(rv).as_matrix();c=(X-loc)@R
 return np.stack([W/2+c[:,0]*W/scale,H/2-c[:,1]*W/scale],1)
def pixel_residual(p):return (project(p)-U).ravel()
def residual(p):
 # Prevent the orthographic fit from collapsing to a nearly horizontal view.
 R=Rotation.from_rotvec(p[3:6]).as_matrix()
 pitch_prior=(R[2,2]-math.sin(math.radians(8.0)))*300.0
 return np.r_[pixel_residual(p),pitch_prior]
loc=np.array([30.,-38.,12.]);target=np.array([10.,4.,3.]);fwd=(target-loc);fwd/=np.linalg.norm(fwd);right=np.cross(fwd,[0,0,1]);right/=np.linalg.norm(right);up=np.cross(right,fwd);R0=np.stack([right,up,-fwd],1)
p0=np.r_[loc,Rotation.from_matrix(R0).as_rotvec(),40.]
lo=np.array([-50.,-100.,-20.,-math.pi,-math.pi,-math.pi,15.]);hi=np.array([100.,-1.,80.,math.pi,math.pi,math.pi,100.])
sol=least_squares(residual,p0,bounds=(lo,hi),loss='soft_l1',f_scale=25,max_nfev=5000)
err=np.linalg.norm(pixel_residual(sol.x).reshape(-1,2),axis=1)
for n,e in zip(names,err):print(f'{n:20s}{e:8.1f}px')
print('rms',round(float(np.sqrt((err**2).mean())),1),'loc',sol.x[:3].round(2),'ortho width',round(float(sol.x[6]),2))
R=Rotation.from_rotvec(sol.x[3:6]).as_matrix();out=sys.argv[1] if len(sys.argv)>1 else 'assets/image_models_20261025/rebuild_commissariat/camera.json'
with open(out,'w') as f:json.dump({'loc':sol.x[:3].tolist(),'rot':R.tolist(),'ortho_width':float(sol.x[6]),'rms':float(np.sqrt((err**2).mean())),'references':{n:{'world':POINTS[n][0],'pixel':POINTS[n][1],'residual':float(e)} for n,e in zip(names,err)}},f,indent=2)
print('WROTE',out)
