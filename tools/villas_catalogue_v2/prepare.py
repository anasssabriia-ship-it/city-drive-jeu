from pathlib import Path
from PIL import Image
import json
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'assets/image_models_20261027/villas_catalogue_v2';OUT.mkdir(parents=True,exist_ok=True)
src=Path('/home/videtics/Téléchargements/50_villas_sans_numeros_8K (1).jpg')
im=Image.open(src).convert('RGB');im.save(OUT/'reference.jpg',quality=96)
# Each entry follows the reference in row-major order, including its duplicated printed numbers.
styles=['sand','dark','sand','sand','white','ochre','white','white','white','white','white','sand','dark','white','white','dark','white','sand','sand','sand','white','sand','white','sand','dark','white','white','sand','white','sand','white','sand','dark','white','dark','white','white','white','white','white','sand','dark','dark','white','white','sand','dark','dark','white','white']
wood={7,10,17,20,21,23,24,26,27,30,41,46}
stonegate={2,6,7,9,12,13,16,18,19,22,23,25,28,30,31,33,36,38,43,46,48}
configs=[]
for i in range(50):
 n=i+1;row,col=divmod(i,5);d=OUT/f'villa_{n:02d}';d.mkdir(exist_ok=True)
 im.crop((col*im.width//5,row*im.height//10,(col+1)*im.width//5,(row+1)*im.height//10)).save(d/'reference.jpg',quality=96)
 configs.append(dict(id=n,row=row+1,column=col+1,style=styles[i],wood_gate=n in wood,stone_boundary=n in stonegate,width=19+(i%4)*.65,upper_left=8.5+(i%3)*.9,upper_right=29-(i%5)*.55,upper_front=5.3+(i%4)*.35,height=7.1+(i%3)*.2,tower=n in {2,6,9,12,13,16,18,23,28,31,33,36,38,40,42,43,46,47,48,49},pergola=n in {2,5,6,20,28,30,35,37,40,46},seed=1000+n))
(OUT/'configurations.json').write_text(json.dumps(configs,indent=2)+'\n')
print('50 references extracted',im.size)
