"""The white wall from the Opera to Val d'Anfa, the California palms' garden, the sawtooth hall set in the
wall (plan.py -> plan.json; the user's marks of 2026-11-01).

- the wall: as the villas' wall across the Ain Diab corniche (tools/build_corniche_ain_diab.py): stretches
  of 18..34 m, 3.0 and 2.6 m high, a coping, a garage door now and then, the gardens' greenery over it on
  the lot side; all white here (the user); open where a street or a path crosses;
- the garden: the green mark, a lawn with a low white curb (its Washingtonias: plan.json palms);
- the hall (Codex's halle_dents_de_scie_v3.glb, refined): mirrored so that its long side with the door
  and the chimney faces the street, pebbles heaped along its nine ridges and the front block's roof
  edge as in the reference (Codex had a few small caps), placed by its matrix (zone.json 'hall').

    blender -b --python tools/touche_claude/opera_val_anfa/build.py
"""
import json, math, os
from pathlib import Path
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/opera_val_anfa'; OUT.mkdir(exist_ok=True)
PLAN = json.loads((HERE / 'plan.json').read_text())
# (2026-11-08) la corniche élargie prolongée jusqu'au rond-point Megarama (trait jaune de l'utilisateur) : le jardin
# recoupé derrière son trottoir et ses palmiers sur la nouvelle chaussée retirés (tools/corniche_elargie/entree_megarama.py)
_ENTREE = ROOT / 'tools/corniche_elargie/entree_megarama.json'
if _ENTREE.exists():
    _e = json.loads(_ENTREE.read_text()); PLAN['garden'] = _e['garden']; PLAN['palms'] = _e['palms']
# SHIFT (env, m): the wall and the hall pushed back from the street that much (2026-11-03: the corniche road
# widened by one lane on their side, tools/corniche_elargie); 0 = as planned
SHIFT = float(os.environ.get('SHIFT', '0'))
if SHIFT:
    _R0 = np.array(PLAN['runs'][0] + PLAN['runs'][1]); _N0 = np.array(PLAN['street'][0] + PLAN['street'][1])
    if os.environ.get('ROUTE_PLAN'):            # (along the road's own normal: wall, hall and Opera move alike, stay glued)
        _RP = json.loads(Path(os.environ['ROUTE_PLAN']).read_text()); _rp, _rn = np.array(_RP['p']), np.array(_RP['n'])
        _rnorm = lambda q: _rn[int(np.argmin(np.linalg.norm(_rp - np.array(q), axis=1)))]
        PLAN['runs'] = [[(np.array(q) + _rnorm(q) * SHIFT).tolist() for q in R] for R in PLAN['runs']]
    else:
        PLAN['runs'] = [(np.array(R) - np.array(NS) * SHIFT).tolist() for R, NS in zip(PLAN['runs'], PLAN['street'])]
    _h = PLAN['hall']
    _k = int(np.argmin(np.linalg.norm(_R0 - np.array(_h['front_mid']), axis=1)))
    _back = -_N0[_k] / np.linalg.norm(_N0[_k]) * SHIFT
    if os.environ.get('ROUTE_PLAN'):
        _back = _rnorm(_h['front_mid']) * SHIFT
    elif os.environ.get('HALL_BACK'):            # "x,z": the road's own normal there (the wall's turns away at the hall)
        _back = np.array([float(v) for v in os.environ['HALL_BACK'].split(',')]) * SHIFT
    _h['front_mid'] = (np.array(_h['front_mid']) + _back).tolist()
    _h['corners'] = (np.array(_h['corners']) + _back).tolist()
