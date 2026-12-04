"""Morocco Mall (2026-11-24) d'après plan.json (plan.py) : bâtiment en lentille de 20 m (toit = image satellite, façade
crème à affiches côté boulevard, façade vitrée côté mer et aux bouts, acrotère), verrière nord, coupole ovale argentée,
coupoles vitrées sud et petite, sphère argentée (IMAX) au nord, lagune côté mer (eau + margelle), chapiteau blanc au
sud-ouest -> assets/morocco_mall/mall.glb (coordonnées du jeu, posé à l'identité).
    blender -b --python tools/morocco_mall/build.py"""
import bpy, bmesh, json, math
from mathutils import Vector
D = 'C:/dev/game/assets/morocco_mall/'; P = json.load(open('C:/dev/game/tools/morocco_mall/plan.json'))
CADRE = json.load(open(D + 'toit_sat.json'))['cadre']; K = P['echelle']; SR = P['sat_ref']; GR = P['jeu_ref']
H = 20.0
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(nom, couleur, rough, metal=0.0, img=None, alpha=None):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = couleur + (1,); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if img:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(D + img); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m
M = dict(toit=mat('mm_toit', (1, 1, 1), 0.85, img='toit_sat.jpg'), creme=mat('mm_facade_creme', (1, 1, 1), 0.8, img='facade_creme.png'),
         verre=mat('mm_facade_verre', (1, 1, 1), 0.25, 0.3, img='facade_verre.png'), verriere=mat('mm_verriere', (1, 1, 1), 0.15, 0.5, img='verriere.png'),
         argent=mat('mm_argent', (0.78, 0.76, 0.72), 0.22, 0.9), eau=mat('mm_eau', (0.05, 0.22, 0.26), 0.05, 0.1),
         pierre=mat('mm_pierre', (0.82, 0.78, 0.7), 0.85), toile=mat('mm_chapiteau', (0.93, 0.92, 0.88), 0.7), acrotere=mat('mm_acrotere', (0.9, 0.88, 0.84), 0.8))
ORDRE = list(M)
def G(x, y, z): return Vector((x, -y, z))
def sat_uv(x, y):
    px = SR[0] + (x - GR[0]) / K; py = SR[1] + (y - GR[1]) / K
    return ((px - CADRE[0]) / (CADRE[2] - CADRE[0]), 1 - (py - CADRE[1]) / (CADRE[3] - CADRE[1]))
bm = bmesh.new(); uvl = bm.loops.layers.uv.new()
def face(pts, m, uvs):
    f = bm.faces.new([bm.verts.new(p) for p in pts]); f.material_index = ORDRE.index(m)
    for l, uv in zip(f.loops, uvs): l[uvl].uv = uv
    return f
B = P['batiment']; n = len(B)
# sens : anneau anti-horaire vu du dessus (Blender)
aire = sum(B[i][0] * (-B[(i + 1) % n][1]) - B[(i + 1) % n][0] * (-B[i][1]) for i in range(n))
if aire < 0: B = B[::-1]
creme = set()
for i in range(n):                                                   # façade côté boulevard (sud-est) : normale vers l'est / le sud
    a, b = B[i], B[(i + 1) % n]; nx, ny = (b[1] - a[1]), -(b[0] - a[0])
    if nx + ny * 0.3 < 0 and math.dist(a, b) > 3: creme.add(i)
s = 0.0
for i in range(n):
    a, b = B[i], B[(i + 1) % n]; L = math.dist(a, b); m = 'creme' if i in creme else 'verre'; k = 10.0 if m == 'creme' else 8.0
    face([G(*a, 0), G(*b, 0), G(*b, H), G(*a, H)], m, [(s / k, 0), ((s + L) / k, 0), ((s + L) / k, 1), (s / k, 1)]); s += L
    # acrotère (1 m, 0,4 m d'épaisseur, vers l'intérieur)
    face([G(*a, H), G(*b, H), G(*b, H + 1.0), G(*a, H + 1.0)], 'acrotere', [(0, 0), (1, 0), (1, 1), (0, 1)])
