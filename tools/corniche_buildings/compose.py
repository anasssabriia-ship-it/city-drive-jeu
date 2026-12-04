"""Assemble identically framed Blender controls without changing their rendering."""
from pathlib import Path
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'render-backups/corniche_buildings_20261109'
names=['calypso_affine_3d_v3','kosakura_v3','hotel_val_anfa_3d_v2','megarama']
canvas=Image.new('RGB',(1600,4*630+70),'#eeeeee');d=ImageDraw.Draw(canvas)
d.text((16,12),'CONTROLES BLENDER DES MODELES : AVANT / APRES',fill='black')
d.text((16,34),'Memes cameras et eclairage de controle. Scene Electron complete non reproduite.',fill='black')
for row,name in enumerate(names):
    for col,mode in enumerate(['before','after']):
        a=Image.open(OUT/mode/(name+'.png')).convert('RGB');a.thumbnail((800,600))
        x=800*col;y=70+row*630;canvas.paste(a,(x,y));d.text((x+10,y+604),name+' - '+mode,fill='black')
canvas.save(OUT/'batiments_avant_apres.jpg',quality=91)
