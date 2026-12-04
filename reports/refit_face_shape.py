"""Refit the existing head surface. Only vertex positions and normals are replaced."""
import json, struct
from pathlib import Path
import numpy as np

from scipy.interpolate import PchipInterpolator

root=Path('resultats_codex/personnage_reference_match_20261203/visage_reference')
dest=root/'forme_v2'
dest.mkdir(exist_ok=True)
data=bytearray((root/'morocco_portrait.glb').read_bytes())
length=struct.unpack_from('<I',data,12)[0]
doc=json.loads(data[20:20+length]); offset=28+length
def array(prim,name):
    a=doc['accessors'][prim['attributes'][name]]
    v=doc['bufferViews'][a['bufferView']]
    return np.frombuffer(data,'<f4',a['count']*3,offset+v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,3)
body,head=doc['meshes'][0]['primitives']
raw=array(head,'POSITION'); normals=array(head,'NORMAL')
rows,cols=103,145
grid=raw[:rows*cols].reshape(rows,cols,3)
v,t=np.meshgrid(np.linspace(9,338,rows),np.linspace(-np.pi,np.pi,cols),indexing='ij')
yaw=-.43
s,c=np.sin(t),np.cos(t)
def section(knots,values):
    return PchipInterpolator(knots,values)(v.clip(knots[0],knots[-1]))
def bell(q,center,width):return np.exp(-((q-center)/width)**2)
def hill(x,v,cx,cy,wx,wy):return bell(x,cx,wx)*bell(v,cy,wy)
# From the front portrait the dome is round through the temples. The jaw stays wide
# below the cheek and turns upward towards the ears in the oblique portrait.
knots=[9,20,45,75,105,135,165,190,219,247,270,292,308]
width=section(knots,[0,45,75,94,101,103,103,102,100,94,87,74,55])
front=section(knots,[0,53,85,104,113,115,111,111,108,108,110,110,105])
back=section(knots,[0,58,98,124,138,143,141,136,127,116,100,82,70])
# Ellipsoidal cap has a horizontal tangent at the apex.
blend=np.clip((61-v)/35,0,1)
cap=np.sqrt(np.maximum(0,1-((v-118)/109)**2))
width=(1-blend)*width+blend*103*cap
front=(1-blend)*front+blend*117*cap
back=(1-blend)*back+blend*142*cap
ear=bell(abs(t),1.43,.21)*np.exp(-((v-193)/30)**4)
x=(width+12*ear)*s
z=np.where(c>=0,front,back)*c
anterior=np.maximum(c,0)**1.5
relief=(22*hill(x,v,0,190,18,14)+16*hill(x,v,0,168,12,34)
       +6*hill(abs(x),v,15,194,10,9)-5*hill(x,v,0,206,21,6)
       +9*hill(x,v,0,227,34,11)+5*hill(x,v,0,240,26,8)
       -5*hill(x,v,0,255,28,8)+5*hill(x,v,0,283,34,17)
       -8*hill(abs(x),v,46,148,19,12)+6*hill(abs(x),v,46,131,21,10)
       +11*hill(abs(x),v,67,180,22,22)-6*hill(abs(x),v,69,226,17,26))
z+=anterior*relief
z-=9*ear
# The side of the mandible is higher than the chin, especially behind its angle.
rise=(1-np.maximum(c,0)**2.4)*section([9,180,217,247,275,296,308],[0,0,4,11,21,35,48])
y=1.807-(v-9-rise)*.00076
def placed(x,y,z):
    return np.stack([-.018+.00078*(x*np.cos(yaw)+z*np.sin(yaw)),y,.038+.00078*(-x*np.sin(yaw)+z*np.cos(yaw))],axis=-1)
form=placed(x,y,z)
# Preserve the exact common neck ring on both meshes and narrow the upper neck.
def narrow_neck(points):
    h=np.clip((points[:,1]-1.51)/.041,0,1)
    amount=.11*h*h*(3-2*h)
    points[:,0]-=(points[:,0]+.014)*amount
    points[:,2]-=(points[:,2]-.013)*amount+.011*h
bp=array(body,'POSITION')
narrow_neck(bp)
narrow_neck(raw[rows*cols:])
base=grid[-1].copy();narrow_neck(base)
# Transition below the jaw independently at each meridian. The chin turns
# underneath the face, whereas the nape runs gradually into the neck.
for column,angle in enumerate(t[0]):
    forward=max(0,np.cos(angle))
    rearward=max(0,-np.cos(angle))
    start=np.searchsorted(v[:,0],253+46*forward**2-27*rearward)
    initial=form[start,column].copy()
    tangent=(initial-form[start-1,column])*(rows-1-start)
    final=base[column]
    end_tangent=np.array([0,(final[1]-initial[1])*.86,0])
    lateral_scale=.55+.40*rearward
    tangent[[0,2]]*=lateral_scale
    for row in range(start+1,rows):
        h=(row-start)/(rows-1-start)
        h=h**(1.0+.85*(1-forward**2))
        h2=h*h;h3=h2*h
        form[row,column]=(2*h3-3*h2+1)*initial+(h3-2*h2+h)*tangent+(-2*h3+3*h2)*final+(h3-h2)*end_tangent
        # The submental fold brings the throat back behind the point of the chin.
        inset=.024*forward**2*np.sin(np.pi*h)**2
        form[row,column,0]-=np.sin(yaw)*inset
        form[row,column,2]-=np.cos(yaw)*inset
form[-1]=base
grid[:]=form
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
# Poles and UV seams share the same tangents as the adjacent section.
dr=np.gradient(form,axis=0);dt=np.gradient(form,axis=1)
dt[:,0]=dt[:,-1]=(form[:,1]-form[:,-2])*.5
n=unit(np.cross(dr,dt))
n[0]=[0,1,0];n[-1]=normals[:rows*cols].reshape(rows,cols,3)[-1].copy()
normals[:rows*cols]=n.reshape(-1,3)
for prim in [body,head]:
    a=doc['accessors'][prim['attributes']['POSITION']]
    pts=array(prim,'POSITION');a.update(min=pts.min(0).tolist(),max=pts.max(0).tolist())
js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
tail=data[20+length:];(dest/'morocco_visage_v2.glb').write_bytes(struct.pack('<4sII',b'glTF',2,20+len(js)+len(tail))+struct.pack('<I4s',len(js),b'JSON')+js+tail)
