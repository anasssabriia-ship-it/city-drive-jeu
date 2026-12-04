import io
import json
import os
import struct
from pathlib import Path

from PIL import Image
import cv2
import numpy as np

source = Path(os.environ["GLB_SOURCE"])
dest = Path(os.environ["GLB_TEXTURE_DIR"])
base_size = int(os.environ.get("GLB_BASE_TEXTURE_SIZE", "1024"))
detail_size = int(os.environ.get("GLB_DETAIL_TEXTURE_SIZE", "512"))
base_quality = int(os.environ.get("GLB_BASE_TEXTURE_QUALITY", "65"))
detail_quality = int(os.environ.get("GLB_DETAIL_TEXTURE_QUALITY", "50"))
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
    if index == 0:
        reduced = image.resize((2048, 2048), Image.Resampling.LANCZOS)
        # A gentle edge-preserving pass keeps the generated facade detail;
        # the previous stronger filtering erased much of the source texture.
        denoised = cv2.bilateralFilter(
            np.asarray(reduced),
            int(os.environ.get("GLB_DENOISE_DIAMETER", "5")),
            float(os.environ.get("GLB_DENOISE_COLOR", "10")),
            float(os.environ.get("GLB_DENOISE_SPACE", "3")),
        )
        image = Image.fromarray(denoised, "RGB")
    max_size = base_size if index == 0 else detail_size
    image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    quality = base_quality if index == 0 else detail_quality
    dest_path = dest / f"texture_{index}.jpg"
    image.save(dest_path, "JPEG", quality=quality, optimize=True)
    print(index, image.size, dest_path.stat().st_size)
