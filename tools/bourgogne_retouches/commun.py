"""Outils communs des retouches du quartier Bourgogne (2026-11-26) : annotations, matières, géométrie en coordonnées du
monde (Blender X = x carte, Y = -y carte, Z = haut), UV planaires à l'échelle réelle, gabarits de plantes, export."""
import bpy, bmesh, json, math, random
from pathlib import Path
from mathutils import Vector, Matrix
from mathutils.geometry import tessellate_polygon
import numpy as np

R = Path('C:/dev/game'); OUT = R / 'assets/bourgogne_retouches'; OUT.mkdir(exist_ok=True)
TEX = OUT / 'tex'; TEX.mkdir(exist_ok=True); RENDUS = OUT / 'rendus'; RENDUS.mkdir(exist_ok=True)
ANN = {a['num']: a for a in json.load(open(R / 'comparaisons/annotations_carte_20261126.json', encoding='utf8'))}
UP = np.array([0, 0, 1.])


def W(p, z=0.):
    """point carte (x, y) -> Blender (x, -y, z)"""
    return np.array([p[0], -p[1], z], float)


def poly(num, tol=0.0, ferme=True):
    """Points de l'annotation, doublons retirés (< 0,3 m), point de fermeture retiré (< 1,5 m du premier), sommets
    presque alignés retirés (écart < tol)."""
    p = [np.array(q, float) for q in ANN[num]['points']]; o = [p[0]]
    for q in p[1:]:
        if np.linalg.norm(q - o[-1]) > .3: o.append(q)
    if ferme:
        while len(o) > 3 and np.linalg.norm(o[-1] - o[0]) < 1.5: o.pop()
    if tol > 0:
        chg = True
        while chg and len(o) > 3:
            chg = False
            for i in range(len(o)):
                a, b, c = o[i - 1], o[i], o[(i + 1) % len(o)]; t = c - a; L = np.linalg.norm(t)
                if L > 1e-6 and abs(np.cross(t / L, b - a)) < tol: o.pop(i); chg = True; break
    return np.array(o)


def aire(P):
    return .5 * sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P)))


def decale(P, d):
    """Polygone fermé décalé de d vers l'INTÉRIEUR (onglets)."""
    s = 1 if aire(P) > 0 else -1; n = len(P); out = []
    for i in range(n):
        a, b, c = P[i - 1], P[i], P[(i + 1) % n]
        t1 = (b - a) / np.linalg.norm(b - a); t2 = (c - b) / np.linalg.norm(c - b)
        n1 = np.array([-t1[1], t1[0]]) * s; n2 = np.array([-t2[1], t2[0]]) * s     # (normale gauche si aire > 0 = intérieur, repère carte)
        m = n1 + n2; m /= np.linalg.norm(m); out.append(b + m * d / max(.3, m.dot(n1)))
    return np.array(out)


def interieur_normale(P, a, b):
    """normale (carte) du côté a -> b vers l'intérieur du polygone P"""
    t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]])
    return n if dedans(P, (a + b) / 2 + n * .3) else -n


def dedans(P, q):
    x, y = q; c = False
    for (x1, y1), (x2, y2) in zip(P, np.roll(P, -1, 0)):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c


def mat(nom, rgb=(255, 255, 255), rough=.9, metal=0., tex=None, alpha=False):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in rgb], 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha:
            m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
            try: m.surface_render_method = 'DITHERED'
            except Exception: pass
            m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
    return m


