"""Les textures de la Logan (assets/taxi_marocain/source/logan.glb, Sketchfab « Dacia Logan » de romanian_guy_0069,
CC BY 4.0) sans marque : les monogrammes chromés (DACIA, LOGAN, RENAULT...) effacés, la plaque roumaine remplacée par
une plaque marocaine inventée (tex/plaque_av.png). Sorties : assets/taxi_marocain/tex/logan_logos.png, logan_misc.png.
    python3 tools/taxi_marocain/logan_textures.py"""
import json, struct
from pathlib import Path
import numpy as np, cv2
ROOT = Path(__file__).resolve().parents[2]; TEX = ROOT / 'assets/taxi_marocain/tex'
b = open(ROOT / 'assets/taxi_marocain/source/logan.glb', 'rb').read(); n = struct.unpack('<I', b[12:16])[0]
j = json.loads(b[20:20 + n]); b0 = 20 + n + 8
def img(i):
    bv = j['bufferViews'][j['images'][i]['bufferView']]; o = b0 + bv.get('byteOffset', 0)
    return cv2.imdecode(np.frombuffer(b[o:o + bv['byteLength']], np.uint8), cv2.IMREAD_UNCHANGED)
logos = img(1); logos[130:, :, 3] = 0                                    # (les lettres chromées)
cv2.imwrite(str(TEX / 'logan_logos.png'), logos)
misc = img(4)
m = np.zeros(misc.shape[:2], np.uint8); m[355:400, 200:330] = 255         # (le mot sur la plaquette dégradée)
misc[..., :3] = cv2.inpaint(np.ascontiguousarray(misc[..., :3]), m, 6, cv2.INPAINT_TELEA)
pl = cv2.imread(str(TEX / 'plaque_av.png')); x0, y0, x1, y1 = 192, 422, 508, 508
misc[y0:y1, x0:x1, :3] = cv2.flip(cv2.resize(pl, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA), 1)
if misc.shape[2] == 4: misc[y0:y1, x0:x1, 3] = 255
cv2.imwrite(str(TEX / 'logan_misc.png'), misc)
# la plaque « LOGAN » (texture de l'intérieur) : le mot effacé, le numéro marocain à sa place (en miroir, comme lui)
inter = img(6)
X0, X1, Y0, Y1 = 280, 470, 332, 378                                   # (le mot, lu sur la texture)
roi = inter[Y0:Y1, X0:X1, :3]; dark = roi.max(2) < 160
ys, xs = np.nonzero(dark); x0, x1, y0, y1 = xs.min() + X0, xs.max() + X0, ys.min() + Y0, ys.max() + Y0
print('mot LOGAN', x0, x1, y0, y1)
inter[y0 - 2:y1 + 3, x0 - 2:x1 + 3, :3] = 245
pl = cv2.imread(str(TEX / 'plaque_av.png'))[20:200, 20:1020]       # (sans le cadre)
w = int((x1 - x0) * 1.2); h = int(w * pl.shape[0] / pl.shape[1]); cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
pl = cv2.flip(cv2.resize(pl, (w, h), interpolation=cv2.INTER_AREA), 0)   # (la texture est lue tête en bas)
inter[cy - h // 2:cy - h // 2 + h, cx - w // 2:cx - w // 2 + w, :3] = pl
cv2.imwrite(str(TEX / 'logan_interieur.png'), inter)