# MUR_DROIT=1 (2026-11-07, l'utilisateur : « le mur doit être droit et ne dépasse pas le trottoir ») : le long mur
# (runs[1] : de la halle à l'immeuble devant Val d'Anfa) redressé en lignes droites (Douglas-Peucker 3 m), chaque ligne
# posée juste derrière l'espace de rue actuel (espace_rue.npz : chaussées, trottoirs, corniche élargie) : sa face rue
# 10 cm derrière le point le plus en retrait du bord du trottoir (débouchés de rues et entrées ignorés) ; angles = intersection
# des lignes voisines.
if os.environ.get('MUR_DROIT') == '1':
    _E = np.load(HERE / 'espace_rue.npz'); _ST, _X0, _Z0, _K = _E['street'], float(_E['x0']), float(_E['z0']), int(_E['k'])
    def _is_street(q):
        j, i = int((q[0] - _X0) * _K), int((q[1] - _Z0) * _K)
        return 0 <= i < _ST.shape[0] and 0 <= j < _ST.shape[1] and bool(_ST[i, j])
    def _dp(P, tol):
        keep = {0, len(P) - 1}; stack = [(0, len(P) - 1)]
        while stack:
            a, b = stack.pop()
            if b - a < 2: continue
            d = P[b] - P[a]; L = np.linalg.norm(d) or 1
            dist = np.abs(np.cross(d, P[a + 1:b] - P[a])) / L
            k = int(np.argmax(dist))
            if dist[k] > tol: keep.add(a + 1 + k); stack += [(a, a + 1 + k), (a + 1 + k, b)]
        return sorted(keep)
    for ri in (1,):
        R = np.array(PLAN['runs'][ri], float); NS = np.array(PLAN['street'][ri], float); G = list(PLAN['gaps'][ri])
        idx = _dp(R, 3.0); lines = []
        for i0, i1 in zip(idx[:-1], idx[1:]):
            d = R[i1] - R[i0]; L = np.linalg.norm(d); d = d / L
            n = np.array([-d[1], d[0]])
            if n @ NS[i0:i1 + 1].mean(0) < 0: n = -n                       # (n : vers la rue)
            edges = []
            for t in np.arange(0, L, 0.5):
                base = R[i0] + d * t; seen = False; e = None
                for o in np.arange(20, -12, -0.25):                         # de la rue vers les lots : bord arrière
                    st = _is_street(base + n * o)
                    if st: seen = True
                    elif seen: e = o + 0.125; break
                edges.append(e)
            E = np.array([e for e in edges if e is not None])
            if len(E) == 0: o_line = 0.0
            else:
                med = np.median(E); E = E[E > med - 2.5]                   # (débouchés de rues, entrées : ignorés)
                o_line = E.min() - (T_OUT_ := 0.15) - 0.10
            lines.append((R[i0] + n * o_line, d, n, i0, i1, o_line))
        def _inter(l0, l1):
            p0, d0 = l0[0], l0[1]; p1, d1 = l1[0], l1[1]
            den = d0[0] * d1[1] - d0[1] * d1[0]
            if abs(den) < 1e-3: return (p0 + d0 * ((R[l0[4]] - p0) @ d0) + p1) / 2
            t = ((p1 - p0)[0] * d1[1] - (p1 - p0)[1] * d1[0]) / den
            return p0 + d0 * t
        V_ = [lines[0][0] + lines[0][1] * ((R[0] - lines[0][0]) @ lines[0][1])]
        for l0, l1 in zip(lines[:-1], lines[1:]): V_.append(_inter(l0, l1))
        V_.append(lines[-1][0] + lines[-1][1] * ((R[-1] - lines[-1][0]) @ lines[-1][1]))
        newR, newN = [], []
        for k, (a, b) in enumerate(zip(V_[:-1], V_[1:])):
            L = np.linalg.norm(b - a); m = max(1, int(round(L)))
            for j in range(m):
                newR.append(a + (b - a) * j / m); newN.append(lines[k][2])
        newR.append(V_[-1]); newN.append(lines[-1][2])
        newR = np.array(newR)
        near = [int(np.argmin(((R - q) ** 2).sum(1))) for q in newR]      # (pas de scipy dans Blender)
        PLAN['runs'][ri] = newR.tolist(); PLAN['street'][ri] = np.array(newN).tolist(); PLAN['gaps'][ri] = [G[i] for i in near]
        print('MUR_DROIT run %d : %d lignes droites, décalages %s m' % (ri, len(lines), [round(l[5], 1) for l in lines]))
