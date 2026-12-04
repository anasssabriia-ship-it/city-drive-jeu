# Réseau routier du jeu (assets/roads.json, dm) -> C:\dev\Casa\Donnees\routes.bin pour ACasaCirculation (2026-11-12).
# Format : 'CASR' u32 nNoeuds u32 nTroncons ; noeuds : 2 float (x, z en m) ; tronçons : u32 a, u32 b, float largeur (m),
# u8 principal, u8 sens_unique (1 = seulement a -> b ; les -1 sont retournés à l'export), u16 nPoints, puis nPoints x 2 float (x, z en m). Repère du jeu (Unreal : X = x, Y = z).
import json, struct, sys
src = sys.argv[1] if len(sys.argv) > 1 else r'C:\dev\game\assets\roads.json'
dst = sys.argv[2] if len(sys.argv) > 2 else r'C:\dev\Casa\Donnees\routes.bin'
r = json.load(open(src, encoding='utf8'))
# tronçons fermés par le jeu (repères posés dessus, main.js closedRoads ; relevés dans le jeu, largeur 0)
import os
f = r'C:\dev\game\export_unreal/routes_fermees.json'
FERMES = set(json.load(open(f))['fermes']) if os.path.exists(f) else set()
out = bytearray(b'CASR' + struct.pack('<II', len(r['nodes']), len(r['edges'])))
for x, z in r['nodes']: out += struct.pack('<ff', x / 10, z / 10)
# sens uniques réels d'OSM (tools/circulation/sens_osm.py), prioritaires sur la déduction des doubles chaussées
f = r'C:\dev\game\export_unreal\sens_osm.json'
SENS = {int(k): v for k, v in json.load(open(f)).items()} if os.path.exists(f) else {}
# pièges : un sens unique qui mène à (ou sort d') une zone dont on ne peut plus ressortir -> rendu à double sens
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
def sens_de(k, e): return 0 if k in FERMES else SENS.get(k, e[4])
nN = len(r['nodes']); rendus = 0
while True:
    src_, dst_ = [], []
    for k, e in enumerate(r['edges']):
        if k in FERMES: continue
        o = sens_de(k, e); a_, b_ = e[0], e[1]
        if o >= 0: src_.append(a_); dst_.append(b_)
        if o <= 0: src_.append(b_); dst_.append(a_)
    g = coo_matrix((np.ones(len(src_)), (src_, dst_)), shape=(nN, nN))
    _, lab = connected_components(g, directed=True, connection='strong')
    _, labf = connected_components(g, directed=False)
    taille = np.bincount(lab)
    # composante forte principale de chaque composante faible (le réseau a plusieurs îlots)
    princ = {}
    for n in range(nN):
        c = labf[n]
        if c not in princ or taille[lab[n]] > taille[princ[c]]: princ[c] = lab[n]
    ok = np.array([lab[n] == princ[labf[n]] for n in range(nN)])
    pieges = [k for k, e in enumerate(r['edges']) if k not in FERMES and sens_de(k, e) != 0 and not (ok[e[0]] and ok[e[1]])]
    if not pieges: break
    for k in pieges: SENS[k] = 0
    rendus += len(pieges)
print(rendus, 'sens uniques rendus à double sens (pièges)', sum(1 for k, e in enumerate(r['edges']) if sens_de(k, e) != 0), 'sens uniques')
for k, e in enumerate(r['edges']):
    a, b, w, major, oneway = e[:5]
    if k in FERMES: w = 0
    pts = e[5:]
    oneway = SENS.get(k, oneway)
    if oneway < 0:                       # sens b -> a : on retourne le tronçon (le jeu ne connaît que « a -> b »)
        a, b = b, a; pts = [v for i in range(len(pts) - 2, -1, -2) for v in pts[i:i + 2]]
    out += struct.pack('<IIfBBH', a, b, w / 10, 1 if major else 0, 1 if oneway else 0, len(pts) // 2)
    out += struct.pack('<%df' % len(pts), *[v / 10 for v in pts])
open(dst, 'wb').write(out)
print(len(FERMES), 'fermés,', len(r['nodes']), 'noeuds,', len(r['edges']), 'tronçons ->', dst, '%.1f Mo' % (len(out) / 1e6))
