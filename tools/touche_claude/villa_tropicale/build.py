"""Touche Claude — villa_tropicale.
Part du GLB V23 (Codex) et le retouche :
  - corps en pierre surélevé (+1,32 m = 6 pas de joints) pour qu'il domine la clôture comme sur la référence ;
  - couronnement fin en débord sur le volume pierre, casquette fine et profonde au-dessus de la baie ;
  - toits plats des ailes blanches avec dalles fines en débord (casquettes) ;
  - palmiers éventail reconstruits (palmes dressées au lieu de disques couchés) ;
  - massifs arbustifs denses derrière la clôture (vert visible au-dessus du mur, comme la référence) ;
  - fougères du trottoir allégées (1 plante sur 2) pour compenser.
usage : blender -b -t 4 --python build.py -- <in.glb> <out.glb>
"""
import sys, math, random
import bpy, bmesh
from mathutils import Vector, Matrix

args = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = args[0], args[1]
random.seed(7)
H = 1.32  # surélévation du volume pierre (6 x 0,22 m, pas des joints)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
O = bpy.data.objects
M = bpy.data.materials


def in_stone(co):
    return co.x > 10.95 and co.y < 15.05 and co.x < 31.05 and co.y > 4.95


# ---------------------------------------------------------------- A. surélévation
def raise_with_uv(ob, zmin):
    me = ob.data
    uv = me.uv_layers.active.data if me.uv_layers else None
    moved = {v.index for v in me.vertices if v.co.z > zmin and in_stone(v.co)}
    if uv:
        newuv = {}
        for p in me.polygons:
            vids = list(p.vertices)
            mv = [i for i in vids if i in moved]
            if not mv or len(mv) == len(vids):
                continue
            # application affine plan->uv à partir des 3 premiers sommets
            L = list(p.loop_indices)
            P = [me.vertices[me.loops[l].vertex_index].co.copy() for l in L]
            U = [uv[l].uv.copy() for l in L]
            e1, e2 = P[1] - P[0], P[2] - P[0]
            n = e1.cross(e2)
            if n.length < 1e-9:
                continue
            A = Matrix((e1, e2, n)).transposed()  # colonnes
            Ai = A.inverted()
            d1, d2 = U[1] - U[0], U[2] - U[0]
            Mu = Matrix(((d1.x, d2.x, 0), (d1.y, d2.y, 0), (0, 0, 0))) @ Ai
            for l, pc in zip(L, P):
                vi = me.loops[l].vertex_index
                if vi in moved:
                    q = pc + Vector((0, 0, H))
                    r = Mu @ (q - P[0])
                    newuv[l] = (U[0].x + r.x, U[0].y + r.y)
        for l, (a, b) in newuv.items():
            uv[l].uv = (a, b)
    for i in moved:
        me.vertices[i].co.z += H
    me.update()
    return len(moved)


print('Murs', raise_with_uv(O['Murs'], 5.8))
print('Toitures', raise_with_uv(O['Toitures'], 5.5))
for v in O['Ventilations'].data.vertices:
    v.co.z += H

# joints : duplique les lits supérieurs (>= 5.85-H) et les décale de +H
jo = O['Joints_pierre']
bm = bmesh.new(); bm.from_mesh(jo.data)
faces = [f for f in bm.faces if min(v.co.z for v in f.verts) >= 5.85 - H - 0.01]
ret = bmesh.ops.duplicate(bm, geom=faces)
bmesh.ops.translate(bm, verts=[e for e in ret['geom'] if isinstance(e, bmesh.types.BMVert)], vec=(0, 0, H))
bm.to_mesh(jo.data); bm.free()

TOP = 5.85 + H

# ---------------------------------------------------------------- matériaux
def mat_rgb(name, rgb, rough=.8):
    m = M.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    return m

BETON = mat_rgb('Beton clair casquettes', (0.55, 0.54, 0.50), .85)
ENDUIT = M['Enduit blanc casse']
HAIE = M['Haie feuillage photo']
LEAF = [M['Feuille tropicale %d' % i] for i in range(7)]
STEM = M['Tiges vegetales']
BARK = M['Ecorce des palmiers']


