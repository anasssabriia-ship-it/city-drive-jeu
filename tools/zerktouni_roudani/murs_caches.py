"""Faces cachées en murs (2026-12-04, l'utilisateur, tracés 9 / 22 : « les faces qui sont cachées et collées aux autres
bâtiments mets-les comme des murs ») : immeuble résidentiel et commercial installé (scan + vraies fenêtres + vitrines,
avant en y = 0 Blender, profondeur vers +y) -> flancs gauche / droit (au-delà des pans arrondis de l'avant) et arrière
remplacés par un mur d'enduit plat (texture des murs du quartier populaire, comme l'immeuble résidentiel urbain) :
  - faces du scan tournées vers le côté (|n.x| > 0,55, y > Y_COTE) ou vers l'arrière (n.y > 0,55, y > 0,6 P) -> matériau mur,
    sommets ramenés sur le plan du mur (x = xmin / xmax, y = ymax), triangles fondus ;
  - fenêtres et vitrines posées sur ces côtés supprimées.
    blender -b --python tools/zerktouni_roudani/murs_caches.py -- entree.glb sortie.glb g,d,arriere [mur.jpg]"""
import bpy, bmesh, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; SRC, DST = a[0], a[1]; COTES = set(a[2].split(','))
MUR = a[3] if len(a) > 3 else 'C:/dev/game/assets/immeuble_residentiel_urbain/murs/atlas_d.jpg'
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
obs = {o.name: o for o in bpy.context.scene.objects if o.type == 'MESH'}
scan = max(obs.values(), key=lambda o: len(o.data.polygons))
for o in obs.values():
    o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bb = [Vector(c) for c in scan.bound_box]
X0, X1 = min(p.x for p in bb), max(p.x for p in bb); Y1 = max(p.y for p in bb); H = max(p.z for p in bb)
P = Y1; Y_COTE = 9.0; Y_ARR = 0.6 * P; MARGE = 2.2
print('SCAN', scan.name, 'x %.1f..%.1f  y ..%.1f  h %.1f' % (X0, X1, Y1, H))
def cote_de(c, n=None):
    """'g' / 'd' / 'arriere' / None pour un point (et une normale) du modèle"""
    if 'arriere' in COTES and c.y > Y1 - MARGE and (n is None or n.y > 0.55): return 'arriere'
    if c.y > Y_COTE:
        if 'g' in COTES and c.x < X0 + MARGE and (n is None or n.x < -0.55): return 'g'
        if 'd' in COTES and c.x > X1 - MARGE and (n is None or n.x > 0.55): return 'd'
    return None
m = bpy.data.materials.new('mur_enduit'); m.use_nodes = True; nt = m.node_tree; bs = nt.nodes['Principled BSDF']
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(MUR); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.92
me = scan.data; me.materials.append(m); IM = len(me.materials) - 1
import numpy as np
V = np.array([v.co[:] for v in me.vertices])
def haut(k):
    m = (V[:, 0] < X0 + 3) if k == 'g' else (V[:, 0] > X1 - 3) if k == 'd' else (V[:, 1] > Y1 - 3)
    return float(np.percentile(V[m, 2], 97)) if m.any() else H
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
sup = [f for f in bm.faces if cote_de(f.calc_center_median())]
bmesh.ops.delete(bm, geom=sup, context='FACES'); print('SCAN faces supprimées', len(sup))
uv = bm.loops.layers.uv.active; PER = H * 0.76
def quad(P):
    vs = [bm.verts.new(p) for p in P]; f = bm.faces.new(vs); f.material_index = IM
    for lp in f.loops:
        v = lp.vert.co; arr = abs(P[0][1] - P[1][1]) < 1e-6
        lp[uv].uv = ((v.x if arr else v.y) / PER, v.z / H)
E = 0.03
if 'g' in COTES: h = haut('g'); quad([(X0 + E, Y1, 0), (X0 + E, Y_COTE - 1.5, 0), (X0 + E, Y_COTE - 1.5, h), (X0 + E, Y1, h)])
if 'd' in COTES: h = haut('d'); quad([(X1 - E, Y_COTE - 1.5, 0), (X1 - E, Y1, 0), (X1 - E, Y1, h), (X1 - E, Y_COTE - 1.5, h)])
if 'arriere' in COTES: h = haut('arriere'); quad([(X1, Y1 - E, 0), (X0, Y1 - E, 0), (X0, Y1 - E, h), (X1, Y1 - E, h)])
bm.normal_update(); bm.to_mesh(me); bm.free()
# fenêtres / vitrines des côtés cachés
for nom, o in obs.items():
    if o is scan: continue
    bm = bmesh.new(); bm.from_mesh(o.data); bm.faces.ensure_lookup_table()
    from collections import defaultdict
    # composantes connexes (une fenêtre = un morceau) : supprimée si son centre est sur un côté caché
    vus = set(); sup = []
    for f in bm.faces:
        if f.index in vus: continue
        pile = [f]; comp = []
        while pile:
            g = pile.pop()
            if g.index in vus: continue
            vus.add(g.index); comp.append(g)
            for e in g.edges:
                for h in e.link_faces:
                    if h.index not in vus: pile.append(h)
        c = sum((g.calc_center_median() for g in comp), Vector()) / len(comp)
        if cote_de(c): sup += comp
    bmesh.ops.delete(bm, geom=list(set(sup)), context='FACES'); bm.to_mesh(o.data); bm.free()
    print('OBJET', nom, 'faces supprimées', len(set(sup)))
bpy.ops.export_scene.gltf(filepath=DST, export_format='GLB', export_yup=True, export_image_format='AUTO')
print('ECRIT', DST)
