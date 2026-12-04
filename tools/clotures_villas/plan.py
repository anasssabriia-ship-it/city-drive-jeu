"""Redistribution des pièces de clôture des villas selon les deux planches de l'utilisateur (2026-11-19) et réécriture
des groupes de clôture dans C:\\dev\\Casa\\Donnees\\instances.bin (sauvegarde dans tools/clotures_villas/sauvegarde).
  modèle impair (planche végétalisée) : pas de piliers, jasmin fleuri (FleursCouronne / FleursRetombee), crotons + agaves ;
  modèle pair (planche piliers) : MurBas + PilierChapeau, HaieTaillee au-dessus du mur, pas de retombées, crotons + agaves.
Les entrées (SM_ClotureJardin_Entree_NN, refaites par modeliser.py), balustrades et raccords de portail restent posés tels quels.
    python tools/clotures_villas/plan.py"""
from pathlib import Path
import json, pickle, math, struct, shutil, sys, collections
import numpy as np, shapely
from shapely.geometry import shape
from shapely.strtree import STRtree
ICI = Path(__file__).resolve().parent; RC = Path(r'C:\dev\game\resultats_codex')
SRC = RC / 'clotures_jardins_reference_20261119' / 'clotures_instances.json'
BIN = Path(r'C:\dev\Casa\Donnees\instances.bin')
rng = np.random.default_rng(1119)
G = json.loads(SRC.read_text())
vs = pickle.loads((RC / 'villas_fideles_catalogue_20261119' / 'plan_parcelles.pkl').read_bytes())['placed']
arbre = STRtree([shape(v['parcel']) for v in vs]); modele = np.array([int(v['model']) for v in vs])
def impair(rows):
    a = np.asarray(rows, float); return modele[arbre.nearest(shapely.points(a[:, :2]))] % 2 == 1

N = collections.defaultdict(list); stats = collections.Counter()
def pose(nom, row): N[nom].append([float(x) for x in row]); stats[nom] += 1

# murs / piliers / bordures — (2026-11-19, image 30 « rendu_aerien ») murets bas à piliers partout ;
# style impair : jasmin / bougainvillée qui déborde du muret ; style pair : haie taillée au-dessus (+ retombées par endroits)
DZ = .52                                                         # haut du Mur (2,41 m) - haut du MurBas (1,89 m)
a = np.array(G['SM_ClotureJardin_Mur']); od = impair(a)
for r, o in zip(a, od):
    pose('SM_ClotureJardin_MurBas', r)
    if o: pose('SM_ClotureJardin_MurBrique', [r[0], r[1], r[2], r[3], r[4], 1.0, 1.0])     # (bande de briques rouges au pied)
for r in G['SM_ClotureJardin_Pilier']: pose('SM_ClotureJardin_PilierChapeau', r)
for r in G['SM_ClotureJardin_Bordure']: pose('SM_ClotureJardin_Bordure', r)

def plantes_du_pied(r, base_scale):
    """crotons (3 teintes) ou plante à feuilles en pointe, à la place d'un massif / buisson rond"""
    x, y, z, yaw, sx, sy, sz = r
    if rng.random() < .30:
        k = base_scale * rng.uniform(1.7, 2.3); pose('SM_ClotureJardin_Agave', [x, y, .17, rng.uniform(-180, 180), k, k, k * rng.uniform(.9, 1.2)])
    else:
        v = 'ABC'[rng.integers(3)]; k = base_scale * rng.uniform(1.0, 1.25)
        pose('SM_ClotureJardin_Croton' + v, [x, y, .17, rng.uniform(-180, 180), k, k, k * rng.uniform(1.0, 1.35)])

def fleurs(nom, r):
    pass      # (2026-11-19, l'utilisateur : plus de fleurs roses ni blanches, seulement du vert)

# couronnes : au-dessus du mur (z > 1) ou buissons ronds au pied
a = np.array(G['SM_ClotureJardin_Couronne']); od = impair(a)
for r, o in zip(a, od):
    x, y, z, yaw, sx, sy, sz = r
    if z > 1:
        if o:
            r2 = [x, y, z - DZ, yaw, sx * 1.15, sy * 1.3, sz * rng.uniform(2.0, 2.6)]   # (vert touffu, plus haut : photo d'Anfa)
            pose('SM_ClotureJardin_Couronne', r2)
            if rng.random() < .85: fleurs('FleursCouronne', r2)
        else:                                                  # haie taillée qui dépasse du mur bas, entre les piliers
            pas = sx * 2.2 / 1.08
            pose('SM_ClotureJardin_HaieTaillee', [x, y, 1.40 * 1.15 - .12, yaw, pas / 2 * 1.04, 1.15, rng.uniform(1.6, 2.0)])
    else:
        plantes_du_pied(r, max(sx, .5) * .95)
