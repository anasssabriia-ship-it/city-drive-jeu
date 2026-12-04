"""Haie des murets et lierre retombant d'après les modèles fournis par l'utilisateur (2026-11-21), allégés :
  - HaieBombee : feuilles du buisson resultats_codex/bush (1).glb (26 000 feuilles de 4 triangles, 129 000 tri) ; on ne garde
    que la coque extérieure, répartie en touffes qui se chevauchent le long du muret (4 grosses + 3 sur le dessus), feuilles
    agrandies et pré-compensées de l'échelle des instances (x~1,1 ; hauteur x1,8 ; épaisseur x1,3), feuilles cachées dans
    une autre touffe retirées, trois verts (plus clair en haut), cœur sombre ; ~2 200 feuilles -> ~9 000 tri ;
  - LierreA / LierreB : vignes realistic_vine_plants / vine_branch décimées (decimer_vignes.py, 1 600 tri chacune, texture
    512), deux rideaux côte à côte sur 1,8 m dans le repère de SM_ClotureJardin_Retombee (haut à 1,19 m, épaisseur 0,37 m).
Sorties : tools/clotures_villas/modeles/{HaieBombee,LierreA,LierreB}.glb + jobs dans tools/clotures_villas/modeles.json.
    python tools/villas_reference/haie_vigne/modeles.py"""
from pathlib import Path
import sys, json, math, shutil
import numpy as np
sys.path.insert(0, r'C:\dev\game\tools\clotures_villas'); sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from mesh_builder import Builder
from glb import GLB
import modeliser as M
ICI = Path(__file__).resolve().parent; RC = Path(r'C:\dev\game\resultats_codex'); rng = np.random.default_rng(211121)

