"""Create source-versus-export comparison sheets for V3 image buildings."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'assets/image_models_20261026/batiments_v3'
for key,label in [('opra','Opra Casablanca'),('bab_atlas','Restaurant Bab Atlas'),('eurolux','EuroLUX')]:
    folder=BASE/key
    source=Image.open(BASE/'references'/({'opra':'opra_casablanca.png','bab_atlas':'restaurant_bab_atlas.png','eurolux':'eurolux.jpeg'}[key])).convert('RGB')
    render=Image.open(folder/'inspection.png').convert('RGB')
    width,height=2400,1120
    sheet=Image.new('RGB',(width,height),(247,247,247));draw=ImageDraw.Draw(sheet)
    try: font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',30)
    except OSError: font=ImageFont.load_default()
    panels=[(30,90,1150,990,source),(1220,90,1150,990,render)]
    for idx,(x,y,w,h,img) in enumerate(panels):
        draw.text((x,y-48),('Référence : ' if idx==0 else 'GLB V3 : ')+label,font=font,fill=(30,35,40))
        scale=min(w/img.width,h/img.height);size=(round(img.width*scale),round(img.height*scale))
        view=img.resize(size,Image.Resampling.LANCZOS)
        sheet.paste(view,(x+(w-size[0])//2,y+(h-size[1])//2))
    sheet.save(folder/'comparaison_v3.png')
