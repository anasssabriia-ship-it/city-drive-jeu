"""Extract a tileable plaster material from the Hotel Suisse reference image.

Usage: python3 tools/prep_hotel_suisse_textures_v2.py [reference.jpeg] [out_dir]
The default output is the isolated hotel_suisse_v2_1 material folder.
"""
from pathlib import Path
import shutil
import sys
import numpy as np
import cv2
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / 'assets/image_models_20261026/hotel_suisse_v2_1/hotel_suisse/material_textures'
LOCAL_REFERENCE = DEFAULT_OUT.parent / 'reference_hotel_suisse.jpeg'
DOWNLOAD_REFERENCE = Path('/home/videtics/Téléchargements/Gemini_Generated_Image_7xi2fp7xi2fp7xi2.jpeg')
DEFAULT_SOURCE = LOCAL_REFERENCE if LOCAL_REFERENCE.is_file() else DOWNLOAD_REFERENCE
source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_SOURCE
out = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_OUT
out.mkdir(parents=True, exist_ok=True)
image = Image.open(source).convert('RGB')
reference_copy = out.parent / 'reference_hotel_suisse.jpeg'
if source.resolve() != reference_copy.resolve():
    shutil.copy2(source, reference_copy)
sign_dir = out.parent / 'textures'
sign_dir.mkdir(parents=True, exist_ok=True)
scale = image.width / 2048.0
corners = np.float32([(1473, 642), (1786, 662), (1786, 734), (1473, 713)]) * scale
target_corners = np.float32([(0, 0), (1536, 0), (1536, 384), (0, 384)])
transform = cv2.getPerspectiveTransform(corners, target_corners)
sign = cv2.warpPerspective(cv2.imread(str(source)), transform, (1536, 384), flags=cv2.INTER_CUBIC)
cv2.imwrite(str(sign_dir / 'enseigne_hotel.jpg'), sign, [cv2.IMWRITE_JPEG_QUALITY, 96])
print('TEXTURE', sign_dir / 'enseigne_hotel.jpg')
billboard_corners = np.float32([(300, 1082), (486, 1090), (486, 1232), (300, 1226)])
billboard_transform = cv2.getPerspectiveTransform(billboard_corners, np.float32([(0,0),(768,0),(768,576),(0,576)]))
billboard = cv2.warpPerspective(cv2.imread(str(source)), billboard_transform, (768,576), flags=cv2.INTER_CUBIC)
cv2.imwrite(str(sign_dir / 'billboard_hotel.jpg'), billboard, [cv2.IMWRITE_JPEG_QUALITY, 94])
print('TEXTURE', sign_dir / 'billboard_hotel.jpg')


def seamless(a):
    """Cross-fade opposite edges so the sampled finish repeats without a seam."""
    a = a.copy()
    for axis in (0, 1):
        n = a.shape[axis]
        k = n // 7
        first = np.take(a, range(k), axis=axis).copy()
        last = np.take(a, range(n-k, n), axis=axis).copy()
        for i in range(k):
            t = i / max(1, k - 1)
            mixed = first.take(i, axis=axis) * (1-t) + last.take(i, axis=axis) * t
            if axis == 0:
                a[i, :, :] = mixed
                a[n-k+i, :, :] = mixed
            else:
                a[:, i, :] = mixed
                a[:, n-k+i, :] = mixed
    return a


# Clean stucco on the large blank wall beside the hotel lobby. Its broad cast
# shadow is divided out, retaining only the fine surface grain and warm tint.
patch = image.crop((1270, 950, 1390, 1100)).resize((512, 512), Image.Resampling.LANCZOS)
rgb = np.asarray(patch, dtype=np.float32) / 255.0
blurred = np.asarray(patch.convert('L').filter(ImageFilter.GaussianBlur(72)), dtype=np.float32) / 255.0
blurred = np.maximum(blurred[..., None], 0.04)
detail = rgb / blurred * float(blurred.mean())
channel_mean = np.maximum(detail.mean(axis=(0, 1)), 0.01)
target = np.array([.88, .86, .82], dtype=np.float32)
detail *= target / channel_mean
detail = seamless(np.clip(detail, 0, 1))
Image.fromarray(np.uint8(np.clip(detail * 255, 0, 255))).save(out / 'hotel_suisse_enduit_photo.jpg', quality=94, optimize=True)
print('TEXTURE', out / 'hotel_suisse_enduit_photo.jpg')
