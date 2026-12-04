import os
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

root = Path(os.environ["GLB_TEXTURE_DIR"])
source = root / "texture_0.jpg"
image = Image.open(source).convert("RGB")
gray = ImageOps.grayscale(image)
# Keep the roof's seams and equipment shading while shifting its color to a
# clear architectural gray. The original UV layout remains unchanged.
gray = ImageEnhance.Contrast(gray).enhance(1.16)
gray = ImageEnhance.Brightness(gray).enhance(0.68)
result = Image.merge("RGB", (gray, gray, gray))
target = root / "roof_texture.jpg"
result.save(target, "JPEG", quality=86, optimize=True)
print(target, result.size, target.stat().st_size)
