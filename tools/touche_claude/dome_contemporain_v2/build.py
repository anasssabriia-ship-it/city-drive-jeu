# Touche Claude - dome_contemporain_v2
# Part du GLB V23 (Codex) et ajoute de la geometrie :
#  - nervures de voute en relief (caisson + couvre-joint clair) sur les 15 portiques interieurs
#  - bourrelet/rive epaisse autour des deux pignons (voute en debord)
#  - joints horizontaux de panneaux sur les tympans + bandeau/corniche au-dessus des vitrages
#  - corniche blanche a la naissance de la voute sur les longs pans
#  - pilastres blancs rythmant le soubassement (tous les 7 m) + piles d'angle
# blender -b -t 4 --python build.py -- in.glb out.glb
import bpy, bmesh, sys, math
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
M = bpy.data.materials

# Voute : demi-ellipse a=22 (x), b=12.4 (z), centre z=5.8 (mesuree sur Toiture_percee)
A, B, Z0, L = 22.0, 12.4, 5.8, 56.0

def ell(t, off):
    c, s = math.cos(t), math.sin(t)
    n = Vector((c / A, s / B)).normalized()
    return Vector((A * c + n.x * off, Z0 + B * s + n.y * off))

def mat(name, rgb, rough, metal):
    m = M.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m

m_rib = mat('Nervures relief vert patine', (0.072, 0.17, 0.152), 0.42, 0.35)
m_cap = M['Cerclage aluminium oculus']
m_ivo = M['Parement pierre ivoire']
m_joint = mat('Joints panneaux pignon', (0.36, 0.34, 0.29), 0.7, 0.0)

objs = {}
def bm_for(name, m):
    if name not in objs:
        objs[name] = (bmesh.new(), m)
    return objs[name][0]

def box(bm, x0, x1, y0, y1, z0, z1):
    v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([v[i] for i in f])

def sweep(bm, y0, y1, o0, o1, n=72, t0=0.0, t1=math.pi, closed_ends=True):
    """Profil rectangulaire (offset radial o0..o1, epaisseur y0..y1) balaye le long de l'ellipse."""
    rings = []
    for i in range(n + 1):
        t = t0 + (t1 - t0) * i / n
        p, q = ell(t, o0), ell(t, o1)
        rings.append([bm.verts.new((p.x, y0, p.y)), bm.verts.new((q.x, y0, q.y)),
                      bm.verts.new((q.x, y1, q.y)), bm.verts.new((p.x, y1, p.y))])
    for i in range(n):
        r, s = rings[i], rings[i + 1]
        for k in range(4):
            bm.faces.new((r[k], r[(k + 1) % 4], s[(k + 1) % 4], s[k]))
    if closed_ends:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])

# 1) Nervures en relief (portiques internes tous les 7 m) - caisson 0.7 x 0.45 + couvre-joint
for k in range(-7, 8):
    y = 7.0 * k
    sweep(bm_for('Nervures_relief', m_rib), y - 0.35, y + 0.35, -0.05, 0.42, n=80)
    sweep(bm_for('Couvre_joints_nervures', m_cap), y - 0.09, y + 0.09, 0.42, 0.50, n=80)
# naissance des nervures : petit sabot jusqu'a la corniche
# 2) Rive epaisse des pignons (debord de voute)
for sgn in (-1, 1):
    y0, y1 = (sgn * 55.75, sgn * 56.75)
    sweep(bm_for('Rives_pignons', m_rib), min(y0, y1), max(y0, y1), -0.6, 0.55, n=96)
# bandeau ivoire juste sous la rive (encadrement en relief de l'arc)
for sgn in (-1, 1):
    ya, yb = sorted((sgn * 56.0, sgn * 56.45))
    sweep(bm_for('Bandeau_arc_pignons', m_ivo), ya, yb, -1.3, -0.6, n=96)

# 3) Joints horizontaux des tympans + corniche au-dessus des vitrages
bmj = bm_for('Joints_tympans', m_joint)
for sgn in (-1, 1):
    ya, yb = sorted((sgn * 56.0, sgn * 56.09))
    z = 7.35
    while z < 17.0:
        hw = A * math.sqrt(max(0.0, 1 - ((z - Z0) / B) ** 2)) - 1.45
        if hw > 1.0:
            box(bmj, -hw, hw, ya, yb, z, z + 0.07)
        z += 1.55
    # joints verticaux discrets (panneaux de 4 m) dans la partie basse du tympan
    for x in [-18 + 4 * i for i in range(10)]:
        zt = Z0 + B * math.sqrt(max(0.0, 1 - ((abs(x) + 1.45) / A) ** 2)) - 0.1
        box(bmj, x - 0.035, x + 0.035, ya, yb, 6.45, min(zt, 6.45 + 1.55 * 6))
    ya, yb = sorted((sgn * 55.9, sgn * 56.55))
    box(bm_for('Corniches_pignons', m_ivo), -22.55, 22.55, ya, yb, 5.62, 6.42)
    ya, yb = sorted((sgn * 56.3, sgn * 56.7))
    box(bm_for('Corniches_pignons', m_ivo), -22.75, 22.75, ya, yb, 6.1, 6.42)

# 4) Corniche de naissance sur les longs pans
for sgn in (-1, 1):
    xa, xb = sorted((sgn * 21.7, sgn * 22.6))
    box(bm_for('Corniches_naissance', m_ivo), xa, xb, -56.0, 56.0, 5.55, 6.3)
    xa, xb = sorted((sgn * 22.4, sgn * 22.8))
    box(bm_for('Corniches_naissance', m_ivo), xa, xb, -56.0, 56.0, 6.05, 6.3)

# 5) Pilastres du soubassement + piles d'angle
bmp = bm_for('Pilastres', m_ivo)
for sgn in (-1, 1):
    xa, xb = sorted((sgn * 22.0, sgn * 22.5))
    for k in range(-7, 8):
        y = 7.0 * k
        box(bmp, xa, xb, y - 0.55, y + 0.55, 0.0, 5.55)
    for sy in (-1, 1):
        xa, xb = sorted((sgn * 21.2, sgn * 22.7))
        ya, yb = sorted((sy * 54.9, sy * 56.6))
        box(bmp, xa, xb, ya, yb, 0.0, 5.62)

for name, (bm, m) in objs.items():
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(m)
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    print('ADD', name, len(me.polygons))

bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_image_format='AUTO',
                          export_apply=True, export_yup=True)
