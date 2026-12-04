"""Bourgogne 4 : outils de géométrie des îlots (côtés droits ajustés sur le bord réel des trottoirs, coins)."""
import json
from pathlib import Path
import numpy as np, shapely
from shapely.geometry import Polygon, LineString, Point, shape
from shapely.geometry.polygon import orient
J = Path('C:/dev/game'); CMP = J / 'comparaisons/bourgogne4_20261127'
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
cross = lambda a, b: float(a[0] * b[1] - a[1] * b[0])
def charger_ilots():
    return [shape(g) for g in json.load(open(CMP / 'ilots.json'))]
def cotes(g, tol=0.6, ang=22.0, lmin=7.0, pan=16.0):
    """côtés droits du contour extérieur de g, parcourus de façon que n = (-e.y, e.x) soit la normale EXTÉRIEURE.
    -> liste de dict(p=point de départ (sur la droite ajustée), e=direction, L=longueur, n=normale ext.)"""
    R = np.array(orient(Polygon(g.exterior), sign=-1.0).exterior.coords)[:-1]
    # sens : vérifier n extérieur sur le plus long segment
    S = np.roll(R, -1, 0) - R; k = int(np.argmax(np.linalg.norm(S, axis=1))); e = unit(S[k]); n = np.array([-e[1], e[0]])
    if g.contains(Point(*(R[k] + S[k] / 2 + n * 0.5))): R = R[::-1]
    R = np.array(LineString(np.vstack([R, R[:1]])).simplify(tol).coords)[:-1]
    m = len(R); S = np.roll(R, -1, 0) - R; Ls = np.linalg.norm(S, axis=1); D = S / Ls[:, None]
    # démarrer sur une cassure franche
    tour = [np.degrees(np.arccos(np.clip(np.dot(D[i - 1], D[i]), -1, 1))) for i in range(m)]
    s0 = int(np.argmax(tour)); idx = [(s0 + i) % m for i in range(m)]
    groupes = [[idx[0]]]
    for i in idx[1:]:
        g_ = groupes[-1]; dref = unit(sum(S[j] for j in g_))
        if np.degrees(np.arccos(np.clip(np.dot(dref, D[i]), -1, 1))) < ang and np.degrees(np.arccos(np.clip(np.dot(D[g_[-1]], D[i]), -1, 1))) < ang * 1.5: g_.append(i)
        else: groupes.append([i])
    out = []
    for g_ in groupes:
        pts = np.vstack([np.linspace(R[j], R[j] + S[j], max(2, int(Ls[j] / 0.5))) for j in g_])
        a, b = R[g_[0]], R[g_[-1]] + S[g_[-1]]
        if np.linalg.norm(b - a) < lmin: continue
        c = pts.mean(0); _, _, vt = np.linalg.svd(pts - c); e = vt[0] if np.dot(vt[0], b - a) > 0 else -vt[0]
        n = np.array([-e[1], e[0]])
        h = (pts - c) @ n; c = c + n * min(0.0, float(np.percentile(h, 3)))     # (bord ondulé / courbe : droite au point le plus
        t0, t1 = float(np.dot(a - c, e)), float(np.dot(b - c, e))                #  rentré, rien ne déborde sur le trottoir)
        out.append(dict(p=c + e * t0, e=e, L=t1 - t0, n=n, pts=pts, a=a, b=b))
    def ajuste(pts, a, b):
        c = pts.mean(0); _, _, vt = np.linalg.svd(pts - c); e = vt[0] if np.dot(vt[0], b - a) > 0 else -vt[0]
        n = np.array([-e[1], e[0]]); h = (pts - c) @ n
        dev = float(np.percentile(h, 97) - np.percentile(h, 3))
        c = c + n * min(0.0, float(np.percentile(h, 3))); t0, t1 = float(np.dot(a - c, e)), float(np.dot(b - c, e))
        return dict(p=c + e * t0, e=e, L=t1 - t0, n=n, pts=pts, a=a, b=b), dev
    # côtés presque alignés (bord ondulé, décrochements de quelques mètres) : fusionnés si les points restent à 3 m de la droite
    chg = True
    while chg and len(out) > 3:
        chg = False; best = None
        for k in range(len(out)):
            a, b = out[k], out[(k + 1) % len(out)]
            tr = abs(np.degrees(np.arctan2(cross(a['e'], b['e']), np.dot(a['e'], b['e']))))
            if tr > 28: continue
            m, dev = ajuste(np.vstack([a['pts'], b['pts']]), a['a'], b['b'])
            if dev < 5.5 and (best is None or dev < best[0]): best = (dev, k, m)
        if best:
            _, k, m = best; k2 = (k + 1) % len(out); out[k] = m; out.pop(k2); chg = True
    # pans coupés courts entre deux coins convexes : retirés (le coin est tenu par les modèles d'angle, reculés)
    chg = True
    while chg and len(out) > 3:
        chg = False
        for k in range(len(out)):
            a, b, c_ = out[k - 1], out[k], out[(k + 1) % len(out)]
            t1 = np.degrees(np.arctan2(cross(a['e'], b['e']), np.dot(a['e'], b['e']))); t2 = np.degrees(np.arctan2(cross(b['e'], c_['e']), np.dot(b['e'], c_['e'])))
            if b['L'] < pan and t1 < -15 and t2 < -15 and abs(np.degrees(np.arctan2(cross(a['e'], c_['e']), np.dot(a['e'], c_['e'])))) > 40:
                out.pop(k); chg = True; break
    return out
def inter(p, e, q, f):
    t = cross(q - p, f) / cross(e, f); return p + e * t
