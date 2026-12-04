"""Extract a small reference glass crop for the window material."""
from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parents[2]
out=root/'assets/image_models_20261026/commercial_orange_v3'
src=out/'reference/commercial_orange.png'
tex=out/'textures';tex.mkdir(parents=True,exist_ok=True)
im=Image.open(src).convert('RGB')
# Clean central pane crop: no frame or door handles, retains the soft reflections.
im.crop((560,389,770,482)).save(tex/'glass_upper.jpg',quality=92)
print('Prepared',tex/'glass_upper.jpg')