# MUR_ROUGE=1 (2026-11-08, l'utilisateur : « supprime tous les murs qui ne sont pas sur la ligne rouge ») : ce mur est
# ouvert partout dans les emprises des captures annotées (tools/corniche_elargie/traits_20261108.json 'foot') ; les murs
# voulus y sont les traits rouges, construits par tools/corniche_elargie/build_mur.py (mur_plan_rouge.json).
if os.environ.get('MUR_ROUGE') == '1':
    # (2026-11-09) le tracé réellement construit (après MUR_DROIT), pour tools/cafe_vagues/plan.py
    (HERE / 'runs_construits.json').write_text(json.dumps({'runs': [np.round(np.array(r), 2).tolist() for r in PLAN['runs']]}))
    _T = json.loads((ROOT / 'tools/corniche_elargie/traits_20261108.json').read_text())
    def _in_quad(P, Q):                                   # (emprises = rectangles : convexes ; pas de matplotlib dans Blender)
        Q = np.array(Q); s = []
        for a, b in zip(Q, np.roll(Q, -1, 0)):
            s.append((b[0] - a[0]) * (P[:, 1] - a[1]) - (b[1] - a[1]) * (P[:, 0] - a[0]))
        s = np.array(s); return np.all(s >= 0, 0) | np.all(s <= 0, 0)
    for ri, R in enumerate(PLAN['runs']):
        _in = np.any([_in_quad(np.array(R), f) for f in _T['foot']], axis=0)
        # (2026-11-09) le bout remplacé par le mur végétal du trait jaune (tools/cafe_vagues/plan.json 'coupes')
        _CV = ROOT / 'tools/cafe_vagues/plan.json'
        if _CV.exists():
            _cv = np.any([_in_quad(np.array(R), f) for f in json.loads(_CV.read_text())['coupes']], axis=0)
            print('MUR_ROUGE run %d : %d échantillons de plus (cafe_vagues)' % (ri, int((_cv & ~_in).sum())))
            _in = _in | _cv
        _GA = ROOT / 'tools/touche_claude/opera_val_anfa/garder.json'                      # (2026-11-09 : les morceaux à garder)
        if _GA.exists(): _in = _in & ~np.any([_in_quad(np.array(R), f) for f in json.loads(_GA.read_text())['garder']], axis=0)
        PLAN['gaps'][ri] = [bool(g) or bool(x) for g, x in zip(PLAN['gaps'][ri], _in)]
        print('MUR_ROUGE run %d : %d / %d échantillons ouverts' % (ri, int(_in.sum()), len(R)))
rng = np.random.default_rng(20261101)
bpy.ops.wm.read_factory_settings(use_empty=True)


def V(p, y):
    return Vector((float(p[0]), -float(p[1]), float(y)))     # game (x, z), height -> Blender


def material(name, color, image=None, rough=0.9, alpha=False):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    b.inputs['Base Color'].default_value = (*color, 1)
    if image:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(image))
        if alpha:
            m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        else:
            mx = m.node_tree.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'
            mx.inputs['Factor'].default_value = 1.0; mx.inputs['B'].default_value = (*color, 1)
            m.node_tree.links.new(t.outputs['Color'], mx.inputs['A']); m.node_tree.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    return m


def lin(c):
    return tuple(((v / 255 + .055) / 1.055) ** 2.4 if v / 255 > .04045 else v / 255 / 12.92 for v in c)


def obj(name, bm, mats):
    me = bpy.data.meshes.new(name); bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    return o


WHITE = material('ova_mur_blanc', lin((240, 238, 232)), ROOT / 'assets/textures/v2/plaster.jpg')
COPING = material('ova_chaperon', lin((226, 224, 218)), ROOT / 'assets/textures/v2/plaster.jpg', rough=.85)
DOOR = material('ova_porte', lin((125, 116, 104)), rough=.6)
LAWN = material('ova_pelouse', (1, 1, 1), ROOT / 'assets/textures/road/grass.jpg', rough=.95)
CARDS = {'plants_mid': (10.1, 4.5), 'plants_left': (10.6, 5.9)}
CMATS = [material('ova_' + n, (1, 1, 1), ROOT / f'assets/models9/mur_soutenement/{n}.png', rough=.85, alpha=True) for n in CARDS]


def quad(bm, uvl, vs, uvs, mi, outward):
    f = bm.faces.new([bm.verts.new(v) for v in vs]); f.material_index = mi
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    f.normal_update()
    if f.normal.dot(outward) < 0: f.normal_flip()


