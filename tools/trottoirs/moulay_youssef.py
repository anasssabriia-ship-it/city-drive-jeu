"""Boulevard Moulay Youssef (2026-11-23, l'utilisateur : « le jardin du milieu a deux trottoirs, il ne faut que les trottoirs
principaux ») : le terre-plein (assets/median/moulay_youssef.json, ~5 m) est plus étroit que l'espace laissé entre les deux
chaussées des tuiles (~9 m) : de chaque côté une bande de ~2 m sans rien (le sol gris du jeu) faisait comme un second
trottoir. On la comble : gazon (matériau M_Casa_Gazon du terre-plein) à 0,226 m de la chaussée jusqu'au terre-plein,
et face de bordure (pierre peinte M_ihuu3v, 0,05 -> 0,226 m) le long de la chaussée.
Sortie assets/moulay_youssef/gazon_bandes.glb (coordonnées du monde, repère posé à l'identité).
    python tools/trottoirs/moulay_youssef.py"""
from pathlib import Path
import json, sys
import numpy as np, shapely
from shapely.geometry import Polygon, LineString
sys.path.insert(0, r'C:\dev\game\resultats_codex\remplacement_villas_cotieres\scripts'); from glb import GLB
sys.path.insert(0, r'C:\dev\game\tools\presque_gratuit'); import glbw
OUT = Path(r'C:\dev\game\assets\moulay_youssef'); OUT.mkdir(parents=True, exist_ok=True)
H = 0.245   # (au-dessus de la bordure blanche du terre-plein, 0,24 m : elle disparaît sous le gazon)
d = json.load(open(r'C:\dev\game\assets\median\moulay_youssef.json'))
segs = d.get('segments') or [{'line': d['line'], 'widths': [d['width']] * len(d['line'])}]
med = shapely.union_all([LineString(s['line']).buffer(np.mean(s['widths']) / 2, cap_style='flat') for s in segs])
EX = Path('C:/dev/game/export_unreal'); man = json.loads((EX / 'manifeste.json').read_text()); occupe = []
for t in man['tuiles']:
    b = t['bornes']
    if b[1] < med.bounds[0] - 10 or b[0] > med.bounds[2] + 10 or b[3] < med.bounds[1] - 10 or b[2] > med.bounds[3] + 10: continue
    o = t['origine']
    for node, prim, P, I in GLB(EX / t['fichier']).geometry((0, 0, 0)):
        n = node.lower()
        if not ('roads_' in n or 'sidewalk' in n or 'pedestrian' in n or 'markings' in n): continue
        occupe += [g for g in (Polygon(np.c_[P[i][:, 0] + o[0], P[i][:, 2] + o[2]]) for i in I) if g.area > 1e-4]
occ = shapely.union_all(occupe).buffer(0.02); shapely.prepare(occ)
vide = med.buffer(3.5).difference(occ).difference(med.buffer(-0.3))
vide = shapely.union_all([g for g in getattr(vide, 'geoms', [vide]) if g.intersects(med) and g.area > 1.0]).buffer(-0.01).buffer(0.01)
P_ = []; I_ = []
for part in getattr(vide, 'geoms', [vide]):
    if part.geom_type != 'Polygon': continue
    for t_ in shapely.constrained_delaunay_triangles(part).geoms:
        if not part.buffer(1e-6).contains(t_.representative_point()): continue
        k = len(P_); P_ += [(x, H, y) for x, y in list(t_.exterior.coords)[:3]]; I_.append((k, k + 1, k + 2))
P_ = np.array(P_); I_ = glbw.vers_le_haut(P_, I_)
# faces de bordure le long de la chaussée (bords de la bande qui ne touchent pas le terre-plein)
PB = []; IB = []; UB = []; route = shapely.union_all(occupe).buffer(0.3); s_ = 0.0
for part in getattr(vide, 'geoms', [vide]):
    if part.geom_type != 'Polygon': continue
    ring = list(part.exterior.coords)
    for a, b in zip(ring, ring[1:]):
        seg = LineString([a, b])
        if seg.length < 0.05 or not route.contains(seg.interpolate(0.5, normalized=True)): continue
        k = len(PB); L_ = seg.length
        PB += [(a[0], 0.05, a[1]), (b[0], 0.05, b[1]), (b[0], H, b[1]), (a[0], H, a[1])]
        UB += [(s_ / 3.0, 1), ((s_ + L_) / 3.0, 1), ((s_ + L_) / 3.0, 0.75), (s_ / 3.0, 0.75)]; s_ += L_
        IB += [(k, k + 1, k + 2), (k, k + 2, k + 3)]
morceaux = [('gazon', P_, I_, P_[:, [0, 2]] / 4.0, None)]
if PB: morceaux.append(('M_ihuu3v', np.array(PB), np.array(IB), np.array(UB), None))
glbw.ecrire(OUT / 'gazon_bandes.glb', morceaux, 'gazon_bandes')
print('bandes comblées : %.0f m2 (%d triangles), bordure %.0f m' % (vide.area, len(I_), s_))
