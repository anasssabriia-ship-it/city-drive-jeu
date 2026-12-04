"""Assemble actual paired render frames into a review sheet and looping GIF."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont

WORK=Path(__file__).parent/'shoulders';P=WORK/'preview'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',18)
sheet=Image.new('RGB',(1440,810),(28,29,31));d=ImageDraw.Draw(sheet)
for row,label,title in [(0,'before','Avant'),(1,'after','Après — épaules et bras corrigés')]:
    y=row*390;d.text((15,y+8),title,font=font,fill='white')
    for column,frame in enumerate([0,3,6,9]):
        im=Image.open(P/f'{label}_{frame:02d}_front.png').convert('RGB').resize((360,360))
        sheet.paste(im,(column*360,y+32))
d.text((15,787),'Même cycle, mêmes vues et éclairage de contrôle Blender — hors du jeu',font=font,fill=(205,205,205))
sheet.save(WORK/'comparaison_epaules.jpg',quality=93)
frames=[]
for frame in range(12):
    canvas=Image.new('RGB',(720,540),(28,29,31));d=ImageDraw.Draw(canvas)
    for col,label,title in [(0,'before','Avant'),(1,'after','Après')]:
        canvas.paste(Image.open(P/f'{label}_{frame:02d}_back.png').convert('RGB'),(col*360,32))
        d.text((col*360+15,8),title,font=font,fill='white')
    d.text((15,517),'Contrôle Blender du GLB exporté — hors du jeu',font=font,fill=(205,205,205))
    frames.append(canvas)
strip=Image.new('RGB',(180,135*12))
for i,im in enumerate(frames):strip.paste(im.resize((180,135)),(0,i*135))
palette=strip.quantize(colors=256)
frames=[im.quantize(palette=palette,dither=Image.Dither.NONE)for im in frames]
frames[0].save(WORK/'course_avant_apres.gif',save_all=True,append_images=frames[1:],loop=0,duration=[60 if i%3==0 else 50 for i in range(12)],disposal=2,optimize=True)
print(WORK/'comparaison_epaules.jpg');print(WORK/'course_avant_apres.gif')
