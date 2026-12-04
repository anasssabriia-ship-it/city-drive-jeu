"""Les entrées de club (modèle « Tahiti », tools/build_tahiti_beach.py) que l'utilisateur a posées sur la corniche
d'Aïn Diab dans Godot (tahiti_beach2..5, 2026-11-08) intégrées (sa demande : « le même garde-corps, enlever les garde-
corps de la porte, change tous les noms, derrière la porte un bâtiment comme derrière la Cascade, un peu en bas, noir ou
blanc ») :
  - chaque copie a son club : noms des panneaux, bannière, lettres (CLUBS ci-dessous) ;
  - sa terrasse (la dalle du modèle, 6 m au-delà du garde-corps de la promenade, au-dessus de la plage 3,3 m plus bas) :
    le garde-corps de la corniche ouvert sur sa largeur (build_corniche_ain_diab.py lit 'ouvertures'), son bord côté mer
    et ses deux bouts avec le garde-corps de la corniche (lames de pierre, tubes inox) ;
  - dessous, sur le sable, contre le mur de la promenade, un bâtiment bas (toit sous la terrasse), blanc (enduit de
    l'Opéra) ou noir, vitré côté mer.
Lit assets/godot/edits.json (sync de Godot), tools/corniche_ain_diab_plan.json. Écrit clubs.json et les textures des
noms dans assets/clubs_corniche/club_<k>/.
    python3 tools/clubs_corniche/plan.py"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.chdir(ROOT)
HERE = 'tools/clubs_corniche'
CLUBS = {   # copie Godot -> (lettres du grand panneau, panneau gauche, panneau du milieu, sous-titre, bannière, bâtiment)
    'tahiti_beach2': ('Oasis Beach Club', 'AZUR', 'LE KIOSQUE', '& PLAGE', 'AZUR', 'blanc'),
    'tahiti_beach3': ('Bahia Beach', 'MARINA', 'BAR À JUS', '& GRILLADES', 'MARINA', 'noir'),
    'tahiti_beach4': ('Sunset Lounge', 'LA PERGOLA', 'COCO BAR', '& BEACH LOUNGE', 'PERGOLA', 'blanc'),
    'tahiti_beach5': ('Atlantica Beach', 'OCÉANE', 'LE CABANON', '& FRUITS DE MER', 'OCÉANE', 'noir'),
}
X0, X1, DEPTH = -9.0, 30.0, 6.0            # (la dalle du modèle : x le long de la façade, y vers la mer)
PLAN = json.load(open('tools/corniche_ain_diab_plan.json'))
B = np.array(PLAN['sea_back']); WD = np.array(PLAN['width'])
S = np.r_[0, np.cumsum(np.linalg.norm(np.diff(B, axis=0), axis=1))]
T = np.gradient(B, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
C = np.array(PLAN['curb']); NS = np.c_[-T[:, 1], T[:, 0]]; NS *= np.sign(np.einsum('ij,ij->i', B - C, NS))[:, None]
PROM, DROP, ZB0 = 15.5, 3.05, -0.29        # (build_corniche_ain_diab.py)
def u_of(q): return float(S[int(np.argmin(np.linalg.norm(B - q, axis=1)))])
def at(u):
    i = min(int(np.searchsorted(S, u) - 1), len(B) - 2); i = max(i, 0); f = (u - S[i]) / (S[i + 1] - S[i])
    n = NS[i] * (1 - f) + NS[i + 1] * f; n /= np.linalg.norm(n)
    return B[i] * (1 - f) + B[i + 1] * f, n, min(float(np.interp(u, S, WD)), PROM)

SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf'; SERIF_B = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
rng = np.random.default_rng(11)
def board(text, sub, path, w=1600, h=300):        # (comme tools/prep_tahiti_beach_tex.py)
    x = np.linspace(0, 1, w)[None, :]; y = np.linspace(0, 1, h)[:, None]; gg = np.zeros((h, w))
    for _ in range(10):
        fr = rng.uniform(4, 30); ph = rng.uniform(0, 6.3)
        gg += rng.uniform(0.3, 1) * np.sin(2 * math.pi * fr * (y + 0.02 * np.sin(2 * math.pi * 1.5 * x + ph)) + ph)
    gg = (gg - gg.min()) / np.ptp(gg)
    wood = np.array([0.80, 0.62, 0.28])[None, None] * (0.85 + 0.25 * gg[..., None])
    wood *= 1 - 0.25 * gaussian_filter(rng.random((h, w)), 25)[..., None]
    im = Image.fromarray(np.clip(wood * 255, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=(70, 50, 30), width=14); d.rectangle([22, 22, w - 23, h - 23], outline=(120, 85, 40), width=4)
    size = int(h * (0.48 if sub else 0.56)); f = ImageFont.truetype(SERIF, size)
    while d.textlength(text, font=f) > w * 0.88: size -= 4; f = ImageFont.truetype(SERIF, size)
    d.text(((w - d.textlength(text, font=f)) / 2, int(h * (0.16 if sub else 0.2))), text, font=f, fill=(48, 32, 18))
    if sub:
        f2 = ImageFont.truetype(SERIF, int(h * 0.12)); d.text(((w - d.textlength(sub, font=f2)) / 2, int(h * 0.72)), sub, font=f2, fill=(60, 42, 24))
    im.save(path, quality=92)
def banner(text, path):
    im = Image.new('RGB', (600, 900), (238, 236, 232)); d = ImageDraw.Draw(im)
    size = 120; f = ImageFont.truetype(SERIF_B, size)
    while ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) > 840: size -= 6; f = ImageFont.truetype(SERIF_B, size)
    txt = Image.new('RGBA', (900, 200), (0, 0, 0, 0)); ImageDraw.Draw(txt).text((20, 20), text, font=f, fill=(180, 30, 35, 255))
    txt = txt.rotate(90, expand=True); im.paste(txt, (230, 0), txt)
    d.line([(180, 60), (180, 840)], fill=(180, 30, 35), width=6)
    im.filter(ImageFilter.GaussianBlur(0.6)).save(path, quality=92)

E = json.load(open('assets/godot/edits.json'))
out = {'_doc': __doc__.split('\n')[0], 'clubs': [], 'ouvertures': []}
for a in E['added']:
    if a['name'] not in CLUBS: continue
    k = a['name'].replace('tahiti_beach', '')
    m = np.array(a['matrix']).reshape(4, 4); X = m[0, [0, 2]]; Zc = m[2, [0, 2]]; O = m[3, [0, 2]]
    sea = -Zc / np.linalg.norm(Zc); al = X / np.linalg.norm(X)
    u0 = u_of(O); p, n, w = at(u0)
    y_wall = float((p + n * w - O) @ sea)                 # (le mur de la promenade, côté plage, dans le repère du modèle)
    us = sorted([u_of(O + al * X0), u_of(O + al * X1)])
    letters, left, mid, sub, ban, col = CLUBS[a['name']]
    d = f'assets/clubs_corniche/club_{k}'; os.makedirs(d, exist_ok=True)
    board(left, None, f'{d}/sign_left.jpg'); board(mid, sub, f'{d}/sign_mid.jpg', 1600, 280); banner(ban, f'{d}/banner.jpg')
    out['clubs'].append({'node': a['name'], 'k': k, 'letters': letters, 'tex': d, 'building': col, 'y_wall': round(y_wall, 2),
                         'z_beach': ZB0 - DROP, 'u': round(u0, 1), 'glb': f'club_corniche_{k}.glb'})
    out['ouvertures'].append([round(us[0], 2), round(us[1], 2)])
    print(a['name'], letters, 'u %.1f..%.1f' % tuple(us), 'mur à y %.2f' % y_wall, col)
# (2026-11-08) le café et le panneau de beach club posés par l'utilisateur dans Godot (lus dans ~/mygame/main.tscn : le
# café « vespucci_beach_cafe_3d_v2 », son socle 39,5 m ; le panneau « enseigne_club » (à la place du palmier repère)) : garde-
# corps ouvert sur leur largeur, pas de lampadaire ni de banc sous le café ('emprises')
import re
TSCN = open(os.path.expanduser('~/mygame/main.tscn')).read()
def node(name):
    m = re.search(r'\[node name="%s"[^\]]*\]\ntransform = Transform3D\(([^)]*)\)' % re.escape(name), TSCN)
    v = [float(x) for x in m.group(1).split(',')]
    return np.array([v[0], v[6]]) / np.hypot(v[0], v[6]), np.array([v[9], v[11]])     # (axe X du modèle, origine x z)
out['emprises'] = []
for name, half, pad in (('vespucci_beach_cafe_3d_v2', 19.75, 0.3), ('enseigne_club', 1.45, 0.2)):
    try: ax, O = node(name)
    except Exception: print('pas trouvé', name); continue
    us = sorted([u_of(O + ax * half), u_of(O - ax * half)])
    out['ouvertures'].append([round(us[0] - pad, 2), round(us[1] + pad, 2)])
    out['emprises'].append([round(us[0] - 1.0, 2), round(us[1] + 1.0, 2)])
    if 'cafe' in name:
        out['cafe'] = {'u': [round(us[0], 2), round(us[1], 2)]}
        fr = np.array([-ax[1], ax[0]])                      # (sa façade : +Z du glTF = vers la rue)
        if fr @ (O - B[int(np.argmin(np.linalg.norm(B - O, axis=1)))]) > 0: fr = -fr
        quad = [O + ax * sx * (half + .3) - fr * yb for sx, yb in ((-1, -2.4), (1, -2.4), (1, 8.2), (-1, 8.2))]
        R2 = [[round(float(x), 2), round(float(z), 2)] for x, z in quad]
        json.dump({'_doc': "tools/clubs_corniche/plan.py : le café de la corniche (posé dans Godot) : pas de voiture garée ni d'objet de la carte sous lui",
                   'replace': [R2], 'closedRoads': [R2], 'clearProps': [R2], 'noTrees': True}, open('assets/clubs_corniche/zone.json', 'w'))
    else: out['enseigne'] = {'pos': O.round(3).tolist()}
    print(name, 'u %.1f..%.1f' % tuple(us))
json.dump(out, open(f'{HERE}/clubs.json', 'w'), indent=1, ensure_ascii=False)
