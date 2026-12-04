"""Marquage du boulevard le long de la promenade Hassan II, comme sur les images de l'utilisateur (2026-11-21) :
  - par chaussée (deux sens, 9-11 m) : 3 voies, pointillés blancs 3 m / 5 m entre voies, lignes de rive continues (0,15 m,
    0,3 m du bord) ; partie large (entrée du tunnel) : voies de ~3,5 m, double ligne continue au milieu ;
  - à chaque carrefour (chaussees.json) : passage piéton = zébra 3 m + plateau surélevé en briques rouges à quadrillage blanc
    (6 m, 8 cm, rampes de 0,8 m) + zébra 3 m, sur toute la largeur de chaque chaussée (dos d'âne bas de la photo) ;
  - zone_marquage.json : emprise où l'ancien marquage est retiré (chaussées du boulevard, hors rues adjacentes).
Écrit geometrie.json (triangles par rôle, avec UV) lu par blender_marquages.py.
    python tools/promenade_hassan2/marquages.py"""
from pathlib import Path
import json, math
import numpy as np, shapely
from shapely.geometry import shape, LineString, Polygon
ICI = Path(__file__).resolve().parent
C = json.loads((ICI / 'chaussees.json').read_text()); PR = C['profils']; CAR = C['carrefours']
R = shape(json.loads((ICI / 'routes_boulevard.json').read_text()))
Z_ROUTE = 0.05; Z_MARQ = Z_ROUTE + 0.012; H_PLAT = 0.08; RAMPE = 0.8
DASH, GAP, LARG, RIVE = 3.0, 5.0, 0.15, 0.3
G = {'blanc': [], 'plateau': [], 'bitume': []}                                     # triangles [(x, y, z, u, v) * 3]

def P(i, d):                                                         # point du profil i à la distance d du bord
    p = PR[i]; t = np.array(p[3:5]); nv = np.array([-t[1], t[0]])
    if nv[1] < 0: nv = -nv
    return np.array(p[1:3]) + nv * d
def quad(role, a, b, c, d, z, uv=None):
    uv = uv or [(0, 0), (1, 0), (1, 1), (0, 1)]
    q = [(*a, z), (*b, z), (*c, z), (*d, z)]
    G[role] += [[(*q[0], *uv[0]), (*q[1], *uv[1]), (*q[2], *uv[2])], [(*q[0], *uv[0]), (*q[2], *uv[2]), (*q[3], *uv[3])]]

# carrefours -> passages (s du centre) : au centre des courts, aux deux bouts des longs
# (2026-11-23b, l'utilisateur : « le passage piéton 16, il faut le déplacer à 17 ») carrefour x -594 -> profil x -576
DEPLACES = {979: 997}
passages = []
for c in CAR:
    if c['fin'] - c['debut'] > 60: passages += [c['debut'] - 8, c['fin'] + 8]
    else: passages.append(DEPLACES.get(c['s'], c['s']))
# (passage vu sur l'image retouchée de l'utilisateur, x -470 : imposé) ; passages à moins de 30 m fusionnés
IMPOSES_X = [-470.0, -576.0]   # (2026-11-23b : -576 = trait 17 de l utilisateur, le passage 16 y est déplacé)
for xi in IMPOSES_X: passages.append(int(np.argmin([abs(p_[1] - xi) for p_ in PR])))
passages = sorted(s for s in passages if 10 < s < len(PR) - 10)
fus = []
for s in passages:
    if fus and s - fus[-1][-1] < 30: fus[-1].append(s)
    else: fus.append([s])
passages = [int(round(np.mean(g))) if len(g) > 1 and not any(abs(PR[x][1] - xi) < 3 for x in g for xi in IMPOSES_X) else
            next((x for x in g if any(abs(PR[x][1] - xi) < 3 for xi in IMPOSES_X)), g[0]) for g in fus]
coeur = set()
for c in CAR:
    if c['fin'] - c['debut'] <= 60: coeur |= set(range(c['debut'] - 3, c['fin'] + 4))
bloque = set(coeur)
for s in passages: bloque |= set(range(s - 7, s + 8))                 # pas de lignes de voie sur les passages

def _brut(i):
    segs = PR[i][5]
    if len(segs) >= 2 and all(6 < b - a < 14 for a, b in segs[:2]): return [tuple(s) for s in segs[:2]], False
    if len(segs) >= 1 and 14 <= segs[0][1] - segs[0][0] < 45: return [tuple(segs[0])], True
    return [], False
