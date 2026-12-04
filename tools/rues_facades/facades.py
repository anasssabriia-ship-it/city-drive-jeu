# Rues et façades (2026-12-01) : façades sur rue, usure et kit de rez-de-chaussée calculés HORS du jeu, sur la vraie
# géométrie des bâtiments (beaucoup de bâtiments n'ont pas de collision dans Unreal : les rayons du jeu ne les voyaient pas).
#   python -X utf8 tools/rues_facades/facades.py [zone ...]      (zones : voir ZONES ; défaut : test)
# Sources (coordonnées du jeu, m, y en haut) : tuiles export_unreal (local + origine), bâtiments indépendants
# (assets/independants, nœud BAT_* + matrice de batiments.json), repères du manifeste (url + matrice), repères traités
# (fichier + origine), repères Bourgogne (assets/bourgogne4/reperes.json).
# Méthode : coupes horizontales des triangles verticaux à plusieurs hauteurs -> segments 2D ; depuis la ligne médiane des
# trottoirs (Donnees/pietons_reseau.bin, un point tous les 3,5 m), rayons 2D perpendiculaires des deux côtés -> pans de
# façade (mêmes règles que la première version en C++), puis décalques d'usure, objets du kit, ouvertures meublées.
# Écrit C:\dev\Casa\Donnees\rue_facades.bin :
#   'CASF' u32 version(1) u32 nDecals u32 nObjets
#   décalque : 9 float  X Y Z (cm, centre) lacet(°, axe X du décalque = vers le mur) demiLong demiHaut sol(m) haut(m) graine
#   objet    : u8 type + 7 float  X Y Z (cm) lacet(°, X = hors du mur) échelle X Y Z
import json, math, os, random, struct, sys, time
from pathlib import Path
import numpy as np
J = Path(r'C:\dev\game')
sys.path.insert(0, str(J / 'tools/zone24')); from glb_monde import triangles
EX = J / 'export_unreal'
SORTIE = Path(r'C:\dev\Casa\Donnees\rue_facades.bin')
ZONES = {   # (x0, z0, x1, z1) en m du jeu (= X, Y Unreal / 100)
    'bourgogne_zerktouni': (-1050, 40, 120, 1650),
    'depart': (-220, -260, 120, 60),
}
# zones sans rien (2026-12-01 : terrasse du café Aria refaite à part par un autre agent)
INTERDITS = [(-32, -127, 11, -80)]
GROUPES = {'test': ['bourgogne_zerktouni', 'depart']}
EXCLUS = ('mosque', 'esplanade', 'tremie', 'frise', 'mur_vegetal', 'grillage', 'cloture', 'foret', 'haie', 'mur_blanc', 'plage',
          'mer', 'tram', 'abribus', 'kiosque', 'terre_plein', 'marquage', 'bordure', 'escalier', 'villa', 'hassan', 'promenade',
          'lignes', 'plateaux', 'sol', 'angle_cafe', 'aria', 'road', 'route', 'trottoir', 'parking', 'jardin', 'palm', 'arbre', 'tree', 'plante')
# types d'objets (ordre de l'enum EKit de CasaRue.cpp)
CLIM, APPLIQUE, COMPTEUR, BOITIER, COFFRE, GLISSIERE, RIDEAU, CABLE, DESCENTE, AFFICHE0 = range(10)
PLAQUE0 = AFFICHE0 + 6; BOUTIQUE0 = PLAQUE0 + 4
SOL = 0.15        # la ville est plate (plancher de sécurité à -0,4 m) ; sol des trottoirs ~0,1-0,2 m
t0 = time.time()
def log(*a): print('[facades %5.0f s]' % (time.time() - t0), *a, flush=True)

def mat4(m): return np.array(m, float).reshape(4, 4).T
def dans(b, zone, marge=20):
    (x0, _, z0), (x1, _, z1) = b
    return x1 >= zone[0] - marge and x0 <= zone[2] + marge and z1 >= zone[1] - marge and z0 <= zone[3] + marge

def verticaux(T):
    """triangles verticaux (|ny| < 0,35) en hauteur utile (sous 30 m)"""
    if not len(T): return T
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(n, axis=1) + 1e-12
    ok = (np.abs(n[:, 1]) / L < 0.35) & (L > 1e-6) & (T[:, :, 1].min(1) < 30)
    return T[ok]