# ---------------------------------------------------------------- helpers géométrie
def box(name, x0, x1, y0, y1, z0, z1, mat, uvscale=3.0, chamfer=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
    if chamfer:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6 and
                                  max(e.verts[0].co.z, e.verts[1].co.z) > z1 - 1e-6],
                        offset=chamfer, segments=1, affect='EDGES', profile=.5)
    uvl = bm.loops.layers.uv.new('UVMap')
    for f in bm.faces:
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > .7: u, w = c.x, c.y
            elif abs(n.x) > .7: u, w = c.y, c.z
            else: u, w = c.x, c.z
            l[uvl].uv = (u / uvscale, w / uvscale)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def join(obs, name):
    obs = [o for o in obs if o]
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.join(); obs[0].name = name; obs[0].data.name = name
    return obs[0]


# ---------------------------------------------------------------- B/C/D. casquettes et débords
parts = []
# couronnement fin du volume pierre (débord 0,22 m)
for bx in [(10.78, 31.22, 4.78, 5.55), (10.78, 31.22, 14.45, 15.22), (10.78, 11.55, 5.55, 14.45), (30.45, 31.22, 5.55, 14.45)]:
    parts.append(box('c1', bx[0], bx[1], bx[2], bx[3], TOP - 0.02, TOP + 0.16, BETON))
# casquette de la baie : dalle fine, profonde (remplace l'auvent épais en pierre)
bpy.data.objects.remove(O['Auvent_baie'])
parts.append(box('c2', 12.2, 26.8, 3.75, 5.0, 4.22, 4.38, BETON))
# ailes blanches : dalles en débord sur les acrotères
parts.append(box('c3', 3.55, 10.94, 9.55, 17.45, 5.15, 5.33, ENDUIT))
parts.append(box('c4', 2.05, 17.45, 15.05, 19.42, 4.6, 4.78, ENDUIT))
# bandeau saillant fin au-dessus de la porte latérale du volume pierre (côté portail)
parts.append(box('c5', 31.0, 31.7, 6.8, 10.0, 3.95, 4.08, BETON))
join(parts, 'Casquettes')

# ---------------------------------------------------------------- E. palmiers éventail dressés
pe = O['Palmiers_eventail']
bm = bmesh.new(); bm.from_mesh(pe.data); bm.verts.ensure_lookup_table()
bark_idx = [i for i, m in enumerate(pe.data.materials) if m.name.startswith('Ecorce')]
seen = set(); centers = []
for f in bm.faces:
    if f.material_index not in bark_idx or f.index in seen: continue
    st = [f]; comp = []; seen.add(f.index)
    while st:
        g = st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen and h.material_index in bark_idx:
                    seen.add(h.index); st.append(h)
    vs = [v.co for g in comp for v in g.verts]
    centers.append((sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs),
                    min(v.z for v in vs), max(v.z for v in vs)))
bm.free()
_c = []
for c in centers:
    if not any((c[0] - q[0]) ** 2 + (c[1] - q[1]) ** 2 < 0.36 for q in _c):
        _c.append(c)
centers = _c
print('palmiers eventail', len(centers), [tuple(round(c, 2) for c in cc) for cc in centers])
bpy.data.objects.remove(pe)


