"""Build the separate glasses and pinnae and sculpt the nose into the head."""
import io,json,struct
from pathlib import Path
import cv2,numpy as np
from PIL import Image,ImageDraw
from scipy.interpolate import CubicSpline, LinearNDInterpolator
root=Path('resultats_codex/personnage_reference_match_20261203/visage_reference')
out=root/'forme_v2'
src=(out/'morocco_visage_v2.glb').read_bytes()
length=struct.unpack_from('<I',src,12)[0];doc=json.loads(src[20:20+length]);buf=bytearray(src[28+length:])
body,head=doc['meshes'][0]['primitives']; material=doc['materials'][head['material']]
def accessor(i):
 a=doc['accessors'][i];b=doc['bufferViews'][a['bufferView']]
 return np.frombuffer(buf,{5126:'<f4',5121:'u1',5123:'<u2'}[a['componentType']],a['count']*{'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1}[a['type']],b.get('byteOffset',0)).copy()
def replace(i,a):
 b=doc['bufferViews'][doc['accessors'][i]['bufferView']];o=b.get('byteOffset',0);buf[o:o+b['byteLength']]=a.astype('<f4').tobytes()
def view(payload,target=None):
 buf.extend(bytes(-len(buf)%4));o=len(buf);buf.extend(payload);v={'buffer':0,'byteOffset':o,'byteLength':len(payload)}
 if target:v['target']=target
 doc['bufferViews'].append(v);return len(doc['bufferViews'])-1
def acc(a,ct,typ,tar):
 d={'bufferView':view(a.tobytes(),tar),'componentType':ct,'count':len(a),'type':typ}
 if typ=='VEC3':d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
 doc['accessors'].append(d);return len(doc['accessors'])-1
def picture(im,label):
 stream=io.BytesIO();Image.fromarray(np.uint8(im)).save(stream,format='JPEG',quality=97,subsampling=0)
 doc['images'].append({'bufferView':view(stream.getvalue()),'mimeType':'image/jpeg','name':label});doc['textures'].append({'source':len(doc['images'])-1});return len(doc['textures'])-1
def mat(name,pbr,**opts):
 doc['materials'].append({'name':name,'pbrMetallicRoughness':pbr,'doubleSided':True,**opts});return len(doc['materials'])-1
def unit(a):return a/np.maximum(np.linalg.norm(a,axis=-1,keepdims=True),1e-12)
def mesh(name,points,faces,normals,mid,uv=None):
 p=np.asarray(points,'<f4').reshape(-1,3)
 j=np.zeros((len(p),4),'u1');j[:,0]=4;w=np.zeros((len(p),4),'<f4');w[:,0]=1
 attrs={k:acc(a,ct,typ,34962) for k,a,ct,typ in [('POSITION',p,5126,'VEC3'),('NORMAL',np.asarray(normals,'<f4').reshape(-1,3),5126,'VEC3'),('JOINTS_0',j,5121,'VEC4'),('WEIGHTS_0',w,5126,'VEC4')]}
 if uv is not None:attrs['TEXCOORD_0']=acc(np.asarray(uv,'<f4').reshape(-1,2),5126,'VEC2',34962)
 doc['meshes'][0]['primitives'].append({'attributes':attrs,'material':mid,'indices':acc(np.asarray(faces,'<u2').ravel(),5123,'SCALAR',34963),'extras':{'name':name}})
yaw=-.43
def world(x,y,z):
 x,y,z=np.broadcast_arrays(x,y,z)
 return np.stack([-.018+.00078*(x*np.cos(yaw)+z*np.sin(yaw)),1.807-(y-9)*.00076,.038+.00078*(-x*np.sin(yaw)+z*np.cos(yaw))],-1)
def local(p):
 x=(p[...,0]+.018)/.00078;z=(p[...,2]-.038)/.00078
 return np.stack([x*np.cos(yaw)-z*np.sin(yaw),9+(1.807-p[...,1])/.00076,x*np.sin(yaw)+z*np.cos(yaw)],-1)
ai=head['attributes']['POSITION'];ni=head['attributes']['NORMAL']
p=accessor(ai).reshape(-1,3);n=accessor(ni).reshape(-1,3)
grid=p[:103*145].reshape(103,145,3);coords=local(grid);x,y,z=coords.transpose(2,0,1)
def gauss(x,c,w):return np.exp(-((x-c)/w)**2)
def hill(x,y,a,b,w,h):return gauss(x,a,w)*gauss(y,b,h)
nose=(-4*hill(x,y,0,190,17,14)+9*hill(abs(x),y,15,197,8,7)-10*hill(abs(x),y,13,201,4.7,3.8)+5*hill(x,y,0,201,5,6)-4*hill(abs(x),y,22,195,4,10)+3*hill(x,y,0,162,9,24))
coords[...,2]+=nose*(np.cos(np.linspace(-np.pi,np.pi,145))[None,:]>.6)
# Lower the painted-ear surface underneath the sculpted pinna.
coords[...,0]-=np.sign(x)*8*gauss(abs(np.linspace(-np.pi,np.pi,145))[None,:],1.46,.30)*gauss(y,188,42)
grid[:]=world(*coords.transpose(2,0,1));newnorm=unit(np.cross(np.gradient(grid,axis=0),np.gradient(grid,axis=1)))
n[1*145:100*145]=newnorm[1:100].reshape(-1,3);replace(ai,p);replace(ni,n)
# Erase the underlying painted frames and ear details where the new geometry sits.
tid=material['pbrMetallicRoughness']['baseColorTexture']['index'];img=doc['images'][doc['textures'][tid]['source']];bv=doc['bufferViews'][img['bufferView']]
atlas=np.array(Image.open(io.BytesIO(buf[bv['byteOffset']:bv['byteOffset']+bv['byteLength']])).convert('RGB'))
H,W=atlas.shape[:2];v,t=np.meshgrid(np.linspace(9,338,H),np.linspace(-np.pi,np.pi,W),indexing='ij')
fw=np.interp(v,[9,83,106,129,148,165,184,204,224],[1,96,101,103,103,102,100,98,93])
rw=np.interp(v,[9,83,106,129,148,165,184,204,224],[1,95,101,103,102,100,96,94,88])
ang=abs(t);xc=(rw+(fw-rw)*np.maximum(0,np.cos(t))+15*np.exp(-((v-194)/32)**4)*gauss(ang,1.44,.28))*np.sin(t)+np.interp(v,[9,100,200,270],[132,132,134,136])
left=np.array([[39,146],[52,135],[78,131],[103,132],[117,139],[116,155],[109,173],[97,182],[71,185],[55,181],[47,169],[43,157]])
right=np.array([[143,138],[153,131],[176,127],[200,127],[214,132],[213,150],[207,167],[198,177],[175,180],[158,177],[148,166],[144,152]])
def spline(points,closed=True,n=80):
 q=np.array(points,float)
 if closed:q=np.vstack([q,q[0]])
 d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(q,axis=0),axis=1))]
 return CubicSpline(d,q,bc_type='periodic' if closed else 'natural')(np.linspace(0,d[-1],n,endpoint=not closed))
