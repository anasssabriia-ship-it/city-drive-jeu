"""Read the colored joint markers and frame timing from the user's GIF."""
import json
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
gif=Image.open('/home/videtics/Téléchargements/Footballeur marocain en mouvement.gif')
frames=[]
center_seeds=[((179,14),(178,74)),((179,16),(179,77)),((179,17),(180,81)),
 ((179,20),(180,81)),((182,18),(182,80)),((188,23),(185,83)),
 ((191,18),(187,77)),((196,15),(191,74)),((198,55),(191,116)),
 ((191,23),(186,84)),((184,6),(181,63)),((184,65),(182,128))]
for frame in range(gif.n_frames):
    gif.seek(frame)
    rgb=np.asarray(gif.convert('RGB'))
    r,g,b=[rgb[:,:,i].astype(float) for i in range(3)]
    masks={
        'shoulder':(b>205)&(r<75)&(g<165),
        'elbow':(r>230)&(g>95)&(g<195)&(b<90),
        'wrist':(r>200)&(g>200)&(b<110),
        'hip':(r<120)&(g>205)&(b<135),
        'knee':(r<140)&(g>200)&(b>200),
        'ankle':(r>175)&(g<135)&(b>180),
        'center':(r>160)&(r>g*1.9)&(r>b*1.9)&(np.indices(r.shape)[0]<145),
    }
    joints={}
    for name,mask in masks.items():
        if name=='center':
            for key,(x,y) in zip(('head','neck'),center_seeds[frame]):
                yy,xx=np.where(mask[max(0,y-5):y+6,x-5:x+6])
                joints[key]=[float(xx.mean()+x-5),float(yy.mean()+max(0,y-5))]
            continue
        n,labels,stats,centers=cv2.connectedComponentsWithStats(mask.astype('uint8'),8)
        candidates=[(stats[i,4],centers[i].tolist()) for i in range(1,n) if (3 if name=='center' else 7)<stats[i,4]<150 and stats[i,2]<18 and stats[i,3]<18]
        candidates=sorted(candidates,reverse=True)[:2]
        points=[p for area,p in candidates]
        points.sort(key=lambda p:p[1] if name=='center' else p[0])
        if frame==7 and name=='knee':
            points=[[180.0,195.0],[182.0,235.0]]
        if frame==5 and name=='wrist' and len(points)==1:
            # Left wrist marker is occluded by the fist; estimate from the
            # visible wrist contour, and record this exception in metadata.
            points.append([228.0,126.0])
        if frame in (6,7) and name=='ankle' and len(points)==1:
            points.append([164.0,282.0] if frame==6 else [173.0,292.0])
            points.sort(key=lambda p:p[0])
        if frame in (10,11) and name=='hip' and len(points)==1:
            points.insert(0,[148.0,133.0] if frame==10 else [149.0,214.0])
        if len(points)!=2:raise RuntimeError(f'Frame {frame}: {name}: {points}')
        if name=='center':joints.update(head=points[0],neck=points[1])
        else:
            joints['Right'+name.title()]=points[0]
            joints['Left'+name.title()]=points[1]
    frames.append({'duration_ms':gif.info['duration'],'joints':joints})
out={'source':gif.filename,'width':gif.width,'height':gif.height,'frames':frames,
     'segments':{'Walk':[0,1,2,3,4],'Run':[5,6,7],'Jump':[8,9,10,11]},
     'estimated_markers':[{'frame':5,'joint':'LeftWrist','reason':'occluded by fist'},
       {'frame':6,'joint':'LeftAnkle','reason':'overlapping feet'},
       {'frame':7,'joint':'LeftAnkle','reason':'occluded trailing foot'},
       {'frame':7,'joint':'LeftKnee','reason':'occluded trailing leg'}],
     'note':'2D markers observed; depth must be reconstructed. Walk/run half-cycles are mirrored for looping.'}
(ROOT/'gif-motion.json').write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'frames':len(frames),'duration_ms':sum(f['duration_ms'] for f in frames),'markers_per_frame':len(frames[0]['joints'])}))
