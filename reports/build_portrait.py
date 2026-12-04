from portrait_glb import *
import math
folder=out/'visage_reference'
folder.mkdir(exist_ok=True)
sheet=np.asarray(Image.open(out/'planche_reference.png').convert('RGB'))
front=sheet[645:1000,80:350]
rear=sheet[665:976,715:964]
side=sheet[:110,520:640]
# Measured silhouette widths and front/back depths, from crown to neck.
level=np.array([9,13,22,38,61,83,106,129,148,165,184,204,224,242,262,278,293,305,314,324,338])
fw=np.array([1,22,46,66,85,96,101,103,103,102,100,98,93,89,82,72,58,43,23,30,57])
rw=np.array([1,19,44,65,83,95,101,103,102,100,96,94,88,82,75,71,67,65,64,62,60])
fd=np.array([0,24,49,70,88,101,110,115,113,107,111,113,109,108,113,113,111,106,100,81,68])
bd=np.array([0,29,53,79,99,114,124,129,130,127,122,116,106,95,84,76,71,70,68,66,67])
def interp(v,table):return np.interp(v,level,table)
def shape(v,t):
 s=np.sin(t);c=np.cos(t);cx=np.clip(c,0,1)
 half=interp(v,rw)+(interp(v,fw)-interp(v,rw))*cx
 ear=15*np.exp(-((v-194)/32)**4)*np.exp(-((abs(t)-1.44)/.28)**2)
 x=(half+ear)*s
 z=np.where(c>=0,interp(v,fd),interp(v,bd))*c
 def hill(px,py,wx,wy):return np.exp(-((x-px)/wx)**2-((v-py)/wy)**2)
 z+=cx**2*(23*hill(0,193,21,15)+15*hill(0,168,12,39)+9*hill(0,228,34,11)-8*(hill(47,148,22,14)+hill(-47,148,22,14)))
 return x,z
