"""Extract only annotated local reference patches, keeping original inputs intact."""
from pathlib import Path
import argparse,json,sys,shutil,hashlib
import cv2,numpy as np
sys.path.insert(0,str(Path(__file__).parent));from remaining_specs import SPECS
R=Path(__file__).resolve().parents[2];OUT=R/'assets/all_new_models_v23';ap=argparse.ArgumentParser();ap.add_argument('--key',required=True);a=ap.parse_args();s=json.loads(json.dumps(SPECS[a.key]));it=next(i for i in json.load(open(OUT/'inventaire.json'))['items'] if i['key']==a.key);d=OUT/a.key;d.mkdir(exist_ok=True);T=d/'textures';T.mkdir(exist_ok=True);im=cv2.imread(it['reference']);im=cv2.resize(im,tuple(s['image_size']),interpolation=cv2.INTER_AREA);cv2.imwrite(str(d/'reference.png'),im);overlay=im.copy()
s.update(source=it['primary'],source_sha256=it['sha256'],reference=it['reference'],reference_sha256=hashlib.sha256(Path(it['reference']).read_bytes()).hexdigest(),glb=Path(it['primary']).name)
if a.key=='hotel_suisse_v3':
 c=json.load(open(R/'assets/all_new_models/hotel_suisse_v3/hotel_suisse/camera_reference.json'));loc=np.array(c['loc']);rot=np.array(c['rot']);measurements=json.load(open(Path(__file__).parent/'measurements/source_meshes.json'))[a.key];glass=next(o for o in measurements if o['name']=='Vitrages')
 for comp in glass['components']:
  lo,hi=comp['lo'],comp['hi']
  if abs(lo[1]-2.16)>.01 or abs(hi[1]-2.16)>.01 or lo[2]<8 or hi[0]-lo[0]<1:continue
  pts=np.array([(lo[0],2.03,hi[2]),(hi[0],2.03,hi[2]),(hi[0],2.03,lo[2]),(lo[0],2.03,lo[2])]);v=(pts-loc)@rot;q=np.stack([c['width']/2+c['f']*v[:,0]/-v[:,2],c.get('principal_y',c['height']/2)-c['f']*v[:,1]/-v[:,2]],axis=1).tolist()
  s['patches'].append(dict(name='loggia_%02d'%len(s['patches']),group='Vitrages',axis=0,fixed=2.16,bounds=[lo[0],hi[0],lo[2],hi[2]],quad=q))
 assert len(s['patches'])==45,len(s['patches'])
if 'preview_camera' in s:
 shutil.copy2(Path(__file__).parent/'measurements'/(a.key+'_camera.json'),d/'measurement_camera.json')
for p in s['patches']+s.get('hi_panels',[]):
 q=np.float32(p['quad']);ww=max(np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[2]-q[3]));hh=max(np.linalg.norm(q[3]-q[0]),np.linalg.norm(q[2]-q[1]));w=max(64,min(2048,int(ww*2)));h=max(64,min(1024,int(hh*2)));M=cv2.getPerspectiveTransform(q,np.float32([(0,0),(w-1,0),(w-1,h-1),(0,h-1)]));img=cv2.warpPerspective(im,M,(w,h),flags=cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE);
 if a.key=='hotel_suisse_v3':
  # The front balcony rail and foreground wing obscure parts of the room
  # windows. Keep the largest unobstructed blue/dark glass rectangle only;
  # do not paint a second balcony or a red banner onto the back glazing.
  bgr=img.astype('float32');val=bgr.max(axis=2);mask=(val<155)&(bgr[:,:,0]>bgr[:,:,2]*1.06)&(bgr[:,:,1]>bgr[:,:,2]*.85)
  mask=cv2.morphologyEx(mask.astype('uint8'),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
  heights=np.zeros(w,dtype=int);best=(0,0,0,0,0)
  for yy in range(max(1,int(h*.65))):
   heights=(heights+1)*mask[yy];stack=[]
   for xx in range(w+1):
    ht=int(heights[xx]) if xx<w else 0;start=xx
    while stack and stack[-1][1]>ht:
     left,hh0=stack.pop();area=(xx-left)*hh0
     if area>best[0]:best=(area,left,yy-hh0+1,xx,yy+1)
     start=left
    stack.append((start,ht))
  area,left,top,right,bottom=best
  if right-left>=12 and bottom-top>=8 and area>=80:
   p['clean_glass_rectangle']=[left,top,right,bottom];img=cv2.resize(img[top:bottom,left:right],(w,h),interpolation=cv2.INTER_CUBIC)
  else:
   p['occluded_glazing_inferred']=True
   # Reference-derived neutral glazing, retaining no occluding facade detail.
   clean=cv2.imread(str(T/'loggia_00.jpg'))
   if clean is None:clean=np.full((64,64,3),(72,62,47),np.uint8)
   img=cv2.resize(clean,(w,h),interpolation=cv2.INTER_CUBIC)
 cv2.imwrite(str(T/(p['name']+'.jpg')),img,[cv2.IMWRITE_JPEG_QUALITY,96]);p['texture']='textures/'+p['name']+'.jpg';p['texture_size']=[w,h]
 cv2.polylines(overlay,[q.astype('int32')],True,(0,80,230),2);cv2.putText(overlay,p['name'],tuple(q[0].astype('int32')),cv2.FONT_HERSHEY_SIMPLEX,.3,(0,0,190),1)
 if p.get('relief'):
  hsv=cv2.cvtColor(img,cv2.COLOR_BGR2HSV);mask=(cv2.inRange(hsv,np.array([10,60,125]),np.array([42,255,255])) if p['relief']=='gold' else cv2.inRange(hsv,np.array([0,0,190]),np.array([179,90,255])));cs,hi=cv2.findContours(mask,cv2.RETR_CCOMP,cv2.CHAIN_APPROX_SIMPLE);contours=[]
  if hi is not None:
   for ci,c in enumerate(cs):
    if cv2.contourArea(c)<5:continue
    z=cv2.approxPolyDP(c,.8,True)[:,0,:];contours.append(dict(points=[[float(x)/(w-1),1-float(y)/(h-1)] for x,y in z],hole=bool(hi[0,ci,3]>=0)))
  p['relief_contours']=contours
  if p.get('glyph_only'):
   rgba=cv2.cvtColor(img,cv2.COLOR_BGR2BGRA);rgba[:,:,3]=mask;cv2.imwrite(str(T/(p['name']+'.png')),rgba);p['texture']='textures/'+p['name']+'.png'
cv2.imwrite(str(d/'releve_ouvertures.jpg'),overlay,[cv2.IMWRITE_JPEG_QUALITY,94])
if a.key=='commercial_orange':
 bt=d/'base/textures';bt.mkdir(parents=True,exist_ok=True);cv2.imwrite(str(bt/'glass_upper.jpg'),im[389:482,560:770]);cv2.imwrite(str(bt/'glass_shop.jpg'),im[641:760,1125:1199])
(d/'facade_annotations.json').write_text(json.dumps(s,indent=2,ensure_ascii=False)+'\n');print(a.key,len(s['patches']),len(s.get('hi_panels',[])))