def sources(zone):
    man = json.load(open(EX / 'manifeste.json', encoding='utf8'))
    tris = []; cls = []
    for t in man['tuiles']:
        b = t['bornes']
        if not (b[1] >= zone[0] and b[0] <= zone[2] and b[3] >= zone[1] and b[2] <= zone[3]): continue
        for nom, T in triangles(EX / t['fichier'], True):
            if not nom.startswith('map_5osm_buildings'): continue
            tris.append(verticaux(T + np.asarray(t['origine'], float))); cls.append(0)
    log('tuiles', sum(len(x) for x in tris))
    bats = {b['noeud']: b for b in json.load(open(J / 'assets/independants/batiments.json', encoding='utf8'))['batiments']}
    supp = set(json.load(open(J / 'assets/independants/editions.json', encoding='utf8')).get('supprimes', []) or [])
    fichiers = sorted({b['fichier'] for b in bats.values()})
    n0 = sum(len(x) for x in tris)
    for f in fichiers:
        for nom, T in triangles(J / f, True):
            b = bats.get(nom)
            if not b or nom in supp or b['id'] in supp: continue
            M = mat4(b['matrice']); P = T.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
            tris.append(verticaux(P.reshape(-1, 3, 3))); cls.append(1)
    log('indépendants', sum(len(x) for x in tris) - n0)
    reps = [(r['url'], mat4(r['matrice']), r.get('bornes')) for r in man['reperes']]
    reps += [(r['url'], mat4(r['matrice']), r.get('bornes')) for r in json.load(open(J / 'assets/bourgogne4/reperes.json', encoding='utf8'))['reperes']]
    vus = set(); n0 = sum(len(x) for x in tris); nr = 0
    for url, M, b in reps:
        cle = (url, tuple(np.round(M[:3, 3], 1)))
        if cle in vus or (b and not dans(b, zone)) or any(e in url.lower() for e in EXCLUS) or not (J / url).exists(): continue
        vus.add(cle)
        T = triangles(J / url)
        if not len(T): continue
        P = T.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
        V = verticaux(P.reshape(-1, 3, 3))
        c = V.mean(1) if len(V) else V
        if len(V): V = V[(c[:, 0] > zone[0] - 20) & (c[:, 0] < zone[2] + 20) & (c[:, 2] > zone[1] - 20) & (c[:, 2] < zone[3] + 20)]
        if len(V): tris.append(V); cls.append(2); nr += 1
    for r in man['reperesTraites']:
        f = r.get('fichier') or ''
        if not f or not r.get('bornes') or not dans(r['bornes'], zone) or any(e in f.lower() for e in EXCLUS): continue
        T = triangles(EX / f)
        if len(T): tris.append(verticaux(T + np.asarray(r['origine'], float))); cls.append(2); nr += 1
    log('repères', nr, 'triangles', sum(len(x) for x in tris) - n0)
    return np.concatenate([t for t in tris if len(t)]), np.concatenate([np.full(len(t), c, np.int8) for t, c in zip(tris, cls) if len(t)])

