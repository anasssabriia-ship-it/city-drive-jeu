import json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
sys.path.insert(0,'tools/zone24')
from glb_monde import triangles
ROOT=Path(r'C:\dev\game'); report=json.load(open(ROOT/'reports/placements_annotations_buildings.json',encoding='utf-8'))
ann={
 '1 — agentic_0003': [[-508.9114728533337,484.9467249617952],[-510.84198057329166,468.4301589132659],[-497.97192910690524,466.9286529088542]],
 '2 — agentic_0003': [[-512.7724882932497,408.584419594569],[-508.4824711377875,424.67198392755205],[-503.3344505512329,426.60249164751],[-490.6788999426196,424.2429822120058]],
 '3 — agentic_0002 texturé': [[-485.27782059046234,664.9674591439996],[-483.4331182570946,647.7502373659008],[-458.52963675663045,643.7533823102708]]}
files=['assets/bourgogne3/reperes.json','assets/bourgogne4/reperes.json','assets/bourgogne2/reperes.json']
imgs=[]
try: font=ImageFont.truetype('arial.ttf',20); small=ImageFont.truetype('arial.ttf',15)
except: font=small=ImageFont.load_default()
for (title,pts),repfile in zip(ann.items(),files):
 d=json.load(open(ROOT/repfile,encoding='utf-8'))
 r=next(r for r in d['reperes'] if ('agentic_0003' in r['url'] if title.startswith(('1','2')) else 'agentic_0002_textured' in r['url']))
 tri=triangles(str(ROOT/r['url'])).reshape(-1,3); lo=tri.min(0)
 btm=tri[tri[:,1]<=lo[1]+0.28][:,[0,2]]
 if len(btm)<3:btm=tri[:,[0,2]]
 M=np.array(r['matrice']).reshape(4,4).T
 world=np.column_stack((btm[:,0],np.full(len(btm),lo[1]),btm[:,1],np.ones(len(btm))))@M.T
 from shapely.geometry import MultiPoint
 poly=MultiPoint(world[:,[0,2]]).convex_hull
 x=[p[0] for p in pts]+list(poly.exterior.xy[0]);z=[p[1] for p in pts]+list(poly.exterior.xy[1]);pad=2
 xmin,xmax=min(x)-pad,max(x)+pad;zmin,zmax=min(z)-pad,max(z)+pad
 S=750/max(xmax-xmin,zmax-zmin); W=int((xmax-xmin)*S)+40;H=int((zmax-zmin)*S)+100
 im=Image.new('RGB',(W,H),'#f7f5f1');dr=ImageDraw.Draw(im)
 off=(20,62);conv=lambda p:(off[0]+(p[0]-xmin)*S,off[1]+(p[1]-zmin)*S)
 coords=[conv(p) for p in poly.exterior.coords]
 dr.polygon(coords,fill='#ded5c7',outline='#284f76',width=4)
 linepts=[conv(p) for p in pts];dr.line(linepts,fill='#e62d34',width=5,joint='curve')
 for x0,y0 in linepts:
  dr.ellipse((x0-4,y0-4,x0+4,y0+4),fill='#e62d34')
 # Anchor corner from the actual placement transform (target trace elbow / intersection)
 meta=report['placements'][len(imgs)]; corner=conv(meta['corner']);dr.ellipse((corner[0]-7,corner[1]-7,corner[0]+7,corner[1]+7),fill='#ffd43b',outline='#202020',width=2)
 dr.text((20,15),title,font=font,fill='#17212b');dr.text((20,H-28),f"empreinte {meta['footprint_area_m2']} m²  |  hauteur {meta['height_m']} m",font=small,fill='#333333')
 imgs.append(im)
canvas=Image.new('RGB',(sum(i.width for i in imgs),max(i.height for i in imgs)),'white');x=0
for im in imgs:canvas.paste(im,(x,0));x+=im.width
out=ROOT/'reports/placements_annotations_preview.png';canvas.save(out);print(out,canvas.size)