# Build a continuous cylindrical atlas from registered front, profile and rear portraits.
rows,cols=768,1536
v,t=np.meshgrid(np.linspace(9,338,rows),np.linspace(-np.pi,np.pi,cols),indexing='ij')
x,z=shape(v,t);ang=abs(t)
def sample(img,xx,yy):
 return cv2.remap(img,xx.astype('f'),yy.astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(float)
center=np.interp(v, [9,100,200,270,314,338],[132,132,134,136,135,134])
# Constrain texture samples within the inked silhouette even at extreme angles.
width=np.interp(v,level,fw)
xc=np.minimum(abs(x),np.maximum(1,width-2)+15*np.exp(-((v-194)/34)**4))*np.sign(x)
face=sample(front,center+xc,np.maximum(v,13))
ry=np.interp(v,[9,61,129,165,204,242,278,314,338],[16,52,105,143,175,208,235,255,269])
rwidth=np.interp(ry,[16,22,34,54,78,105,140,175,208,235,269],[2,24,49,67,78,85,86,88,75,71,70])
back=sample(rear,124-rwidth*np.sin(t)*.95,ry)
sy=np.interp(v,[9,83,129,148,193,230,270,305,338],[9,27,42,45,59,68,78,89,94])
sx=73-z*.365
profile=sample(side,np.clip(sx,19,99),sy)
def fade(a,b): 
 h=np.clip((ang-a)/(b-a),0,1);return (h*h*(3-2*h))[...,None]
mix=fade(.99,1.30); paint=face*(1-mix)+profile*mix
mix=fade(1.83,2.38);paint=paint*(1-mix)+back*mix
# Unified crown cap at the pole.
cap=np.clip((v-10)/13,0,1)[...,None];paint=paint*cap+np.array([180,118,78])*(1-cap)
atlas=Image.fromarray(np.uint8(np.clip(paint,0,255))); bio=io.BytesIO();atlas.save(bio,format='JPEG',quality=96,subsampling=0)
def view(data,target=None):
 buf.extend(bytes(-len(buf)%4));o=len(buf);buf.extend(data);d={'buffer':0,'byteOffset':o,'byteLength':len(data)}
 if target:d['target']=target
 j['bufferViews'].append(d);return len(j['bufferViews'])-1
def acc(a,ctype,kind,target,bounds=False):
 d={'bufferView':view(a.tobytes(),target),'componentType':ctype,'count':len(a),'type':kind}
 if bounds:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 j['accessors'].append(d);return len(j['accessors'])-1
prim=j['meshes'][0]['primitives'][0]
# Fit the head in the scanned resting orientation. Original skin weights and clips remain on the body.
keep=pos[idx,1].mean(1)<1.548
prim['indices']=acc(idx[keep].astype('<u2').ravel(),5123,'SCALAR',34963)
V,T=np.meshgrid(np.linspace(9,338,103),np.linspace(-np.pi,np.pi,145),indexing='ij')
X,Z=shape(V,T); yaw=-.43
X*=.00078;Z*=.00078
P=np.stack([-.018+X*np.cos(yaw)+Z*np.sin(yaw),1.807-(V-9)*.00076,.038-X*np.sin(yaw)+Z*np.cos(yaw)],axis=-1)
# Close the underside inside the neck.
P[-1,:,0]=-.012+.058*np.sin(T[-1]);P[-1,:,2]=.010+.063*np.cos(T[-1]);P[-1,:,1]=1.551
P[0]=[-.018,1.807,.038]
N=np.cross(np.gradient(P,axis=0),np.gradient(P,axis=1));N/=np.maximum(np.linalg.norm(N,axis=2,keepdims=True),1e-10);N[0]=[0,1,0];N[:,-1]=N[:,0]
F=[]; stride=T.shape[1]
for r in range(V.shape[0]-1):
 for c in range(stride-1):
  a=r*stride+c;F.extend([a,a+stride,a+1,a+1,a+stride,a+stride+1])
P=P.reshape(-1,3).astype('<f4');N=N.reshape(-1,3).astype('<f4')
UV=np.stack([(T+np.pi)/(2*np.pi),(V-9)/329],-1).reshape(-1,2).astype('<f4')
J=np.zeros((len(P),4),'u1');J[:,0]=4;J[:,1]=3
W=np.zeros((len(P),4),'<f4');W[:,0]=np.clip((P[:,1]-1.55)/.047,0,1);W[:,1]=1-W[:,0]
# Join the scanned neck boundary to the new head, using identical boundary vertices and skinning.
weld=np.unique(np.round(pos,5),axis=0,return_inverse=True)[1]
def edges(faces):
 result={}
 for a,b,c in faces:
  for i,k in ((a,b),(b,c),(c,a)):result[tuple(sorted((weld[i],weld[k])))]=(i,k)
 return result
body_edges=edges(idx[keep]); gone_edges=edges(idx[~keep])
rim=[body_edges[key] for key in body_edges.keys() & gone_edges.keys()]
ring_start=len(P)-stride
# Lift and enlarge the base of the new head so the connecting neck tapers naturally.
for k,t0 in enumerate(T[-1]):
 P[ring_start+k]=[-.014+.061*np.sin(t0+yaw),1.566,.013+.065*np.cos(t0+yaw)]
def angle(point):
 return (np.arctan2(point[0]+.014,point[2]-.013)-yaw+np.pi)%(2*np.pi)-np.pi
# Follow the exact rest-pose contour and shading of the scanned neck.
rim_ids=np.unique(np.array(rim).ravel())
# Level the irregular triangle cut to a single skin-weighted cross-section.
boundary=np.isin(weld,weld[rim_ids])
edge_angle=np.arctan2(pos[boundary,0]+.014,pos[boundary,2]-.013)
pos[boundary,0]=-.014+.070*np.sin(edge_angle)
pos[boundary,2]=.013+.069*np.cos(edge_angle)
pos[boundary,1]=1.551
joints[boundary]=[3,4,0,0];weights[boundary]=[.8,.2,0,0]
norm[boundary]=np.stack([np.sin(edge_angle),np.zeros_like(edge_angle),np.cos(edge_angle)],-1)
for semantic,array,ct,kind in [('POSITION',pos,5126,'VEC3'),('NORMAL',norm,5126,'VEC3'),('JOINTS_0',joints,5121,'VEC4'),('WEIGHTS_0',weights,5126,'VEC4')]:
 prim['attributes'][semantic]=acc(array,ct,kind,34962,semantic=='POSITION')
rim_theta=np.array([angle(pos[q]) for q in rim_ids]); sorted_ids=np.argsort(rim_theta)
def around(values,theta):
 return np.stack([np.interp(theta,rim_theta[sorted_ids],v[sorted_ids],period=2*np.pi) for v in values.T],-1)
bottom=around(pos[rim_ids],T[-1])
bottom_norm=around(norm[rim_ids],T[-1])
start=np.searchsorted(V[:,0],308)
for row in range(start,len(V)):
 h=(row-start)/(len(V)-1-start)
 start_points=P[(start-1)*stride:start*stride]
 bottom_target=bottom.copy();bottom_target[:,1]+=.0004
 P[row*stride:(row+1)*stride]=start_points*(1-h)+bottom_target*h
 N[row*stride:(row+1)*stride]=(1-h)*N[(start-1)*stride:start*stride]+h*bottom_norm
# Match all original shoulder, neck and head bone influences along the join.
dense=np.zeros((len(rim_ids),len(j['skins'][0]['joints'])))
for slot in range(4):np.add.at(dense,(np.arange(len(rim_ids)),joints[rim_ids,slot]),weights[rim_ids,slot])
base_skin=around(dense,T[-1])
W[:start*stride]=[1,0,0,0]
grid=P.reshape(V.shape+(3,))
geom=np.cross(np.gradient(grid,axis=0),np.gradient(grid,axis=1));geom/=np.maximum(np.linalg.norm(geom,axis=2,keepdims=True),1e-10)
N[(start-1)*stride:]=geom.reshape(-1,3)[(start-1)*stride:]
N[-stride:]=bottom_norm
for row in range(start,len(V)):
 h=(row-start)/(len(V)-1-start)
 skin=base_skin*h;skin[:,4]+=1-h
 strongest=np.argsort(skin,axis=1)[:,-4:]
 active=np.take_along_axis(skin,strongest,axis=1)
 J[row*stride:(row+1)*stride]=strongest
 W[row*stride:(row+1)*stride]=active/active.sum(axis=1,keepdims=True)
# Finish the transition using actual colours sampled around the body's neck rim.
texid=j['materials'][0]['pbrMetallicRoughness']['baseColorTexture']['index']
bv=j['bufferViews'][j['images'][j['textures'][texid]['source']]['bufferView']]
body_tex=np.asarray(Image.open(io.BytesIO(buf[bv['byteOffset']:bv['byteOffset']+bv['byteLength']])).convert('RGB'))
rim_col=body_tex[(uv[rim_ids,1]*len(body_tex)).astype(int)%len(body_tex),(uv[rim_ids,0]*body_tex.shape[1]).astype(int)%body_tex.shape[1]]
neckcol=around(rim_col,t[-1]);neckcol[:]=[228,167,137]
neckblend=np.clip((v-309)/27,0,1)[...,None]
paint=paint*(1-neckblend)+neckcol[None,:,:]*neckblend
bio=io.BytesIO();Image.fromarray(np.uint8(np.clip(paint,0,255))).save(bio,format='JPEG',quality=96,subsampling=0)
j['images'].append({'bufferView':view(bio.getvalue()),'mimeType':'image/jpeg','name':'Portrait fourni, trois vues'})
j['textures'].append({'source':len(j['images'])-1})
j['materials'].append({'name':'Portrait du joueur','doubleSided':True,'pbrMetallicRoughness':{'baseColorTexture':{'index':len(j['textures'])-1},'metallicFactor':0,'roughnessFactor':.91}})
extra_p=[];extra_n=[];extra_j=[];extra_w=[];extra_uv=[]
for i,k in rim:
 angles=np.array([angle(pos[i]),angle(pos[k])])
 a,b=np.rint((angles+np.pi)/(2*np.pi)*(stride-1)).astype(int)
 if b-a>stride//2:b-=stride-1
 if a-b>stride//2:b+=stride-1
 first=len(P)+len(extra_p)
 for q in (i,k):
  extra_p.append(pos[q]);extra_n.append(norm[q]);extra_j.append(joints[q]);extra_w.append(weights[q]);extra_uv.append([(angle(pos[q])+np.pi)/(2*np.pi),1])
 rail=[ring_start+h%(stride-1) for h in range(a,b+(1 if b>=a else -1),1 if b>=a else -1)]
 F.extend([first+1,first,rail[0]])
 for m,n in zip(rail,rail[1:]):F.extend([first+1,m,n])
P=np.vstack((P,extra_p)).astype('<f4');N=np.vstack((N,extra_n)).astype('<f4');J=np.vstack((J,extra_j)).astype('u1');W=np.vstack((W,extra_w)).astype('<f4');UV=np.vstack((UV,extra_uv)).astype('<f4')
attrs={k:acc(a,ct,kind,34962,k=='POSITION') for k,a,ct,kind in [('POSITION',P,5126,'VEC3'),('NORMAL',N,5126,'VEC3'),('TEXCOORD_0',UV,5126,'VEC2'),('JOINTS_0',J,5121,'VEC4'),('WEIGHTS_0',W,5126,'VEC4')]}
j['meshes'][0]['primitives'].append({'attributes':attrs,'indices':acc(np.array(F,'<u2'),5123,'SCALAR',34963),'material':len(j['materials'])-1})
buf.extend(bytes(-len(buf)%4));j['buffers'][0]['byteLength']=len(buf);js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
(folder/'morocco_portrait.glb').write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
