"""Make a labelled source/GLB-render comparison without retouching either view."""
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[1]
BASE=Path(os.environ.get('BUILDING_V2_OUTPUT_ROOT',ROOT/'assets/image_models_20261026/hotel_suisse_v2_3'))
folder=BASE/'hotel_suisse'
reference=Image.open(folder/'reference_hotel_suisse.jpeg').convert('RGB').resize((2048,1143),Image.Resampling.LANCZOS)
render=Image.open(folder/'photo_reference.png').convert('RGB').resize((2048,1143),Image.Resampling.LANCZOS)
sheet=Image.new('RGB',(2048,620),(241,242,244))
draw=ImageDraw.Draw(sheet)
try:font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',22)
except OSError:font=ImageFont.load_default()
for x,im,title in [(0,reference,'Image initiale'),(1024,render,'V2.3 — rendu du GLB réimporté')]:
    draw.text((x+16,12),title,font=font,fill=(25,29,34))
    sheet.paste(im.resize((1024,572),Image.Resampling.LANCZOS),(x,48))
sheet.save(BASE/'comparaison_reference_v2_3.png')
Image.blend(reference,render,.5).save(BASE/'superposition_controle.png')
print(BASE/'comparaison_reference_v2_3.png')
