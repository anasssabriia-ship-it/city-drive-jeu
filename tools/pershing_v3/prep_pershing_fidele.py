"""Prepare the source photo and transparent billboard-lattice crop."""
from pathlib import Path
from PIL import Image, ImageDraw
import numpy as np
root=Path(__file__).resolve().parents[2]
base=root/'assets/image_models_20261026/pershing_fidele'
base.mkdir(parents=True,exist_ok=True)
im=Image.open(root/'assets/image_models_20261026/pershing_v3/reference/pershing.png').convert('RGB')
im.save(base/'reference.jpg',quality=94,subsampling=0,optimize=True)
im=Image.open(base/'reference.jpg').convert('RGB');a=np.array(im)
mask=Image.new('L',im.size,0)
ImageDraw.Draw(mask).polygon([(303,338),(500,260),(501,52),(632,405),(575,395),(379,377),(303,390)],fill=255)
alpha=np.clip((245-a.min(axis=2).astype('int16'))*9,0,255).astype('uint8')
out=im.convert('RGBA');out.putalpha(Image.fromarray(np.minimum(alpha,np.array(mask))))
out.save(base/'charpente.png',optimize=True)
