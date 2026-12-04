"""The corniche road widened by one lane (WIDEN m) on its land side, Megarama roundabout -> Val d'Anfa
roundabout (the user, 2026-11-03), from route_plan.json (plan_route.py):
- asphalt across the whole road, sea curb -> land curb + WIDEN, at the tiles' road height;
  four one-way lanes, white separators clipped to 3/5 m paint/gap intervals along the reference
  stationing, stable through side-street flares, and solid edge lines;
- the new curb at curb + WIDEN and the sidewalk behind it, as wide as the old one (tiles' height 0.2 m);
  none where a side street opens (the plan's gaps): there the asphalt meets the street;
- route_k.glb pieces of CHUNK m (landmarks at the origin), zone.json: the map's ground cut under the new
  asphalt and sidewalk (convex quads), the street props and map trees off the new lane, props.json: the old
  sidewalk's street lights / benches / bins moved back by WIDEN onto the new sidewalk (as placed props).
geometry.py repairs the Megarama sidewalk join and the folded inside offsets at Val d'Anfa.
The land side's buildings were pushed back with it: tools/build_corniche_ain_diab.py FAR_SHIFT,
tools/touche_claude/opera_val_anfa/build.py SHIFT, assets/corniche_elargie/moves.json (Godot-placed).

    blender -b --python tools/corniche_elargie/build_route.py
"""
import json, math, os, glob, sys
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geometry import dash_spans, lane_curb, entrance_samples, road_boundaries
OUT = ROOT / 'assets/corniche_elargie'; OUT.mkdir(exist_ok=True)
P = json.loads((HERE / 'route_plan.json').read_text())
WIDEN = P['widen']
STEP, CHUNK = 2, 400
LANES = 4
Y_ROAD, Y_MARK, Y_SIDE = 0.046, 0.06, 0.2
bpy.ops.wm.read_factory_settings(use_empty=True)
V = lambda p, y: Vector((float(p[0]), -float(p[1]), float(y)))
p_ = np.array(P['p']); n_ = np.array(P['n']); c_ = np.array(P['curb']); w_ = np.array(P['sidewalk']); g_ = np.array(P['gap'])
# (2026-11-09) la rue latérale au pied de l'Opéra devenue trottoir (tools/opera_rue_trottoir.py) : son entrée (points 145
# à 169 du plan) est refermée, trottoir, bordure et ligne de rive continus (la fourche de la ligne, cercle rouge)
for _a, _b in ((145, 169),): g_[_a:_b + 1] = False
lane_c_ = lane_curb(c_, g_)
SEA_EDGE, LAND_EDGE, SIDE_EDGE, BEND_REPAIRS = road_boundaries(P)
print('offset folds repaired:', json.dumps(BEND_REPAIRS))
I = list(range(P['start'], P['end'], STEP)) + [P['end']]
MARK_END = int(os.environ.get('MARK_END', '1376'))   # (no lane / edge lines past it: the Val d'Anfa junction)
# BLUE LINES (2026-11-08, the user's blue strokes on my top views, traits_20261108.py -> traits_20261108.json: « en bleu
# les lignes de route à corriger »): the edge lines are painted along the strokes (smoothed a little, kept 0.3 m on the
# asphalt); the old edge lines within BLUE_NEAR m of a stroke are not drawn. The strokes on the Val d'Anfa roundabout's
# ring = its dashed ring line erased in the north by the new asphalt: the dashes put back on the ring's circle, in phase
# with the remaining ones (measured on my capture 13_hotel_val_anfa.jpg: centre, radius, a dash every 26.6 deg).
TRAITS = HERE / 'traits_20261108.json'
BLUE = [np.array(l, float) for l in json.loads(TRAITS.read_text())['blue_paint']] if TRAITS.exists() else []   # (blue_paint: the strokes brought 0.3 m into the asphalt, tiles' included)
# (2026-11-09, l'utilisateur, cercles jaunes de tools/mcdo_aindiab_v3/annotations.png : « corriger ces imperfections de
# ligne de route » le long du McDo d'Aïn Diab) : là, les traits à main levée tremblaient et remplaçaient la ligne de rive
# régulière du plan ; ceux qui passent dans la boîte du McDo sont écartés, la ligne de rive du plan revient
MCDO_BOX = (-4190.0, -4062.0, 940.0, 1070.0)
BLUE = [l for l in BLUE if np.mean((l[:, 0] > MCDO_BOX[0]) & (l[:, 0] < MCDO_BOX[1]) & (l[:, 1] > MCDO_BOX[2]) & (l[:, 1] < MCDO_BOX[3])) < .5]
RING_C, RING_R, RING_STEP, RING_DASHES = np.array([-4089.25, 1415.75]), 16.2, 26.6, (250.1, 276.7, 303.3, 329.9)
def _len(l): return float(np.linalg.norm(np.diff(l, axis=0), axis=1).sum())
RING_STROKES = [l for l in BLUE if _len(l) < 6 and np.all(np.abs(np.linalg.norm(l - RING_C, axis=1) - RING_R) < 1.5)]
BLUE = [l for l in BLUE if not any(l is r for r in RING_STROKES)]
BLUE_NEAR = 2.0
def _dense(l, s=.5):
    out = [l[0]]
    for a, b in zip(l[:-1], l[1:]):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / s))); out += [a + (b - a) * t for t in np.arange(1, n + 1) / n]
    return np.array(out)
