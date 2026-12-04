"""Zone #24 : ajoute les immeubles placés (assets/zone24/placements.json) au manifeste comme repères (un GLB de module, posé à
chaque matrice : l'import Unreal pose un acteur par matrice). Anciennes entrées zone24 retirées d'abord ; sauvegarde
export_unreal/manifeste.json.avant_zone24. Écrit aussi la liste des modules à importer et le tour de captures.
    python tools/zone24/manifeste.py"""
import json, shutil, random, os
from pathlib import Path
import numpy as np
J = Path('C:/dev/game'); F = J / 'export_unreal/manifeste.json'
sv = F.with_name(F.name + '.avant_zone24')
if not sv.exists(): shutil.copy2(F, sv)
# (2026-11-25) plusieurs quartiers (tools/zone24/zones.json : #24, #29/#30...) : modules partagés (assets/zone24/modules),
# immeubles d'angle par zone ; CASA_QUARTIERS = la (les) zone(s) en cours (pas CASA_ZONE : pris par import_ville.py) (tour de captures, immeubles d'angle à réimporter)
ZONES = json.load(open(J / 'tools/zone24/zones.json')); ZCS = os.environ.get('CASA_QUARTIERS', 'zone24').split(','); ZC = ZCS[-1]   # (plusieurs : 'zone24,zone29')
zc = next(z for z in ZONES if z['nom'] == ZC)
man = json.loads(F.read_text())
man['reperes'] = [r for r in man['reperes'] if not any(r['url'].startswith(z['assets'] + '/') for z in ZONES)]
mods = set(); urls_coins = []; n_poses = 0
for z in ZONES:
    fp = J / z['assets'] / 'placements.json'
    if not fp.exists(): continue
    Pz = json.load(open(fp)); n_poses += len(Pz['poses'])
    for p in Pz['poses']:
        man['reperes'].append(dict(url='assets/zone24/modules/%s.glb' % p['module'], matrice=p['matrice'], bornes=p['bornes'])); mods.add(p['module'])
    # immeubles d'angle sur mesure (tools/zone24/coins.py) : GLB par secteur, repère translaté (ancre, sol)
    CJ = J / z['assets'] / 'coins.json'; CA = J / z['assets'] / 'coins/coins_ancres.json'
    Cz = json.load(open(CJ))['coins'] if CJ.exists() else []; ANC = json.load(open(CA)) if CA.exists() else {}
    for nom, a in sorted(ANC.items()):
        cs = [c for c in Cz if c['graine'] in set(a['graines'])]
        if not cs: continue
        xs = [p[0] for c in cs for p in c['poly']]; ys = [p[1] for c in cs for p in c['poly']]
        u = '%s/coins/%s.glb' % (z['assets'], nom)
        if z['nom'] in ZCS: urls_coins.append(u)
        man['reperes'].append(dict(url=u, matrice=[1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, a['ancre'][0], a['sol'], a['ancre'][1], 1],
                                   bornes=[[min(xs), a['sol'] - 0.5, min(ys)], [max(xs), a['sol'] + 20.0, max(ys)]]))
# (2026-11-26) repères posés à la main par zone (assets/<zone>/reperes.json : immeubles du kit, éléments fabriqués) et
# matrices de repères existants modifiées (salle de sport allongée, château d'eau rehaussé : Bourgogne)
urls_zone = []
for z in ZONES:
    RJ = J / z['assets'] / 'reperes.json'
    if not RJ.exists(): continue
    RZ = json.load(open(RJ)); man['reperes'] = [r for r in man['reperes'] if r.get('zone') != z['nom']]
    for r in RZ['reperes']:
        if not (J / r['url']).exists(): print('  absent (pas posé) :', r['url']); continue
        man['reperes'].append({k: v for k, v in r.items() if k != 'fabrique'}); urls_zone.append(r['url'])
    for u, mo in RZ.get('modifier', {}).items():
        for r in man['reperes']:
            if r['url'] == u: r['matrice'] = mo['matrice']; r['bornes'] = mo['bornes']; urls_zone.append(u)
F.write_text(json.dumps(man))
mods = sorted(mods)
(J / 'tools/zone24/urls_modules.txt').write_text(','.join(['assets/zone24/modules/%s.glb' % m for m in mods] + urls_coins + sorted(set(urls_zone))))
if not (J / zc['assets'] / 'placements.json').exists(): print('MANIFESTE (pas de tour pour %s)' % ZC); raise SystemExit
P = json.load(open(J / zc['assets'] / 'placements.json'))
CJ = J / zc['assets'] / 'coins.json'; COINS = json.load(open(CJ))['coins'] if CJ.exists() else []
# captures : vue d'ensemble, oblique, 3 vues de rue devant des façades
Z = np.array(P['zone']); c = Z.mean(0); rnd = random.Random(3); L = []
# (2026-11-26) caméras au milieu de la rue (le plus loin possible des emprises de TOUTES les zones et des immeubles d'angle) :
# dans les ruelles de #29/#30, 6 m / 13 m devant la façade tombaient dans l'immeuble d'en face
import shapely
from shapely.geometry import shape, Point, Polygon
_occ = []
for z in ZONES:
    if (J / z['assets'] / 'emprises.json').exists(): _occ.append(shape(json.load(open(J / z['assets'] / 'emprises.json'))))
    if (J / z['assets'] / 'coins.json').exists(): _occ += [Polygon(c_['poly']).buffer(0) for c_ in json.load(open(J / z['assets'] / 'coins.json'))['coins']]