mask2=np.zeros((355,270),'u1')
for contour in (left,right):cv2.polylines(mask2,[np.rint(spline(contour)).astype('i')],True,255,14)
for line in [[(108,139),(138,138),(150,137)],[(26,158),(32,144),(50,139)],[(207,132),(222,134),(242,147)]]:cv2.polylines(mask2,[np.array(line)],False,255,13)
spect=cv2.remap(mask2,xc.astype('f'),v.astype('f'),cv2.INTER_NEAREST)>0
dark=(atlas.max(2)<134)
mask=(spect&(ang<1.38)&dark)|((ang>1.10)&(ang<1.96)&(v>120)&(v<168)&dark)
mask=cv2.dilate(np.uint8(mask),np.ones((5,5),'u1'))
# Remove green spill from the original profile crop at the nape.
rgb=atlas.astype(float)
spill=(ang>1.18)&(v>238)&(rgb[:,:,1]>rgb[:,:,0]*.89)&(rgb[:,:,2]<rgb[:,:,1]*1.07)
mask|=cv2.dilate(np.uint8(spill),np.ones((7,7),'u1'))
atlas=cv2.inpaint(atlas,mask,7,cv2.INPAINT_TELEA)
# Cover the old projected pinna with nearby temple and neck skin before placing the separate ear.
for sign in [-1,1]:
 a=t*sign
 mix=np.clip((a-1.10)/.18,0,1)*np.clip((2.12-a)/.19,0,1)*np.clip((v-137)/18,0,1)*np.clip((239-v)/17,0,1)
 col=cv2.GaussianBlur(atlas,(0,0),13,22)[:,int((2.25*sign+np.pi)/(2*np.pi)*(W-1)):][:,:1]
 atlas=np.uint8(atlas*(1-mix[...,None])+col*mix[...,None])
