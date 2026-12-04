"""Écume et vagues (2026-11-23) :
  assets/presque_gratuit/ecume.glb : ruban le long de tout le rivage (contour 0,5 de assets/map/shore.png, mer retirée sous
    la plage élargie d'Anfa), du bord jusqu'à 35 m vers le large, à -0,32 m (mer -0,35). UV0 : u = abscisse / 20 m,
    v = 0 au bord -> 1 au large (le matériau M_Ecume fait avancer des lignes de vagues vers la côte et les brise au bord).
  assets/presque_gratuit/gerbes.glb : gerbes de vague contre le mur de la promenade Hassan II (garde-corps
    SM_GardeCorps_Corniche de instances.bin, modules à moins de 14 m de la mer) : un plan vertical 7 x 6 m tous les ~10 m,
    côté mer, UV1.x = phase (0..1) pour que les gerbes ne partent pas ensemble (matériau M_Gerbe, atlas 4 x 4).
    python tools/presque_gratuit/ecume.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, LineString
from PIL import Image, ImageDraw
from skimage import measure
from scipy.ndimage import uniform_filter1d, distance_transform_edt
sys.path.insert(0, str(Path(__file__).parent)); import glbw
sys.path.insert(0, r'C:\dev\game\tools\villas_reference'); from haies_taillees import lire
OUT = Path(r'C:\dev\game\assets\presque_gratuit'); OUT.mkdir(parents=True, exist_ok=True)
c = json.load(open(r'C:\dev\game\assets\map\map.json')); r = np.array(Image.open(r'C:\dev\game\assets\map\shore.png')).astype(np.float32)
r = r[..., 0] if r.ndim == 3 else r; px = c['size'] / r.shape[0]   # (valeurs brutes, mer si > 0,5 comme mer_maillage.py)
# mer retirée sous la plage élargie d'Anfa (comme mer_maillage.py)
pl = json.loads(Path(r'C:\dev\game\tools\anfa_cote\plage.json').read_text())['retirer_mer']
im = Image.new('L', (r.shape[1], r.shape[0]), 0)
ImageDraw.Draw(im).polygon([((x - c['minX']) / px, (y - c['minZ']) / px) for x, y in pl], fill=1)
mer = (r > 0.5) & ~np.array(im, bool)
from scipy.ndimage import label as _lab
_l, _n = _lab(mer); _t = np.bincount(_l.ravel()); _t[0] = 0; mer = _l == _t.argmax()          # (la mer seule : pas les petites taches de la carte)
X = lambda j: c['minX'] + (j + 0.5) * px; Y = lambda i: c['minZ'] + (i + 0.5) * px
def est_mer(p):
    i, j = int((p[1] - c['minZ']) / px), int((p[0] - c['minX']) / px)
    return 0 <= i < mer.shape[0] and 0 <= j < mer.shape[1] and mer[i, j]
morceaux = []; long_tot = 0
for cc in measure.find_contours(mer.astype(np.float32), 0.5):
    if len(cc) < 30: continue
    L = np.c_[X(cc[:, 1]), Y(cc[:, 0])]
    ls = LineString(L).simplify(1.0)
    if ls.length < 60: continue
    L = np.array([ls.interpolate(s).coords[0] for s in np.arange(0, ls.length, 4.0)])
    if len(L) < 4: continue
    L = np.c_[uniform_filter1d(L[:, 0], 5, mode='nearest'), uniform_filter1d(L[:, 1], 5, mode='nearest')]
    T = np.gradient(L, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9; Ng = np.c_[-T[:, 1], T[:, 0]]
    vote = np.mean([est_mer(p + n * 12) for p, n in zip(L[::5], Ng[::5])])
    if vote > 0.5: L = L[::-1]                                     # la mer doit être à droite (côté larg_d)
    P, I, UV = glbw.ruban(L, 1.5, 35.0, -0.32, 1 / 20.0)
    P[:, 1] = -0.32; I = glbw.vers_le_haut(P, I)
    morceaux.append(('ecume', P, I, UV, None)); long_tot += ls.length
glbw.ecrire(OUT / 'ecume.glb', [('ecume', np.concatenate([m[1] for m in morceaux]),
                                 np.concatenate([m[2] + sum(len(q[1]) for q in morceaux[:k]) for k, m in enumerate(morceaux)]),
                                 np.concatenate([m[3] for m in morceaux]), None)], 'ecume')
print('écume : rivage %.1f km, %d triangles' % (long_tot / 1000, sum(len(m[2]) for m in morceaux)))
# --- gerbes contre le mur de la promenade
_, groupes = lire(Path(r'C:\dev\Casa\Donnees\instances.bin').read_bytes())
G = np.concatenate([m for (a, b), m in groupes if a == 'SM_GardeCorps_Corniche'])
pos = G[:, 9:11] / 100.0
dm = distance_transform_edt(~mer) * px                                     # distance à la mer (m)
def dmer(p):
    i, j = int((p[1] - c['minZ']) / px), int((p[0] - c['minX']) / px)
    return dm[i, j] if 0 <= i < dm.shape[0] and 0 <= j < dm.shape[1] else 1e9
proches = np.array([dmer(p) < 14 for p in pos])
P_ = []; I_ = []; U0 = []; U1 = []; rng = np.random.default_rng(7); pris = []
for p, m in zip(pos[proches], G[proches]):
    if any(np.hypot(*(p - q)) < 10 for q in pris): continue
    u = m[0:2] / (np.linalg.norm(m[0:2]) + 1e-9)                              # axe du module
    n = np.array([-u[1], u[0]])
    if not est_mer(p + n * 12) and dmer(p + n * 12) > dmer(p - n * 12): n = -n   # vers la mer
    b = p + n * 1.8; a0 = b - u * 3.5; a1 = b + u * 3.5; ph = rng.random(); k = len(P_)
    z0, z1 = -0.4, 5.6
    for (x, y), z, uv in [(a0, z0, (0, 1)), (a1, z0, (1, 1)), (a1, z1, (1, 0)), (a0, z1, (0, 0))]:
        P_.append((x, z, y)); U0.append(uv); U1.append((ph, ph))
    I_ += [(k, k + 1, k + 2), (k, k + 2, k + 3)]; pris.append(p)
if P_:
    glbw.ecrire(OUT / 'gerbes.glb', [('gerbe', np.array(P_), np.array(I_), np.array(U0), np.array(U1))], 'gerbes')
print('gerbes : %d plans le long du mur (%d modules de garde-corps près de la mer sur %d)' % (len(pris), proches.sum(), len(pos)))
