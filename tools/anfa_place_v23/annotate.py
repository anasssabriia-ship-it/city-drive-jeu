from pathlib import Path
import cv2,numpy as np,json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/all_new_models_v23/anfa_place';OUT.mkdir(parents=True,exist_ok=True)
im=cv2.imread(str(ROOT/'assets/all_new_models/anfa_place/reference.png'));quad=np.float32([[570,47],[1454,80],[1454,168],[570,157]]);M=cv2.getPerspectiveTransform(quad,np.float32([[0,0],[2048,0],[2048,300],[0,300]]));plane=cv2.warpPerspective(im,M,(2048,300));b,g,r=cv2.split(plane.astype('float32'))
brown=(r>g*1.12)&(r>b*1.32)&(r>80);score=np.mean(brown[70:230],axis=0);mask=(score>.45).astype('uint8')*255;mask=cv2.morphologyEx(mask.reshape(1,-1),cv2.MORPH_CLOSE,np.ones((1,7),np.uint8)).ravel()>0
runs=[];start=None
for i,val in enumerate(~mask):
 if val and start is None:start=i
 if start is not None and (not val or i==2047):
  end=i if not val else i+1
  if end-start>=24:runs.append([start+2,end-2])
  start=None
# Front glass has measured unequal spans; retain at least 0.3 m at each masonry jamb.
intervals=[[31+98.5*a/2048,31+98.5*c/2048] for a,c in runs]
(OUT/'facade_annotations.json').write_text(json.dumps(dict(reference_plane=quad.tolist(),working_size=[2048,300],detection='ochre masonry column mask; visually reviewed overlay',pixel_ranges=runs,world_ranges=intervals),indent=2)+'\n')
for a,c in runs:cv2.rectangle(plane,(a,60),(c,287),(0,220,40),2)
cv2.imwrite(str(OUT/'releve_ouvertures.jpg'),plane);print(len(runs),'front bays',intervals)