def lire(path):
    g = GLB(path)
    for node, prim, p, ids in g.geometry((0, 0, 0)):
        a = prim['attributes']
        n = g.read(a['NORMAL']).astype(float) if 'NORMAL' in a else np.zeros_like(p)
        uv = g.read(a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else np.zeros((len(p), 2))
        mat = g.doc['materials'][prim['material']]['name'] if 'material' in prim else ''
        yield mat, p.astype(float), n, uv, np.asarray(ids).reshape(-1, 3)

def composantes(ids, nv):
    par = np.arange(nv)
    def f(a):
        while par[a] != a: par[a] = par[par[a]]; a = par[a]
        return a
    for t in ids:
        a = f(t[0])
        for v in t[1:]: par[f(v)] = a
    return np.array([f(i) for i in range(nv)])

# ------------------------------------------------------------------ haie
def haie():
    F = []                                                            # feuilles : (positions, normales, triangles locaux)
    for mat, p, n, uv, ids in lire(RC / 'bush (1).glb'):
        if not mat.startswith('Material_3'): continue
        r = composantes(ids, len(p)); lab = r[ids[:, 0]]
        ordre = np.argsort(lab, kind='stable'); lab_s = lab[ordre]; coupes = np.flatnonzero(np.diff(lab_s)) + 1
        for grp in np.split(ordre, coupes):
            t = ids[grp]; v, inv = np.unique(t, return_inverse=True)
            F.append((p[v], n[v], inv.reshape(-1, 3)))
    C = np.array([f[0].mean(0) for f in F]); lo, hi = C.min(0), C.max(0); ce = (lo + hi) / 2; R = (hi - lo) / 2
    U = (C - ce) / R; rr = np.linalg.norm(U, axis=1)
    print('buisson :', len(F), 'feuilles, étendue', (hi - lo).round(1))
    coque = np.flatnonzero(rr > .62)
    # touffes (repère haie : x longueur [-1,1], y hauteur, z épaisseur ; même gabarit que l'ancienne HaieBombee)
    T = []
    for k, x in enumerate((-.74, -.25, .25, .74)):
        T.append((np.array([x + rng.uniform(-.05, .05), .35 + rng.uniform(-.03, .03), rng.uniform(-.03, .03)]), np.array([.36, .44, .37]), 470))
    for x in (-1.0, -.5, 0, .5, 1.0):                                # (2026-11-21) rangée basse : plus d'encoches au ras du muret
        T.append((np.array([x + rng.uniform(-.04, .04), .13, rng.uniform(-.03, .03)]), np.array([.30, .17, .38]), 110))
    for x in (-.5, 0, .5):
        T.append((np.array([x + rng.uniform(-.08, .08), .68 + rng.uniform(-.04, .06), rng.uniform(-.06, .06)]), np.array([.27, .24, .28]), 230))
    COMP = np.array([1.1, 1.8, 1.3]); TAILLE = 4.4                   # échelle moyenne des instances / agrandissement des feuilles
    roles = {'haie_f1': [], 'haie_f2': [], 'haie_f3': []}; b = Builder((0, 0)); nf = 0
    def tourne(a, b_):                                                # rotation qui amène a sur b_
        v = np.cross(a, b_); s = np.linalg.norm(v); c_ = a @ b_
        if s < 1e-8: return np.eye(3) if c_ > 0 else -np.eye(3)
        K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return np.eye(3) + K + K @ K * ((1 - c_) / s ** 2)
    for k, (c, r, nb) in enumerate(T):
        # feuilles réparties uniformément sur la surface de la touffe (le dessous du buisson d'origine est vide),
        # forme des feuilles du buisson, tournées face à l'extérieur (± 35°) puis pivotées au hasard
        for _ in range(nb):
            d = rng.normal(size=3); d /= np.linalg.norm(d); pos = c + r * d * rng.uniform(.8, 1.04)
            if pos[1] < .01: continue                                 # dans le muret
            i = rng.choice(coque); p, n, t = F[i]
            nl = n.mean(0); nl /= np.linalg.norm(nl) + 1e-9
            cible = d + rng.normal(0, .35, 3); cible /= np.linalg.norm(cible)
            a = rng.uniform(0, 2 * math.pi); K = np.array([[0, -cible[2], cible[1]], [cible[2], 0, -cible[0]], [-cible[1], cible[0], 0]])
            Ry = (np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K) @ tourne(nl, cible)
            cache = False                                             # à l'intérieur d'une autre touffe : invisible
            for j, (c2, r2, _) in enumerate(T):
                if j != k and np.linalg.norm((pos - c2) / r2) < .8: cache = True; break
            if cache: continue
            q = ((p - C[i]) / R.mean() * .45 * TAILLE) @ Ry.T / COMP + pos
            rad = (pos - c) / r; rad /= np.linalg.norm(rad) + 1e-9
            nn = (n @ Ry.T) / (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9); nn *= np.sign((nn @ rad)[:, None] + 1e-6)
            rad = rad / r; rad /= np.linalg.norm(rad)                    # (normale de l ellipsoïde ; Unreal applique ensuite l échelle)
            nn = .65 * rad + .35 * nn; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
            h = pos[1] + rng.normal(0, .12)
            role = 'haie_f3' if h > .72 else ('haie_f2' if h > .38 else 'haie_f1')
            if rng.random() < .18: role = rng.choice(list(roles))
            M.ajoute(b, role, q, nn, np.zeros((len(q), 2)), t); nf += 1
    # cœur sombre : une boule basse par grosse touffe (cache le jour à travers la haie)
    th, ph = np.meshgrid(np.linspace(0, math.pi, 6), np.linspace(0, 2 * math.pi, 9), indexing='ij')
    S = np.c_[(np.sin(th) * np.cos(ph)).ravel(), np.cos(th).ravel(), (np.sin(th) * np.sin(ph)).ravel()]
    tri = []
    for i in range(5):
        for j in range(8):
            a0 = i * 9 + j; tri += [[a0, a0 + 9, a0 + 1], [a0 + 1, a0 + 9, a0 + 10]]
    tri = np.array(tri)
    for c, r, nb in T: M.ajoute(b, 'haie_fond', c + S * r * .72, S, np.zeros((len(S), 2)), tri)
    p = M.OUT / 'HaieBombee.glb'
    if p.exists() and not (M.OUT / 'HaieBombee_v1.glb').exists(): shutil.copy2(p, M.OUT / 'HaieBombee_v1.glb')
    tris = b.save(p); print('HaieBombee', nf, 'feuilles', tris, 'triangles'); return dict(name='SM_ClotureJardin_HaieBombee', source=str(p), kind='vegetation', triangles=tris)

# ------------------------------------------------------------------ lierre
def vigne(nom):
    out = []
    for mat, p, n, uv, ids in lire(ICI / (nom + '_1600.glb')): out.append((p, n, uv, ids))
    P = np.concatenate([o[0] for o in out]); lo, hi = P.min(0), P.max(0)
    return out, lo, hi

def lierre(nom, gauche, droite):
    b = Builder((0, 0))
    for (src, role), cote in ((gauche, -1), (droite, 1)):
        parts, lo, hi = vigne(src); w = hi[0] - lo[0]; d = hi[2] - lo[2]
        for p, n, uv, ids in parts:
            q = p.copy(); q[:, 0] = (p[:, 0] - (lo[0] + hi[0]) / 2) / w * .98 + cote * .45
            q[:, 1] = (p[:, 1] - hi[1]) / (hi[1] - lo[1]) * 1.19 + 1.19; q[:, 2] = (p[:, 2] - (lo[2] + hi[2]) / 2) / d * .37
            nn = n.copy()
            if cote < 0 and src == 'vigne_a': q[:, 0] = -q[:, 0] - .9 + .0; nn[:, 0] = -nn[:, 0]; ids = ids[:, ::-1]   # en miroir
            M.ajoute(b, role, q, nn, uv, ids)
    p = M.OUT / (nom + '.glb'); tris = b.save(p); print(nom, tris, 'triangles')
    return dict(name='SM_ClotureJardin_' + nom, source=str(p), kind='vegetation', triangles=tris)

if __name__ == '__main__':
    jobs = [haie(), lierre('LierreA', ('vigne_a', 'lierre_a'), ('vigne_a', 'lierre_a')), lierre('LierreB', ('vigne_a', 'lierre_a'), ('vigne_b', 'lierre_b'))]
    J = M.ICI / 'modeles.json'; noms = {j['name'] for j in jobs}
    J.write_text(json.dumps([j for j in json.loads(J.read_text()) if j['name'] not in noms] + jobs, indent=1))
    (ICI / 'seuls.txt').write_text(','.join(sorted(noms)))
