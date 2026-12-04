"""Réseau des piétons sur les vrais trottoirs (2026-11-20).
Avant : CasaPietons marchait sur l'axe de la route décalé de largeur/2 + 2 m, et coupait les carrefours en diagonale.
Ici, à partir des maillages des tuiles exportées (export_unreal/tuiles/*.glb : noeud « sidewalks » + chemins piétons,
routes « map_5osm_roads_* »), rastérisés à 0,5 m :
  - pour chaque tronçon de roads.json et chaque côté, on cherche latéralement le trottoir (bande marchable au-delà de la
    chaussée) tous les 3 m -> polyligne de marche au milieu du trottoir ;
  - à chaque noeud, on relie les bouts de trottoirs : « coin » si le trajet reste hors chaussée, « traversée » s'il coupe
    une seule chaussée sur 14 m au plus (passage piéton : le piéton attend que la voie soit libre).
Sortie : C:/dev/Casa/Donnees/pietons_reseau.bin
  'CASP' u32 nTrottoirs u32 nLiens ; trottoir : u32 noeudDebut u32 noeudFin u16 nPts puis nPts x (float x, float z) en m ;
  lien : u32 trottoirA u8 boutA (0 début, 1 fin) u32 trottoirB u8 boutB u8 traversée
    python tools/pietons/reseau_pietons.py"""
from pathlib import Path
import json, struct, sys, math, collections, time
import numpy as np, cv2
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts')
from glb import GLB

