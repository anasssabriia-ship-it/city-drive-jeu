"""Dessus de bordure (2026-11-23, l'utilisateur : « l'épaisseur des briques du trottoir est petite, il faut l'agrandir ») :
dans les tuiles, la bordure (matériau M_ihuu3v) n'est que sa face verticale (0,02 -> 0,20 m) ; on ajoute son DESSUS :
une bande de 25 cm à 0,204 m, côté trottoir, le long de l'arête haute de chaque face, même matériau (pierre peinte de
M_Bordure, UV u repris de la face pour garder les joints alignés, v = 0 -> 1 à travers la bande).
Arêtes hautes chaînées en polylignes et simplifiées à 2 cm. Sortie : un GLB par groupe de 2 x 2 tuiles,
assets/bordures_larges/b_<i>_<j>.glb (coordonnées du monde ; repères posés à l'identité).
    python tools/trottoirs/bordures_larges.py [tile_-1_0 ...]   (sans argument : toutes les tuiles)"""
from pathlib import Path
import json, struct, sys, collections, math
import numpy as np
from shapely.geometry import LineString
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); import glbw
EX = Path('C:/dev/game/export_unreal'); OUT = Path(r'C:\dev\game\assets\bordures_larges'); OUT.mkdir(parents=True, exist_ok=True)
LARG, DZ, TOL = 0.25, 0.004, 0.02   # (relief de 4 cm essayé le 2026-11-23 : x3 triangles, 211 Mo -> abandonné ; FACES = False)
FACES = False

def lire_bordures(f):
    d = f.read_bytes(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
    def acc(i):
        a = J['accessors'][i]; v = J['bufferViews'][a['bufferView']]; o = B0 + v.get('byteOffset', 0) + a.get('byteOffset', 0)
        k = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}[a['type']]; dt = {5126: '<f4', 5123: '<u2', 5125: '<u4'}[a['componentType']]
        return np.frombuffer(d[o:o + a['count'] * k * np.dtype(dt).itemsize], dt).reshape(-1, k).astype(np.float64)
    for nd in J['nodes']:
        if 'mesh' not in nd: continue
        for p in J['meshes'][nd['mesh']]['primitives']:
            if J['materials'][p['material']]['name'] != 'M_ihuu3v': continue
            P = acc(p['attributes']['POSITION']); I = acc(p['indices']).reshape(-1, 3).astype(int)
            UV = acc(p['attributes']['TEXCOORD_0']) if 'TEXCOORD_0' in p['attributes'] else np.zeros((len(P), 2))
            yield P, I, UV

def bande(P, I, UV):
    """arêtes hautes des faces verticales -> polylignes (x, z, u) avec la normale de la face (vers la route)."""
    f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); l = np.linalg.norm(f, axis=1) + 1e-12; N = f / l[:, None]
    haut = P[:, 1].max()
    cle = lambda k: (round(P[k][0], 3), round(P[k][2], 3))
    aretes = {}
    for t, nn in zip(I, N):
        if abs(nn[1]) > 0.5: continue
        hs = [k for k in t if P[k][1] > haut - 0.03]
        if len(hs) == 2:
            a, b = cle(hs[0]), cle(hs[1])
            if a != b: aretes[(a, b)] = (UV[hs[0]][0], UV[hs[1]][0], nn[[0, 2]])
    # chaînage
    voisins = collections.defaultdict(list)
    for (a, b) in aretes: voisins[a].append(b); voisins[b].append(a)
    vus = set(); lignes = []
    for (a0, b0) in list(aretes):
        if (a0, b0) in vus or (b0, a0) in vus: continue
        chaine = [a0, b0]; vus.add((a0, b0))
        for sens in (0, 1):
            while True:
                bout = chaine[-1]; suite = [c for c in voisins[bout] if (bout, c) not in vus and (c, bout) not in vus]
                if not suite: break
                c = suite[0]; vus.add((bout, c)); chaine.append(c)
            chaine.reverse()
        lignes.append(chaine)
    return lignes, aretes, haut

