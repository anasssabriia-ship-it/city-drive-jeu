"""Murs à grille des maillages de jardin de Codex (villas_fideles_catalogue_20261119/amenagements/parcelle_<clé>.glb, fusionnés
dans /Game/Casa/VillasCotieresVille/Parcelles) là où le kit de clôture (SM_ClotureJardin_MurBas) n'a pas posé de muret :
on en extrait le tracé (faces du dessus des matériaux mur_*, au-dessus de 1 m) et on écrit des tronçons de muret épais (0,6 m,
englobe le mur à grille de 0,5 m) dans murs_jardins.json ; murs_hauts.py les pose (muret + haie taillée, puis rehausse + bac).
Repère : UE (cm) = origine de la cellule + (x, z) du GLB x 100.
    python tools/villas_reference/murs_jardins.py"""
from pathlib import Path
import json, struct, sys, collections
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).parent)); from haies_taillees import lire
A = Path(r'C:\dev\game\resultats_codex\villas_fideles_catalogue_20261119\amenagements')
impl = json.loads(Path(r'C:\dev\Casa\Donnees\villas_cotieres_implantation.json').read_text())
orig = {c['key']: c['origin_cm'] for c in impl['cells']}
_, g = lire(Path(r'C:\dev\Casa\Donnees\instances.bin.bak-20261120-murs').read_bytes())
_K = np.concatenate([m for (a, b), m in g if a in ('SM_ClotureJardin_MurBas', 'SM_ClotureJardin_Mur') or a.startswith('SM_ClotureJardin_Entree') or a.startswith('SM_ClotureJardin_Balustrade')])
_ux = _K[:, 0:2]                                                  # axe X de la pièce, longueur = demi-longueur x 100 cm
_pts = np.concatenate([_K[:, 9:11] + _ux * f for f in np.linspace(-100, 100, 5)])  # points le long de chaque pièce (pièce de 2 m)
kit = cKDTree(_pts)

def lire_glb(f):
    b = f.read_bytes(); n = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + n]); B = 20 + n + 8
    def acc(i):
        a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; o = B + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        dt = {5126: '<f4', 5125: '<u4', 5123: '<u2'}[a['componentType']]; c = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a['type']]
        x = np.frombuffer(b, dt, a['count'] * c, o); return x.reshape(-1, c) if c > 1 else x
    for p in j['meshes'][0]['primitives']:
        if j['materials'][p['material']]['name'].startswith(('mur_', 'chaperon')):
            yield acc(p['attributes']['POSITION']), acc(p['indices']).astype(np.int64).reshape(-1, 3)

segments = []; st = collections.Counter()
for f in sorted(A.glob('parcelle_*.glb')):
    cle = f.stem.removeprefix('parcelle_')
    if cle not in orig: st['cellule absente'] += 1; continue
    o = np.array(orig[cle][:2], float)
    for P, T in lire_glb(f):
        tri = P[T]; nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
        haut = (np.abs(nrm[:, 1]) > .9) & (tri[:, :, 1].mean(1) > .6)
        T = T[haut]
        if not len(T): continue
        # composantes connexes par sommets confondus (1 mm)
        cle_s = np.round(P[:, [0, 2]] * 1000).astype(np.int64); _, uid = np.unique(cle_s, axis=0, return_inverse=True); uid = uid.ravel()
        par = np.arange(uid.max() + 1)
        def r(x):
            while par[x] != x: par[x] = par[par[x]]; x = par[x]
            return x
        for a_, b_, c_ in uid[T]:
            ra, rb, rc = r(a_), r(b_), r(c_); par[rb] = ra; par[r(rc)] = ra
        grp = collections.defaultdict(list)
        for t in T: grp[r(uid[t[0]])].extend(t)
        for idx in grp.values():
            q = P[np.unique(idx)][:, [0, 2]]
            c = q.mean(0); u, s, vt = np.linalg.svd(q - c, full_matrices=False); d = vt[0]
            proj = (q - c) @ d; w = np.ptp((q - c) @ vt[1]); L = np.ptp(proj)
            if L < .6 or w > .9: st['rejeté'] += 1; continue
            m0 = c + d * (proj.min() + proj.max()) / 2
            segments.append((o + m0 * 100, d, L * 100))
