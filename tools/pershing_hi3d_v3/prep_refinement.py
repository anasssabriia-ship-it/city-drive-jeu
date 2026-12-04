"""Prepare sign photos from the generated frontal reference and billboard text."""
from PIL import Image,ImageDraw,ImageFont
from pathlib import Path
root=Path(__file__).resolve().parents[2]
im=Image.open(root/'assets/image_models_20261026/pershing_vues_reference/vue_face.png').convert('RGB')
out=root/'assets/image_models_20261026/pershing_hi3d_affine/textures';out.mkdir(parents=True,exist_ok=True)
for name,rect in {'pershing':(529,303,903,359),'exchange':(324,578,496,636),'ellys':(497,578,708,636),'oliver':(710,577,1017,636),'croisette':(1447,603,1698,651)}.items():
 im.crop(rect).resize(((rect[2]-rect[0])*2,(rect[3]-rect[1])*2),Image.Resampling.LANCZOS).save(out/(name+'.jpg'),quality=94,subsampling=0)
im=Image.new('RGB',(1200,850),(183,208,223));d=ImageDraw.Draw(im)
font='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf';reg='/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed.ttf'
d.text((80,155),'TOYOTA',font=ImageFont.truetype(reg,130),fill=(22,38,52))
d.text((635,145),'C-HR',font=ImageFont.truetype(font,150),fill=(22,38,52))
d.text((65,365),'AN ICON WORTH THE WAIT.',font=ImageFont.truetype(font,74),fill=(22,38,52))
im.save(out/'billboard.jpg',quality=93)