def construire(tuiles):
    morceaux = []
    for t in tuiles:
        o = t['origine']
        for P, I, UV in lire_bordures(EX / t['fichier']):
            lignes, aretes, haut = bande(P, I, UV)
            for ch in lignes:
                if len(ch) < 2: continue
                # u et normale le long de la chaîne (depuis les arêtes)
                us = []; ns = []
                for a, b in zip(ch, ch[1:]):
                    if (a, b) in aretes: ua, ub, nn = aretes[(a, b)]
                    else: ub, ua, nn = aretes[(b, a)]
                    us.append((ua, ub)); ns.append(nn)
                ls = LineString(ch); s = ls.simplify(TOL)
                Q = np.array(s.coords)
                if len(Q) < 2: continue
                # u à chaque sommet simplifié : par abscisse curviligne sur la chaîne d'origine
                cum = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(ch, ch[1:])])]
                uo = np.r_[us[0][0], [u[1] for u in us]]
                uq = np.interp([ls.project(__import__('shapely.geometry', fromlist=['Point']).Point(q)) for q in Q], cum, uo)
                nm = np.mean(ns, axis=0)
                T = np.gradient(Q, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True) + 1e-9
                Nn = np.c_[-T[:, 1], T[:, 0]]
                if np.mean(np.sum(Nn[:-1] * np.array(ns[:len(Nn) - 1] if len(ns) >= len(Nn) - 1 else [nm] * (len(Nn) - 1)), axis=1)) > 0: Nn = -Nn   # vers le trottoir (opposé à la face)
                A = Q; B = Q + Nn * LARG
                k0 = sum(len(m[1]) for m in morceaux) if False else 0
                Pv = np.zeros((2 * len(Q), 3)); Pv[0::2] = np.c_[A[:, 0] + o[0], np.full(len(Q), haut + o[1] + DZ), A[:, 1] + o[2]]
                Pv[1::2] = np.c_[B[:, 0] + o[0], np.full(len(Q), haut + o[1] + DZ), B[:, 1] + o[2]]
                UVv = np.zeros((2 * len(Q), 2)); UVv[0::2, 0] = UVv[1::2, 0] = uq; UVv[0::2, 1] = 0; UVv[1::2, 1] = 1
                Ii = []
                for k in range(len(Q) - 1):
                    a, b, c, d = 2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 3; Ii += [(a, b, d), (a, d, c)]
                Ii = glbw.vers_le_haut(Pv, Ii); morceaux.append((Pv, Ii, UVv))
                # faces verticales de 4 cm : côté route (prolonge la face des tuiles) et côté trottoir
                for E_ in ((A, B) if FACES else ()):
                    Pf = np.zeros((2 * len(Q), 3)); Pf[0::2] = np.c_[E_[:, 0] + o[0], np.full(len(Q), haut + o[1] - 0.005), E_[:, 1] + o[2]]
                    Pf[1::2] = np.c_[E_[:, 0] + o[0], np.full(len(Q), haut + o[1] + DZ), E_[:, 1] + o[2]]
                    Uf = np.zeros((2 * len(Q), 2)); Uf[0::2, 0] = Uf[1::2, 0] = uq; Uf[0::2, 1] = 0.2; Uf[1::2, 1] = 0.0
                    If = []
                    for k in range(len(Q) - 1):
                        a, b, c, d = 2 * k, 2 * k + 1, 2 * k + 2, 2 * k + 3; If += [(a, c, d), (a, d, b)]
                    morceaux.append((Pf, np.array(If), Uf))
    return morceaux

def ecrire(nom, morceaux):
    if not morceaux: return 0
    P = np.concatenate([m[0] for m in morceaux]); off = np.cumsum([0] + [len(m[0]) for m in morceaux[:-1]])
    I = np.concatenate([m[1] + o for m, o in zip(morceaux, off)]); UV = np.concatenate([m[2] for m in morceaux])
    glbw.ecrire(OUT / (nom + '.glb'), [('M_ihuu3v', P, I, UV, None)], nom); return len(I)

if __name__ == '__main__':
    man = json.loads((EX / 'manifeste.json').read_text())
    noms = set(sys.argv[1:])
    tuiles = [t for t in man['tuiles'] if not noms or Path(t['fichier']).stem in noms]
    groupes = collections.defaultdict(list)
    for t in tuiles:
        i, j = map(int, Path(t['fichier']).stem.split('_')[1:3]); groupes[(i // 2, j // 2)].append(t)
    tot = 0
    for (gi, gj), ts in sorted(groupes.items()):
        n = ecrire('b_%d_%d' % (gi, gj), construire(ts)); tot += n
        print('b_%d_%d' % (gi, gj), len(ts), 'tuiles', n, 'triangles', flush=True)
    print('TOTAL', tot, 'triangles')
