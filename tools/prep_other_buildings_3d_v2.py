"""Rectify painted Calypso cladding and the Suisse sign, excluding scene backgrounds."""
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'assets/image_models_20261025/buildings_3d_v2'
DL = Path('/home/videtics/Téléchargements')
SOURCES = {
    'complexe_calypso': 'Gemini_Generated_Image_edjziqedjziqedjz.jpeg',
    'immeuble_eurolux': 'Gemini_Generated_Image_or6iuaor6iuaor6i.jpeg',
    'hotel_suisse': 'Gemini_Generated_Image_7xi2fp7xi2fp7xi2.jpeg',
}
# Coordinates read on the 2048 px reference previews; scale to the source image.
CROPS = {
    'complexe_calypso': {
        'fresque_avant.jpg': ([(40, 487), (1009, 448), (1009, 655), (40, 605)], (2048, 512)),
        'fresque_laterale.jpg': ([(1075, 458), (1501, 489), (1501, 615), (1075, 660)], (1536, 768)),
    },
    'hotel_suisse': {
        'enseigne_hotel.jpg': ([(1473, 642), (1786, 662), (1786, 734), (1473, 713)], (1024, 256)),
    },
}
for key, filename in SOURCES.items():
    if key not in CROPS:
        continue
    image = cv2.imread(str(DL / filename))
    if image is None:
        raise FileNotFoundError(DL / filename)
    folder = OUT / key / 'textures'
    folder.mkdir(parents=True, exist_ok=True)
    factor = image.shape[1] / 2048
    for name, (corners, (w, h)) in CROPS.get(key, {}).items():
        transform = cv2.getPerspectiveTransform(np.float32(corners) * factor, np.float32([(0, 0), (w, 0), (w, h), (0, h)]))
        result = cv2.warpPerspective(image, transform, (w, h), flags=cv2.INTER_CUBIC)
        cv2.imwrite(str(folder / name), result, [cv2.IMWRITE_JPEG_QUALITY, 96])
        print('TEXTURE', folder / name)