# --- the wall ------------------------------------------------------------------------------------------------
bm = bmesh.new(); uvl = bm.loops.layers.uv.verify()
cb = bmesh.new(); cuv = cb.loops.layers.uv.verify()
T_OUT, T_IN = 0.15, 0.20                                # (the street face 0.15 m out of the line, the lot face 0.2 in)
total, n_doors = 0.0, 0
for R, NS, GAP in zip(PLAN['runs'], PLAN['street'], PLAN['gaps']):
    R = np.array(R); NS = np.array(NS); GAP = np.array(GAP)
    U = np.r_[0, np.cumsum(np.linalg.norm(np.diff(R, axis=0), axis=1))]
    # stretches between the openings, cut in pieces of 18..34 m, heights alternating
    i, k = 0, 0
    while i < len(R) - 1:
        if GAP[i]: i += 1; continue
        j = i
        while j < len(R) - 1 and not GAP[j + 1]: j += 1
        # samples i..j: a run without opening
        s = i
        while s < j:
            e = s
            ln = rng.uniform(18, 34)
            while e < j and U[e] - U[s] < ln: e += 1
            h = 3.0 if k % 2 == 0 else 2.6
            idx = range(s, e + 1)
            for a, b in zip(list(idx)[:-1], list(idx)[1:]):
                n_a, n_b = NS[a], NS[b]
                for off, sgn in ((T_OUT, 1), (-T_IN, -1)):
                    pa, pb = R[a] + n_a * off, R[b] + n_b * off
                    quad(bm, uvl, [V(pa, 0), V(pb, 0), V(pb, h), V(pa, h)],
                         [(U[a] / 3, 0), (U[b] / 3, 0), (U[b] / 3, h / 3), (U[a] / 3, h / 3)], 0, V(n_a * sgn, 0) - V((0, 0), 0))
                # the coping, 5 cm over both faces, 12 cm thick
                ca0, cb0 = R[a] + n_a * (T_OUT + .05), R[b] + n_b * (T_OUT + .05)
                ca1, cb1 = R[a] - n_a * (T_IN + .05), R[b] - n_b * (T_IN + .05)
                quad(cb, cuv, [V(ca0, h + .12), V(cb0, h + .12), V(cb1, h + .12), V(ca1, h + .12)], [(U[a], 0), (U[b], 0), (U[b], .4), (U[a], .4)], 0, Vector((0, 0, 1)))
                quad(cb, cuv, [V(ca0, h - .02), V(cb0, h - .02), V(cb1, h - .02), V(ca1, h - .02)], [(U[a], 0), (U[b], 0), (U[b], .4), (U[a], .4)], 0, Vector((0, 0, -1)))
                for c0, c1, sgn in ((ca0, cb0, 1), (ca1, cb1, -1)):
                    quad(cb, cuv, [V(c0, h - .02), V(c1, h - .02), V(c1, h + .12), V(c0, h + .12)], [(U[a], 0), (U[b], 0), (U[b], .1), (U[a], .1)], 0, V(n_a * sgn, 0) - V((0, 0), 0))
            # its two ends (the step to the next stretch, an opening)
            for q, sg in ((s, -1), (e, 1)):
                t = R[min(q + 1, len(R) - 1)] - R[max(q - 1, 0)]; t = t / np.linalg.norm(t)
                pa, pb = R[q] + NS[q] * T_OUT, R[q] - NS[q] * T_IN
                quad(bm, uvl, [V(pa, 0), V(pb, 0), V(pb, h), V(pa, h)], [(0, 0), (.12, 0), (.12, h / 3), (0, h / 3)], 0, V(t * sg, 0) - V((0, 0), 0))
            # a garage door now and then, on the street face
            if k % 3 == 1 and U[e] - U[s] > 14:
                m_ = (U[s] + U[e]) / 2
                qa = int(np.searchsorted(U, m_ - 1.6)); qb = int(np.searchsorted(U, m_ + 1.6))
                for a, b in zip(range(qa, qb), range(qa + 1, qb + 1)):
                    pa, pb = R[a] + NS[a] * (T_OUT + .02), R[b] + NS[b] * (T_OUT + .02)
                    quad(bm, uvl, [V(pa, 0), V(pb, 0), V(pb, 2.3), V(pa, 2.3)], [(U[a] / 1.2, 0), (U[b] / 1.2, 0), (U[b] / 1.2, 1), (U[a] / 1.2, 1)], 1, V(NS[a], 0) - V((0, 0), 0))
                n_doors += 1
            # the gardens' greenery over it on the lot side
            u = U[s] + 1.0
            while u < U[e] - 3:
                name = list(CARDS)[int(u) % 2]; w, hh = CARDS[name]
                ua, ub = u, min(U[e] - .5, u + w)
                qa, qb = int(np.searchsorted(U, ua)), int(np.searchsorted(U, ub))
                qb = min(qb, len(R) - 1)
                for dv, sc in ((-1.2, .7), (-3.0, .9)):
                    pa, pb = R[qa] + NS[qa] * dv, R[qb] + NS[qb] * dv
                    z0 = h - .8
                    f = cb.faces.new([cb.verts.new(V(pa, z0)), cb.verts.new(V(pb, z0)), cb.verts.new(V(pb, z0 + hh * sc)), cb.verts.new(V(pa, z0 + hh * sc))])
                    f.material_index = 1 + list(CARDS).index(name)
                    for l, uv in zip(f.loops, [(0, 0), ((ub - ua) / w, 0), ((ub - ua) / w, 1), (0, 1)]): l[cuv].uv = uv
                u += w * .85
            total += U[e] - U[s]
            s, k = e, k + 1
        i = j + 1