BLUE_PTS = np.concatenate([_dense(l) for l in BLUE]) if BLUE else np.zeros((0, 2))
def near_blue(q): return len(BLUE_PTS) > 0 and float(np.min(np.sum((BLUE_PTS - q) ** 2, axis=1))) < BLUE_NEAR ** 2


def lin(c): return tuple((v / 255) ** 2.2 for v in c)


def material(name, color, image=None, rough=0.9):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1); b.inputs['Roughness'].default_value = rough
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(image))
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


ASPHALT = material('ce_asphalte', (1, 1, 1), ROOT / 'assets/textures/road/asphalt.jpg', rough=.95)
PAINT = material('ce_marquage', lin((235, 235, 228)), rough=.8)
SIDE = material('ce_trottoir', (1, 1, 1), ROOT / 'assets/textures/road/sidewalk.jpg', rough=.9)
CURB = material('ce_bordure', (1, 1, 1), ROOT / 'assets/textures/road/curb.jpg', rough=.9)
YELLOW = material('ce_marquage_jaune', lin((235, 190, 40)), rough=.8)
MATS = [ASPHALT, PAINT, SIDE, CURB, YELLOW]


def pt(i, v):
    land=c_[i]+WIDEN
    if v<=land:
        t=(v+P['sea_curb'][i])/(land+P['sea_curb'][i])
        return SEA_EDGE[i]+(LAND_EDGE[i]-SEA_EDGE[i])*t
    return LAND_EDGE[i]+(SIDE_EDGE[i]-LAND_EDGE[i])*((v-land)/w_[i])


def quad(bm, uvl, vs, uvs, mi, up):
    f = bm.faces.new([bm.verts.new(v) for v in vs]); f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    f.normal_update()
    if f.normal.dot(up) < 0: f.normal_flip()


UPV = Vector((0, 0, 1))
s_ = np.array(P['sea_curb'])
cuts, lane, clear = [], [], []
chunks = {}


def dashed(bm, uvl, a, b, va, vb, ua, ub, w=.14, mi=1):
    """a dash (3 m painted, 5 m not) at v = va .. vb"""
    low_a, low_b = pt(a, va-w/2), pt(b, vb-w/2)
    high_a, high_b = pt(a, va+w/2), pt(b, vb+w/2)
    for t0, t1 in dash_spans(ua, ub):
        low0, low1 = low_a+(low_b-low_a)*t0, low_a+(low_b-low_a)*t1
        high0, high1 = high_a+(high_b-high_a)*t0, high_a+(high_b-high_a)*t1
        quad(bm, uvl, [V(low0,Y_MARK),V(low1,Y_MARK),V(high1,Y_MARK),V(high0,Y_MARK)], [(0,0),(1,0),(1,1),(0,1)], mi, UPV)


def solid(bm, uvl, a, b, va, vb, w=.14, mi=1):
    quad(bm, uvl, [V(pt(a, va - w / 2), Y_MARK), V(pt(b, vb - w / 2), Y_MARK), V(pt(b, vb + w / 2), Y_MARK), V(pt(a, va + w / 2), Y_MARK)], [(0, 0), (1, 0), (1, 1), (0, 1)], mi, UPV)


