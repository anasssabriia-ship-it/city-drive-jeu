# Reconstruit dans Blender une ville exportée par export_ville.mjs (manifeste + glb + table des matériaux) et en fait
# un rendu : contrôle de l'export avant Unreal (mêmes conventions : glb en coordonnées du jeu, matériaux depuis la
# table, repères placés par leur matrice, instances).
#   blender -b -P tools/unreal/apercu_blender.py -- DOSSIER_EXPORT sortie.png [cx cz distance] [--blend f.blend]
import bpy, json, math, os, sys
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index('--') + 1:]
EXPORT, SORTIE = os.path.abspath(argv[0]), argv[1]
num = [a for a in argv[2:5] if not a.startswith('--')]
JEU = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
man = json.load(open(os.path.join(EXPORT, 'manifeste.json'), encoding='utf8'))
instances = json.load(open(os.path.join(EXPORT, man['instances']), encoding='utf8'))
# --zone x0,z0,x1,z1 (coordonnées du jeu) : seulement ce qui touche ce rectangle
if '--zone' in argv:
    Z = [float(v) for v in argv[argv.index('--zone') + 1].split(',')]
    touche = lambda x0, x1, z0, z1: x1 >= Z[0] and x0 <= Z[2] and z1 >= Z[1] and z0 <= Z[3]
    man['tuiles'] = [t for t in man['tuiles'] if touche(*t['bornes'])]
    bz = lambda r: not r.get('bornes') or touche(r['bornes'][0][0], r['bornes'][1][0], r['bornes'][0][2], r['bornes'][1][2])
    man['reperes'] = [r for r in man['reperes'] if bz(r) and (r['bornes'][1][0] - r['bornes'][0][0]) < 5000]
    man['reperesTraites'] = [r for r in man['reperesTraites'] if bz(r)]
    instances = {k: [m for m in v if Z[0] - 50 <= m[12] <= Z[2] + 50 and Z[1] - 50 <= m[14] <= Z[3] + 50] for k, v in instances.items()}
    man['modeles'] = [m for m in man['modeles'] if instances.get(m['nom'])]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# three.js (Y en haut) -> Blender (Z en haut), comme l'importeur glTF : (x, y, z) -> (x, -z, y)
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
CI = C.inverted()
def mat_jeu(m16):
    m = Matrix([m16[0:4], m16[4:8], m16[8:12], m16[12:16]]).transposed()   # colonne par colonne
    return C @ m @ CI

images = {}
def image(ref, couleur):
    chemin = os.path.join(JEU, ref['fichier']) if 'fichier' in ref else os.path.join(EXPORT, ref['extrait'])
    cle = (chemin, couleur)
    if cle not in images:
        if not os.path.exists(chemin):
            print('  image absente', chemin); images[cle] = None
        else:
            im = bpy.data.images.load(chemin, check_existing=True)
            if not couleur: im.colorspace_settings.name = 'Non-Color'
            images[cle] = im
    return images[cle]

