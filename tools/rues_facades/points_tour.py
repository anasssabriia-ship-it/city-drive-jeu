# Choisit des points de vue « rue » (trottoir -> rez-de-chaussée) pour les captures avant/après de l'étape
# « rues et façades » (2026-12-01). Écrit tools/rues_facades/tour.csv (format CasaTour : nom;camX;camY;camZ;cibleX;cibleY;cibleZ en cm Unreal).
import json, struct, math, random
from shapely.geometry import shape, Polygon, Point, LineString
from shapely.ops import unary_union
from shapely.strtree import STRtree
J = r'C:\dev\game'
D = open(r'C:\dev\Casa\Donnees\pietons_reseau.bin', 'rb').read()
assert D[:4] == b'CASP'
nt, nl = struct.unpack_from('<II', D, 4); p = 12
lignes = []
for i in range(nt):
    a, b, n = struct.unpack_from('<IIH', D, p); p += 10
    pts = [struct.unpack_from('<ff', D, p + 8 * k) for k in range(n)]; p += 8 * n
    lignes.append(pts)
polys = []
for x in json.load(open(J + r'\assets\independants\batiments.json', encoding='utf8'))['batiments']:
    try: polys.append(Polygon(x['emprise']).buffer(0))
    except Exception: pass
g = json.load(open(J + r'\assets\bourgogne4\emprises.json', encoding='utf8'))
bg = shape(g).buffer(0); polys += list(getattr(bg, 'geoms', [bg]))
arbre = STRtree(polys)
def zone(x, z, nom):
    if nom == 'bourgogne': return -560 < x < 80 and 60 < z < 640
    if nom == 'zerktouni': return -1000 < x < 0 and 1000 < z < 1600
choix = []
random.seed(3)
for nomz, nb in (('bourgogne', 4), ('zerktouni', 2)):
    cand = []
    for pts in lignes:
        for k in range(len(pts) - 1):
            (x0, z0), (x1, z1) = pts[k], pts[k + 1]
            L = math.hypot(x1 - x0, z1 - z0)
            if L < 6 or not zone(x0, z0, nomz): continue
            dx, dz = (x1 - x0) / L, (z1 - z0) / L
            mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
            for cote in (1, -1):
                nx, nz = -dz * cote, dx * cote
                # bâtiment à 3-9 m sur ce côté, sur 20 m devant
                ok = 0
                for t in range(0, 21, 4):
                    q = Point(mx + dx * t + nx * 6, mz + dz * t + nz * 6)
                    if any(polys[i].distance(q) < 3 for i in arbre.query(q.buffer(3))): ok += 1
                libre = not any(polys[i].contains(Point(mx, mz)) for i in arbre.query(Point(mx, mz)))
                if ok >= 4 and libre: cand.append((mx, mz, dx, dz, nx, nz))
    random.shuffle(cand)
    pris = []
    for c in cand:
        if all(math.hypot(c[0] - o[0], c[1] - o[1]) > 90 for o in pris): pris.append(c)
        if len(pris) >= nb: break
    for i, (mx, mz, dx, dz, nx, nz) in enumerate(pris):
        cam = (mx * 100 - nx * 150, mz * 100 - nz * 150, 210)
        cib = ((mx + dx * 14 + nx * 6) * 100, (mz + dz * 14 + nz * 6) * 100, 260)
        choix.append(('%s_%d' % (nomz, i), cam, cib))
# départ : café Aria / mosquée (points de tools/bugs_nuit/tour.csv et tour_cafe_aria.csv)
choix += [('aria', (-3750, -8800, 200), (-1000, -10300, 200)),
          ('aria_terrasse', (-2900, -9200, 190), (-1200, -10400, 170)),
          ('depart_facade', (-3750, -8800, 250), (-1750, -8800, 150)),
          ('cafe_ouest', (-3400, -10300, 250), (-1200, -10300, 150))]
with open(J + r'\tools\rues_facades\tour.csv', 'w') as f:
    for n, c, t in choix: f.write('%s;%d;%d;%d;%d;%d;%d\n' % ((n,) + tuple(round(v) for v in c) + tuple(round(v) for v in t)))
print(open(J + r'\tools\rues_facades\tour.csv').read())