for a, b in zip(I[:-1], I[1:]):
    k = int(P['u'][a] // CHUNK)
    bm, uvl = chunks.setdefault(k, (lambda m: (m, m.loops.layers.uv.verify()))(bmesh.new()))
    ua, ub = P['u'][a], P['u'][b]
    ca, cb = c_[a], c_[b]
    sa, sb = -s_[a], -s_[b]                       # the sea-side curb (v < 0)
    gap = g_[a] or g_[b]
    # the whole road resurfaced, sea curb -> new land curb
    A0, B0, A1, B1 = pt(a, sa), pt(b, sb), pt(a, ca + WIDEN), pt(b, cb + WIDEN)
    W_ = (ca + WIDEN - sa)
    quad(bm, uvl, [V(A0, Y_ROAD), V(B0, Y_ROAD), V(B1, Y_ROAD), V(A1, Y_ROAD)], [(ua / 6, 0), (ub / 6, 0), (ub / 6, W_ / 6), (ua / 6, W_ / 6)], 0, UPV)
    # markings: one-way from the roundabout to Val d'Anfa (the user): LANES lanes, dashed lines between, edge lines
    # (the lane lines: smoothed polylines drawn after this loop, see LANE LINES)
    if b <= MARK_END and not near_blue((pt(a, sa + .35) + pt(b, sb + .35)) / 2): solid(bm, uvl, a, b, sa + .35, sb + .35, .12)
    if not gap:
        if b <= MARK_END and not near_blue((pt(a, ca + WIDEN - .35) + pt(b, cb + WIDEN - .35)) / 2): solid(bm, uvl, a, b, ca + WIDEN - .35, cb + WIDEN - .35, .12)
        quad(bm, uvl, [V(A1, Y_ROAD), V(B1, Y_ROAD), V(B1, Y_SIDE), V(A1, Y_SIDE)], [(ua, 0), (ub, 0), (ub, .15), (ua, .15)], 3, V(-n_[a], 0))
        wa, wb = w_[a], w_[b]
        S0, S1 = pt(a, ca + WIDEN + wa), pt(b, cb + WIDEN + wb)
        quad(bm, uvl, [V(A1, Y_SIDE), V(B1, Y_SIDE), V(S1, Y_SIDE), V(S0, Y_SIDE)], [(ua / 3, 0), (ub / 3, 0), (ub / 3, wb / 3), (ua / 3, wa / 3)], 2, UPV)
        quad(bm, uvl, [V(S0, -.02), V(S1, -.02), V(S1, Y_SIDE), V(S0, Y_SIDE)], [(ua, 0), (ub, 0), (ub, .2), (ua, .2)], 3, V(n_[a], 0))
        cuts.append([pt(a, sa + .1), pt(b, sb + .1), pt(b, cb + WIDEN + wb + .05), pt(a, ca + WIDEN + wa + .05)])
    else:
        cuts.append([pt(a, sa + .1), pt(b, sb + .1), B1, A1])
    clear.append([pt(a, sa + .1), pt(b, sb + .1), B1, A1])
# the entry from the Megarama roundabout (2026-11-08, the user's yellow line): entree_megarama.py -> entree_megarama.json,
# the widened road carried on to the roundabout (same lanes, the land curb straight, its sidewalk behind)
ENTREE = HERE / 'entree_megarama.json'
if ENTREE.exists():
    E = entrance_samples(json.loads(ENTREE.read_text())['samples'], P)[::-1]
    bm, uvl = chunks.setdefault(0, (lambda m: (m, m.loops.layers.uv.verify()))(bmesh.new()))
    U0 = E[0]['u']
    at = lambda o, f: np.array(o['sea']) + (np.array(o['land']) - np.array(o['sea'])) * f
    def strip(oa, ob, fa, fb, w, mi=1, t0=0., t1=1.):
        na = (np.array(oa['land']) - np.array(oa['sea'])); na /= np.linalg.norm(na)
        nb = (np.array(ob['land']) - np.array(ob['sea'])); nb /= np.linalg.norm(nb)
        pa, pb = at(oa, fa), at(ob, fb)
        la,lb,ha,hb=pa-na*w/2,pb-nb*w/2,pa+na*w/2,pb+nb*w/2
        quad(bm, uvl, [V(la+(lb-la)*t0,Y_MARK),V(la+(lb-la)*t1,Y_MARK),V(ha+(hb-ha)*t1,Y_MARK),V(ha+(hb-ha)*t0,Y_MARK)], [(0,0),(1,0),(1,1),(0,1)], mi, UPV)
    for oa, ob in zip(E[:-1], E[1:]):
        ua, ub = U0 - oa['u'], U0 - ob['u']
        Sa, Sb, La, Lb = np.array(oa['sea']), np.array(ob['sea']), np.array(oa['land']), np.array(ob['land'])
        Wa, Wb = np.linalg.norm(La - Sa), np.linalg.norm(Lb - Sb)
        quad(bm, uvl, [V(Sa, Y_ROAD), V(Sb, Y_ROAD), V(Lb, Y_ROAD), V(La, Y_ROAD)], [(ua / 6, 0), (ub / 6, 0), (ub / 6, Wb / 6), (ua / 6, Wa / 6)], 0, UPV)
        if ub > 2.5 and not near_blue((at(oa, .35 / Wa) + at(ob, .35 / Wb)) / 2):
            gate=max(0.,(2.5-ua)/(ub-ua))
            strip(oa, ob, .35 / Wa, .35 / Wb, .12, t0=gate)
        if not near_blue((at(oa, 1 - .35 / Wa) + at(ob, 1 - .35 / Wb)) / 2): strip(oa, ob, 1 - .35 / Wa, 1 - .35 / Wb, .12)
        Da, Db = np.array(oa['side']), np.array(ob['side'])
        nl = (La - Sa) / Wa
        quad(bm, uvl, [V(La, Y_ROAD), V(Lb, Y_ROAD), V(Lb, Y_SIDE), V(La, Y_SIDE)], [(ua, 0), (ub, 0), (ub, .15), (ua, .15)], 3, V(-nl, 0))
        quad(bm, uvl, [V(La, Y_SIDE), V(Lb, Y_SIDE), V(Db, Y_SIDE), V(Da, Y_SIDE)], [(ua / 3, 0), (ub / 3, 0), (ub / 3, 1), (ua / 3, 1)], 2, UPV)
        quad(bm, uvl, [V(Da, -.02), V(Db, -.02), V(Db, Y_SIDE), V(Da, Y_SIDE)], [(ua, 0), (ub, 0), (ub, .2), (ua, .2)], 3, V(nl, 0))
        cuts.append([Sa + nl * .1, Sb + nl * .1, Db + nl * .05, Da + nl * .05])
        clear.append([Sa + nl * .1, Sb + nl * .1, Lb, La])
    print('entrée Megarama : %d m' % round(U0))
# LANE LINES (2026-11-08, the user: « des courbes, des bosses » in the lines): the separators were set at fractions of
# the local width, so every bump of a curb or of the axis (side streets, the hall, the Megarama entry's turn) bent all
# of them. Now: the raw separators of the entry + the corniche as continuous polylines, resampled every metre and
# smoothed (gaussian, LANE_SIGMA m), dashed 3/5 m along their own length in phase with the corniche's stationing;
# they stop MARK_END (route sample) before the Val d'Anfa junction (no lanes painted across the junction) and 2.5 m
# short of the Megarama roundabout's ring.
LANE_SIGMA = 12.0
secs = []                                           # (sea, land, route u)
if ENTREE.exists():
    for o in E[:-1]: secs.append((np.array(o['sea']), np.array(o['land']), P['u'][P['start']] - o['u']))
for i in I:
    if i > MARK_END: break
    secs.append((pt(i, -s_[i]), pt(i, lane_c_[i] + WIDEN), P['u'][i]))
SU = np.array([q[2] for q in secs])
def smooth_line(Q, U):
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Q, axis=0), axis=1))]
    t = np.arange(0, L[-1], 1.0); R = np.c_[np.interp(t, L, Q[:, 0]), np.interp(t, L, Q[:, 1])]; RU = np.interp(t, L, U)
    r = int(3 * LANE_SIGMA); kern = np.exp(-0.5 * (np.arange(-r, r + 1) / LANE_SIGMA) ** 2); kern /= kern.sum()
    pad = np.r_[np.repeat(R[:1], r, 0), R, np.repeat(R[-1:], r, 0)]
    # (ends held: the padding mirrors the end tangent, so the line keeps its direction there)
    pad[:r] = R[0] - (R[1:r + 1][::-1] - R[0]); pad[-r:] = R[-1] + (R[-1] - R[-r - 1:-1][::-1])
    Sm = np.c_[np.convolve(pad[:, 0], kern, 'valid'), np.convolve(pad[:, 1], kern, 'valid')]
    return Sm, RU