# bords lissés (moyenne glissante sur 21 coupes, par type de profil et par chaussée) : lignes sans ondulation
_B = [_brut(i) for i in range(len(PR))]
_L = {}
for large, nch in ((False, 2), (True, 1)):
    for k in range(nch):
        for j in (0, 1):
            v = np.array([b[0][k][j] if b[0] and b[1] == large and k < len(b[0]) else np.nan for b in _B])
            if large:                       # (2026-11-23b, zone jaune 43) la voie qui rejoint gonflait la chaussée large sur
                _m = v.copy()               # ~15 coupes : la double ligne du milieu ondulait. Médiane glissante sur 51 coupes.
                for i in np.nonzero(~np.isnan(v))[0]:
                    _seg = v[max(0, i - 25):i + 26]; _m[i] = np.nanmedian(_seg)
                v = _m
            ok = ~np.isnan(v); w = 10; out = v.copy()
            for i in np.nonzero(ok)[0]:
                seg = v[max(0, i - w):i + w + 1]; out[i] = np.nanmean(seg)
            _L[(large, k, j)] = out
def chaussees(i):
    """morceaux (d0, d1) à marquer au profil i (lissés) : 2 sens normaux, ou une large chaussée unique."""
    ch, large = _B[i]
    if not ch: return [], False
    return [(float(_L[(large, k, 0)][i]), float(_L[(large, k, 1)][i])) for k in range(len(ch))], large

# lignes : chaque ligne = suite de points sur des profils consécutifs ; pointillés sur l'abscisse cumulée
def trace(fr, plein, i0, i1, k_ch, large):
    pts = []
    for i in range(i0, i1 + 1):
        ch, lg = chaussees(i)
        if i in bloque or not ch or lg != large or k_ch >= len(ch): pts.append(None); continue
        a, b = ch[k_ch]; pts.append(P(i, a + (b - a) * fr) if fr not in (0, 1) else P(i, a + RIVE if fr == 0 else b - RIVE))
    s = 0.0
    for q0, q1 in zip(pts[:-1], pts[1:]):
        if q0 is None or q1 is None: continue
        L = np.linalg.norm(q1 - q0)
        if L < 1e-3 or L > 3: continue
        on = plein or ((s % (DASH + GAP)) < DASH); s += L
        if not on: continue
        t = (q1 - q0) / L; n = np.array([-t[1], t[0]]) * LARG / 2
        quad('blanc', q0 - n, q1 - n, q1 + n, q0 + n, Z_MARQ)

n = len(PR)
for large in (False, True):
    for k_ch in (0, 1) if not large else (0,):
        # largeur typique -> nombre de voies
        W = [chaussees(i)[0][k_ch][1] - chaussees(i)[0][k_ch][0] for i in range(n) if chaussees(i)[0] and chaussees(i)[1] == large and k_ch < len(chaussees(i)[0])]
        if not W: continue
        nl = max(2, int(round(np.median(W) / (3.4 if not large else 3.5))))
        trace(0, True, 0, n - 1, k_ch, large); trace(1, True, 0, n - 1, k_ch, large)
        for k in range(1, nl):
            fr = k / nl
            if large and abs(fr - 0.5) < 1e-6:                      # double ligne continue au milieu
                for dd in (-0.012, 0.012): trace(0.5 + dd, True, 0, n - 1, k_ch, large)
            else: trace(fr, False, 0, n - 1, k_ch, large)

# (2026-11-21, l'utilisateur : « des traces de trottoir sur la route ») la bande de ~1 m entre les deux sens laissait voir
# le sol pavé des tuiles : recouverte d'asphalte (un peu sous le marquage), d'un bord de chaussée à l'autre
for i in range(n - 1):
    s0, s1 = PR[i][5], PR[i + 1][5]
    if len(s0) >= 2 and len(s1) >= 2 and all(6 < b - a < 14 for a, b in s0[:2] + s1[:2]):
        g0, g1 = (s0[0][1] - 0.15, s0[1][0] + 0.15), (s1[0][1] - 0.15, s1[1][0] + 0.15)
        if g0[1] - g0[0] > 6 or g1[1] - g1[0] > 6: continue
        q = [P(i, g0[0]), P(i + 1, g1[0]), P(i + 1, g1[1]), P(i, g0[1])]
        G['bitume'].append([(*q[0], Z_ROUTE + 0.004, q[0][0] / 4, q[0][1] / 4), (*q[1], Z_ROUTE + 0.004, q[1][0] / 4, q[1][1] / 4), (*q[2], Z_ROUTE + 0.004, q[2][0] / 4, q[2][1] / 4)])
        G['bitume'].append([(*q[0], Z_ROUTE + 0.004, q[0][0] / 4, q[0][1] / 4), (*q[2], Z_ROUTE + 0.004, q[2][0] / 4, q[2][1] / 4), (*q[3], Z_ROUTE + 0.004, q[3][0] / 4, q[3][1] / 4)])

