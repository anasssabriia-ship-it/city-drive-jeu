"""Les traits de l'utilisateur sur mes vues de dessus (2026-11-08, captures mur_user_20261108/ = mes images
comparaisons/corniche_vue_haut_20261108/*.jpg recadrées, échelle 1) : rouge = les murs voulus, bleu = les lignes de
bord de chaussée à refaire. « supprime tous les murs qui ne sont pas sur la ligne rouge et fais les murs comme la ligne
rouge ; les murs qui ne sont pas visibles sur les captures sont corrects ».
Recalage SIFT + similitude (RANSAC) sur la meilleure des 14 vues ; un pixel de trait = rouge/bleu pur ET différent de
ma vue au même endroit (pas les toits rouges, voitures). Vectorisation : raster monde 0,1 m, fermeture, squelette,
chemins entre nœuds, Douglas-Peucker 0,25 m.
Sortie traits_20261108.json : {red: [polylignes], blue: [polylignes], foot: [quadrilatères des captures]}.
    python3 tools/corniche_elargie/traits_20261108.py"""
import cv2, numpy as np, glob, json, os
from scipy import ndimage
from skimage.morphology import skeletonize
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
HERE = os.path.join(ROOT, 'tools/corniche_elargie')
CAP = os.path.join(ROOT, 'comparaisons/corniche_vue_haut_20261108/')
VIEWS = json.load(open(os.path.join(CAP, 'vues.json')))
sift = cv2.SIFT_create(6000); bf = cv2.BFMatcher()
caps = []
for v in VIEWS:
    im = cv2.imread(CAP + v['name'] + '.jpg'); k, d = sift.detectAndCompute(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), None)
    caps.append((v, im, k, d))
pix = {'red': [], 'blue': []}; foots = []
for f in sorted(glob.glob(os.path.join(HERE, 'mur_user_20261108/*.png'))):
    u = cv2.imread(f); k, d = sift.detectAndCompute(cv2.cvtColor(u, cv2.COLOR_BGR2GRAY), None)
    best = None
    for v, im, kc, dc in caps:
        good = [a for a, b in bf.knnMatch(d, dc, k=2) if a.distance < .75 * b.distance]
        if len(good) < 10: continue
        A = np.float32([k[a.queryIdx].pt for a in good]); B = np.float32([kc[a.trainIdx].pt for a in good])
        M, inl = cv2.estimateAffinePartial2D(A, B, ransacReprojThreshold=3)
        if M is not None and (best is None or inl.sum() > best[0]): best = (int(inl.sum()), v, im, M)
    n, v, im, M = best
    H, W = im.shape[:2]; half = v['half']; asp = W / H; cx, cz = v['center'][0], v['center'][2]
    to_w = lambda P: np.c_[cx + (P[:, 0] - W / 2) / (W / 2) * half * asp, cz + (P[:, 1] - H / 2) / (H / 2) * half]
    mine = cv2.warpAffine(im, cv2.invertAffineTransform(M), (u.shape[1], u.shape[0]))
    diff = np.abs(u.astype(int) - mine.astype(int)).sum(-1) > 90
    b, g, r = [u[..., i].astype(int) for i in range(3)]
    masks = {'red': (r > 200) & (g < 60) & (b < 60) & diff, 'blue': (b > 200) & (r < 60) & (g < 60) & diff}
    for c, m in masks.items():
        m = ndimage.binary_opening(m, iterations=1) | m & ndimage.binary_dilation(ndimage.binary_opening(m), iterations=2)
        ys, xs = np.nonzero(m); P = np.c_[xs, ys, np.ones(len(xs))] @ M.T
        pix[c].append(to_w(P))
    hh, ww = u.shape[:2]
    foots.append(to_w(np.float32([[0, 0, 1], [ww, 0, 1], [ww, hh, 1], [0, hh, 1]]) @ M.T).round(2).tolist())
    print(os.path.basename(f), v['name'], n, {c: len(p[-1]) for c, p in pix.items()})