for kk in range(1, LANES):
    Q = np.array([sea + (land - sea) * kk / LANES for sea, land, _ in secs])
    Sm, RU = smooth_line(Q, SU)
    A_u = P['u'][P['start']]
    # the phase: the corniche's stationing at the junction with the entry, arc length elsewhere
    L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(Sm, axis=0), axis=1))]
    jA = int(np.argmin(np.abs(RU - A_u)))
    PH = A_u + (L - L[jA])
    for a in range(len(Sm) - 1):
        if L[a] < 2.5 and ENTREE.exists(): continue          # (short of the Megarama ring)
        d = Sm[a + 1] - Sm[a]; ln = np.linalg.norm(d)
        if ln < 1e-6: continue
        nn = np.array([-d[1], d[0]]) / ln * .07
        k = max(0, int(RU[a] // CHUNK)); bm, uvl = chunks[k]
        for t0, t1 in dash_spans(PH[a], PH[a + 1]):
            if (t1 - t0) * ln < .05: continue                    # (no sliver at a cut)
            q0, q1 = Sm[a] + d * t0, Sm[a] + d * t1
            quad(bm, uvl, [V(q0 - nn, Y_MARK), V(q1 - nn, Y_MARK), V(q1 + nn, Y_MARK), V(q0 + nn, Y_MARK)], [(0, 0), (1, 0), (1, 1), (0, 1)], 1, UPV)
print('lane lines smoothed, sigma %.0f m, end at sample %d' % (LANE_SIGMA, MARK_END))
# BLUE LINES (see above): the edge lines along the user's strokes, the ring's dashes
_edges = [(SEA_EDGE[i], n_[i]) for i in range(P['start'], P['end'] + 1)] + [(LAND_EDGE[i], -n_[i]) for i in range(P['start'], P['end'] + 1)]
if ENTREE.exists():
    for o in E:
        nl = np.array(o['land']) - np.array(o['sea']); nl /= np.linalg.norm(nl)
        _edges += [(np.array(o['sea']), nl), (np.array(o['land']), -nl)]
_EP = np.array([e[0] for e in _edges]); _EN = np.array([e[1] for e in _edges])
def _chunk(q): return int(P['u'][int(np.argmin(np.linalg.norm(p_ - q, axis=1)))] // CHUNK)
def _paint(Q, w=.12):
    T = np.gradient(Q, axis=0); T /= np.maximum(np.linalg.norm(T, axis=1)[:, None], 1e-9); Nn = np.c_[-T[:, 1], T[:, 0]] * w / 2
    bm, uvl = chunks.setdefault(_chunk(Q.mean(0)), (lambda m: (m, m.loops.layers.uv.verify()))(bmesh.new()))
    for a in range(len(Q) - 1):
        quad(bm, uvl, [V(Q[a] - Nn[a], Y_MARK), V(Q[a + 1] - Nn[a + 1], Y_MARK), V(Q[a + 1] + Nn[a + 1], Y_MARK), V(Q[a] + Nn[a], Y_MARK)], [(0, 0), (1, 0), (1, 1), (0, 1)], 1, UPV)
blue_len, pushed = 0., 0
for l in BLUE:
    Q = _dense(l, .5)
    if len(Q) >= 5:                                          # a gaussian of 1 m, ends kept
        k = np.exp(-.5 * (np.arange(-6, 7) * .5 / 1.0) ** 2); k /= k.sum()
        pad = np.r_[2 * Q[0] - Q[6:0:-1], Q, 2 * Q[-1] - Q[-2:-8:-1]]
        Q = np.c_[np.convolve(pad[:, 0], k, 'valid'), np.convolve(pad[:, 1], k, 'valid')]
    # (2026-11-09, l'utilisateur, cercles rouges : décrochés de la ligne de rive) le long d'une bordure (< 2 m), le trait
    # est calé à 0,35 m de la bordure, comme les anciennes lignes : il suit la bordure lisse au lieu des tremblements du
    # trait à main levée, et se raccorde sans décalage aux anciennes lignes à ses extrémités (fondu de 2 à 1,4 m)
    for j, q in enumerate(Q):
        d = np.linalg.norm(_EP - q, axis=1); i = int(d.argmin())
        if d[i] < 2.0:
            off = float((q - _EP[i]) @ _EN[i]); w = min(1.0, (2.0 - d[i]) / .6)
            Q[j] = q + _EN[i] * (.35 - off) * w; pushed += 1
    if len(Q) >= 9:                                          # (puis un second lissage de 2 m : les paliers du calage)
        k = np.exp(-.5 * (np.arange(-12, 13) * .5 / 2.0) ** 2); k /= k.sum()
        pad = np.r_[2 * Q[0] - Q[12:0:-1], Q, 2 * Q[-1] - Q[-2:-14:-1]]
        Q = np.c_[np.convolve(pad[:, 0], k, 'valid'), np.convolve(pad[:, 1], k, 'valid')]
    _paint(Q); blue_len += _len(Q)
for a0 in RING_DASHES:                                       # the ring's dashes, 3 m
    t = np.radians(a0) + np.linspace(-1.5, 1.5, 7) / RING_R
    _paint(RING_C + RING_R * np.c_[np.cos(t), np.sin(t)], .14)
print('blue lines %.0f m (%d strokes, %d points pushed onto the asphalt), ring dashes %d (strokes %d)' % (blue_len, len(BLUE), pushed, len(RING_DASHES), len(RING_STROKES)))
# sidewalk ends at the gaps (a curb across)
for a, b in zip(I[:-1], I[1:]):
    if g_[a] != g_[b]:
        i = a if not g_[a] else b
        t = p_[b] - p_[a]; t /= np.linalg.norm(t); sgn = 1 if not g_[a] else -1
        k = int(P['u'][i] // CHUNK); bm, uvl = chunks[k]
        q0, q1 = pt(i, c_[i] + WIDEN), pt(i, c_[i] + WIDEN + w_[i])
        quad(bm, uvl, [V(q0, Y_ROAD), V(q1, Y_ROAD), V(q1, Y_SIDE), V(q0, Y_SIDE)], [(0, 0), (1, 0), (1, .15), (0, .15)], 3, V(t * sgn, 0))

# one mesh per material, named as the tiles' (main.js retextures them like the tiles: CITY.textures)
NAMES = ['roads_secondary', 'markings_white', 'sidewalks', 'sidewalks']
for k, (bm, uvl) in chunks.items():
    objs = []
    for name, mis in (('roads_secondary', {0}), ('markings_white', {1}), ('markings_yellow', {4}), ('sidewalks', {2, 3})):
        b2 = bm.copy()
        bmesh.ops.delete(b2, geom=[f for f in b2.faces if f.material_index not in mis], context='FACES')
        for f in b2.faces: f.material_index = sorted(mis).index(f.material_index)
        me = bpy.data.meshes.new(f'{name}_{k}'); b2.to_mesh(me); b2.free()
        for mi in sorted(mis): me.materials.append(MATS[mi])
        o = bpy.data.objects.new(f'{name}_{k}', me); bpy.context.scene.collection.objects.link(o); objs.append(o)
    bm.free()
    for x in bpy.context.scene.objects: x.select_set(x in objs)
    path = OUT / f'route_{k}.glb'
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='AUTO')
    print('written', path, os.path.getsize(path) // 1024, 'ko')
    for o in objs: bpy.data.objects.remove(o)

# the old sidewalk's street furniture, moved back onto the new one
PLACED = {'streetlight': 'streetlight_free', 'bench': 'bench_free', 'bin': 'bin_free'}
moved = []
lo, hi = p_.min(0) - 30, p_.max(0) + 30
for f in glob.glob(str(ROOT / 'assets/casablanca_tiles/tile_*.props.json')):
    for pr in json.load(open(f)):
        kind = pr[0]
        if kind not in PLACED or not (lo[0] < pr[1] < hi[0] and lo[1] < pr[3] < hi[1]): continue
        q = np.array([pr[1], pr[3]]); d = np.linalg.norm(p_ - q, axis=1); i = int(d.argmin())
        if i < P['start'] or i > P['end'] or g_[i] or d[i] > 25: continue
        off = float(np.dot(q - p_[i], n_[i]))
        if c_[i] - .6 <= off <= c_[i] + WIDEN + .3:
            nq = q + n_[i] * WIDEN
            moved.append([PLACED[kind], round(float(nq[0]), 2), Y_SIDE, round(float(nq[1]), 2), pr[4] if len(pr) > 4 else 0.0])
json.dump(moved, open(OUT / 'mobilier.props.json', 'w'))
R2 = lambda poly: [[round(float(x), 2), round(float(z), 2)] for x, z in poly]
json.dump({'_doc': "tools/corniche_elargie/build_route.py: the corniche road's new lane and sidewalk: the map's ground cut under them, street props and trees off the new lane",
           'cut': [R2(q) for q in cuts], 'clearProps': [R2(q) for q in clear], 'clearTrees': [R2(q) for q in clear]},
          open(OUT / 'zone.json', 'w'))
print('chunks', sorted(chunks), 'cuts', len(cuts), 'street furniture moved', len(moved))
