# Parcours d'essai de conduite (2026-11-12) : marches sur le réseau routier du jeu (assets/roads.json, dm),
# en préférant les voies larges et sans demi-tour, depuis quelques points de départ. Écrit
# export_unreal/conduite.txt : "R nom" puis un point par ligne "x;y" (cm, repère Unreal), tous les ~12 m.
import json, math, random, sys
JEU = r'C:\dev\game'
r = json.load(open(JEU + r'\assets\roads.json', encoding='utf8'))
nodes = r['nodes']
man = json.load(open(JEU + r'\export_unreal\manifeste.json', encoding='utf8'))
ZONES = []
for rep in man['reperes'] + man['reperesTraites']:
    b = rep.get('bornes')
    if b and (b[1][0] - b[0][0]) < 1500 and (b[1][2] - b[0][2]) < 1500:   # (pas les très grands : esplanade, côte)
        ZONES.append((b[0][0] - 40, b[1][0] + 40, b[0][2] - 40, b[1][2] + 40))
def modelise(x, z):   # m
    return any(a <= x <= b and c <= z <= d for a, b, c, d in ZONES)
adj = {}
FERMES = set(json.load(open(JEU + r'\export_unreal/routes_fermees.json'))['fermes'])
for k, e in enumerate(r['edges']):
    a, b, w = e[0], e[1], e[2]
    if k in FERMES or w == 0: continue
    pts = [(e[i], e[i + 1]) for i in range(5, len(e), 2)]
    if not pts or not all(modelise(px / 10, pz / 10) for px, pz in pts): continue
    adj.setdefault(a, []).append((k, b, w, pts))
    adj.setdefault(b, []).append((k, a, w, pts[::-1]))
def proche(x, z):   # m -> noeud le plus proche (bien relié)
    X, Z = x * 10, z * 10
    return min((i for i in adj if len(adj[i]) >= 2), key=lambda i: (nodes[i][0] - X) ** 2 + (nodes[i][1] - Z) ** 2)
def marche(depart, longueur_m, graine):
    rnd = random.Random(graine)
    n, vus, chemin, total, cap, dernier = depart, set(), [tuple(nodes[depart])], 0.0, None, None
    while total < longueur_m * 10:
        choix = []
        for k, b, w, pts in adj.get(n, []):
            if k in vus or len(pts) < 2: continue
            d = math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])
            vire = 0 if cap is None else abs((d - cap + math.pi) % (2 * math.pi) - math.pi)
            if vire > 2.2: continue                                   # pas de demi-tour
            choix.append((w * 2 - vire * 30 + rnd.random() * 20, k, b, pts))
        if not choix:   # cul-de-sac : n'importe quel tronçon, même déjà pris (sauf celui d'où l'on vient)
            choix = [(rnd.random(), k, b, pts) for k, b, w, pts in adj.get(n, []) if len(pts) >= 2 and k != dernier]
        if not choix:   # vrai cul-de-sac : demi-tour par le même tronçon
            choix = [(0, k, b, pts) for k, b, w, pts in adj.get(n, []) if len(pts) >= 2]
        if not choix or len(chemin) > 20000: break
        _, k, b, pts = max(choix)
        dernier = k
        vus.add(k)
        for p, q in zip(pts, pts[1:]): total += math.dist(p, q)
        # voie de droite (trafficLanes.js laneOffset), à droite du sens de marche : (-dz, dx)
        lw_m = [ww for kk, bb, ww, pp in adj[n] if kk == k][0] / 10
        ch = lw_m / 2; nv = max(1, int((ch + 0.15) // 3)); lv = ch / nv
        dec = max(0.0, lw_m / 2 - lv / 2 - (lv if nv >= 3 else 0)) * 10   # dm
        dec_pts = []
        for i, (px, pz) in enumerate(pts):
            a, b2 = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
            dx, dz = b2[0] - a[0], b2[1] - a[1]; l = math.hypot(dx, dz) or 1
            dec_pts.append((px - dz / l * dec, pz + dx / l * dec))
        chemin += dec_pts[1:]
        cap = math.atan2(pts[-1][1] - pts[-2][1], pts[-1][0] - pts[-2][0])
        n = b
    # rééchantillonnage tous les 12 m
    out, reste = [chemin[0]], 0.0
    for p, q in zip(chemin, chemin[1:]):
        d = math.dist(p, q); t = 120 - reste
        while t <= d:
            out.append((p[0] + (q[0] - p[0]) * t / d, p[1] + (q[1] - p[1]) * t / d)); t += 120
        reste = d - (t - 120)
    return out, total / 10
# départs : centres de repères (tour.txt : nom;caméra;cible en cm)
cibles = {}
for l in open(JEU + r'\export_unreal/tour.txt', encoding='utf8'):
    c = l.strip().split(';'); cibles[c[0]] = (float(c[4]) / 100, float(c[5]) / 100)
QUARTIERS = {'depart': None, 'mosquee': 'tremie_mosquee', 'el_hank': 'elhank_station', 'megarama': 'megarama',
             'twin_center': 'twin_center', 'corniche_ain_diab': '049_corniche_ain_diab', 'aindiab_mcdo': 'corniche_mcdo'}
departs = {}
for q, rep in QUARTIERS.items():
    if rep is None: departs[q] = (-37.5, -88); continue
    k = next((n for n in cibles if n == rep or n.endswith(rep)), None)
    if k: departs[q] = cibles[k]
    else: print('repère absent', rep)
# (2026-11-15) murs invisibles : aussi les nouveaux enclos (mur végétal complexe, GO SLOW, grillage, pont)
departs.update({'complexe': (-4323, 1656), 'go_slow': (-4665, 1835), 'grillage': (-5211, 2191), 'pont': (-6436, 2568)})
lignes = []
for k, (nom, (x, z)) in enumerate(departs.items()):
    pts, lon = marche(proche(x, z), 1500, k)
    lignes.append('R ' + nom)
    lignes += ['%.0f;%.0f' % (px * 10, pz * 10) for px, pz in pts]   # dm -> cm ; Unreal X = x, Y = z
    print(nom, len(pts), 'points', round(lon), 'm')
open(JEU + r'\export_unreal\conduite.txt', 'w', encoding='utf8').write('\n'.join(lignes) + '\n')
