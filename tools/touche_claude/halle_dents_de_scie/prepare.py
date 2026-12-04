"""V3 silhouette record and V2.3 measured window crops for the new reference."""
from pathlib import Path
import json,shutil
import numpy as np
import cv2
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'assets/models_touche_claude/halle_dents_de_scie'
T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
SOURCE=Path('/home/videtics/Téléchargements/5915467f-6ee1-420d-ae64-405dff9f1067.png')
shutil.copy2(SOURCE,OUT/'reference.png')
im=cv2.imread(str(SOURCE));height,width=im.shape[:2]
silhouette={
 'method':'V3 silhouette first, facade V2.3; new building, no previous model',
 'reference':str(SOURCE),'reference_size':[width,height],
 'dimensions_estimated_metres':{'width':16.4,'front_depth':7.,'bay_pitch':6.3,'bay_count':9,'length':63.7,'wall_height':5.6,'roof_valley':7.05,'roof_peak':9.65,'front_roof_height':9.4,'chimney_height':12.4},
 'plan':{'shape':'rectangle with projecting front window surround','corner_radii':0,'status':'visible shape, estimated dimensions'},
 'volumes':[{'name':'avant_corps','front_height':9.4,'rear_height':7.05,'status':'visible tapered side profile; estimated depth'},
            {'name':'halle','roof':'nine transverse double pitches, repeated along length','valley':7.05,'peak':9.65,'status':'visible in primary view and side elevation'},
            {'name':'cheminee','position':[8.3,1.1],'section':[.65,.75],'height':12.4,'status':'visible; position and depth estimated'}],
 'overhangs':{'roof':.3,'sawtooth_edge_band':.16,'front_surround':.45,'status':'visible; depths estimated'},
 'depths':{'front_glass_recess':.77,'side_door_recess':.18,'pilaster_projection':.16,'status':'visible; depths estimated'},
 'signature':['nine folded roof bays','deep connected front window surround','seven visible window panes grouped 2+2+2+1','slender chimney','dark continuous side band','gray plinth','single double metal side door'],
 'ambiguities':['The last alternate rear view suggests a short-end gable inconsistent with the repeated transverse roof folds in the main/aerial/side views. The consistent repeated-fold scheme is retained.',
                'Small gray roof-edge objects are ambiguous; modelled as simplified caps/fastenings, without asserting that these are specific equipment.']
}
(OUT/'silhouette.json').write_text(json.dumps(silhouette,indent=2,ensure_ascii=False)+'\n')
quads=[[(79,189),(126,187),(126,228),(78,230)],[(130,187),(179,185),(179,226),(130,228)],
       [(198,184),(253,181),(253,222),(198,225)],[(258,181),(313,178),(313,219),(258,222)],
       [(334,178),(384,176),(384,217),(334,219)],[(390,176),(442,174),(442,214),(390,217)],
       [(465,172),(514,170),(514,211),(465,213)]]
# One shared perspective-to-facade transform for the complete window band.
H=cv2.getPerspectiveTransform(np.float32([(78,189),(515,169),(515,212),(78,231)]),np.float32([(-6.9,8.35),(6.9,8.35),(6.9,6.85),(-6.9,6.85)]))
annotation=Image.open(SOURCE).convert('RGB');draw=ImageDraw.Draw(annotation)
windows=[]
for i,q in enumerate(quads,1):
 points=cv2.perspectiveTransform(np.float32([q]),H)[0]
 x0=float((points[0,0]+points[3,0])/2);x1=float((points[1,0]+points[2,0])/2)
 item={'id':f'W{i:02}','quad_px':q,'x0':x0,'x1':x1,'z0':6.85,'z1':8.35,'closure':'dark glazing; no invented shutters','texture':f'window_{i:02}.jpg'}
 windows.append(item)
 cropH=cv2.getPerspectiveTransform(np.float32(q),np.float32([(0,0),(256,0),(256,192),(0,192)]))
 cv2.imwrite(str(T/item['texture']),cv2.warpPerspective(im,cropH,(256,192)),[cv2.IMWRITE_JPEG_QUALITY,95])
 draw.line(q+[q[0]],fill='#ff3434',width=2);draw.text((q[0][0],q[0][1]-13),item['id'],fill='#ff3434')
draw.rectangle((1036,333,1104,440),outline='#009f62',width=2);draw.text((1036,319),'D01',fill='#009f62')
annotation.save(OUT/'reference_annotee.png')
facade={'reference_size':[width,height],'transform_pixels_to_front_x_z':H.tolist(),'windows':windows,
 'door':{'id':'D01','quad_px':[[1036,333],[1104,333],[1104,440],[1036,440]],'axis':'Y','fixed_x':8.2,'y0':25.2,'y1':27.45,'z0':.05,'z1':3.65,'note':'Location estimated from side elevation and perspective; double door with two slit windows.'}}
(OUT/'facade_annotations.json').write_text(json.dumps(facade,indent=2,ensure_ascii=False)+'\n')

# Clean native material maps retain the reference palette, without projecting
# window shadows or repeating the full photographed facade on masonry.
rng=np.random.default_rng(2051);n=512;yy,xx=np.mgrid[:n,:n]
for name,rgb in [('enduit',(216,215,210)),('soubassement',(117,116,112)),('tole',(198,199,195)),('bandeau',(107,111,109))]:
 grain=rng.normal(0,1.15,(n,n));value=np.clip(np.array(rgb)+grain[...,None],0,255).astype('uint8')
 Image.fromarray(value).save(T/(name+'.jpg'),quality=94)
print('PREPARED',OUT,flush=True)
