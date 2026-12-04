"""Plan des demandes du 2026-11-09 (traits.py -> traits.json, captures 02-34 / 02-35 / 02-29 de l'utilisateur) :
- bleu : le café Les Vagues (planche « UNION TOWN / CAFE LES VAGUES ») à la place de l'immeuble de la tuile, dans la
  forme bleue (angle nord-ouest arrondi) ; repère local : u le long de la façade (côté grande rue, du coin sud C vers
  le nord), v vers l'intérieur ;
- rose : le bâtiment bas « Tío Paco » (planche « TIO PEPE », nom changé) entre la rue latérale et le grand immeuble
  (bords relevés sur la vue de haut comparaisons/cafe_vagues_20261109/grille_rose.jpg) ;
- jaune : le mur végétal (celui de la Cascade, 4,4 m) à la place du mur de la corniche (mur_plan_rouge ligne 15,
  prolongée jusqu'au café) et du bout du mur Opéra -> Val d'Anfa jusqu'à x -3999,9 (fin du trait) ;
- vert : un vieux mur blanc de 4 m, collé au coin sud-ouest d'Eurolux, le long de la rue puis sur le mur du jardin
  (ligne 16) jusqu'à la fin du trait.
Sortie : plan.json (lu par build.py ; 'coupes' lu par tools/corniche_elargie/mur_rouge.py et opera_val_anfa/build.py).
    python3 tools/cafe_vagues/plan.py"""
import json, numpy as np
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
T = json.loads((HERE / 'traits.json').read_text())
r2 = lambda P: np.round(np.asarray(P, float), 2).tolist()
# --- café ---------------------------------------------------------------------------------------------------------
C = np.array([-4115.0, 1339.67]); W1 = np.array([-4121.6, 1322.6])
F = (W1 - C) / np.linalg.norm(W1 - C)                     # le long de la façade, vers le nord
N = np.array([-F[1], F[0]])                                # vers l'intérieur ?
if N @ (np.array([-4103.33, 1334.44]) - C) < 0: N = -N
loc = lambda p: [float((np.array(p) - C) @ F), float((np.array(p) - C) @ N)]
cafe_pts = [C, [-4103.33, 1334.44], [-4112.89, 1312.89], [-4118.22, 1315.89], [-4121.11, 1319.78], W1]
cafe = {'C': r2(C), 'F': r2(F), 'N': r2(N), 'local': [np.round(loc(p), 2).tolist() for p in cafe_pts], 'monde': r2(cafe_pts)}
# l'immeuble de la tuile à retirer (contour du toit de map_5.osm_buildings)
immeuble = [[-4113.0, 1313.5], [-4125.2, 1318.5], [-4116.8, 1339.2], [-4104.5, 1334.2]]
# --- Tío Paco -----------------------------------------------------------------------------------------------------
P1, P2, P3 = np.array([-4188.44, 1366.67]), np.array([-4146.11, 1355.11]), np.array([-4133.33, 1355.89])
P4, P5, P6 = np.array([-4129.4, 1365.3]), np.array([-4151.2, 1368.3]), np.array([-4148.6, 1379.7])
Q = np.array([-4230.8, 1419.2])                            # (le long bord en diagonale du grand immeuble, de P6 vers Q)
d1 = np.array([-4195.56, 1389.67]) - P1                     # (le bord gauche du trait rose)
A = np.c_[d1, -(Q - P6)]; s, t = np.linalg.solve(A, P6 - P1); P7 = P1 + s * d1
tio = [P1, P2, P3, P4, P5, P6, P7]
# un peu en retrait du grand immeuble (0,25 m) : les sommets P4..P7 glissés vers l'intérieur
cen = np.mean(tio, 0)
tio = [p if i < 4 else p + (cen - p) / np.linalg.norm(cen - p) * .25 for i, p in enumerate(tio)]
# --- mur végétal (jaune) ------------------------------------------------------------------------------------------
M = json.loads((ROOT / 'tools/corniche_elargie/traits_20261108.json').read_text())['red']         # (les traits rouges, avant coupes)
L15 = [l for l in M if abs(l[0][0] + 4022.0) < .2 and abs(l[-1][0] + 4112.4) < .2][0]
_RC = ROOT / 'tools/touche_claude/opera_val_anfa/runs_construits.json'      # (le tracé construit, après MUR_DROIT)
OVA = np.array(json.loads((_RC if _RC.exists() else ROOT / 'tools/touche_claude/opera_val_anfa/plan.json').read_text())['runs'][1])
i0 = int(np.argmin(np.linalg.norm(OVA - [-3999.89, 1360.22], axis=1))); i1 = int(np.argmin(np.linalg.norm(OVA - L15[0], axis=1)))
ova = OVA[min(i0, i1):max(i0, i1) + 1]
if np.linalg.norm(ova[0] - L15[0]) < np.linalg.norm(ova[-1] - L15[0]): ova = ova[::-1]
a, b = np.array(L15[-2]), np.array(L15[-1]); dd = (b - a) / np.linalg.norm(b - a)
Wl = lambda u, v: C + F * u + N * v
# (2026-11-09, « le café doit être collé au mur ») : le mur va jusque dans le coin du bloc de pierre du café
fin = Wl(.5, 3.5)
jaune = np.vstack([ova[:-1][::3], L15, [fin]])
# --- vieux mur blanc (vert) ---------------------------------------------------------------------------------------
G0 = np.array([-4143.02, 1279.57])                          # coin sud-ouest d'Eurolux (eurolux_v3.glb, edits.json)
D = np.array([-4128.5, 1307.4]); Cg = np.array([-4103.2, 1287.0])
uC = (Cg - D) / np.linalg.norm(Cg - D); E = D + uC * float((np.array(T['vert'][-1]) - D) @ uC)
vert = np.array([G0, D, E])
# --- coupes : rectangles le long des tronçons remplacés (convexes : opera_val_anfa/build.py) -----------------------
def rects(P, w=1.4, ext=.3):
    out = []
    for a, b in zip(P[:-1], P[1:]):
        t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]]); a2, b2 = a - t * ext, b + t * ext
        out.append(r2([a2 + n * w, b2 + n * w, b2 - n * w, a2 - n * w]))
    return out
cafe_big = [Wl(-.6, -.6), Wl(19.0, -.6), Wl(25.0, 11.4), Wl(.7, 13.3)]             # (le café et sa terrasse : rien de l'ancien mur)
coupes = rects(np.vstack([ova, L15[1:], [fin]])) + rects(np.array([D, E])) + [r2(cafe_big)]
plan = {'_doc': 'tools/cafe_vagues/plan.py (2026-11-09)', 'cafe': cafe, 'immeuble': immeuble, 'tio': r2(tio),
        'jaune': r2(jaune), 'vert': r2(vert), 'coupes': coupes, 'banc': r2([Wl(-3.5, -1.5), Wl(1.0, -1.5), Wl(1.0, 4.0), Wl(-3.5, 4.0)])}
(HERE / 'plan.json').write_text(json.dumps(plan, indent=1))
print('café local', cafe['local']); print('tío', r2(tio)); print('jaune', len(jaune), 'pts', round(float(np.linalg.norm(np.diff(jaune, axis=0), axis=1).sum()), 1), 'm')
print('vert', r2(vert), round(float(np.linalg.norm(np.diff(vert, axis=0), axis=1).sum()), 1), 'm'); print('coupes', len(coupes))