if os.environ.get('NO_WALL') == '1':            # (2026-11-03: the corniche's one white wall replaces it, tools/corniche_elargie)
    bm.free(); cb.free()
else:
    obj('ova_mur', bm, [WHITE, DOOR])
    obj('ova_chaperon_verdure', cb, [COPING] + CMATS)
print('WALL %.0f m, %d doors' % (total, n_doors))

# --- the garden: lawn and a low white curb ----------------------------------------------------------------------
G = np.array(PLAN['garden'], float)
gb = bmesh.new(); guv = gb.loops.layers.uv.verify()
ctr = G.mean(0)
inner = np.array([ctr + (p - ctr) * (1 - .35 / max(1e-3, np.linalg.norm(p - ctr))) for p in G])
vs = [gb.verts.new(V(p, .12)) for p in inner]
f = gb.faces.new(vs); f.material_index = 0
for l in f.loops: l[guv].uv = (l.vert.co.x / 3, l.vert.co.y / 3)
f.normal_update()
if f.normal.z < 0: f.normal_flip()
bmesh.ops.triangulate(gb, faces=[f])
for a, b, ia, ib in zip(G, np.roll(G, -1, 0), inner, np.roll(inner, -1, 0)):
    out = V((a + b) / 2 - ctr, 0) - V((0, 0), 0)
    quad(gb, guv, [V(a, 0), V(b, 0), V(b, .18), V(a, .18)], [(0, 0), (1, 0), (1, .1), (0, .1)], 1, out)
    quad(gb, guv, [V(a, .18), V(b, .18), V(ib, .18), V(ia, .18)], [(0, 0), (1, 0), (1, .1), (0, .1)], 1, Vector((0, 0, 1)))
    quad(gb, guv, [V(ia, .12), V(ib, .12), V(ib, .18), V(ia, .18)], [(0, 0), (1, 0), (1, .1), (0, .1)], 1, -out)
obj('ova_jardin', gb, [LAWN, COPING])


