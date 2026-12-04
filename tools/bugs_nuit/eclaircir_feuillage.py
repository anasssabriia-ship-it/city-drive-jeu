"""Bugs nuit (2026-12-01) : buissons et palmiers rendus en masses noires au pied des bâtiments Godot (vetuste_light au
départ, près du café Aria : capture casa_050 de l'étude Sleeping Dogs). Même défaut, moins visible et non traité ici :
rangee_light, mixte_med_light, oiseaux_light (passer leur nom en argument, puis importer comme importer_feuillage.py).
Cause : ces bâtiments n'ont qu'un matériau (« rebuilt ») et une texture couleur (« c_net ») ; les texels des plantes y sont
noirs ou olive très sombre (sRGB ~35,31,12, albédo linéaire ~0,015) : aucune lumière ne les sort du noir.
Correction (texture seulement, le maillage et le matériau ne changent pas) :
  1. triangles candidats : normale hors des axes du bâtiment (les murs, fenêtres et la fresque sont alignés) et texels
     sombres ou olive ;
  2. îlots UV de ces triangles : gardés s'ils contiennent de l'olive (>= 4 %) et sont sombres, ou s'ils sont presque
     entièrement noirs sans aucun triangle aligné (palmes noires) -> masque du feuillage (contrôle : rendu Blender) ;
  3. dans le masque : olive -> gain commun vers un vert de feuillage plausible ; noir -> ombre interne verte variée.
    python tools/bugs_nuit/eclaircir_feuillage.py [batiment ...]
Sorties : tools/bugs_nuit/textures/<batiment>_c_net.png (+ .avant_bugs.png, _masque.png)"""
import json, struct, io, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

SRC = Path(r'C:\dev\game\assets\godot')
OUT = Path(__file__).with_name('textures'); OUT.mkdir(exist_ok=True)
BATIMENTS = sys.argv[1:] or ['vetuste_light']
CIBLE = np.array([72., 96., 46.])          # sRGB moyen visé pour le feuillage

def lin(x): x = np.asarray(x, float) / 255.; return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)
def srgb(x): x = np.clip(x, 0, 1); return 255. * np.where(x <= 0.0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - 0.055)
def lum(L): return 0.2126 * L[..., 0] + 0.7152 * L[..., 1] + 0.0722 * L[..., 2]

def charger(nom):
    d = (SRC / (nom + '.glb')).read_bytes()
    l, = struct.unpack_from('<I', d, 12); j = json.loads(d[20:20 + l]); b0 = 20 + l + 8
    def acc(i):
        a = j['accessors'][i]; bv = j['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3}[a['type']]; dt = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]
        r = np.frombuffer(d, dtype=dt, count=a['count'] * n, offset=b0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0))
        return r.reshape(-1, n) if n > 1 else r
    pr = j['meshes'][0]['primitives'][0]
    P = acc(pr['attributes']['POSITION']).astype(float); UV = acc(pr['attributes']['TEXCOORD_0']).astype(float)
    I = acc(pr['indices']).reshape(-1, 3)
    im = next(i for i in j['images'] if i.get('name') == 'c_net'); bv = j['bufferViews'][im['bufferView']]
    C = np.asarray(Image.open(io.BytesIO(d[b0 + bv.get('byteOffset', 0): b0 + bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB')).astype(float)
    return P, UV, I, C

def raster(UV, I, sel, W, H):
    M = Image.new('L', (W, H), 0); dr = ImageDraw.Draw(M)
    for t in np.nonzero(sel)[0]:
        dr.polygon([(float(u % 1 * W), float(v % 1 * H)) for u, v in UV[I[t]]], fill=255, outline=255)
    return np.asarray(M) > 0

for nom in BATIMENTS:
    P, UV, I, C = charger(nom); H, W = C.shape[:2]
    A, B, Cc = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
    N = np.cross(B - A, Cc - A); ar = np.linalg.norm(N, axis=1) + 1e-12; N = N / ar[:, None]
    hor = np.abs(N[:, 1]) < 0.3
    az = np.degrees(np.arctan2(N[hor, 2], N[hor, 0])) % 90
    h, e = np.histogram(az, bins=90, range=(0, 90), weights=ar[hor]); th0 = e[h.argmax()] + 0.5
    dev = np.abs(((np.degrees(np.arctan2(N[:, 2], N[:, 0])) - th0) + 45) % 90 - 45)
    aligne = (np.abs(N[:, 1]) > 0.97) | ((np.abs(N[:, 1]) < 0.1) & (dev < 8))
    def samp(w):
        uv = (UV[I] * w[None, :, None]).sum(1)
        return C[np.clip((uv[:, 1] % 1) * H, 0, H - 1).astype(int), np.clip((uv[:, 0] % 1) * W, 0, W - 1).astype(int)]
    cols = np.stack([samp(np.array(w)) for w in ([1/3, 1/3, 1/3], [.6, .2, .2], [.2, .6, .2], [.2, .2, .6])])
    olive_t = ((cols[..., 2] < 0.6 * cols[..., 1]) & (cols[..., 0] < 1.35 * cols[..., 1]) & (cols[..., 1] > 10) & (cols.max(2) < 120)).mean(0)
    noir_t = (cols.max(2) < 30).mean(0)
    cand = (~aligne) & ((olive_t > 0) | (noir_t >= 0.5))
    M = raster(UV, I, cand, W, H); AM = raster(UV, I, aligne, W, H)
    lab, nl = ndimage.label(M); idx = np.arange(1, nl + 1)
    R, G, Bc = C[..., 0], C[..., 1], C[..., 2]
    ol = (Bc < 0.6 * G) & (R < 1.35 * G) & (G > 10) & (C.max(2) < 120)
    dk = C.max(2) < 30
    n = ndimage.sum(np.ones_like(M), lab, idx); fo = ndimage.sum(ol, lab, idx) / n; fd = ndimage.sum(dk, lab, idx) / n
    fa = ndimage.sum(AM, lab, idx) / n
    keep = ((fo >= 0.04) & (fo + fd >= 0.6) & (n >= 30)) | ((fd >= 0.85) & (fa < 0.05) & (n >= 200))
    F = np.isin(lab, idx[keep])
    # recoloration dans le masque
    L = lin(C); moy = lin(CIBLE)
    olf = F & ol
    gain = np.clip(lum(moy) / max(lum(L[olf]).mean(), 1e-4), 1.0, 8.0) if olf.any() else 1.0
    out = L.copy()
    f = L[olf] * gain
    out[olf] = 0.7 * f + 0.3 * moy * (f.sum(1, keepdims=True) / moy.sum())
    rng = np.random.default_rng(7)
    bruit = ndimage.gaussian_filter(rng.random((H, W)), 3); bruit = (bruit - bruit.min()) / (np.ptp(bruit) + 1e-6)
    reste = F & ~ol
    k = (0.35 + 0.45 * bruit[reste])[:, None]
    out[reste] = np.maximum(L[reste], moy * k)
    res = srgb(out).round().clip(0, 255).astype(np.uint8)
    Image.fromarray(res).save(OUT / (nom + '_c_net.png'))
    Image.fromarray(C.astype(np.uint8)).save(OUT / (nom + '_c_net.avant_bugs.png'))
    Image.fromarray((F * 255).astype(np.uint8)).save(OUT / (nom + '_masque.png'))
    print(nom, 'axe %.1f' % th0, 'ilots %d gardes %d' % (nl, keep.sum()), 'masque %.3f' % F.mean(), 'gain %.2f' % gain,
          'avant', C[F].mean(0).round(1), 'apres', res[F].mean(0).round(1), flush=True)
