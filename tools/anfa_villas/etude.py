"""Ã‰tude des 4 secteurs autour d'Anfa Place / El Hank envoyÃ©s par l'utilisateur le 2026-11-22 (captures du jeu
resultats_codex/3993533b, 7c2b42cd, c23e5678, ae3c6fa3 recalÃ©es sur la carte interactive) : oÃ¹ sont les terrains
encore vides (sol gris), c.-Ã -d. ni chaussÃ©e / trottoir / chemin, ni bÃ¢timent, ni vÃ©gÃ©tation des tuiles, ni parcelle de
villa dÃ©jÃ  posÃ©e (tous les plans de Codex + tools/villas_zones_vides), ni acteur du niveau (inventaire de Codex), ni zone
dÃ©jÃ  refaite (complexe balnÃ©aire, El Hank, plage d'Anfa, promenade), ni mer. Raster 1 m.
Sorties : vides.json (polygones des vides >= 400 m2, numÃ©rotÃ©s), comparaisons/anfa_villas_20261122/vides_plan.png.
    python tools/anfa_villas/etude.py"""
from pathlib import Path
import json, pickle, sys
import numpy as np, shapely, cv2
from shapely.geometry import Polygon, shape, box, mapping
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB
ICI = Path(__file__).parent; OUT = Path(r'C:\dev\game\comparaisons\anfa_villas_20261122'); OUT.mkdir(parents=True, exist_ok=True)
RC = Path(r'C:\dev\game\resultats_codex'); EX = Path('C:/dev/game/export_unreal')
SECTEURS = {'A_el_hank_nord': (-3136, -327, -1994, 239), 'B_rond_point_ouest': (-3842, 726, -2892, 1203),
            'C_arriere_anfa_place': (-3276, 528, -2329, 999), 'D_anfa_place': (-3410, 165, -2267, 731)}
X0, Y0, X1, Y1 = -3850, -330, -1990, 1210; W, H = X1 - X0, Y1 - Y0
def px(x, y): return (x - X0, y - Y0)
couches = {k: Image.new('L', (W, H), 0) for k in ('voirie', 'bati', 'vert', 'villas', 'acteurs', 'refait', 'maisons')}
dr = {k: ImageDraw.Draw(v) for k, v in couches.items()}
def poly(k, coords):
    if len(coords) >= 3: dr[k].polygon([px(*c) for c in coords], fill=255)
man = json.loads((EX / 'manifeste.json').read_text())
for t in man['tuiles']:
    b = t['bornes']
    if b[1] < X0 or b[0] > X1 or b[3] < Y0 or b[2] > Y1: continue
    o = t['origine']
    for node, prim, P, ids in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        k = ('voirie' if any(s in n for s in ('roads_', 'sidewalk', 'paths_', 'pedestrian')) else
             'bati' if 'building' in n else 'vert' if any(s in n for s in ('vegetation', 'forest', 'park', 'grass')) else None)
        if not k: continue
        P = np.asarray(P, float); I = np.asarray(ids).reshape(-1, 3)
        for a, b_, c in I: poly(k, [(P[q][0] + o[0], P[q][2] + o[2]) for q in (a, b_, c)])
# villas dÃ©jÃ  posÃ©es (tous les plans connus)
nv = 0
for f in RC.glob('*/plan_parcelles.pkl'):
    for v in pickle.loads(f.read_bytes()).get('placed', []):
        g = shape(v['parcel'])
        if g.bounds[2] < X0 or g.bounds[0] > X1 or g.bounds[3] < Y0 or g.bounds[1] > Y1: continue
        for gg in getattr(g, 'geoms', [g]): poly('villas', list(gg.exterior.coords)); nv += 1
# (2026-11-23) maisons reellement dans le jeu (Donnees/villas_cotieres_implantation.json) : la carte interactive n'en
# montre qu'une partie. Emprise de la maison (dimensions du modele x echelle) + 7 m de jardin autour.
import math
_mod = {m['id']: m['maison']['dimensions_blender_m'] for m in json.loads((RC / 'remplacement_villas_cotieres' / 'modeles_prets.json').read_text())}
nm = 0
for c_ in json.loads(Path(r'C:\dev\Casa\Donnees\villas_cotieres_implantation.json').read_text())['cells']:
    for h in c_['houses']:
        x, y = h[1] / 100, h[2] / 100
        if not (X0 - 50 < x < X1 + 50 and Y0 - 50 < y < Y1 + 50): continue
        Wm, Dm, _ = _mod.get(h[0], (12, 12, 6)); t = math.radians(h[4]); U = np.array([math.cos(t), math.sin(t)]); V = np.array([-U[1], U[0]])
        a_, b_ = Wm * h[5] / 2 + 7, Dm * h[6] / 2 + 7
        poly('maisons', [tuple(np.array([x, y]) + sx * U * a_ + sy * V * b_) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))]); nm += 1
print('maisons du jeu dans le cadre :', nm)
# acteurs du niveau (emprises), sauf les trÃ¨s grands (sol, mer)
for a in json.loads((RC / 'remplacement_villas_cotieres' / 'inventaire_acteurs.json').read_text()):
    mn, mx = a.get('min_game'), a.get('max_game')
    if not mn or (mx[0] - mn[0]) * (mx[1] - mn[1]) > 40000 or mx[0] < X0 or mn[0] > X1 or mx[1] < Y0 or mn[1] > Y1: continue
    poly('acteurs', [(mn[0], mn[1]), (mx[0], mn[1]), (mx[0], mx[1]), (mn[0], mx[1])])