# retombées côté rue : partout sur le style impair, 60 % sur le style pair (verdure qui déborde, photo d'Anfa)
a = np.array(G['SM_ClotureJardin_Retombee']); od = impair(a)
for r, o in zip(a, od):
    if o or rng.random() < .6:
        r2 = [r[0], r[1], r[2] - DZ, r[3], r[4] * 1.1, r[5], r[6] * 1.1]
        pose('SM_ClotureJardin_Retombee', r2)
        if rng.random() < .9: fleurs('FleursRetombee', r2)
# (2026-11-19) style pair : Codex n'y a presque pas posé de retombées -> une par segment de muret, côté rue
# (côté +n du mur à 0,07 m, comme les retombées du style impair), surtout de la bougainvillée
a = np.array(G['SM_ClotureJardin_Mur']); od = impair(a)
for r, o in zip(a, od):
    if o or rng.random() > .85: continue
    t_ = math.radians(r[3]); nx, ny = -math.sin(t_), math.cos(t_)
    r2 = [r[0] + nx * .07, r[1] + ny * .07, 1.35 - DZ, r[3], r[4] * 2.05, .92, .84 * rng.uniform(.9, 1.15)]
    pose('SM_ClotureJardin_Retombee', r2)
# massifs fleuris d'ixora -> crotons / agaves
for r in G['SM_ClotureJardin_Massif']: plantes_du_pied(r, r[4])

# pins de Norfolk derrière le mur côté rue (planche végétalisée : pins et palmiers des Canaries dépassent du mur ;
# les palmiers des Canaries sont déjà plantés par Codex dans les jardins)
E = json.loads((RC / 'clotures_villas_reference_20261119' / 'entrees.json').read_text()); parc = {v['id']: v for v in vs}
for ident, e in E.items():
    v = parc.get(ident)
    if v is None or int(v['model']) % 2 == 0 or rng.random() > .65: continue
    R, U, O = (np.array(e[k], float) for k in ('center', 'u', 'outward'))
    zone = shape(v['parcel']).buffer(-2.2).difference(shape(v['body_rectangle']).buffer(2.5))
    for _ in range(12):
        P = R - O * rng.uniform(3.0, 5.0) + U * rng.choice([-1, 1]) * rng.uniform(5.0, 10.0)
        if zone.contains(shapely.Point(P)):
            k = rng.uniform(.6, .85); pose('SM_ClotureJardin_PinNorfolk', [P[0], P[1], .12, rng.uniform(-180, 180), k, k, k]); break

SORTE = lambda n: 'tree_villa_palmiers' if 'Canaries' in n else 'kit_trottoir_villa' if 'Trottoir' in n else 'tree_villa_pin' if 'Pin' in n and 'Pilier' not in n else ( 'median_agave_jardin' if 'Retombee' in n else ('kit_cloture_jardin' if any(k in n for k in ('Mur', 'Pilier', 'Bordure')) else 'median_cloture_jardin'))
REMPLACES = {'SM_ClotureJardin_Mur', 'SM_ClotureJardin_Pilier', 'SM_ClotureJardin_Couronne', 'SM_ClotureJardin_Retombee', 'SM_ClotureJardin_Massif', 'SM_ClotureJardin_Bordure'}

def matrices(rows):
    a = np.array(rows); t = np.radians(a[:, 3]); c, s = np.cos(t), np.sin(t); m = np.zeros((len(a), 12), '<f4')
    m[:, 0] = a[:, 4] * c; m[:, 1] = a[:, 4] * s; m[:, 3] = -a[:, 5] * s; m[:, 4] = a[:, 5] * c; m[:, 8] = a[:, 6]; m[:, 9:12] = a[:, :3] * 100
    return m

