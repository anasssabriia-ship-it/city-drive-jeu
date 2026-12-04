import io
import json
import struct
from pathlib import Path

from PIL import Image

source = Path(r"C:\Users\anass\Pictures\Hi3D_Modèle de Palmier 3D Réaliste_allparts_20261201_103006.glb")
dest = Path(r"C:\dev\game\reports\palmier_textures")
dest.mkdir(parents=True, exist_ok=True)
raw = source.read_bytes()
json_length = struct.unpack_from("<I", raw, 12)[0]
doc = json.loads(raw[20:20 + json_length].decode("utf-8").rstrip())
bin_offset = 20 + json_length
bin_length = struct.unpack_from("<I", raw, bin_offset)[0]
binary = raw[bin_offset + 8:bin_offset + 8 + bin_length]

for index, image_info in enumerate(doc["images"]):
    view = doc["bufferViews"][image_info["bufferView"]]
    start = view.get("byteOffset", 0)
    image = Image.open(io.BytesIO(binary[start:start + view["byteLength"]])).convert("RGB")
    max_size = 512 if index == 0 else 256
    image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    image.save(dest / f"texture_{index}.jpg", "JPEG", quality=60 if index == 0 else 45, optimize=True)
    print(index, image.size, (dest / f"texture_{index}.jpg").stat().st_size)