K = 10
def vector(pts, spur=2.0):
    X0, Z0 = pts.min(0) - 5; X1, Z1 = pts.max(0) + 5
    g = np.zeros((int((Z1 - Z0) * K), int((X1 - X0) * K)), bool)
    ij = ((pts - [X0, Z0]) * K).astype(int); g[ij[:, 1], ij[:, 0]] = True
    g = ndimage.binary_closing(ndimage.binary_dilation(g, iterations=3), iterations=4)
    sk = skeletonize(g); ys, xs = np.nonzero(sk); S = set(zip(ys.tolist(), xs.tolist()))
    NB = [(a, b) for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b]
    nbr = lambda p: [(p[0] + a, p[1] + b) for a, b in NB if (p[0] + a, p[1] + b) in S]
    for _ in range(6):                                   # petites barbes du squelette
        rem = 0
        for e in [p for p in S if len(nbr(p)) == 1]:
            if e not in S: continue
            path = [e]
            while True:
                nx = [q for q in nbr(path[-1]) if q not in path]
                if len(nx) != 1 or len(nbr(path[-1])) > 2: break
                path.append(nx[0])
            if len(path) / K < spur and len(nbr(path[-1])) > 2:
                for q in path[:-1]: S.discard(q); rem += 1
        if not rem: break
    nodes = {p for p in S if len(nbr(p)) != 2}; seen = set(); paths = []
    for n0 in nodes:
        for q in nbr(n0):
            if (n0, q) in seen: continue
            path = [n0, q]
            while path[-1] not in nodes:
                nx = [r for r in nbr(path[-1]) if r != path[-2] and r not in path]
                if not nx: break
                path.append(nx[0])
            seen.add((n0, q)); seen.add((path[-1], path[-2])); paths.append(path)
    def dp(P, tol=.25):
        if len(P) < 3: return P
        a, b = P[0], P[-1]; ab = b - a; L = np.linalg.norm(ab)
        dd = np.abs(ab[0] * (P[:, 1] - a[1]) - ab[1] * (P[:, 0] - a[0])) / L if L > 1e-6 else np.linalg.norm(P - a, axis=1)
        i = int(dd.argmax())
        return np.vstack([dp(P[:i + 1], tol)[:-1], dp(P[i:], tol)]) if dd[i] > tol else np.array([a, b])
    out = []
    for path in paths:
        P = np.array([[x / K + X0, y / K + Z0] for y, x in path])
        if np.linalg.norm(np.diff(P, axis=0), axis=1).sum() < 1.0: continue
        out.append(np.round(dp(P), 2).tolist())
    return out
res = {c: vector(np.concatenate(p)) for c, p in pix.items()}
res['foot'] = foots
json.dump(res, open(os.path.join(HERE, 'traits_20261108.json'), 'w'))
for c in ('red', 'blue'):
    print(c, len(res[c]), 'lignes', round(sum(np.linalg.norm(np.diff(np.array(l), axis=0), axis=1).sum() for l in res[c])), 'm')

# Les lignes bleues peintes : chaque point ramené à 0,3 m au moins DANS une chaussée (routes des tuiles + la corniche
# élargie et son entrée), au point le plus proche (le trait à la main déborde parfois sur un trottoir ou un îlot).
import sys
sys.path.insert(0, os.path.join(ROOT, 'tools')); sys.path.insert(0, HERE)
import glb_reader
from geometry import road_boundaries, entrance_samples
G = 5; B = np.concatenate([np.array(l) for l in res['blue']]); lo = B.min(0) - 20; hi = B.max(0) + 20
pave = np.zeros((int((hi[1] - lo[1]) * G), int((hi[0] - lo[0]) * G)), np.uint8)
poly = lambda Q: cv2.fillPoly(pave, [np.int32(np.round((np.array(Q) - lo) * G))], 1)
for tx in range(int(lo[0] // 1000), int(hi[0] // 1000) + 1):
    for tz in range(int(lo[1] // 1000), int(hi[1] // 1000) + 1):
        tp = os.path.join(ROOT, f'assets/casablanca_tiles/tile_{tx}_{-tz - 1}.glb')
        if not os.path.exists(tp): continue
        for name, parts in glb_reader.read_meshes(tp).items():
            if 'roads' not in name: continue
            for _, pos, idx in parts:
                T_ = pos[idx][:, :, [0, 2]]
                for t in T_[((T_.max(1) >= lo) & (T_.min(1) <= hi)).all(1)]: poly(t)
RP = json.load(open(os.path.join(HERE, 'route_plan.json'))); SE, LE, _, _ = road_boundaries(RP)
for i in range(RP['start'], RP['end']): poly([SE[i], SE[i + 1], LE[i + 1], LE[i]])
EN = entrance_samples(json.load(open(os.path.join(HERE, 'entree_megarama.json')))['samples'], RP)
for a, b in zip(EN[:-1], EN[1:]): poly([a['sea'], b['sea'], b['land'], a['land']])
pave = ndimage.binary_closing(pave.astype(bool), iterations=1)
deep = ndimage.distance_transform_edt(pave) / G >= 0.3
_, (iy, ix) = ndimage.distance_transform_edt(~deep, return_indices=True)
moved = 0; paint = []
for l in res['blue']:
    D = []                                      # (densifié à 0,25 m pour suivre le bord)
    for a, b in zip(np.array(l)[:-1], np.array(l)[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / .25))); D += [a + (b - a) * t for t in np.arange(n) / n]
    D.append(np.array(l)[-1]); D = np.array(D)
    j = np.clip(np.int32((D - lo) * G), 0, [pave.shape[1] - 1, pave.shape[0] - 1])
    ok = deep[j[:, 1], j[:, 0]]
    D2 = np.where(ok[:, None], D, np.c_[ix[j[:, 1], j[:, 0]], iy[j[:, 1], j[:, 0]]] / G + lo + .5 / G)
    moved += int((~ok).sum()); paint.append(np.round(D2, 2).tolist())
res['blue_paint'] = paint
json.dump(res, open(os.path.join(HERE, 'traits_20261108.json'), 'w'))
print('lignes bleues : %d points ramenés dans la chaussée' % moved)