if __name__ == '__main__':
    sv = ICI / 'sauvegarde'; sv.mkdir(exist_ok=True)
    if not (sv / 'instances.bin').exists(): shutil.copy2(BIN, sv / 'instances.bin')
    d = (sv / 'instances.bin').read_bytes(); assert d[:4] == b'CASI'
    n = struct.unpack_from('<I', d, 8)[0]; o = 12; out = bytearray(d[:12]); garde = 0
    # (2026-11-19, photo d'Anfa + rendu_aerien.png) arbres de rue des trottoirs des villas -> grands palmiers fins (tree_18)
    U = shapely.union_all([shape(v['parcel']) for v in vs]); RUE = U.buffer(6.0)
    rue_palmiers = []; canaries = []; retires = collections.Counter()
    def pos(m): return m[:, 9] / 100, m[:, 10] / 100
    for _ in range(n):
        o0 = o; noms = []
        for _ in range(2):
            l = struct.unpack_from('<H', d, o)[0]; o += 2; noms.append(d[o:o + l].decode()); o += l
        c = struct.unpack_from('<I', d, o)[0]; m = np.frombuffer(d, '<f4', c * 12, o + 4).reshape(c, 12); o += 4 + c * 48
        if noms[0] in REMPLACES and noms[1] != 'kit_raccord_portail': continue      # (remplacé ci-dessous)
        if noms[1] == 'tree_villa_palmiers':                                       # palmiers des jardins -> palmiers des Canaries
            if noms[0] == 'SM_I_w0wk67':
                for r in m: canaries.append([float(v_) for v_ in (r[9] / 100, r[10] / 100, r[11] / 100, math.degrees(math.atan2(r[1], r[0])), math.hypot(r[0], r[1]))])
            continue
        if noms[1] == 'tree_villa_buissons' and c:                                # massifs des jardins plus gros
            m = m.copy(); m[:, :9] *= 1.3; m[:, 11] -= 3
            out += struct.pack('<H', len(noms[0].encode())) + noms[0].encode() + struct.pack('<H', len(noms[1].encode())) + noms[1].encode()
            out += struct.pack('<I', len(m)) + m.tobytes(); garde += 1; continue
        if noms[1] == 'tree_villa_haies' and c:                                   # (photo d'Anfa) haies plus hautes et touffues, qui dépassent des murs
            m = m.copy(); m[:, 8] *= 1.4; m[:, 3:5] *= 1.25
            out += struct.pack('<H', len(noms[0].encode())) + noms[0].encode() + struct.pack('<H', len(noms[1].encode())) + noms[1].encode()
            out += struct.pack('<I', len(m)) + m.tobytes(); garde += 1; stats['haies_rehaussees'] += c; continue
        if noms[1] in ('tree_0', 'tree_1') and c:
            x, y = pos(m); dans = shapely.contains_xy(RUE, x, y)
            if dans.any():
                if not rue_palmiers or noms[1] not in {t for *_, t in rue_palmiers}:
                    for xx, yy, zz in zip(x[dans], y[dans], m[dans, 11] / 100): rue_palmiers.append((xx, yy, zz, noms[1]))
                retires[noms[0]] += int(dans.sum()); m = m[~dans]
                out += struct.pack('<H', len(noms[0].encode())) + noms[0].encode() + struct.pack('<H', len(noms[1].encode())) + noms[1].encode()
                out += struct.pack('<I', len(m)) + m.tobytes(); garde += 1; continue
        out += d[o0:o]; garde += 1
    # un palmier par arbre retiré (les pièces d'un même arbre partagent la position : dédoublonnage)
    vus = set(); RP = []
    for xx, yy, zz, _ in rue_palmiers:
        k_ = (round(xx, 1), round(yy, 1))
        if k_ in vus: continue
        vus.add(k_); h = rng.uniform(1.35, 1.75); RP.append([float(xx), float(yy), float(zz), rng.uniform(-180, 180), h, h, h])
    for piece in ('SM_I_w0wk67', 'SM_I_228l6f', 'SM_I_x6wsuy'):
        N[(piece, 'tree_villa_rue')] = RP
    BASE18 = 11.067; CAN = 10.04                                                    # hauteurs : palmier tree_18 / palmier des Canaries
    for x, y, z, yaw, k in canaries:                                              # buissons vert-jaune sous les palmiers (image 30)
        if rng.random() < .5:
            t_ = rng.uniform(0, 2 * math.pi); d_ = rng.uniform(.8, 1.8); kk = rng.uniform(.8, 1.2)
            N.setdefault('SM_ClotureJardin_BuissonDore', []).append([x + d_ * math.cos(t_), y + d_ * math.sin(t_), .14, rng.uniform(-180, 180), kk, kk, kk * rng.uniform(.8, 1.1)])
    stats['buissons_dores'] = len(N.get('SM_ClotureJardin_BuissonDore', []))
    N['SM_ClotureJardin_PalmierCanaries'] = [[x, y, z, yaw, k * BASE18 / CAN, k * BASE18 / CAN, k * BASE18 / CAN * rng.uniform(.9, 1.1)] for x, y, z, yaw, k in canaries]
    stats['palmiers_rue'] = len(RP); stats['palmiers_canaries'] = len(canaries); stats['arbres_rue_retires'] = sum(retires.values())
    # trottoirs en briques (trottoirs.py)
    for t in json.loads((ICI / 'trottoirs.json').read_text())['poses']: N.setdefault(t['nom'], []).append([t['x'], t['y'], 0, 0, 1, 1, 1])
    assert o == len(d)
    for nom, rows in N.items():
        if not rows: continue
        nm, so = nom if isinstance(nom, tuple) else (nom, SORTE(nom))
        for s in (nm.encode(), so.encode()): out += struct.pack('<H', len(s)) + s
        m = matrices(rows); out += struct.pack('<I', len(m)) + m.tobytes()
    struct.pack_into('<I', out, 8, garde + sum(1 for r in N.values() if r))
    BIN.write_bytes(out)
    (ICI / 'clotures_instances.json').write_text(json.dumps({(k if isinstance(k, str) else '|'.join(k)): v for k, v in N.items()}, separators=(',', ':')))
    print(dict(stats)); print('instances.bin :', garde, 'modèles gardés +', len(N), 'groupes de clôture ->', BIN, '%.0f Mo' % (len(out) / 1e6))
