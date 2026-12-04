"""V3 silhouette record, measured orthographic facades and per-opening crops."""
from pathlib import Path
import json,shutil
import cv2
import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[3];OUT=ROOT/'assets/models_touche_claude/kosakura';T=OUT/'textures';T.mkdir(parents=True,exist_ok=True)
source=Path('/home/videtics/Téléchargements/Planche architecturale KoSakura multifacette.png')
shutil.copy2(source,OUT/'reference.png');im=cv2.imread(str(source));picture=Image.open(source).convert('RGB');draw=ImageDraw.Draw(picture)
S={'pipeline':'V3 silhouette first + V2.3 measured facades; Claude-derived method','reference':str(source),'reference_size':[1536,1024],
 'dimensions':{'overall_frontage':24.,'main_x0':-12.,'main_x1':8.8,'main_height':8.5,'depth':11.7,'wood_x1':12.,'wood_y0':1.2,'wood_height':9.3,'roof_level':7.4},
 'plan':{'shape':'rectangular main block with a recessed taller wood-clad right service volume','radii':0,'status':'visible; depth estimated'},
 'volumes':[{'name':'main','height':8.5,'status':'approximate dimension stated on reference'},
            {'name':'wood_service','width':3.2,'front_setback':1.2,'height':9.3,'status':'visible; dimensions and setback estimated'}],
 'overhangs':{'upper_canopy':.65,'canopy_thickness':.16,'upper_sill':.12,'status':'visible; depths estimated'},
 'recesses':{'glazing':.28,'doors':.32,'wood_screen':.12,'status':'visible; depths estimated'},
 'signature':['KōSakura lettering and eight-petal outline emblem in relief','restaurant japonais subtitle','vertical cartouche and Japanese text','six unequal upper bays','four lower display bays and two entrances','full-height vertical wood slats','weathered blank left wall with gray lower coat','flat technical roof','bollards and entrance steps'],
 'limits':['24 m is interpreted as the complete frontage, including the right wood volume. Main white frontage is 20.8 m.',
           'The approximately 8.50 m dimension applies to the white main volume; the wood screen rises to an estimated 9.30 m.',
           'Plan depth, roof layout, facade recesses and equipment dimensions remain estimates.']}
(OUT/'silhouette.json').write_text(json.dumps(S,indent=2,ensure_ascii=False)+'\n')
def front_x(px):return -12+(px-976)/469*20.8
def front_z(py):return (244-py)/199*8.5
openings=[]
def front_rect(id,rect,kind):
 x0,y0,x1,y1=rect;q=[(x0,y0),(x1,y0),(x1,y1),(x0,y1)];w,h=384,384
 H=cv2.getPerspectiveTransform(np.float32(q),np.float32([(0,0),(w,0),(w,h),(0,h)]))
 file=id+'.jpg';cv2.imwrite(str(T/file),cv2.warpPerspective(im,H,(w,h)),[cv2.IMWRITE_JPEG_QUALITY,95])
 item={'id':id,'kind':kind,'axis':'X','fixed':0,'rect_px':rect,'a':front_x(x0),'b':front_x(x1),'z0':front_z(y1),'z1':front_z(y0),'texture':file}
 openings.append(item);draw.rectangle(rect,outline='#ee3232',width=2);draw.text((x0,y0-12),id,fill='#ee3232')
for i,rect in enumerate([(1008,95,1072,125),(1109,96,1161,125),(1191,96,1230,125),(1258,96,1296,125),(1326,96,1359,125),(1390,96,1423,125)],1):front_rect('F'+str(i),rect,'upper')
for i,rect in enumerate([(1098,173,1162,216),(1178,173,1231,216),(1247,173,1300,216),(1317,173,1365,216)],1):front_rect('R'+str(i),rect,'display')
front_rect('D1',(1003,169,1071,229),'main_door');front_rect('D2',(1394,185,1424,231),'side_door')
for i,cx in enumerate([1116,1204,1274,1343],1):
 item={'id':'V'+str(i),'kind':'vent','axis':'X','fixed':0,'a':front_x(cx-10),'b':front_x(cx+10),'z0':.08,'z1':.58}
 openings.append(item);draw.rectangle((cx-10,229,cx+10,241),outline='#00a16e',width=2)
def back_x(px):return 8.8-(px-1005)/500*20.8
def back_z(py):return (499-py)/149*8.5
for i,(lo,hi) in enumerate([(1067,1160),(1183,1249),(1272,1336),(1357,1419)],1):
 openings.append({'id':'B'+str(i),'kind':'barred','axis':'X','fixed':11.7,'a':back_x(hi),'b':back_x(lo),'z0':back_z(410),'z1':back_z(385)})
 draw.rectangle((lo,385,hi,410),outline='#3182f0',width=2)
openings.append({'id':'DB','kind':'service_door','axis':'X','fixed':11.7,'a':back_x(1448),'b':back_x(1430),'z0':.03,'z1':2.1})
for i,cx in enumerate([1086,1171],1):openings.append({'id':'VB'+str(i),'kind':'vent','axis':'X','fixed':11.7,'a':back_x(cx+8),'b':back_x(cx-8),'z0':.1,'z1':.62})
(OUT/'facade_annotations.json').write_text(json.dumps({'reference_front_bounds':[976,45,1445,244],'main_width':20.8,'main_height':8.5,'openings':openings},indent=2,ensure_ascii=False)+'\n')
picture.save(OUT/'reference_annotee.png')

# One clean blank-side crop, not a projection of windows/doors onto plaster.
left=Image.fromarray(cv2.cvtColor(im[582:694,570:824],cv2.COLOR_BGR2RGB)).resize((1536,768),Image.Resampling.LANCZOS)
left.save(T/'enduit_gauche_patine.jpg',quality=94)
rng=np.random.default_rng(2031);n=512;yy,xx=np.mgrid[:n,:n]
for name,rgb in [('enduit',(229,224,213)),('peinture_grise',(184,191,192)),('soubassement',(83,83,78)),('toiture',(185,181,168)),('pavage',(160,156,144))]:
 a=np.clip(np.array(rgb)+rng.normal(0,1.0,(n,n))[...,None],0,255)
 if name in ['toiture','pavage']:a[(xx%128<2)|(yy%128<2)]*=.9
 Image.fromarray(a.astype('uint8')).save(T/(name+'.jpg'),quality=94)
print('PREPARED',OUT,flush=True)
