"""Explicit reference measurements: pixel coordinates, top-down rows, shutter coverage."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier_v2_2';OUT.mkdir(parents=True,exist_ok=True)
# Reading coordinates on the 2048x1143 working reference. No random facade layout.
configs=[dict(bounds=[50,430],roof_y=384,rows=[(454,489),(553,590),(653,690),(754,792),(852,891)],cols=[(65,99),(124,178),(209,263),(309,344),(374,422)],shutters=[[0,1,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[0,.85,0,.4,0],[0,1,.5,0,0]]),dict(bounds=[430,994],roof_y=142,rows=[(200,249),(308,357),(417,467),(525,575),(635,684),(742,791),(847,896)],cols=[(435,473),(511,568),(593,650),(700,737),(761,794),(814,946)],shutters=[[0,.35,.55,0,0,0],[0,1,.85,.5,0,0],[0,1,1,0,0,0],[0,.5,.55,.85,.65,0],[0,0,0,0,0,0],[0,.3,0,0,0,1],[0,.70,1,.2,0,0]]),dict(bounds=[994,1450],roof_y=98,rows=[(173,224),(288,339),(406,456),(521,572),(638,687),(754,803),(870,916)],cols=[(1019,1087),(1108,1233),(1261,1367),(1397,1420)],shutters=[[0,1,0,0],[0,1,0,0],[0,0,0,0],[0,0,0,0],[0,.55,0,0],[0,0,0,0],[0,0,0,0]])]
records=[]
for block,c in enumerate(configs):
 for row,(top,bottom) in enumerate(c['rows']):
  for col,(left,right) in enumerate(c['cols']):
   if block==1 and col==0 and row==0:continue
   records.append(dict(id=f'b{block}_r{row}_c{col}',block=block,row=row,col=col,rect=[left,top,right,bottom],shutter=c['shutters'][row][col]))
(OUT/'facade_annotations.json').write_text(json.dumps(dict(coordinate_system='2048x1143 working reference',origin_pixel=[50,1100],metres_per_pixel=57.6/1910,blocks=configs,openings=records),indent=2)+'\n')
print(len(records),'individual openings measured')