RES = 0.5; T = 1000; N = int(T / RES) + 40; MARGE = 20          # raster par tuile, 10 m de marge
man = json.loads(Path(r'C:\dev\game\export_unreal\manifeste.json').read_text(encoding='utf8'))
TUILES = {}
for t in man['tuiles']:
    b = t['bornes']; TUILES[(int(b[0] // T), int(b[2] // T))] = t
cache = collections.OrderedDict()

def raster(cle):
    if cle in cache: cache.move_to_end(cle); return cache[cle]
    W = np.zeros((N, N), np.uint8); Rr = np.zeros((N, N), np.uint8); t = TUILES.get(cle)
    if t:
        x0, z0 = cle[0] * T - MARGE * RES, cle[1] * T - MARGE * RES
        g = GLB(Path(r'C:\dev\game\export_unreal') / t['fichier'])
        for nom, prim, p, ids in g.geometry((t['origine'][0], t['origine'][2])):
            if nom == 'sidewalks' or nom.startswith('map_5osm_paths') or 'pedestrian' in nom: cible = W
            elif nom.startswith('map_5osm_roads'): cible = Rr
            else: continue
            tri = np.stack([(p[ids][:, :, 0] - x0) / RES, (p[ids][:, :, 2] - z0) / RES], -1)
            cv2.fillPoly(cible, list(np.round(tri * 4).astype(np.int32)), 1, shift=2)
    M = W | (Rr << 1)                                           # bit 0 : marchable, bit 1 : chaussée
    cache[cle] = M
    if len(cache) > 24: cache.popitem(last=False)
    return M

def lire(xz):                                                    # xz (n,2) en m -> codes
    out = np.zeros(len(xz), np.uint8); kx = np.floor(xz[:, 0] / T).astype(int); kz = np.floor(xz[:, 1] / T).astype(int)
    for cle in set(zip(kx.tolist(), kz.tolist())):
        m = (kx == cle[0]) & (kz == cle[1]); M = raster(cle)
        i = ((xz[m, 1] - cle[1] * T) / RES + MARGE).astype(int); j = ((xz[m, 0] - cle[0] * T) / RES + MARGE).astype(int)
        out[m] = M[np.clip(i, 0, N - 1), np.clip(j, 0, N - 1)]
    return out

r = json.loads(Path(r'C:\dev\game\assets\roads.json').read_text(encoding='utf8'))
ferm = set(json.loads(Path(r'C:\dev\game\export_unreal\routes_fermees.json').read_text())['fermes'])
nodes = np.array(r['nodes'], float) / 10
ordre = sorted(range(len(r['edges'])), key=lambda k: (int(nodes[r['edges'][k][0]][0] // T), int(nodes[r['edges'][k][0]][1] // T)))
D = np.arange(0, 14, RES / 2)                                     # balayage latéral au-delà du bord de chaussée
trottoirs = []; t0 = time.time()
for n_, k in enumerate(ordre):
    e = r['edges'][k]
    if k in ferm or e[2] <= 0: continue
    a, b, w = e[0], e[1], e[2] / 10; pts = np.array(e[5:], float).reshape(-1, 2) / 10
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    if L[-1] < 6: continue
    s = np.arange(1.5, L[-1] - 1.4, 3.)
    if len(s) < 2: continue
    q = np.c_[np.interp(s, L, pts[:, 0]), np.interp(s, L, pts[:, 1])]
    tg = np.gradient(q, axis=0); tg /= np.linalg.norm(tg, axis=1)[:, None] + 1e-9
    nrm = np.c_[-tg[:, 1], tg[:, 0]]
    for cote in (1, -1):
        dd = w / 2 - 1.5 + D                                       # de 1,5 m avant le bord théorique à +12,5 m
        P = q[:, None, :] + cote * nrm[:, None, :] * dd[None, :, None]
        code = lire(P.reshape(-1, 2)).reshape(len(s), len(dd))
        marche = (code & 1) == 1; route = (code & 2) == 2
        off = np.full(len(s), np.nan)
        for i in range(len(s)):
            idx = np.flatnonzero(marche[i])
            if not len(idx): continue
            i0 = idx[0]
            i1 = i0
            while i1 + 1 < len(dd) and marche[i, i1 + 1]: i1 += 1
            if dd[i1] - dd[i0] < .6: continue
            off[i] = (dd[i0] + dd[i1]) / 2 if dd[i1] - dd[i0] < 6 else dd[i0] + 1.5   # large esplanade : 1,5 m du bord
        ok = np.isfinite(off)
        if ok.mean() < .55 or ok.sum() < 2: continue
        # on garde le plus long morceau continu (trous <= 2 échantillons comblés), sans les bouts dans les carrefours
        v = ok.copy(); idx = np.flatnonzero(ok)
        for u0, u1 in zip(idx[:-1], idx[1:]):
            if u1 - u0 <= 3: v[u0:u1] = True
        runs = []; i = 0
        while i < len(v):
            if v[i]:
                j = i
                while j + 1 < len(v) and v[j + 1]: j += 1
                runs.append((i, j)); i = j + 1
            else: i += 1
        i0, i1 = max(runs, key=lambda u: u[1] - u[0])
        if (s[i1] - s[i0]) < 4: continue
        o = np.interp(np.arange(i0, i1 + 1), np.flatnonzero(ok), off[ok])
        o = np.convolve(np.pad(o, 2, mode='edge'), np.ones(5) / 5, 'valid')        # lisse les petits sauts
        chemin = q[i0:i1 + 1] + cote * nrm[i0:i1 + 1] * o[:, None]
        trottoirs.append(dict(k=k, a=a, b=b, pts=chemin, debut_s=s[i0], fin_s=L[-1] - s[i1]))
    if n_ % 5000 == 0: print(n_, 'tronçons,', len(trottoirs), 'trottoirs,', round(time.time() - t0), 's', flush=True)
print('trottoirs', len(trottoirs), flush=True)

# liens aux noeuds
bouts = collections.defaultdict(list)                             # noeud -> (trottoir, bout, point)
for i, t in enumerate(trottoirs):
    bouts[t['a']].append((i, 0, t['pts'][0])); bouts[t['b']].append((i, 1, t['pts'][-1]))
liens = []; stats = collections.Counter()
for n, lst in bouts.items():
    for u in range(len(lst)):
        for v in range(u + 1, len(lst)):
            (i, bi, p), (j, bj, q) = lst[u], lst[v]
            if trottoirs[i]['k'] == trottoirs[j]['k']: continue   # les deux côtés d'une même rue : pas ici
            d = np.linalg.norm(q - p)
            if d > 40: continue
            m = max(2, int(d / .5)); seg = p + (q - p) * np.linspace(0, 1, m)[:, None]
            c = lire(seg); route = (c & 2) == 2
            if route.mean() <= .12: liens.append((i, bi, j, bj, 0)); stats['coin'] += 1
            elif d <= 20:
                runs = np.flatnonzero(np.diff(np.r_[0, route.astype(int), 0]) == 1)
                # une seule chaussée, coupée sur <= 14 m (pas de diagonale à travers le carrefour)
                def sortie(t, bout):                     # direction de marche en sortant du trottoir par ce bout
                    P_ = trottoirs[t]['pts']; v_ = (P_[-1] - P_[-2]) if bout else (P_[0] - P_[1]); return v_ / (np.linalg.norm(v_) + 1e-9)
                u_ = (q - p) / (d + 1e-9); droit = max(np.dot(sortie(i, bi), u_), np.dot(sortie(j, bj), -u_)) >= .8
                if len(runs) == 1 and route.sum() * d / m <= 14 and droit: liens.append((i, bi, j, bj, 1)); stats['traversée'] += 1
                else: stats['refus'] += 1
            else: stats['refus'] += 1
# traversée en milieu de rue : les deux côtés d'une même rue, au bout (passage piéton près du carrefour)
for n, lst in bouts.items():
    par = collections.defaultdict(list)
    for i, bi, p in lst: par[trottoirs[i]['k']].append((i, bi, p))
    for k, l in par.items():
        if len(l) == 2:
            (i, bi, p), (j, bj, q) = l
            if np.linalg.norm(q - p) <= 30: liens.append((i, bi, j, bj, 1)); stats['traversée_rue'] += 1
print('liens', len(liens), dict(stats))

out = bytearray(b'CASP' + struct.pack('<II', len(trottoirs), len(liens)))
for t in trottoirs:
    out += struct.pack('<IIH', t['a'], t['b'], len(t['pts'])) + t['pts'].astype('<f4').tobytes()
for l in liens: out += struct.pack('<IBIBB', *l)
Path(r'C:\dev\Casa\Donnees\pietons_reseau.bin').write_bytes(out)
print('écrit', len(out) / 1e6, 'Mo')
