"""Extract only signs and material samples; no facade photographs in the v2 GLB."""
from pathlib import Path
import shutil
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SOURCE = Path('/home/videtics/Téléchargements/Gemini_Generated_Image_gshxyigshxyigshx.jpeg')
OUT = ROOT / 'assets/image_models_20261025/commissariat_3d_v2/textures'
OUT.mkdir(parents=True, exist_ok=True)
source = cv2.imread(str(SOURCE))
if source is None:
    raise FileNotFoundError(SOURCE)
signs = {
    'enseigne_principale.jpg': ([(896, 528), (1373, 507), (1380, 677), (896, 685)], (1024, 256)),
    'enseigne_police.jpg': ([(279, 524), (454, 546), (454, 662), (279, 650)], (512, 384)),
}
for name, (corners, (w, h)) in signs.items():
    matrix = cv2.getPerspectiveTransform(np.float32(corners), np.float32([(0, 0), (w, 0), (w, h), (0, h)]))
    result = cv2.warpPerspective(source, matrix, (w, h), flags=cv2.INTER_CUBIC)
    cv2.imwrite(str(OUT / name), result, [cv2.IMWRITE_JPEG_QUALITY, 97])
for tile in (ROOT / 'assets/image_models_20261025/manual/textures').glob('stone_*.jpg'):
    shutil.copy2(tile, OUT / tile.name)
paving = cv2.imread(str(ROOT / 'assets/image_models_20261025/rebuild_commissariat/textures/paving_tile.png'))
if paving is not None:
    paving = cv2.resize(paving, (1024, 1024), interpolation=cv2.INTER_AREA)
    cv2.imwrite(str(OUT / 'asphalte.jpg'), paving, [cv2.IMWRITE_JPEG_QUALITY, 92])
print('Textures:', OUT)