# zones dÃ©jÃ  refaites
for f, cle in [(r'C:\dev\game\tools\complexe_balneaire_2\zone.json', 'polygone'), (r'C:\dev\game\tools\el_hank\terrain.json', 'terrain'),
               (r'C:\dev\game\tools\anfa_cote\plage.json', 'plage'), (r'C:\dev\game\tools\promenade_hassan2\zone_marquage.json', None)]:
    if not Path(f).exists(): continue
    d = json.loads(Path(f).read_text()); g = shape(d) if cle is None and 'type' in d else Polygon(d[cle] if cle else d.get('zone', d))
    for gg in getattr(g, 'geoms', [g]): poly('refait', list(gg.exterior.coords))
A = {k: np.array(v) > 0 for k, v in couches.items()}
# mer
c = json.load(open(r'C:\dev\game\assets\map\map.json')); r = np.array(Image.open(r'C:\dev\game\assets\map\shore.png')); r = r[..., 0] if r.ndim == 3 else r
pxm = c['size'] / r.shape[0]; ys, xs = np.mgrid[Y0:Y1, X0:X1] + 0.5
ii = np.clip(((ys - c['minZ']) / pxm).astype(int), 0, r.shape[0] - 1); jj = np.clip(((xs - c['minX']) / pxm).astype(int), 0, r.shape[1] - 1)
A['mer'] = r[ii, jj] > 0.5
A['bati'] = cv2.dilate(A['bati'].astype(np.uint8), np.ones((7, 7), np.uint8)) > 0       # 3 m autour des bÃ¢timents
# plan : mosaÃ¯que de la carte interactive (0,64 px/m, origine -9300,-2900) recadrÃ©e, Ã  1 px/m
T = sorted((RC / 'carte_interactive_casa').glob('v_*'), key=lambda p: p.stat().st_mtime)[-1]
fond = np.zeros((H, W, 3), np.uint8)
for i in range(4, 13):
    for j in range(3, 12):
        f = T / f'm_{i}_{j}.jpg'
        if not f.exists(): continue
        im = cv2.imread(str(f)); x = -9300 + i * 480 / 0.64; y = -2900 + j * 270 / 0.64
        im = cv2.resize(im, (int(480 / 0.64), int(270 / 0.64)))
        xa, ya = int(x - X0), int(y - Y0); xb, yb = max(xa, 0), max(ya, 0); xe, ye = min(xa + im.shape[1], W), min(ya + im.shape[0], H)
        if xe > xb and ye > yb: fond[yb:ye, xb:xe] = im[yb - ya:ye - ya, xb - xa:xe - xa]
# villas réellement dans le jeu : gazon des jardins sur la carte interactive (les plans de Codex contiennent d'anciennes passes)
hsv = cv2.cvtColor(fond, cv2.COLOR_BGR2HSV)
A['plans'] = A.pop('villas')
A['villas'] = cv2.morphologyEx(((hsv[..., 0] > 30) & (hsv[..., 0] < 75) & (hsv[..., 1] > 110) & (hsv[..., 2] > 70)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) > 0
# toits des maisons (blancs / beiges clairs) : maison déjà là, même sans gazon
A['toits'] = cv2.dilate(((hsv[..., 2] > 185) & (hsv[..., 1] < 70)).astype(np.uint8), np.ones((11, 11), np.uint8)) > 0
occ = np.zeros((H, W), bool)
for k, v in A.items():
    if k != 'plans': occ |= v
libre = cv2.morphologyEx((~occ).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
n, lab, st, _ = cv2.connectedComponentsWithStats(libre, 8)
vides = []
for k in range(1, n):
    if st[k, cv2.CC_STAT_AREA] < 400: continue
    cs, _ = cv2.findContours((lab == k).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    g = Polygon([(X0 + p[0][0], Y0 + p[0][1]) for p in max(cs, key=len)]).simplify(1.5).buffer(0)
    sect = [s for s, bb in SECTEURS.items() if box(*bb).intersects(g)]
    if not sect: continue
    vides.append(dict(n=len(vides) + 1, aire=round(g.area), secteurs=sect, centre=[round(g.centroid.x), round(g.centroid.y)], poly=mapping(g)))
json.dump(vides, open(ICI / 'vides.json', 'w'), indent=1)
vue = fond.copy()
cou = {'villas': (60, 200, 60), 'acteurs': (200, 120, 40), 'refait': (200, 60, 200)}
for k, col in cou.items():
    m = A[k]; vue[m] = (vue[m] * 0.6 + np.array(col) * 0.4).astype(np.uint8)
vl = lab > 0; keep = np.zeros_like(vl)
for v in vides:
    pts = np.array([(x - X0, y - Y0) for x, y in v['poly']['coordinates'][0]], np.int32)
    cv2.fillPoly(keep.view(np.uint8), [pts], 1)
vue[keep] = (vue[keep] * 0.45 + np.array((40, 40, 255)) * 0.55).astype(np.uint8)
for s, (a, b, c_, d) in SECTEURS.items():
    cv2.rectangle(vue, (a - X0, b - Y0), (c_ - X0, d - Y0), (255, 255, 255), 2); cv2.putText(vue, s, (a - X0 + 6, b - Y0 + 24), 0, 0.8, (255, 255, 255), 2)
for v in vides:
    cv2.putText(vue, str(v['n']), (v['centre'][0] - X0 - 8, v['centre'][1] - Y0 + 8), 0, 0.7, (255, 255, 255), 2)
cv2.imwrite(str(OUT / 'vides_plan.png'), vue)
print('villas dÃ©jÃ  posÃ©es dans le cadre :', nv, '; vides :', len(vides), 'total %.0f m2' % sum(v['aire'] for v in vides))
for v in vides: print(v['n'], v['aire'], v['centre'], v['secteurs'])