class Geo:
    """Faces accumulées par matière ; UV planaires au mètre : faces verticales u = abscisse horizontale / su,
    v = z / sv ; faces horizontales u = x / su, v = y / su (su, sv propres à chaque matière)."""
    def __init__(s, M, echelles):
        s.M = M; s.E = echelles; s.V = {k: [] for k in M}; s.F = {k: [] for k in M}; s.UV = {k: [] for k in M}

    def face(s, k, pts, uvs=None):
        o = len(s.V[k]); s.V[k] += [tuple(map(float, p)) for p in pts]; s.F[k].append(tuple(range(o, o + len(pts)))); s.UV[k].append(uvs)

    def boite(s, k, a, b, up, w, d, bouts=True):
        """Prisme de section w (le long de up x axe) x d (le long de up... projeté) de a à b (points Blender)."""
        a, b = np.array(a, float), np.array(b, float); ax = b - a; L = np.linalg.norm(ax); ax /= L
        u = np.cross(ax, up); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1., 0, 0]); v = np.cross(u, ax)
        c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; P = [p + u * cu * w / 2 + v * cv * d / 2 for p in (a, b) for cu, cv in c]
        for i in range(4):
            j = (i + 1) % 4; s.face(k, [P[i], P[j], P[4 + j], P[4 + i]])
        if bouts: s.face(k, [P[3], P[2], P[1], P[0]]); s.face(k, [P[4], P[5], P[6], P[7]])

    def mur(s, k, p0, p1, z0, z1, ep, haut=None, bouts=True, dessous=False):
        """Pan de mur vertical le long de p0 -> p1 (carte), épaisseur ep centrée, de z0 à z1 ; haut(t) (t = 0..1) donne
        une arête supérieure irrégulière (liste de (t, z))."""
        a, b = W(p0), W(p1); d = b - a; L = np.linalg.norm(d); d /= L; n = np.array([-d[1], d[0], 0]) * ep / 2
        prof = haut or [(0, z1), (1, z1)]
        for sg in (1, -1):
            bas = [a + sg * n + UP * z0, b + sg * n + UP * z0]; hautp = [a + sg * n + d * L * t + UP * z for t, z in prof]
            P = bas + hautp[::-1]
            s.face(k, P[::-1] if sg > 0 else P)
        for (t1, z1_), (t2, z2_) in zip(prof, prof[1:]):                    # dessus (arête irrégulière)
            q1, q2 = a + d * L * t1, a + d * L * t2
            s.face(k, [q1 - n + UP * z1_, q2 - n + UP * z2_, q2 + n + UP * z2_, q1 + n + UP * z1_])
        if bouts:
            for (t, z), sg in ((prof[0], -1), (prof[-1], 1)):
                q = a + d * L * t; f = [q - n + UP * z0, q + n + UP * z0, q + n + UP * z, q - n + UP * z]
                s.face(k, f if sg > 0 else f[::-1])
        if dessous:
            s.face(k, [a - n + UP * z0, a + n + UP * z0, b + n + UP * z0, b - n + UP * z0])

    def sol(s, k, P, z, trous=()):
        """Polygone horizontal (carte) à la hauteur z, normale vers le haut."""
        loops = [[Vector((float(x), float(-y), 0)) for x, y in P]] + [[Vector((float(x), float(-y), 0)) for x, y in t] for t in trous]
        allp = [p for l in loops for p in l]
        for tri in tessellate_polygon(loops):
            f = [np.array([allp[i].x, allp[i].y, z]) for i in tri]
            nz = np.cross(f[1] - f[0], f[2] - f[0])[2]
            s.face(k, f if nz > 0 else f[::-1])

    def objets(s, prefixe):
        obs = []
        for k in s.M:
            if not s.F[k]: continue
            su, sv = s.E.get(k, (2., 2.))
            me = bpy.data.meshes.new(prefixe + k); me.from_pydata(s.V[k], [], s.F[k]); me.update(); uv = me.uv_layers.new(name='UVMap')
            for poly_, uvs in zip(me.polygons, s.UV[k]):
                n = poly_.normal
                for j, li in enumerate(poly_.loop_indices):
                    if uvs is not None: uv.data[li].uv = uvs[j]; continue
                    co = me.vertices[me.loops[li].vertex_index].co
                    if abs(n.z) > .7: uv.data[li].uv = (co.x / su, co.y / su)
                    else:
                        t = Vector((-n.y, n.x, 0)).normalized(); uv.data[li].uv = (co.dot(t) / su, co.z / sv)
            me.materials.append(s.M[k]); ob = bpy.data.objects.new(prefixe + k, me); bpy.context.collection.objects.link(ob); obs.append(ob)
        return obs


def gabarit(glb, garder=lambda nom: nom.startswith('lod1_'), nom='gabarit'):
    """Importe glb, joint les maillages retenus en un objet (transformations appliquées), supprime le reste."""
    avant = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=str(glb)); new = [o for o in bpy.data.objects if o not in avant]
    noms = [o.name for o in new]
    for o in new:
        if o.type == 'MESH': mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    parts = [o for o in new if o.type == 'MESH' and garder(o.name)]
    bpy.ops.object.select_all(action='DESELECT')
    for o in parts: o.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); g = bpy.context.object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); g.name = nom
    for nm in noms:
        o = bpy.data.objects.get(nm)
        if o is not None and o.name != g.name: bpy.data.objects.remove(o)
    return g


def pose(g, p, z=0., yaw=0., s=(1, 1, 1), lien=True):
    """Copie (maillage partagé si lien) de g au point carte p."""
    o = g.copy()
    if not lien: o.data = g.data.copy()
    bpy.context.collection.objects.link(o); o.location = Vector(tuple(W(p, z))); o.rotation_mode = 'XYZ'; o.rotation_euler = (0, 0, yaw); o.scale = s; return o


def triangles(obs=None):
    obs = obs or [o for o in bpy.context.scene.objects if o.type == 'MESH']
    return sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in obs)


def exporter(chemin, cacher=()):
    for g in cacher: bpy.data.objects.remove(g)
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.context.scene.objects: o.select_set(True)
    n = triangles(); bpy.ops.export_scene.gltf(filepath=str(chemin), export_format='GLB', use_selection=True)
    print('ECRIT', chemin, Path(chemin).stat().st_size // 1024, 'ko', n, 'triangles')
    return n