face([G(*p, H + 0.05) for p in B], 'toit', [sat_uv(*p) for p in B])
def ellipsoide(c, a, b, h, ang, m, z0, plein=False, seg=32, anneaux=10):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang)); rings = []
    for j in range(anneaux + 1):
        t = (j / anneaux) * (math.pi if plein else math.pi / 2); r = math.sin(t) if not plein else math.sin(t); z = math.cos(t)
        ring = []
        for i in range(seg):
            u = 2 * math.pi * i / seg; x, y = a * r * math.cos(u), b * r * math.sin(u)
            ring.append(bm.verts.new(G(c[0] + x * ca - y * sa, c[1] + x * sa + y * ca, z0 + h * z)))
        rings.append(ring)
    for j in range(anneaux):
        for i in range(seg):
            q = [rings[j][i], rings[j + 1][i], rings[j + 1][(i + 1) % seg], rings[j][(i + 1) % seg]]
            try:
                f = bm.faces.new(q); f.material_index = ORDRE.index(m)
                for l, (u, v) in zip(f.loops, [(i / seg * 4, j / anneaux * 2), (i / seg * 4, (j + 1) / anneaux * 2), ((i + 1) / seg * 4, (j + 1) / anneaux * 2), ((i + 1) / seg * 4, j / anneaux * 2)]): l[uvl].uv = (u, v)
            except ValueError: pass
cn = P['coupole_nord']; ellipsoide(cn['c'], cn['r'], cn['r'], cn['r'] * 0.45, 0, 'verriere', H)
ov = P['ovale']; ellipsoide(ov['c'], ov['a'], ov['b'], 7.0, ov['angle'], 'argent', H)
cs = P['coupole_sud']; ellipsoide(cs['c'], cs['r'], cs['r'], cs['r'] * 0.5, 0, 'verriere', H)
pc = P['petite_coupole']; ellipsoide(pc['c'], pc['r'], pc['r'], pc['r'] * 0.6, 0, 'verriere', H)
sp = P['sphere']; ellipsoide(sp['c'], sp['r'], sp['r'], sp['r'], 0, 'argent', sp['r'] * 0.85, plein=True, seg=48, anneaux=24)
# chapiteau : tambour 5 m + cône
ch = P['chapiteau']; c, r = ch['c'], ch['r']; seg = 40
for i in range(seg):
    u0, u1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
    p0 = (c[0] + r * math.cos(u0), c[1] + r * math.sin(u0)); p1 = (c[0] + r * math.cos(u1), c[1] + r * math.sin(u1))
    face([G(*p0, 0), G(*p1, 0), G(*p1, 5), G(*p0, 5)], 'toile', [(0, 0), (1, 0), (1, 1), (0, 1)])
    face([G(*p0, 5), G(*p1, 5), G(*c, 16)], 'toile', [(0, 0), (1, 0), (0.5, 1)])
# lagune : eau + margelle
LA = P['lagune']; m_ = len(LA)
aire = sum(LA[i][0] * (-LA[(i + 1) % m_][1]) - LA[(i + 1) % m_][0] * (-LA[i][1]) for i in range(m_))
if aire < 0: LA = LA[::-1]
face([G(*p, 0.12) for p in LA], 'eau', [((p[0] - LA[0][0]) / 20, (p[1] - LA[0][1]) / 20) for p in LA])
for i in range(m_):
    a, b = LA[i], LA[(i + 1) % m_]
    face([G(*a, 0.0), G(*b, 0.0), G(*b, 0.35), G(*a, 0.35)], 'pierre', [(0, 0), (1, 0), (1, .1), (0, .1)])
bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if f.material_index not in (ORDRE.index('toit'), ORDRE.index('eau'))])
for f in bm.faces:
    if f.material_index in (ORDRE.index('toit'), ORDRE.index('eau')):
        f.normal_update()
        if f.normal.z < 0: f.normal_flip()
me = bpy.data.meshes.new('morocco_mall'); bm.to_mesh(me); bm.free()
for m in ORDRE: me.materials.append(M[m])
o = bpy.data.objects.new('morocco_mall', me); bpy.context.scene.collection.objects.link(o)
# faces doubles (vues des deux côtés) pour acrotère / margelle / chapiteau : modificateur Solidify inutile, on laisse le double-face au matériau
for m in ('acrotere', 'pierre', 'toile', 'creme', 'verre'): M[m].use_backface_culling = False
bpy.ops.export_scene.gltf(filepath=D + 'mall.glb', export_format='GLB', use_selection=False)
print('MALL', len(me.polygons), 'faces, façade crème', len(creme), 'côtés')