def noeud_texture(nt, ref, couleur):
    im = image(ref, couleur)
    if not im: return None
    uv = nt.nodes.new('ShaderNodeUVMap'); uv.uv_map = 'UVMap' if ref.get('canal', 0) == 0 else 'UVMap.001'
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(uv.outputs[0], sep.inputs[0])
    # UV de Blender -> UV du jeu (v = 1 - v), transformation de la texture du jeu, puis sens de l'image
    rx, ry = ref['repeat']; ox, oy = ref['offset']
    def op(o, a, b=None, v=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = o
        nt.links.new(a, n.inputs[0]) if not isinstance(a, float) else n.inputs[0].__setattr__('default_value', a)
        if b is not None: (nt.links.new(b, n.inputs[1]) if not isinstance(b, float) else n.inputs[1].__setattr__('default_value', b))
        return n.outputs[0]
    u = op('MULTIPLY_ADD', sep.outputs[0], float(rx)); u.node.inputs[2].default_value = ox
    v3 = op('SUBTRACT', 1.0, sep.outputs[1])
    v = op('MULTIPLY_ADD', v3, float(ry)); v.node.inputs[2].default_value = oy
    if not ref.get('flipY'): v = op('SUBTRACT', 1.0, v)
    comb = nt.nodes.new('ShaderNodeCombineXYZ'); nt.links.new(u, comb.inputs[0]); nt.links.new(v, comb.inputs[1])
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = im
    t.extension = 'REPEAT' if ref['wrap'][0] != 'clamp' else 'EXTEND'
    nt.links.new(comb.outputs[0], t.inputs[0])
    return t

materiaux = {}
def materiau(nom):
    if nom in materiaux: return materiaux[nom]
    d = man['materiaux'].get(nom)
    m = bpy.data.materials.new(nom); m.use_nodes = True
    materiaux[nom] = m
    if not d: return m
    nt = m.node_tree; bsdf = nt.nodes['Principled BSDF']
    col = d.get('couleur', [1, 1, 1])
    bsdf.inputs['Base Color'].default_value = (*col, 1)
    bsdf.inputs['Roughness'].default_value = d.get('roughness', 0.5)
    bsdf.inputs['Metallic'].default_value = d.get('metalness', 0)
    base = None
    if 'map' in d and 'fichier' in d['map'] or 'extrait' in d.get('map', {}):
        t = noeud_texture(nt, d['map'], True)
        if t:
            mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
            mul.inputs[6].default_value = (*col, 1); nt.links.new(t.outputs[0], mul.inputs[7]); base = mul.outputs[2]
            if d.get('alphaTest', 0) > 0 or d.get('transparent'):
                nt.links.new(t.outputs[1], bsdf.inputs['Alpha'])
    if d.get('couleursSommets'):
        a = nt.nodes.new('ShaderNodeVertexColor')
        mul = nt.nodes.new('ShaderNodeMix'); mul.data_type = 'RGBA'; mul.blend_type = 'MULTIPLY'; mul.inputs[0].default_value = 1
        if base: nt.links.new(base, mul.inputs[6])
        else: mul.inputs[6].default_value = (*col, 1)
        nt.links.new(a.outputs[0], mul.inputs[7]); base = mul.outputs[2]
    if base: nt.links.new(base, bsdf.inputs['Base Color'])
    for k, canal, entree in (('roughnessMap', 1, 'Roughness'), ('metalnessMap', 2, 'Metallic')):
        if isinstance(d.get(k), dict) and ('fichier' in d[k] or 'extrait' in d[k]):
            t = noeud_texture(nt, d[k], False)
            if t:
                s = nt.nodes.new('ShaderNodeSeparateColor'); nt.links.new(t.outputs[0], s.inputs[0])
                mm = nt.nodes.new('ShaderNodeMath'); mm.operation = 'MULTIPLY'; mm.inputs[1].default_value = d.get('roughness' if canal == 1 else 'metalness', 1)
                nt.links.new(s.outputs[canal], mm.inputs[0]); nt.links.new(mm.outputs[0], bsdf.inputs[entree])
    if isinstance(d.get('normalMap'), dict) and ('fichier' in d['normalMap'] or 'extrait' in d['normalMap']):
        t = noeud_texture(nt, d['normalMap'], False)
        if t:
            nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs[0].default_value = d.get('normalScale', [1, 1])[0]
            nt.links.new(t.outputs[0], nm.inputs[1]); nt.links.new(nm.outputs[0], bsdf.inputs['Normal'])
    if 'emissive' in d:
        bsdf.inputs['Emission Color'].default_value = (*d['emissive'], 1)
        bsdf.inputs['Emission Strength'].default_value = d.get('emissiveIntensity', 1)
    if d.get('alphaTest', 0) > 0 or d.get('transparent'):
        m.blend_method = 'HASHED' if hasattr(m, 'blend_method') else None
    if d.get('transparent') and d.get('opacity', 1) < 1: bsdf.inputs['Alpha'].default_value = d['opacity']
    return m

def importer(chemin, materiaux_table=True):
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=chemin, import_shading='NORMALS')
    nouv = [o for o in bpy.data.objects if o not in avant]
    if materiaux_table:
        for o in nouv:
            for s in getattr(o, 'material_slots', []):
                if s.material and s.material.name.split('.')[0] in man['materiaux']:
                    s.material = materiau(s.material.name.split('.')[0])
    return nouv