class Coupes:
    """segments 2D (x, z) des triangles coupés par des plans horizontaux, indexés par cases de 8 m"""
    def __init__(self, T, hauteurs, K):
        self.T = T; self.K = K; self.c = {}
        self.n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
        for h in hauteurs: self.coupe(h)
    def coupe(self, h):
        h = round(h, 2)
        if h in self.c: return self.c[h]
        y = SOL + h; T = self.T
        Y = T[:, :, 1]; sel = (Y.min(1) < y) & (Y.max(1) > y)
        Ts = T[sel]; Ys = Ts[:, :, 1] - y; ns = self.n[sel]; ks = self.K[sel]
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            ya, yb = Ys[:, a], Ys[:, b]; cross = (ya * yb) < 0
            t = np.where(cross, ya / (ya - yb + 1e-12), 0)
            P = Ts[:, a] + (Ts[:, b] - Ts[:, a]) * t[:, None]
            pts.append((cross, P[:, [0, 2]]))
        # deux points d'intersection par triangle
        S = np.zeros((len(Ts), 4)); k = np.zeros(len(Ts), int)
        for cross, P in pts:
            m0 = cross & (k == 0); S[m0, 0:2] = P[m0]
            m1 = cross & (k == 1); S[m1, 2:4] = P[m1]
            k += cross
        ok = k >= 2
        S = S[ok]; Kc = ks[ok]; N = ns[ok][:, [0, 2]]; N = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-12)
        grille = {}
        for i, (x1, z1, x2, z2) in enumerate(S):
            for gx in range(int(math.floor(min(x1, x2) / 8)), int(math.floor(max(x1, x2) / 8)) + 1):
                for gz in range(int(math.floor(min(z1, z2) / 8)), int(math.floor(max(z1, z2) / 8)) + 1):
                    grille.setdefault((gx, gz), []).append(i)
        self.c[h] = (S, N, {k_: np.array(v) for k_, v in grille.items()}, Kc)
        return self.c[h]
    def rayon(self, h, O, D, L):
        """premier segment touché : (distance, normale 2D) ou None"""
        S, N, g, Kc = self.coupe(h)
        E = O + D * L
        cases = set()
        n = int(L / 4) + 2
        for i in range(n + 1):
            p = O + (E - O) * (i / n)
            cx, cz = int(math.floor(p[0] / 8)), int(math.floor(p[1] / 8))
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1): cases.add((cx + dx, cz + dz))
        idx = [g[c] for c in cases if c in g]
        if not idx: return None
        idx = np.unique(np.concatenate(idx))
        A = S[idx, 0:2]; B = S[idx, 2:4]; e = B - A
        den = D[0] * e[:, 1] - D[1] * e[:, 0]
        w = A - O
        t = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / np.where(np.abs(den) < 1e-9, 1e-9, den)
        u = (w[:, 0] * D[1] - w[:, 1] * D[0]) / np.where(np.abs(den) < 1e-9, 1e-9, den)
        ok = (np.abs(den) > 1e-9) & (t > 0) & (t <= L) & (u >= 0) & (u <= 1)
        if not ok.any(): return None
        j = np.argmin(np.where(ok, t, np.inf))
        n2 = N[idx[j]]
        if np.dot(n2, D) > 0: n2 = -n2       # normale vers le rayon (faces mal orientées)
        return float(t[j]), n2, int(Kc[idx[j]])

def echantillons(zone):
    D = open(r'C:\dev\Casa\Donnees\pietons_reseau.bin', 'rb').read(); assert D[:4] == b'CASP'
    nt, nl = struct.unpack_from('<II', D, 4); p = 12; out = []
    for i in range(nt):
        a, b, n = struct.unpack_from('<IIH', D, p); p += 10
        P = np.frombuffer(D[p:p + 8 * n], '<f4').reshape(n, 2).astype(float); p += 8 * n
        reste = 0.0
        for k in range(1, n):
            A, B = P[k - 1], P[k]; L = np.linalg.norm(B - A)
            if L < 0.01: continue
            d = (B - A) / L; s = reste
            while s < L:
                q = A + d * s
                if zone[0] <= q[0] <= zone[2] and zone[1] <= q[1] <= zone[3] and not any(a0 <= q[0] <= a1 and b0 <= q[1] <= b1 for a0, b0, a1, b1 in INTERDITS):
                    out.append((q, d, i))
                s += 3.5
            reste = max(0.0, s - L)
    return out