def fan_palm(bm, cx, cy, z0, height, nleaves, radius, mats):
    """Palmier éventail type Bismarckia : stipe court + palmes plissées dressées."""
    # stipe
    ring = 8
    prev = None
    for k in range(4):
        z = z0 + height * k / 3
        r = 0.22 - 0.04 * k
        cur = [bm.verts.new((cx + r * math.cos(2 * math.pi * i / ring), cy + r * math.sin(2 * math.pi * i / ring), z)) for i in range(ring)]
        if prev:
            for i in range(ring):
                f = bm.faces.new((prev[i], prev[(i + 1) % ring], cur[(i + 1) % ring], cur[i])); f.material_index = 0
        prev = cur
    top = Vector((cx, cy, z0 + height))
    ga = random.random() * 6.28
    for k in range(nleaves):
        az = ga + k * 2.39996  # angle d'or
        el = math.radians(random.uniform(22, 78))
        d = Vector((math.cos(az) * math.cos(el), math.sin(az) * math.cos(el), math.sin(el)))
        plen = random.uniform(1.4, 2.2) * radius
        base = top + d * plen * 0.55
        # pétiole (prisme triangulaire)
        side = d.cross(Vector((0, 0, 1)));
        if side.length < 1e-3: side = Vector((1, 0, 0))
        side.normalize(); up = side.cross(d).normalized()
        w = 0.035
        a = [top + side * w, top - side * w, top + up * w]
        b = [base + side * w, base - side * w, base + up * w]
        av = [bm.verts.new(p) for p in a]; bv = [bm.verts.new(p) for p in b]
        for i in range(3):
            f = bm.faces.new((av[i], av[(i + 1) % 3], bv[(i + 1) % 3], bv[i])); f.material_index = 1
        # limbe : éventail plissé (~260°), 16 rayons, 3 couronnes
        R = radius * random.uniform(0.75, 1.0)
        nr, nc = 16, 3
        fwd = d.copy()
        lat = fwd.cross(Vector((0, 0, 1))).normalized()
        nrm = lat.cross(fwd).normalized()
        tilt = random.uniform(.25, .65)  # palme inclinée vers le ciel
        grid = []
        for c in range(nc + 1):
            row = []
            rr0 = R * (0.08 + 0.92 * c / nc)
            for i in range(nr + 1):
                t = -2.2 + 4.4 * i / nr
                rr = rr0 * (0.8 if (c == nc and i % 2) else 1.0)  # pointes fendues
                pleat = (0.06 if i % 2 else -0.06) * rr / R if c > 0 else 0
                p = base + fwd * (rr * math.cos(t) * 0.6 + rr * 0.4) + lat * (rr * math.sin(t) * 0.9) \
                    + nrm * (pleat + rr * tilt * 0.25) - Vector((0, 0, (rr / R) ** 2 * 0.18 * R * (1 - abs(math.cos(t)) * .5)))
                row.append(bm.verts.new(p))
            grid.append(row)
        mi = 2 + random.randrange(len(mats) - 2)
        for c in range(nc):
            for i in range(nr):
                f = bm.faces.new((grid[c][i], grid[c][i + 1], grid[c + 1][i + 1], grid[c + 1][i])); f.material_index = mi


bm = bmesh.new()
for (cx, cy, z0, z1) in centers:
    fan_palm(bm, cx, cy, max(z0, 0.15), 0.5 + random.uniform(0, .5), 24, 1.35, [0, 0, 0, 0, 0])
me = bpy.data.meshes.new('Palmiers_eventail'); bm.to_mesh(me); bm.free()
for m in [BARK, STEM, LEAF[2], LEAF[3], LEAF[6]]: me.materials.append(m)
for p in me.polygons:
    if p.material_index >= 2: p.material_index = 2 + (p.index // 48) % 3
    p.use_smooth = False
ob = bpy.data.objects.new('Palmiers_eventail', me); bpy.context.scene.collection.objects.link(ob)

# ---------------------------------------------------------------- F. fougères allégées (1 sur 2)
tr = O['Troncs_Fougeres']
bm = bmesh.new(); bm.from_mesh(tr.data)
seen = set(); tcent = []
for f in bm.faces:
    if f.index in seen: continue
    st = [f]; comp = []; seen.add(f.index)
    while st:
        g = st.pop(); comp.append(g)
        for e in g.edges:
            for h in e.link_faces:
                if h.index not in seen: seen.add(h.index); st.append(h)
    vs = [v.co for g in comp for v in g.verts]
    tcent.append((sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs)))
bm.free()
# regroupe les composantes trop proches (un tronc = plusieurs anneaux possibles)
plants = []
for c in tcent:
    if not any((c[0] - p[0]) ** 2 + (c[1] - p[1]) ** 2 < 0.25 for p in plants):
        plants.append(c)
plants.sort()
drop = {i for i in range(len(plants)) if i % 2 == 1}
print('fougeres', len(plants), 'supprimees', len(drop))


def nearest(x, y):
    return min(range(len(plants)), key=lambda i: (x - plants[i][0]) ** 2 + (y - plants[i][1]) ** 2)


