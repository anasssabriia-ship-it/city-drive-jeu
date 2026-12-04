"""Bus Casabus (2026-11-22) : carte « texel -> position 3D » de la caisse du bus de l'utilisateur
(resultats_codex/city_bus_-_rigged__-5236.glb, matériau RoAZ_5236, atlas 1024). Coordonnées du maillage :
x = largeur, y = hauteur, z = longueur (avant vers -z, les rétroviseurs sont à z = -6,2).
Sorties : pos.npy (1024x1024x3, NaN hors des faces), nrm.npy (normales), apercu_uv.png.
    python tools/bus_casa/carte_uv.py"""
import json, struct
from pathlib import Path
import numpy as np, cv2
ICI = Path(__file__).parent
SRC = Path(r'C:\dev\game\resultats_codex\city_bus_-_rigged__-5236.glb')
b = SRC.read_bytes(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin0 = 20 + n + 8
TY = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}; NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}
def acc(i):
    a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]; dt = TY[a['componentType']]; k = NC[a['type']]
    o = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0); st = bv.get('byteStride', 0) or k * np.dtype(dt).itemsize
    raw = np.frombuffer(b, np.uint8, count=st * (a['count'] - 1) + k * np.dtype(dt).itemsize, offset=o)
    return np.lib.stride_tricks.as_strided(raw.view(dt), (a['count'], k), (st, np.dtype(dt).itemsize)).copy()
m = next(m for m in j['meshes'] if m['name'].startswith('RoAZ_Low_RoAZ'))
p = m['primitives'][0]
P = acc(p['attributes']['POSITION']); N = acc(p['attributes']['NORMAL']); UV = acc(p['attributes']['TEXCOORD_0']); I = acc(p['indices']).reshape(-1, 3)
S = 1024
pos = np.full((S, S, 3), np.nan, np.float32); nrm = np.zeros((S, S, 3), np.float32)
px = UV * S - 0.5
for t in I:
    a, bb, c = px[t]
    x0, x1 = int(np.floor(min(a[0], bb[0], c[0]))), int(np.ceil(max(a[0], bb[0], c[0])))
    y0, y1 = int(np.floor(min(a[1], bb[1], c[1]))), int(np.ceil(max(a[1], bb[1], c[1])))
    x0, y0 = max(x0 - 1, 0), max(y0 - 1, 0); x1, y1 = min(x1 + 1, S - 1), min(y1 + 1, S - 1)
    if x1 < x0 or y1 < y0: continue
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    d = (bb[1] - c[1]) * (a[0] - c[0]) + (c[0] - bb[0]) * (a[1] - c[1])
    if abs(d) < 1e-9: continue
    l1 = ((bb[1] - c[1]) * (xs - c[0]) + (c[0] - bb[0]) * (ys - c[1])) / d
    l2 = ((c[1] - a[1]) * (xs - c[0]) + (a[0] - c[0]) * (ys - c[1])) / d
    l3 = 1 - l1 - l2; e = -0.02
    ins = (l1 >= e) & (l2 >= e) & (l3 >= e)
    if not ins.any(): continue
    L = np.stack([l1, l2, l3], -1)[ins]
    pos[ys[ins], xs[ins]] = L @ P[t]; nrm[ys[ins], xs[ins]] = L @ N[t]
np.save(ICI / 'pos.npy', pos); np.save(ICI / 'nrm.npy', nrm)
print('bornes', np.nanmin(pos.reshape(-1, 3), 0), np.nanmax(pos.reshape(-1, 3), 0), 'texels', np.isfinite(pos[..., 0]).sum())
# aperçu : R = longueur (avant rouge), V = hauteur, B = |normale x| (flancs bleus)
ok = np.isfinite(pos[..., 0]); im = np.zeros((S, S, 3), np.uint8)
lo, hi = np.nanmin(pos.reshape(-1, 3), 0), np.nanmax(pos.reshape(-1, 3), 0)
im[ok, 2] = (255 * (hi[2] - pos[ok, 2]) / (hi[2] - lo[2])).astype(np.uint8)
im[ok, 1] = (255 * (pos[ok, 1] - lo[1]) / (hi[1] - lo[1])).astype(np.uint8)
im[ok, 0] = (255 * np.clip(nrm[ok, 0] * 0.5 + 0.5, 0, 1)).astype(np.uint8)
cv2.imwrite(str(ICI / 'apercu_uv.png'), im)