def export(objs, path):
    for o in bpy.context.scene.objects: o.select_set(o in objs)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='AUTO')
    print('written', path, os.path.getsize(path) // 1024, 'ko')


wall_objs = [o for o in bpy.context.scene.objects]
export(wall_objs, OUT / 'mur_jardin.glb')
for o in wall_objs: bpy.data.objects.remove(o)

# --- the hall: Codex's, mirrored (its door and chimney on the street), pebbles on its ridges ------------------------
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/models_touche_claude/halle_dents_de_scie/halle_dents_de_scie_v3.glb'))
hall = [o for o in bpy.context.scene.objects if o.type == 'MESH']
mirror = PLAN['hall']['mirror_x']
for o in hall:
    o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    if mirror:
        o.data.transform(Matrix.Scale(-1, 4, (1, 0, 0)))
        o.data.flip_normals()
for o in [o for o in bpy.context.scene.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
# the ridges: the 'Faitages' vertices' crests (Blender: x across, y along the hall (+y back), z up)
ridge = next(o for o in hall if o.name.startswith('Faitages'))
co = np.array([v.co[:] for v in ridge.data.vertices])
ys = np.sort(np.unique(np.round(co[:, 1], 0)))
crests = []
for y in ys:
    if not crests or y - crests[-1][-1] > 2: crests.append([y])
    else: crests[-1].append(y)
crest_y = [float(np.mean(c)) for c in crests]
z_top = float(co[:, 2].max())
X = float(np.abs(co[:, 0]).max()) - .25
grey = material('ova_galets', lin((150, 148, 142)), rough=.95)
pb = bmesh.new()
n_peb = 0


def pebble(c, r):
    global n_peb
    m = bmesh.ops.create_icosphere(pb, subdivisions=1, radius=1.0)
    sx, sy, sz = r * rng.uniform(.9, 1.4), r * rng.uniform(.8, 1.2), r * rng.uniform(.55, .8)
    for v in m['verts']:
        v.co = Vector((v.co.x * sx * rng.uniform(.85, 1.15), v.co.y * sy * rng.uniform(.85, 1.15), v.co.z * sz)) + c
    n_peb += 1


for y in crest_y:
    for x in np.arange(-X, X, 1.05):
        if rng.random() < .8: pebble(Vector((x + rng.uniform(-.2, .2), y + rng.uniform(-.08, .08), z_top + .05)), rng.uniform(.14, .24))
# the front block's roof: along its street-facing front edge and its gable top
front = next(o for o in hall if o.name.startswith('Toiture_avant'))
fc = np.array([v.co[:] for v in front.data.vertices])
fz = float(fc[:, 2].max()); fy0 = float(fc[:, 1].min())
for x in np.arange(fc[:, 0].min() + .3, fc[:, 0].max() - .3, .95):
    if rng.random() < .85: pebble(Vector((x, fy0 + .35 + rng.uniform(-.1, .1), fz + .04)), rng.uniform(.13, .22))
me = bpy.data.meshes.new('Galets'); pb.to_mesh(me); pb.free(); me.materials.append(grey)
po = bpy.data.objects.new('Galets', me); bpy.context.scene.collection.objects.link(po)
for p in me.polygons: p.use_smooth = True
print('HALL ridges', len(crest_y), 'pebbles', n_peb, 'mirror', mirror)
export(hall + [po], OUT / 'halle.glb')

# --- the zone, the props, the hall's matrix --------------------------------------------------------------------------
H = PLAN['hall']; yaw = H['yaw']; c_, s_ = math.cos(yaw), math.sin(yaw)
fx, fz = H['front_mid']
# HALL_SY (env): the hall's height scaled (2026-11-03, the user: lower it; 0.65 -> ridges ~6.5 m)
HALL_SY = float(os.environ.get('HALL_SY', '1'))
matrix = [c_, 0, -s_, 0, 0, HALL_SY, 0, 0, s_, 0, c_, 0, round(fx, 3), 0.02, round(fz, 3), 1]


def strip(R, w):
    R = np.array(R); T = np.gradient(R, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]; N = np.c_[-T[:, 1], T[:, 0]]
    polys = []
    for a in range(0, len(R) - 1, 10):
        b = min(len(R) - 1, a + 10)
        ring = [R[a] + N[a] * w, R[b] + N[b] * w, R[b] - N[b] * w, R[a] - N[a] * w]
        polys.append([[round(float(x), 2), round(float(z), 2)] for x, z in ring])
    return polys


hall_poly = [[round(float(x), 2), round(float(z), 2)] for x, z in H['corners']]
wall_strips = [p for R in PLAN['runs'] for p in strip(R, 1.2)]
json.dump({'_doc': 'tools/touche_claude/opera_val_anfa: the white wall Opera -> Val d\'Anfa, the garden, the hall: '
                   'the map\'s buildings and trees there gone, the Godot-placed ones on the hall and the garden',
           'replace': [hall_poly, PLAN['garden']], 'noTrees': True, 'clearTrees': [hall_poly] + wall_strips,   # (the garden's palms placed: noTrees there, the map's only)
          
           'clear': [hall_poly], 'hall': {'url': 'assets/opera_val_anfa/halle.glb', 'matrix': matrix}},
          open(OUT / 'zone.json', 'w'))
json.dump(PLAN['palms'], open(OUT / 'jardin.props.json', 'w'))
print('ZONE written; hall matrix', matrix)
