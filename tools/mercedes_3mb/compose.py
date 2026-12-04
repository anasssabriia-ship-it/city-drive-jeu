from common import *
from PIL import Image,ImageDraw
canvas=Image.new('RGB',(1600,4*570+60),'#eeeeee');d=ImageDraw.Draw(canvas)
d.text((15,10),'MERCEDES : ORIGINAUX / VERSIONS SOUS 3 Mo',fill='black')
d.text((15,32),'Memes cameras et lumieres de studio Blender, vues opposees.',fill='black')
for ci,name in enumerate(NAMES):
    for vi,view in enumerate(['front','rear']):
        for col,mode in enumerate(['before','after']):
            image=Image.open(OUT/(name+'-'+mode+'-'+view+'.png')).convert('RGB');image.thumbnail((800,545))
            x=col*800;y=60+(ci*2+vi)*570;canvas.paste(image,(x,y))
            d.text((x+10,y+546),('A45 AMG'if ci==0 else'Classe S')+' - vue '+str(vi+1)+' - '+('original'if mode=='before'else'optimise'),fill='black')
canvas.save(OUT/'mercedes_avant_apres.jpg',quality=92)
