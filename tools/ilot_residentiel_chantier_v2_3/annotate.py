"""Explicit reference measurements: pixel coordinates, top-down rows, shutter coverage."""
from pathlib import Path
import json
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'assets/image_models_20261028/buildings_3d_v2/ilot_residentiel_chantier_v2_3';OUT.mkdir(parents=True,exist_ok=True)
# Reading coordinates on the 2048x1143 working reference. No random facade layout.
configs=[dict(bounds=[50,430],roof_y=384,rows=[(454,489),(553,590),(653,690),(754,792),(852,891)],cols=[(65,99),(124,178),(209,263),(309,344),(374,422)],shutters=[[0,1,0,0,0],[0,0,0,0,0],[0,0,0,0,0],[0,.85,0,.4,0],[0,1,.5,0,0]]),dict(bounds=[430,994],roof_y=142,rows=[(200,249),(308,357),(417,467),(525,575),(635,684),(742,791),(847,896)],cols=[(435,473),(511,568),(593,650),(700,737),(761,794),(814,946)],shutters=[[0,.35,.55,0,0,0],[0,1,.85,.5,0,0],[0,1,1,0,0,0],[0,.5,.55,.85,.65,0],[0,0,0,0,0,0],[0,.3,0,0,0,1],[0,.70,1,.2,0,0]]),dict(bounds=[994,1450],roof_y=98,rows=[(173,224),(288,339),(406,456),(521,572),(638,687),(754,803),(870,916)],cols=[(1019,1087),(1108,1233),(1261,1367),(1397,1420)],shutters=[[0,1,0,0],[0,1,0,0],[0,0,0,0],[0,0,0,0],[0,.55,0,0],[0,0,0,0],[0,0,0,0]])]
records=[]
for block,c in enumerate(configs):
 for row,(top,bottom) in enumerate(c['rows']):
  for col,(left,right) in enumerate(c['cols']):
   if block==1 and col==0 and row==0:continue
   records.append(dict(id=f'b{block}_r{row}_c{col}',block=block,row=row,col=col,rect=[left,top,right,bottom],shutter=c['shutters'][row][col]))
# Refined measurements: white facade rows do not share the same horizontal grid.
refined=[[(505,200,559,249),(584,198,644,249),(700,198,736,249),(757,196,787,248),(862,224,922,248)],
 [(515,312,568,357),(620,309,673,356),(699,308,735,356),(759,307,782,355),(852,335,938,357)],
 [(509,421,561,464),(593,416,649,464),(699,415,736,464),(759,411,790,462),(809,407,950,462)],
 [(518,525,572,575),(620,524,672,573),(703,525,734,571),(757,524,784,571),(854,547,938,572)],
 [(509,634,561,679),(596,633,649,679),(703,625,731,677),(758,624,780,677),(805,627,952,681)],
 [(517,743,568,788),(619,742,671,789),(702,742,734,788),(756,741,780,788),(850,747,940,780)],
 [(508,850,562,895),(594,849,649,895),(705,850,725,875),(755,849,779,873),(850,854,950,896)]]
for w in records:
 if w['block']==1 and w['col']>0:w['rect']=refined[w['row']][w['col']-1]
# Orthogonal outlines of the alternating connected plaster panels, measured in the crop.
# Coordinates below are relative to crop origin (425,125).
contours=[[(70,56),(273,53),(273,156),(149,160),(149,165),(73,162)],
 [(146,163),(272,160),(272,147),(313,145),(313,274),(248,274),(248,267),(146,267)],
 [(70,276),(270,275),(270,370),(164,374),(164,380),(72,378)],
 [(143,385),(248,384),(248,369),(327,369),(327,478),(248,481),(248,488),(143,488)],
 [(70,489),(273,485),(273,591),(163,594),(163,600),(69,596)],
 [(144,603),(245,602),(245,588),(326,588),(326,693),(249,699),(249,702),(144,699)],
 [(69,708),(272,706),(272,800),(69,800)]]
panels=[[(x+425,y+125) for x,y in points] for points in contours]
profiles=[[[50,106,394],[106,201,379],[201,285,388],[285,337,378],[337,430,376]],[[430,477,276],[477,497,134],[497,797,142],[797,994,156]],[[994,1008,132],[1008,1216,102],[1216,1424,94],[1424,1450,126]]]
slab_pixels=[1090,961,830,705,575,490,378,264,140]
(OUT/'facade_annotations.json').write_text(json.dumps(dict(coordinate_system='2048x1143 working reference',origin_pixel=[50,1100],metres_per_pixel=57.6/1910,blocks=configs,openings=records,panel_polygons=panels,roof_profiles=profiles,construction_slabs_pixel_y=slab_pixels),indent=2)+'\n')
print(len(records),'openings; 7 traced panel outlines; 9 measured slab levels')
