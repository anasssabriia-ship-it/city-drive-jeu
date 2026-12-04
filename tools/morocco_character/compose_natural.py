from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).parent/'natural';frames=P/'preview'
font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',17)
small=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf',13)
for name,view,filename,duration in [('Walk','side','marche_avant_apres.gif',45),('Run','back','course_avant_apres.gif',40),('Jump','side','saut_avant_apres.gif',75)]:
    images=[]
    for i in range(12):
        canvas=Image.new('RGB',(720,538),(28,29,31));d=ImageDraw.Draw(canvas)
        for x,mode,title in [(0,'before','Avant'),(360,'candidate','Après')]:
            canvas.paste(Image.open(frames/f'{mode}_{name}_{i:02d}_{view}.png').convert('RGB'),(x,30));d.text((x+12,7),title,font=font,fill='white')
        d.text((12,517),'Phases alignées · poses du contrôleur · rendu Blender hors du jeu',font=small,fill=(205,205,205));images.append(canvas)
    strip=Image.new('RGB',(180,135*12))
    for i,im in enumerate(images):strip.paste(im.resize((180,135)),(0,i*135))
    palette=strip.quantize(colors=256);images=[im.quantize(palette=palette,dither=Image.Dither.NONE)for im in images]
    times=[duration+5 if i%2==0 else duration-5 for i in range(12)]if duration%10 else duration
    images[0].save(P/filename,save_all=True,append_images=images[1:],loop=0,duration=times,disposal=2,optimize=True)
sheet=Image.new('RGB',(1440,1020),(28,29,31));d=ImageDraw.Draw(sheet)
for row,mode,title in [(0,'before','Avant'),(1,'candidate','Après — mains, squelette et appuis repris')]:
    y=row*500;d.text((15,y+7),title,font=font,fill='white')
    for col,(name,i,view)in enumerate([('Idle',0,'front'),('Walk',3,'side'),('Run',4,'back'),('Jump',4,'side')]):
        im=Image.open(frames/f'{mode}_{name}_{i:02d}_{view}.png').convert('RGB').resize((360,468));sheet.paste(im,(col*360,y+30))
d.text((15,1001),'Rendus des poses réelles du contrôleur Three.js · hors Electron',font=small,fill=(205,205,205));sheet.save(P/'comparaison.jpg',quality=93)
print('Generated motion GIFs and comparaison.jpg')