OCC = shapely.union_all(_occ); shapely.prepare(OCC)
def milieu(p0, dirn, k0=2.5, k1=14.0):
    """point de p0 + dirn * k (k0 <= k <= k1) le plus dégagé (au milieu de la rue) ; (point, dégagement)"""
    best = None
    for k in np.arange(k0, k1 + 0.01, 0.5):
        q = p0 + dirn * k; dq = 0.0 if OCC.contains(Point(q)) else OCC.distance(Point(q))
        if best is None or dq > best[1] + 0.05: best = (q, dq)
        if best[1] > 0.5 and dq < best[1] - 1.5: break                      # (on a passé le milieu : on ne traverse pas l'îlot d'en face)
    return best
L.append('haut;%d;%d;32000;%d;%d;0' % (c[0] * 100, c[1] * 100, c[0] * 100 + 1, c[1] * 100))
L.append('oblique;%d;%d;16000;%d;%d;0' % (c[0] * 100, (c[1] + 380) * 100, c[0] * 100, c[1] * 100))
# (2026-11-25) une vue de rue par sorte d'immeuble (modèle de base, façade mixte, maison, appartement urbain) + une au hasard
choix = []
for pref in ('base_', 'facade_mixte', 'maison', 'appartement_urbain'):
    cand = [p for p in P['poses'] if p['module'].startswith(pref)]
    if cand: choix.append(rnd.choice(cand))
choix += rnd.sample(P['poses'], 1)
for k, p in enumerate(choix):
    M = np.array(p['matrice']).reshape(4, 4); o = M[3, :3]; d = M[0, :3] / np.linalg.norm(M[0, :3]); n = M[2, :3] / np.linalg.norm(M[2, :3])
    f = o + d * 4; q, dq = milieu(f[[0, 2]] - d[[0, 2]] * 3, n[[0, 2]] / max(np.linalg.norm(n[[0, 2]]), 1e-6))
    cam = np.array([q[0], o[1], q[1]])                                          # (au milieu de la rue, pas dans l'immeuble d'en face)
    L.append('rue%d;%d;%d;%d;%d;%d;%d' % (k, cam[0] * 100, cam[2] * 100, (o[1] + 1.7) * 100, (f[0] + d[0] * 6) * 100, (f[2] + d[2] * 6) * 100, (o[1] + 6) * 100))
# (2026-11-25) une rue droite (rangée v7) et deux immeubles d'angle
dr_ = [p for p in P['poses'] if p.get('arete', 0) >= 60 and p['module'].startswith('v7_')]
if dr_:
    p = rnd.choice(dr_); M = np.array(p['matrice']).reshape(4, 4); o = M[3, :3]; d = M[0, :3] / np.linalg.norm(M[0, :3]); n = M[2, :3] / np.linalg.norm(M[2, :3])
    n2 = n[[0, 2]] / max(np.linalg.norm(n[[0, 2]]), 1e-6); q, dq = milieu((o - d * 12)[[0, 2]], n2)
    kq = float(np.dot(q - (o - d * 12)[[0, 2]], n2)); cam = np.array([q[0], o[1], q[1]]); tg = o + d * 40 + n * (0.65 * kq)
    L.append('rue_droite;%d;%d;%d;%d;%d;%d' % (cam[0] * 100, cam[2] * 100, (o[1] + 1.8) * 100, tg[0] * 100, tg[2] * 100, (o[1] + 5) * 100))
for k, c in enumerate(rnd.sample([c for c in COINS if sum(c['facades']) >= 2], min(2, len(COINS)))):
    Pc = np.array(c['poly']); cen = Pc.mean(0); best = None
    for i, f in enumerate(c['facades']):
        if not f: continue
        a_, b_ = Pc[i], Pc[(i + 1) % len(Pc)]; Lq = np.linalg.norm(b_ - a_)
        if best is None or Lq > best[0]: best = (Lq, a_, b_)
    Lq, a_, b_ = best; m_ = (a_ + b_) / 2; e_ = (b_ - a_) / Lq; nn = np.array([e_[1], -e_[0]])
    if np.linalg.norm(m_ + nn - cen) < np.linalg.norm(m_ - cen): nn = -nn
    cam, dq = milieu(m_ + e_ * 4, nn, 3.0, 16.0)
    L.append('coin%d;%d;%d;%d;%d;%d;%d' % (k, cam[0] * 100, cam[1] * 100, (c['sol'] + 1.8) * 100, cen[0] * 100, cen[1] * 100, (c['sol'] + 6) * 100))
(J / zc['comparaisons'] / 'tour.csv').write_text('\n'.join(L) + '\n')
print("MANIFESTE +%d repères (toutes zones), %d modules, %d immeubles d'angle à importer (%s)" % (n_poses, len(mods), len(urls_coins), ZC))
