"""Extract small source-photo stone tiles for the Ain Diab police post."""
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
SOURCE=Path('/home/videtics/Téléchargements/Gemini_Generated_Image_gshxyigshxyigshx.jpeg')
OUT=ROOT/'assets/image_models_20261025/manual/textures'
CROPS={
 'stone_01.jpg':(970,1084,1038,1107),
 'stone_02.jpg':(1058,1088,1102,1110),
 'stone_03.jpg':(960,1140,1032,1164),
 'stone_04.jpg':(1060,1162,1105,1188),
 'stone_05.jpg':(970,1200,1042,1222),
}
OUT.mkdir(parents=True,exist_ok=True)
image=Image.open(SOURCE).convert('RGB')
for name,box in CROPS.items():
 image.crop(box).save(OUT/name,quality=94)
 print('WROTE',OUT/name)