def traiter(zone, C, decals, objets):
    ech = echantillons(zone); log('échantillons', len(ech))
    def mur(h, O, D, L):
        r = C.rayon(h, O, D, L)
        if not r: return None
        d, n2 = r[0], r[1]
        return r if np.dot(n2, -D) > 0.6 else None
    def prof(P, N, h, mx=4.5):
        r = C.rayon(h, P + N * 1.5, -N, 1.5 + mx)
        return -1.0 if r is None else r[0] - 1.5
    def pan_(pan):
        N = np.sum([n for _, n, _ in pan], 0); N /= np.linalg.norm(N)
        # boîtes texturées (tuiles, indépendants) : rez-de-chaussée peint, vitrines invisibles à la géométrie -> pas d'objets
        # posés sur le mur sous 3,4 m (sauf affichettes, collées aussi sur les vitres), appliques et clims au-dessus du bandeau
        boite = sum(k < 2 for _, _, k in pan) * 2 > len(pan)
        T = np.array([-N[1], N[0]])
        off = np.mean([np.dot(W, N) for W, _, _ in pan])
        ss = [np.dot(W, T) for W, _, _ in pan]; S0, S1 = min(ss), max(ss)
        Pt = lambda s: T * s + N * off
        plat = lambda s, h, tol=0.14: -tol < prof(Pt(s), N, h, 1.0) < tol
        if plat(S0 - 1.2, 1.5): S0 -= 1.2
        elif plat(S0 - 0.6, 1.5): S0 -= 0.6
        if plat(S1 + 1.2, 1.5): S1 += 1.2
        elif plat(S1 + 0.6, 1.5): S1 += 0.6
        L = S1 - S0
        if L < 3: return 0
        Sm = (S0 + S1) / 2
        R = random.Random(int(Sm * 37) ^ int(off * 101))
        haut = 5.0
        for h in (6, 10, 15, 20, 26):
            d = prof(Pt(Sm), N, h, 2.5)
            if -0.6 < d < 1.5: haut = h + 1.5
            else: break
        haut = min(haut, 28)
        lacet = math.degrees(math.atan2(N[1], N[0]))     # X = hors du mur (repère Unreal : X = x, Y = z du jeu)
        def U(p2, h): return (p2[0] * 100, p2[1] * 100, (SOL + h) * 100)
        # décalque (axe X vers le mur)
        dh = (haut + 0.4) / 2
        c = Pt(Sm)
        decals.append((c[0] * 100, c[1] * 100, (SOL - 0.4 + dh) * 100, lacet + 180, L * 50, dh * 100, SOL, SOL + haut, R.random()))
        def poser(typ, p2, h, sx=1, sy=1, sz=1, dl=0.0, rec=0.0):
            p = p2 - N * rec
            objets.append((typ, p[0] * 100, p[1] * 100, (SOL + h) * 100, lacet + dl, sx, sy, sz))
        pris = []
        libre = lambda a, b: all(not (a < y and b > x) for x, y in pris)
        # ouvertures en retrait
        cols = []
        nb = int((L - 0.4) / 0.5)
        for i in range(nb + 1):
            s = S0 + 0.2 + i * 0.5
            d1 = prof(Pt(s), N, 1.2); d2 = prof(Pt(s), N, 2.2)
            cols.append(((d1 < 0 or d1 > 0.35) and (d2 < 0 or d2 > 0.35), 4.5 if d1 < 0 else d1))
        i = 0
        while i < len(cols):
            if not cols[i][0]: i += 1; continue
            j = i; dm = cols[i][1]
            while j + 1 < len(cols) and cols[j + 1][0]: j += 1; dm = min(dm, cols[j][1])
            a = S0 + 0.2 + i * 0.5 - 0.25; b = S0 + 0.2 + j * 0.5 + 0.25; w = b - a; sc = (a + b) / 2
            i = j + 1
            if w < 0.8 or w > 6: continue
            hautO = None
            for k in range(12):
                h = 2.0 + 0.2 * k
                d = prof(Pt(sc), N, h)
                if -0.2 < d < 0.3: hautO = h; break
            if hautO is None: continue
            if dm > 1.2 and (dm >= 4.4 or w > 4.5): continue     # passage, terrasse profonde
            pris.append((a - 0.3, b + 0.3))
            if dm > 1.2:
                if 1.5 <= w <= 4.5 and hautO <= 3.4 and R.random() < 0.8:
                    pf = min(max(dm - 0.15, 1.2), 3.2)
                    poser(BOUTIQUE0 + R.randrange(8), Pt(sc), 0, pf, w + 0.1, hautO + 0.05, rec=0.06)
                else: poser(RIDEAU, Pt(sc), 0, 1, w + 0.06, hautO, rec=0.14)
            elif w >= 1.5 and hautO <= 3.8:
                poser(COFFRE, Pt(sc), hautO + 0.16, 1, w + 0.24, 1)
                for sg in (a - 0.04, b + 0.04): poser(GLISSIERE, Pt(sg), 0, 1, 1, hautO)
                if R.random() < 0.18: poser(RIDEAU, Pt(sc), 0, 1, w + 0.06, hautO, rec=0.08)
        # kit
        pris_h = []
        libre_h = lambda a, b: all(not (a < y and b > x) for x, y in pris_h)
        s = S0 + 1.5 + R.uniform(0, 1.5)
        while s < S1 - 1.0:
            za = 3.75 if boite else 3.0
            if plat(s, za) and plat(s, za + 0.3) and libre_h(s - 0.6, s + 0.6): poser(APPLIQUE, Pt(s), za); pris_h.append((s - 0.6, s + 0.6))
            s += R.uniform(8, 12)
        for _ in range(R.randint(1, 2) if L > 9 else (1 if R.random() < 0.6 else 0)):
            s = R.uniform(S0 + 0.8, S1 - 0.8); z = R.uniform(4.1, 4.6) if boite else R.uniform(2.75, 3.2)
            if libre_h(s - 0.6, s + 0.6) and plat(s - 0.4, z) and plat(s + 0.4, z) and plat(s, z + 0.25): poser(CLIM, Pt(s), z); pris_h.append((s - 0.6, s + 0.6))
        inv = R.random() < 0.5
        s = S1 - 0.7 if inv else S0 + 0.7
        if not boite and R.random() < 0.65 and libre(s - 0.25, s + 0.25) and all(plat(s + dx, 1.5 + dz) for dx in (-0.18, 0.18) for dz in (-0.25, 0.25)):
            poser(COMPTEUR, Pt(s), 1.5); pris.append((s - 0.25, s + 0.25))
        s = S0 + 0.6 if inv else S1 - 0.6
        if not boite and R.random() < 0.45 and libre(s - 0.15, s + 0.15) and plat(s - 0.12, 2.05) and plat(s + 0.12, 1.75):
            poser(BOITIER, Pt(s), 1.9); pris.append((s - 0.15, s + 0.15))
        for _ in range(R.randint(0, 3 if L > 8 else 2)):
            s = R.uniform(S0 + 0.4, S1 - 0.4); z = R.uniform(1.4, 1.8)
            if libre(s - 0.2, s + 0.2) and plat(s - 0.13, z, 0.06) and plat(s + 0.13, z, 0.06) and plat(s, z + 0.19, 0.06) and plat(s, z - 0.19, 0.06):
                poser(AFFICHE0 + R.randrange(6), Pt(s) + N * 0.004, z, dl=0); pris.append((s - 0.2, s + 0.2))
        if not boite and R.random() < 0.55:
            s = S0 + 1.1 if inv else S1 - 1.1
            if plat(s - 0.1, 2.45, 0.06) and plat(s + 0.1, 2.45, 0.06): poser(PLAQUE0 + R.randrange(4), Pt(s) + N * 0.004, 2.45)
        if L > 6 and R.random() < 0.55:
            a, b = S0 + 0.4, S1 - 0.4
            zc = 3.9 if boite else 3.45
            if plat(a, zc) and plat(b, zc) and plat((a + b) / 2, zc): poser(CABLE, Pt((a + b) / 2) + N * 0.03, zc, 1, b - a, 1)
        if not boite and haut > 7 and R.random() < 0.4:
            s = S0 + 0.25 if inv else S1 - 0.25
            if plat(s, 1.5, 0.2) and plat(s, 4.5, 0.2) and plat(s, haut - 2.5, 0.3): poser(DESCENTE, Pt(s), 0, 1, 1, haut - 1.5)
        return 1
    pans = 0
    for cote in (1, -1):
        pan = []; tr = -1
        def finir():
            nonlocal pan, pans
            if len(pan) >= 2: pans += pan_(pan)
            pan = []
        for q, d, troncon in ech:
            N = np.array([-d[1], d[0]]) * cote
            r = mur(1.5, q, N, 9.0)
            if not r or r[0] <= 0.3: finir(); continue
            dist, n2, kl = r
            W = q + N * dist
            if not any((lambda r2: r2 and abs(r2[0] - dist) < 1.5)(mur(hz, q, N, dist + 3)) for hz in (4.5, 6.5, 9.0)): finir(); continue
            if pan:
                Wp, Np, _ = pan[-1]
                if not (troncon == tr and np.dot(n2, Np) > 0.975 and abs(np.dot(W - Wp, Np)) < 0.45 and np.linalg.norm(W - Wp) < 5.6): finir()
            tr = troncon; pan.append((W, n2, kl))
        finir()

    log('pans', pans)

def main():
    noms = sys.argv[1:] or ['test']
    zs = [z for n in noms for z in GROUPES.get(n, [n])]
    decals, objets = [], []
    hauteurs = [1.2, 1.5, 2.2, 3.0, 3.3, 3.45, 4.5, 6.5, 9.0] + [2.0 + 0.2 * k for k in range(12)]
    for z in zs:
        zone = ZONES[z]; log('zone', z, zone)
        T, K = sources(zone)
        log('triangles verticaux', len(T))
        C = Coupes(T, hauteurs, K)
        n0, m0 = len(decals), len(objets)
        traiter(zone, C, decals, objets)
        log(z, ':', len(decals) - n0, 'décalques,', len(objets) - m0, 'objets')
    with open(SORTIE, 'wb') as f:
        f.write(b'CASF' + struct.pack('<III', 1, len(decals), len(objets)))
        for d in decals: f.write(struct.pack('<9f', *d))
        for o in objets: f.write(struct.pack('<B7f', *o))
    import collections
    log('écrit', SORTIE, len(decals), 'décalques', len(objets), 'objets', dict(collections.Counter(o[0] for o in objets)))

if __name__ == '__main__': main()