material['pbrMetallicRoughness']['baseColorTexture']['index']=picture(atlas,'Peau sous les accessoires')
black=mat('Acétate noir',{'baseColorFactor':[.010,.007,.006,1],'roughnessFactor':.28,'metallicFactor':.12})
glass=mat('Verres clairs',{'baseColorFactor':[.73,.85,.86,.075],'roughnessFactor':.12,'metallicFactor':.12},alphaMode='BLEND')
def tube(name,line,radii,loop=False):
 q=np.asarray(line);m=len(q);r=np.broadcast_to(radii,(m,));tan=unit(np.roll(q,-1,0)-np.roll(q,1,0)) if loop else unit(np.gradient(q,axis=0))
 ref=np.tile([0.,0.,1.],(m,1));ref[np.abs(tan[:,2])>.94]=[1,0,0]
 a=unit(np.cross(tan,ref));b=unit(np.cross(tan,a));ang=np.linspace(0,2*np.pi,12,endpoint=False)
 normal=a[:,None]*np.cos(ang)[None,:,None]+b[:,None]*np.sin(ang)[None,:,None]
 pts=q[:,None]+normal*r[:,None,None];f=[]
 for i in range(m if loop else m-1):
  for k in range(12):
   h=(i+1)%m;l=(k+1)%12;f.extend([i*12+k,i*12+l,h*12+k,i*12+l,h*12+l,h*12+k])
 mesh(name,pts,f,normal,black)
def glass_xyz(points):
 xx=points[:,0]-132; yy=points[:,1]
 return world(xx,yy,128-.0063*xx**2+(yy-145)*.025)
for c0,label in [(left,'droite'),(right,'gauche')]:
 q=spline(c0);ring=glass_xyz(q);tube('Cercle '+label,ring,.0018+.0016*gauss(q[:,1],133,11),True)
 pts=np.vstack([ring.mean(0),ring]);f=[[0,1+i,1+(i+1)%len(ring)] for i in range(len(ring))]
 mesh('Verre '+label,pts,f,np.tile([np.sin(yaw),0,np.cos(yaw)],(len(pts),1)),glass)
tube('Pont nasal',glass_xyz(spline([[115,140],[122,136],[133,136],[145,140]],False,30)),.0025)
for sign,xx,yy in [(-1,40,143),(1,213,134)]:
 start=xx-132
 path=spline([[start,yy,128-.0063*start**2],[sign*97,yy-1,65],[sign*103,yy,41],[sign*108,yy+4,17],[sign*110,yy+9,-4],[sign*109,yy+23,-18]],False,75)
 tube('Branche avec retour',world(*path.T),np.linspace(.0028,.0016,len(path)))
# Sculpted ears. Polar surface with a rolled helix, conchal bowl, antihelix and tragus.
earref=np.asarray(Image.open(root/'ref_trois_quarts.png').convert('RGB'))[132:212,205:250]
earmat=mat('Peau du pavillon',{'baseColorTexture':{'index':picture(earref,'Oreille du portrait')},'roughnessFactor':.88})
rr,aa=np.meshgrid(np.linspace(0,1,35),np.linspace(-np.pi,np.pi,81),indexing='ij')
u=rr*np.cos(aa);h=rr*np.sin(aa)
for sign in [-1,1]:
 forward=-u*24+h*3+9
 vertical=177+37*h
 helix=9*gauss(rr,.83,.11)
 ridge=7*np.exp(-((u-.17+.24*h)/.18)**2)*gauss(h,-.10,.59)
 tragus=7*hill(u,h,-.62,.09,.19,.26)
 bowl=-5*hill(u,h,-.09,.1,.38,.38)
 radial=104+helix*.77+ridge+tragus+bowl+3*(1-rr**2)-20*rr**8-5*h+10*u
 temporal=(coords[...,0]*sign>42)&(coords[...,1]>100)&(coords[...,1]<259)
 skin_radius=LinearNDInterpolator(coords[temporal][:,[1,2]],sign*coords[temporal][:,0],fill_value=98)(vertical,forward)
 # Keep the entire conchal floor in front of the temple; bury only the outer attachment.
 clearance=2.2-8*np.clip((rr-.91)/.09,0,1)
 radial=np.maximum(radial,skin_radius+clearance)
 pts=world(sign*radial,vertical,forward)
 nor=unit(np.cross(np.gradient(pts,axis=0),np.gradient(pts,axis=1)));want=np.array([np.cos(yaw)*sign,0,-np.sin(yaw)*sign]);nor*=np.where((nor*want).sum(2)<0,-1.,1.)[...,None];nor[0]=want
 faces=[]
 for i in range(len(rr)-1):
  for k in range(80):
   e=i*81+k;faces.extend([e,e+81,e+1,e+1,e+81,e+82])
 tri=np.array(faces).reshape(-1,3); flat=pts.reshape(-1,3); dots=(np.cross(flat[tri[:,1]]-flat[tri[:,0]],flat[tri[:,2]]-flat[tri[:,0]])*want).sum(1);tri[dots<0]=tri[dots<0,::-1]
 mesh('Pavillon anatomique',pts,tri,nor,earmat,np.stack([.51+.39*u-.055*h,.50+.42*h],-1))
buf.extend(bytes(-len(buf)%4));doc['buffers'][0]['byteLength']=len(buf);js=json.dumps(doc,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
(out/'morocco_visage_lunettes_3d.glb').write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
