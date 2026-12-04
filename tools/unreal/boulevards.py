# Terre-pleins des boulevards (2026-11-12, demande de l'utilisateur) : appelé par instances_bin.py.
#  - palmiers : ceux des terre-pleins (palmiers des Canaries du système median : median_palm_*) et les Washingtonia
#    du boulevard Moulay Youssef (assets/median/moulay_youssef_palms.props.json : palm_la_tall / palm_la = tree_7 / tree_6)
#    deviennent les palmiers de la corniche d'Aïn Diab faits par Codex (assets/plants/corniche_pack_tall.glb : tree_18,
#    25 m pour les grands, 19 m pour les autres, comme cornicheVegetation.js) ;
#  - touffes d'herbe (grass_patch_0..3, sorte gazon_brins) semées sur le gazon de tous les terre-pleins du même modèle
#    (assets/median/median.json, sidi_mohammed.json, moulay_youssef.json), comme grass.js (1,2 touffe par m²).
import json, math, os, struct
import numpy as np

JEU = r'C:\dev\game'
LAWN_Y = 0.05 + 0.18          # median.js : ROAD_Y + hauteur du terre-plein
CURB = 0.22
HAUTEUR_BRINS = 0.28        # grass.js : 0,3 m (x 0,45 sur les terre-pleins du jeu) ; ici presque toute la hauteur, plus visible
DENSITE = 1.2

def ry(t):
    c, s = math.cos(t), math.sin(t)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]], float)

def colonne(M): return list(M.T.reshape(-1))     # matrice 4x4 -> 16 valeurs colonne par colonne (three.js)

def lignes_medians():
    """[(points (n,2), demi-largeurs (n,))] de tous les terre-pleins du modèle median."""
    out = []
    for f in ('median', 'sidi_mohammed', 'moulay_youssef'):
        d = json.load(open(os.path.join(JEU, 'assets', 'median', f + '.json')))
        segs = d.get('segments') or [{'line': d['line'], 'widths': [d['width']] * len(d['line'])}]
        for s in segs: out.append((np.array(s['line'], float), np.array(s['widths'], float) / 2))
    return out

def glb_min_y(f):
    b = open(f, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n])
    p = [a for a in j['accessors'] if a.get('type') == 'VEC3' and 'min' in a][0]
    return p['min'][1], p['max'][1]

def modifier(modeles, sortes):
    """modeles : [(nom, liste de matrices 16)] ; renvoie la liste modifiée et les sortes ajoutées."""
    rng = np.random.default_rng(7)
    # --- palmiers à remplacer : positions (x, y, z, lacet, grand)
    palmiers = []
    for f in ('median', 'sidi_mohammed', 'moulay_youssef'):
        d = json.load(open(os.path.join(JEU, 'assets', 'median', f + '.json')))
        for k, x, z, yaw in d['items']:
            if k.startswith('palm'): palmiers.append((x, LAWN_Y - 0.06, z, yaw, k == 'palm_tall'))
    props = json.load(open(os.path.join(JEU, 'assets', 'median', 'moulay_youssef_palms.props.json')))
    lieux_props = []
    for k, x, y, z, yaw in props:
        palmiers.append((x, y, z, yaw, k == 'palm_la_tall_free')); lieux_props.append((x, z))
    lieux_props = np.array(lieux_props)
    # modèle de la corniche (tree_18 : 3 morceaux aux mêmes matrices, 25 m)
    gabarits = [(n, np.array(m[0], float).reshape(4, 4).T) for n, m in modeles if sortes.get(n) == 'tree_18']
    if not gabarits: print('!! tree_18 (palmier de la corniche) absent : palmiers non remplacés'); return modeles, {}
    nouveaux = {n: [] for n, _ in gabarits}
    for x, y, z, yaw, grand in palmiers:
        tour = yaw + rng.uniform(-0.4, 0.4)    # (le même pour le pied, le tronc courbé et la couronne)
        for n, A in gabarits:
            L = A.copy(); L[:3, 3] = 0
            if not grand: L[:3, :3] *= 19 / 25
            M = ry(tour); M[:3, 3] = (x, y + 0.05, z)
            nouveaux[n].append(colonne(M @ L))
    sortie, retires = [], 0
    for n, mats in modeles:
        s = sortes.get(n, '')
        if s.startswith('median_palm'): retires += len(mats); continue
        if s in ('tree_6', 'tree_7') and len(lieux_props):
            m = np.asarray(mats, float); xz = m[:, [12, 14]]
            d = np.min(np.linalg.norm(xz[:, None, :] - lieux_props[None], axis=2), axis=1)
            garde = d > 2.5; retires += int((~garde).sum())
            mats = [mats[i] for i in np.nonzero(garde)[0]]
        if n in nouveaux: mats = list(mats) + nouveaux.pop(n)
        sortie.append((n, mats))
    print('palmiers : %d retirés, %d palmiers de la corniche posés' % (retires, len(palmiers)))
    # --- touffes d'herbe sur le gazon des terre-pleins
    ajouts = {}
    brins = [[] for _ in range(4)]
    mins = [glb_min_y(os.path.join(JEU, 'assets', 'plants', 'grass_patch_%d.glb' % i)) for i in range(4)]
    total = 0
    for pts, demi in lignes_medians():
        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]; L = np.linalg.norm(b - a)
            if L < 1e-3: continue
            t = (b - a) / L; nrm = np.array([-t[1], t[0]])
            h = max(0.0, (demi[i] + demi[i + 1]) / 2 - CURB - 0.55)   # (une touffe déborde d'environ 0,5 m de son centre)
            n = rng.poisson(DENSITE * L * 2 * h)
            for _ in range(n):
                u, v = rng.uniform(0, L), rng.uniform(-h, h)
                p = a + t * u + nrm * v
                k = int(rng.integers(0, 4)); y0, y1 = mins[k]
                s = HAUTEUR_BRINS / (y1 - y0) * rng.uniform(0.75, 1.25)
                M = ry(rng.uniform(0, 2 * math.pi)); M[:3, :3] *= s
                M[:3, 3] = (p[0], LAWN_Y - y0 * s - 0.01, p[1])
                brins[k].append(colonne(M)); total += 1
    if os.environ.get('CASA_SANS_BRINS') == '1': brins = [[] for _ in range(4)]
    for k in range(4):
        if brins[k]: sortie.append(('Brins_%d' % k, brins[k])); ajouts['Brins_%d' % k] = 'gazon_brins'
    print('touffes d\'herbe :', total)
    return sortie, ajouts