for name in ['Troncs_Fougeres', 'Rachis_Fougeres', 'Feuillage_Fougeres']:
    ob = O[name]; bm = bmesh.new(); bm.from_mesh(ob.data)
    seen = set(); kill = []
    for f in bm.faces:
        if f.index in seen: continue
        st = [f]; comp = []; seen.add(f.index)
        while st:
            g = st.pop(); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in seen: seen.add(h.index); st.append(h)
        # rattache la composante au pied le plus proche de son point le plus bas
        lo = min((v.co for g in comp for v in g.verts), key=lambda c: c.z)
        if nearest(lo.x, lo.y) in drop: kill += comp
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    bm.to_mesh(ob.data); bm.free()

# ---------------------------------------------------------------- G. massifs denses derrière la clôture
def blob(bm, c, rx, ry, rz, seed):
    rnd = random.Random(seed)
    ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0)
    vs = ret['verts']
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]
    for v in vs:
        n = v.co.normalized()
        k = 1 + 0.16 * math.sin(3 * n.x + ph[0]) * math.cos(4 * n.y + ph[1]) + 0.12 * math.sin(5 * n.z + ph[2]) + rnd.uniform(-.05, .05)
        v.co = Vector((c[0] + n.x * rx * k, c[1] + n.y * ry * k, c[2] + max(n.z, -0.35) * rz * k))
    return vs


bm = bmesh.new()
spots = []
# rideau végétal entre la clôture (y=0,25) et la villa (y=5) : dépasse du mur de 0,4 à 1,4 m
x = 5.9
while x < 27.6:
    hb = (2.6, 3.15) if 12.5 < x < 26.5 else (2.9, 3.9)  # plus bas devant la baie pour la laisser lisible
    spots.append((x + random.uniform(-.3, .3), random.uniform(1.0, 2.0), random.uniform(1.0, 1.5), random.uniform(*hb)))
    x += random.uniform(1.4, 2.0)
# second rang plus bas devant la façade (laisse la baie lisible)
for x in [8.0, 10.2, 27.3]:
    spots.append((x + random.uniform(-.4, .4), random.uniform(3.0, 3.8), random.uniform(.8, 1.2), random.uniform(1.1, 1.6)))
# côté gauche, derrière le muret bas
for x, y in [(1.2, 1.4), (2.8, 1.0), (4.3, 1.6), (1.5, 3.4), (3.6, 3.6), (1.1, 6.0)]:
    spots.append((x, y, random.uniform(.9, 1.3), random.uniform(1.8, 2.8)))
uvl = bm.loops.layers.uv.new('UVMap')
for i, (x, y, r, h) in enumerate(spots):
    blob(bm, (x, y, h * 0.5 + 0.1), r, r * random.uniform(.8, 1.0), h * 0.5, i)
for f in bm.faces:
    for l in f.loops:
        c = l.vert.co; l[uvl].uv = ((c.x + c.y) / 1.6, c.z / 1.6)
me = bpy.data.meshes.new('Massifs_denses'); bm.to_mesh(me); bm.free()
import os
MASSIF = M.new('Massif feuillage dense'); MASSIF.use_nodes = True
_nt = MASSIF.node_tree; _b = _nt.nodes['Principled BSDF']; _b.inputs['Roughness'].default_value = .9
_t = _nt.nodes.new('ShaderNodeTexImage')
_t.image = bpy.data.images.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'textures', 'massif.jpg'))
_nt.links.new(_t.outputs['Color'], _b.inputs['Base Color'])
me.materials.append(MASSIF)
# haies/sous-bois existants : même texture de feuillage (l'ancienne découpe photo jaunâtre lisait comme des rochers)
for _n in HAIE.node_tree.nodes:
    if _n.type == 'TEX_IMAGE': _n.image = _t.image
for p in me.polygons: p.use_smooth = True
ob = bpy.data.objects.new('Massifs_denses', me); bpy.context.scene.collection.objects.link(ob)
print('massifs', len(spots))

# ---------------------------------------------------------------- export
tot = 0
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        o.data.calc_loop_triangles(); tot += len(o.data.loop_triangles)
print('TRIANGLES', tot)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_apply=True, export_yup=True,
                          export_image_format='AUTO', export_draco_mesh_compression_enable=False)
print('EXPORTED', OUT)