# (2026-11-23b, zone jaune 19 : début du boulevard mal marqué) rien ici : le marquage d'El Hank y est refait
import sys as _sys; _sys.path.insert(0, 'C:/dev/game/tools/retouches_20261123'); from annotations import A as _A
_Z19 = Polygon(_A[19][1]).buffer(0)
for _r in ('blanc', 'bitume'):
    G[_r] = [tr for tr in G[_r] if not _Z19.contains(shapely.Point(np.mean([p[0] for p in tr]), np.mean([p[1] for p in tr])))]
# passages : zébra + plateau + zébra, sur toute la largeur de chaque chaussée
plats = []
for s in passages:
    ch, lg = chaussees(s)
    if not ch:
        for d in range(1, 8):
            for s2 in (s - d, s + d):
                if 0 <= s2 < n and chaussees(s2)[0]: ch, lg = chaussees(s2); s = s2; break
            if ch: break
    if not ch: continue
    p = PR[s]; o = np.array(p[1:3]); t = np.array(p[3:5]); nv = np.array([-t[1], t[0]])
    if nv[1] < 0: nv = -nv
    for a, b in ch:
        A, B = o + nv * a, o + nv * b                                 # en travers
        def Q(u, d): return o + t * u + nv * d                        # u le long de la route, d en travers
        # zébras : bandes de 0,5 m, parallèles à la route, 3 m de long, de part et d'autre du plateau
        for u0 in (-6.0, 3.0):
            d = a + 0.4
            while d + 0.5 <= b - 0.3:
                quad('blanc', Q(u0, d), Q(u0 + 3, d), Q(u0 + 3, d + 0.5), Q(u0, d + 0.5), Z_MARQ); d += 1.0
        # plateau : dessus de 4,4 m + deux rampes de 0,8 m ; UV en mètres (texture 2 m de côté)
        zt = Z_ROUTE + H_PLAT
        def uvm(pt): return ((pt - o) @ t / 2.0, (pt - o) @ nv / 2.0)
        def face(p4, z4):
            q = [(*pp, zz, *uvm(pp)) for pp, zz in zip(p4, z4)]
            G['plateau'].extend([[q[0], q[1], q[2]], [q[0], q[2], q[3]]])
        face([Q(-2.2, a), Q(2.2, a), Q(2.2, b), Q(-2.2, b)], [zt] * 4)
        face([Q(-3.0, a), Q(-2.2, a), Q(-2.2, b), Q(-3.0, b)], [Z_ROUTE - 0.01, zt, zt, Z_ROUTE - 0.01])
        face([Q(2.2, a), Q(3.0, a), Q(3.0, b), Q(2.2, b)], [zt, Z_ROUTE - 0.01, Z_ROUTE - 0.01, zt])
        for d_, sg in ((a, 1), (b, -1)):                              # bords latéraux (contre le trottoir)
            face([Q(-2.2, d_), Q(2.2, d_), Q(2.2, d_), Q(-2.2, d_)], [Z_ROUTE - 0.01, Z_ROUTE - 0.01, zt, zt])
        plats.append([float(x) for x in (*o, *t, a, b)])
# emprise de l'ancien marquage à retirer : les chaussées du boulevard (coupes jusqu'à 45 m du bord), un peu élargies
bande = []
for i in range(0, n, 2):
    segs = PR[i][5]
    if not segs: continue
    d1 = max(b for a, b in segs if a < 45)
    bande.append((P(i, 0.5), P(i, d1 + 0.5)))
poly = Polygon([b[0] for b in bande] + [b[1] for b in bande[::-1]]).buffer(0).intersection(R.buffer(0.6))
json.dump(dict(geometrie=G, plateaux=plats, passages=passages), open(ICI / 'geometrie.json', 'w'))
json.dump(shapely.geometry.mapping(poly), open(ICI / 'zone_marquage.json', 'w'))
print('triangles blancs', len(G['blanc']), 'bitume', len(G['bitume']), 'plateau', len(G['plateau']), '; passages', len(passages), [(round(PR[s][1]), round(PR[s][2])) for s in passages], '; zone %.0f m2' % poly.area)