print('segments de mur dans les jardins', len(segments), dict(st))
# dédoublonnage (le dessus du mur et son chaperon donnent deux fois le même tracé) : même centre à 0,8 m près et parallèles
_C = np.array([c for c, d, L in segments]); _D = np.array([d for c, d, L in segments]); _L = np.array([L for c, d, L in segments])
ordre = np.argsort(-_L); garde = np.ones(len(segments), bool); _kd = cKDTree(_C)
for i in ordre:
    if not garde[i]: continue
    for j in _kd.query_ball_point(_C[i], 80):
        if j != i and garde[j] and _L[j] <= _L[i] and abs(_D[i] @ _D[j]) > .95: garde[j] = False
segments = [s_ for s_, k in zip(segments, garde) if k]; print('après dédoublonnage', len(segments))
# on garde ceux qui ne sont pas déjà couverts par le kit (échantillons tous les 0,5 m à moins de 1,2 m d'une pièce du kit)
murs = []
for C, d, L in segments:
    ts = np.linspace(-L / 2, L / 2, max(2, int(L / 50)))
    pts = C + np.outer(ts, d)
    dist, _ = kit.query(pts)
    if (dist < 45).mean() > .5: continue
    n = max(1, int(np.ceil(L / 200))); l = L / n; yaw = float(np.degrees(np.arctan2(d[1], d[0])))
    for k in range(n):
        p = C + d * (-L / 2 + (k + .5) * l); murs.append([float(p[0]), float(p[1]), 16.0, yaw, float(l / 200), 2.0, 1.15])
Path(__file__).with_name('murs_jardins.json').write_text(json.dumps(murs))
print('tronçons de muret à poser', len(murs))
# seulement les murs côté rue (un côté dans une parcelle, l'autre dehors), comme les bacs de murs_hauts.py
import pickle, ast, shapely
from shapely.geometry import shape
RC = Path(r'C:\dev\game\resultats_codex')
vs = pickle.loads((RC / 'villas_fideles_catalogue_20261119' / 'plan_parcelles.pkl').read_bytes())['placed'] + pickle.loads((RC / 'villas_zones_rouges_20261119' / 'plan_parcelles.pkl').read_bytes())['placed']
U = shapely.union_all([shape(ast.literal_eval(v['parcel']) if isinstance(v['parcel'], str) else v['parcel']) for v in vs]); shapely.prepare(U)
a = np.array(murs); t = np.radians(a[:, 3]); nn = np.c_[-np.sin(t), np.cos(t)]; P = a[:, :2] / 100
i1 = shapely.contains_xy(U, *(P + nn * 2.5).T); i2 = shapely.contains_xy(U, *(P - nn * 2.5).T)
rue = i1 ^ i2
murs = a[rue].tolist()
Path(__file__).with_name('murs_jardins.json').write_text(json.dumps(murs)); print('dont côté rue', len(murs))
# et à moins de 7 m du bord de chaussée (roads.json)
_r = json.loads(Path(r'C:\dev\game\assets\roads.json').read_text(encoding='utf8')); _M, _W = [], []
for _e in _r['edges']:
    _p = np.array(_e[5:], float).reshape(-1, 2) / 10
    for _a, _b in zip(_p[:-1], _p[1:]):
        _n = max(1, int(np.linalg.norm(_b - _a) / 2))
        for _k in range(_n): _M.append(_a + (_b - _a) * (_k + .5) / _n); _W.append(_e[2] / 10)
_d, _i = cKDTree(np.array(_M)).query(np.array(murs)[:, :2] / 100)
_M = np.array(_M); murs = np.array(murs); ok = _d - np.array(_W)[_i] / 2 < 7
# +n (côté -sin, cos du lacet) tourné vers la chaussée : c'est le côté du bac planté dans murs_hauts.py
_t = np.radians(murs[:, 3]); _n = np.c_[-np.sin(_t), np.cos(_t)]; _v = _M[_i] - murs[:, :2] / 100
murs[(_n * _v).sum(1) < 0, 3] += 180
murs = murs[ok].tolist()
Path(__file__).with_name('murs_jardins.json').write_text(json.dumps(murs)); print('dont à moins de 7 m de la chaussée', len(murs))