col_t = bpy.data.collections.new('tuiles'); scene.collection.children.link(col_t)
def poser_origine(objs, origine):
    # glb centré sur son origine (coordonnées du jeu) : remis à sa place
    dec = Matrix.Translation((origine[0], -origine[2], origine[1]))
    for o in objs:
        if o.parent is None: o.matrix_world = dec @ o.matrix_world
for t in man['tuiles']:
    objs = importer(os.path.join(EXPORT, t['fichier']))
    poser_origine(objs, t.get('origine', [0, 0, 0]))
    for o in objs:
        for c in o.users_collection: c.objects.unlink(o)
        col_t.objects.link(o)
for r in man['reperesTraites']:
    poser_origine(importer(os.path.join(EXPORT, r['fichier'])), r.get('origine', [0, 0, 0]))

# Repères depuis leur glb d'origine (leurs propres matériaux), placés par leur matrice
deja = {}
for r in man['reperes']:
    chemin = os.path.join(JEU, r['url'])
    if not os.path.exists(chemin): print('repère absent', chemin); continue
    if r['url'] not in deja:
        objs = importer(chemin, materiaux_table=False)
        racine = bpy.data.objects.new('repere_' + os.path.basename(r['url']), None); scene.collection.objects.link(racine)
        for o in objs:
            if o.parent is None: o.parent = racine
        deja[r['url']] = racine
        racine.matrix_world = mat_jeu(r['matrice'])
    else:
        # copie : instance de collection
        src = deja[r['url']]
        col = bpy.data.collections.get('c_' + src.name)
        if not col:
            col = bpy.data.collections.new('c_' + src.name)
            for o in [src, *src.children_recursive]: col.objects.link(o)
        e = bpy.data.objects.new('copie_' + src.name, None); e.instance_type = 'COLLECTION'; e.instance_collection = col
        e.matrix_world = mat_jeu(r['matrice']) @ src.matrix_world.inverted() @ src.matrix_world
        scene.collection.objects.link(e)

# Instances (mobilier, arbres)
col_m = bpy.data.collections.new('modeles'); scene.collection.children.link(col_m)
col_m.hide_render = True
col_i = bpy.data.collections.new('instances'); scene.collection.children.link(col_i)
n_inst = 0
for m in man['modeles']:
    objs = [o for o in importer(os.path.join(EXPORT, m['fichier'])) if o.type == 'MESH']
    if not objs: continue
    src = objs[0]
    src.matrix_world = Matrix()
    for c in src.users_collection: c.objects.unlink(src)
    col_m.objects.link(src)
    for k, m16 in enumerate(instances.get(m['nom'], [])):
        o = bpy.data.objects.new(f"{m['nom']}_{k}", src.data)
        o.matrix_world = mat_jeu(m16) @ src.matrix_basis
        col_i.objects.link(o); n_inst += 1
print(f'tuiles {len(man["tuiles"])}, repères {len(man["reperes"])} + {len(man["reperesTraites"])}, instances {n_inst}')

# Vue
if len(num) == 3:
    cx, cz, dist = map(float, num)
else:
    b = man['tuiles'][0]['bornes']; cx, cz, dist = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2, 250
cible = Vector((cx, -cz, 0))
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); scene.collection.objects.link(cam)
cam.location = cible + Vector((dist * 0.55, -dist * 0.55, dist * 0.6))
cam.rotation_euler = (cible - cam.location).to_track_quat('-Z', 'Y').to_euler()
cam.data.lens = 30; cam.data.clip_end = 20000
scene.camera = cam
sun = bpy.data.objects.new('soleil', bpy.data.lights.new('soleil', 'SUN')); scene.collection.objects.link(sun)
sun.data.energy = 4; sun.rotation_euler = (math.radians(50), 0, math.radians(30))
w = bpy.data.worlds.new('ciel'); scene.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.55, 0.7, 0.9, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
scene.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
scene.render.resolution_x, scene.render.resolution_y = 1600, 900
scene.view_settings.view_transform = 'AgX' if 'AgX' in [v.identifier for v in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Filmic'
scene.render.filepath = os.path.abspath(SORTIE)
bpy.ops.render.render(write_still=True)
if '--blend' in argv: bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(argv[argv.index('--blend') + 1]))
