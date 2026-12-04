# (2026-11-30) T-shirt en vrai tissu : le maillot de morocco.glb (Codex) est fondu dans le corps (un seul maillage, un
# seul matériau). On reconnaît ses faces à la couleur de la texture (rouge du maillot, liseré vert), on les recopie en
# une « coque » séparée, poussée vers l'extérieur (0,8 cm ; bas du maillot et bouts des manches évasés jusqu'à 3 cm
# pour qu'ils ne collent pas), avec son propre matériau « tshirt » -> section à part dans Unreal, où elle reçoit le
# tissu Chaos. Le corps garde son maillot peint dessous (rien ne se voit à travers si le tissu se soulève).
#   blender -b -P tools/tissu/separer_tshirt.py -- assets/characters/morocco/morocco.glb assets/characters/morocco/morocco_tissu.glb
import bpy, bmesh, sys, os, json
from mathutils import Vector
src, dst = sys.argv[sys.argv.index('--') + 1:][:2]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
corps = max((o for o in bpy.data.objects if o.type == 'MESH'), key=lambda o: len(o.data.vertices))
arm = [o for o in bpy.data.objects if o.type == 'ARMATURE'][0]
mat = corps.data.materials[0]
img = next(n.image for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image and 'diffuse' in n.image.name.lower())
W, H = img.size; px = list(img.pixels)
def couleur(u, v):
    x = min(W - 1, max(0, int((u % 1) * W))); y = min(H - 1, max(0, int((v % 1) * H)))
    i = (y * W + x) * 4; return px[i], px[i + 1], px[i + 2]
def maillot(c):
    r, g, b = c
    rouge = r > .35 and g < .22 and b < .22 and r > 2.2 * g
    vert = g > .12 and g > 1.3 * r and g > 1.2 * b and r < .35
    return rouge or vert
me = corps.data; uv = me.uv_layers.active.data
M = corps.matrix_world
zs = [(M @ v.co).z for v in me.vertices]; zmin, zmax = min(zs), max(zs); haut = zmax - zmin
sel = set()
for p in me.polygons:
    cs = [couleur(*uv[l].uv) for l in p.loop_indices]
    u = sum(uv[l].uv[0] for l in p.loop_indices) / len(cs); v = sum(uv[l].uv[1] for l in p.loop_indices) / len(cs)
    cs.append(couleur(u, v))
    z = (M @ p.center).z - zmin
    if sum(maillot(c) for c in cs) * 2 > len(cs) and .40 * haut < z < .86 * haut: sel.add(p.index)
# on comble : une face entourée de faces du maillot en fait partie (coutures, logo, numéro)
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
for _ in range(3):
    ajout = set()
    for f in bm.faces:
        if f.index in sel: continue
        vois = {g.index for e in f.edges for g in e.link_faces if g is not f}
        if vois and sum(i in sel for i in vois) * 3 >= 2 * len(vois) and .40 * haut < (M @ f.calc_center_median()).z - zmin < .86 * haut: ajout.add(f.index)
    sel |= ajout
bm.free()
print('maillot : %d faces sur %d' % (len(sel), len(me.polygons)))
# copie
bpy.ops.object.select_all(action='DESELECT'); corps.select_set(True); bpy.context.view_layer.objects.active = corps
bpy.ops.object.duplicate()
ts = bpy.context.active_object; ts.name = 'tshirt'; ts.data.name = 'tshirt'
bm = bmesh.new(); bm.from_mesh(ts.data)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in sel], context='FACES')
bm.to_mesh(ts.data); bm.free()
# poussée vers l'extérieur
me2 = ts.data; Mi = ts.matrix_world; Minv = Mi.inverted()
pts = [Mi @ v.co for v in me2.vertices]
zb = min(p.z for p in pts); zh = max(p.z for p in pts)
cx = sum(p.x for p in pts) / len(pts); cy = sum(p.y for p in pts) / len(pts)
# bouts de manches : les points les plus écartés de l'axe du corps
lat = [abs(p.x - cx) for p in pts]; latmax = max(lat)
bm = bmesh.new(); bm.from_mesh(me2); bm.verts.ensure_lookup_table(); bm.normal_update()
info = []
for v in bm.verts:
    p = Mi @ v.co; n = (Mi.to_3x3() @ v.normal).normalized()
    bas = max(0., 1. - (p.z - zb) / .10)                 # 10 derniers cm du bas du maillot
    manche = max(0., (abs(p.x - cx) - (latmax - .07)) / .07)   # 7 derniers cm des manches
    d = .008 + .022 * bas + .012 * manche
    radial = Vector((p.x - cx, p.y - cy, 0)).normalized() if bas > 0 else Vector()
    q = p + n * d + radial * .006 * bas
    v.co = Minv @ q
bm.to_mesh(me2); bm.free()
m2 = mat.copy(); m2.name = 'tshirt'; me2.materials.clear(); me2.materials.append(m2)
# données pour les poids du tissu (repère glTF -> Unreal fait à l'import)
json.dump({'faces': len(sel), 'z_bas': zb, 'z_haut': zh, 'cx': cx, 'cy': cy, 'lat_max': latmax},
          open(os.path.splitext(dst)[0] + '.json', 'w'), indent=1)
bpy.ops.object.select_all(action='DESELECT')
for o in (corps, ts, arm): o.select_set(True)
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True, export_animations=False, export_skins=True)
print('->', dst)
