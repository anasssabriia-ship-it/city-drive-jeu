"""Recuit la texture d'un modèle allégé (scan Hi3D refait par ~/mygame/tools/rebuild_from_scan.py) : MÊME géométrie,
mêmes noeuds et transformations, mais de nouvelles UV bien rangées (îlots à densité égale, rangement serré en forme
concave : l'atlas d'origine n'occupait que 7 à 32 % de l'image) et la couleur + le relief recuits depuis le scan
d'origine (8192 px). À taille de texture égale l'image est 2 à 3 fois plus nette.
    blender -b --python tools/affiner_flous/recuire.py -- <allege.glb> <scan_origine.glb> <sortie.glb> [px=4096] [matiere=rebuilt]
Seule la matière 'matiere' est recuite ; les autres objets (enseignes...) sont gardés tels quels."""
import bpy, sys, os, time, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
LOW, HIGH, OUT = a[:3]; PX = int(a[3]) if len(a) > 3 else 4096; MAT = a[4] if len(a) > 4 else 'rebuilt'
T0 = time.time(); log = lambda *x: print('RECUIRE %5.0fs' % (time.time() - T0), *x, flush=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=LOW)
lows = [o for o in bpy.context.scene.objects if o.type == 'MESH' and any(m and m.name.startswith(MAT) for m in o.data.materials)]
assert lows, 'pas de matière ' + MAT
avant = set(bpy.context.scene.objects)
bpy.ops.import_scene.gltf(filepath=HIGH)
highs = [o for o in bpy.context.scene.objects if o not in avant and o.type == 'MESH']
hset = set(o for o in bpy.context.scene.objects if o not in avant)
# même espace ? (le modèle allégé a été fait dans l'espace du scan importé)
def bb(objs):
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    return Vector([min(p[i] for p in pts) for i in range(3)]), Vector([max(p[i] for p in pts) for i in range(3)])
lo, hi = bb(lows); lo2, hi2 = bb(highs); taille = max(hi - lo)
log('allégé', [round(x, 3) for x in lo], [round(x, 3) for x in hi], '| scan', [round(x, 3) for x in lo2], [round(x, 3) for x in hi2])
m_ = .05 * max(hi2 - lo2)                                                   # (allégé = tout ou partie du scan)
assert all(lo[i] > lo2[i] - m_ and hi[i] < hi2[i] + m_ for i in range(3)), 'le modèle allégé sort du scan'
log('scan', sum(len(o.data.polygons) for o in highs), 'faces ; allégé', sum(len(o.data.polygons) for o in lows))

# --- nouvelles UV : on garde le découpage (îlots) mais densité égale + rangement serré
for low in lows:
    me = low.data
    old = me.uv_layers.active
    nu = me.uv_layers.new(name='UV_recuit'); me.uv_layers.active = nu
    bpy.ops.object.select_all(action='DESELECT'); low.select_set(True); bpy.context.view_layer.objects.active = low
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    try:
        bpy.ops.uv.pack_islands(udim_source='CLOSEST_UDIM', rotate=True, rotate_method='ANY', scale=True, merge_overlap=False,
                                margin_method='FRACTION', margin=1.5 / PX * 2, pin=False, shape_method='CONCAVE')
    except TypeError:
        bpy.ops.uv.pack_islands(rotate=True, margin=1.5 / PX * 2)
    bpy.ops.object.mode_set(mode='OBJECT')
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me); lay = bm.loops.layers.uv['UV_recuit']; s = 0.
    for f in bm.faces:
        uv = [l[lay].uv for l in f.loops]
        s += .5 * abs(sum(uv[i].x * uv[(i + 1) % len(uv)].y - uv[(i + 1) % len(uv)].x * uv[i].y for i in range(len(uv))))
    bm.free(); log(low.name, 'couverture UV', round(s * 100), '%')
    low['_vieille_uv'] = old.name

# --- cuisson (Cycles, scan -> allégé), couleur par émission, relief en normales tangentes
sc = bpy.context.scene; sc.render.engine = 'CYCLES'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for dt in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = dt; prefs.get_devices()
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices: d.use = d.type == dt
                sc.cycles.device = 'GPU'; log('GPU', dt); break
        except Exception: pass
except Exception as e: log('CPU', e)
sc.cycles.samples = 4
sc.render.bake.use_selected_to_active = True; sc.render.bake.use_cage = False
T_ = max(hi2 - lo2) * float(os.environ.get('RAYON', '1'))                   # (rayons à l'échelle du scan)
sc.render.bake.cage_extrusion = .003 * T_; sc.render.bake.max_ray_distance = .012 * T_
sc.render.bake.margin = 48; sc.render.bake.margin_type = 'EXTEND'   # (fonds comblés : pas de coutures sombres dans les mipmaps)
for m in {m for o in highs for m in o.data.materials if m}:                     # (émission = couleur de base du scan)
    nt = m.node_tree; b = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if not b: continue
    src = b.inputs['Base Color'].links[0].from_socket if b.inputs['Base Color'].links else None
    em = nt.nodes.new('ShaderNodeEmission')
    if src: nt.links.new(src, em.inputs['Color'])
    else: em.inputs['Color'].default_value = b.inputs['Base Color'].default_value
    outn = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    m['_surface'] = 1; m['_bsdf'] = b.name
    nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
imgs = {k: bpy.data.images.new(f'recuit_{k}', PX, PX, alpha=False) for k in ('color', 'normal')}
imgs['normal'].colorspace_settings.name = 'Non-Color'
for low in lows:
    for m in low.data.materials:
        if not (m and m.name.startswith(MAT)): continue
        nt = m.node_tree
        for k, im in imgs.items():
            t = nt.nodes.get('recuit_' + k) or nt.nodes.new('ShaderNodeTexImage'); t.name = 'recuit_' + k; t.image = im
            uvn = nt.nodes.get('uv_recuit') or nt.nodes.new('ShaderNodeUVMap'); uvn.name = 'uv_recuit'; uvn.uv_map = 'UV_recuit'
            nt.links.new(uvn.outputs['UV'], t.inputs['Vector'])
for k in ('color', 'normal'):
    for low in lows:
        for m in low.data.materials:
            if m and m.name.startswith(MAT):
                nt = m.node_tree
                for n in nt.nodes: n.select = False
                nt.nodes['recuit_' + k].select = True; nt.nodes.active = nt.nodes['recuit_' + k]
    bpy.ops.object.select_all(action='DESELECT')
    for o in highs: o.select_set(True)
    for o in lows: o.select_set(True)
    bpy.context.view_layer.objects.active = lows[0]
    if k == 'color': bpy.ops.object.bake(type='EMIT')
    else: sc.render.bake.normal_space = 'TANGENT'; bpy.ops.object.bake(type='NORMAL')
    log('cuit', k)
    if k == 'color' and os.environ.get('DEFLOUTE', '1') == '1':            # (défloutage Real-ESRGAN, python système)
        import subprocess, tempfile
        d = tempfile.mkdtemp(); p_in, p_out = d + '/c.png', d + '/c_net.png'
        im = imgs['color']; im.filepath_raw = p_in; im.file_format = 'PNG'; im.save()
        env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}      # (Blender pose PYTHONHOME)
        subprocess.run([os.environ.get('PY_TORCH', os.path.expanduser('~/anaconda3/bin/python3')), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'defloute.py'), p_in, p_out, str(PX)], check=True, env=env)
        im.filepath_raw = p_out; im.reload(); log('défloutée')

# --- branchement : la matière utilise les nouvelles images et les nouvelles UV ; l'ancienne UV disparaît
for low in lows:
    for m in low.data.materials:
        if not (m and m.name.startswith(MAT)): continue
        nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
        for n in list(nt.nodes):
            if n.type == 'TEX_IMAGE' and not n.name.startswith('recuit_'): nt.nodes.remove(n)
        nt.links.new(nt.nodes['recuit_color'].outputs['Color'], b.inputs['Base Color'])
        nm = next((n for n in nt.nodes if n.type == 'NORMAL_MAP'), None) or nt.nodes.new('ShaderNodeNormalMap')
        nt.links.new(nt.nodes['recuit_normal'].outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    me = low.data; me.uv_layers.remove(me.uv_layers[low['_vieille_uv']]); me.uv_layers['UV_recuit'].active = True
    me.uv_layers['UV_recuit'].active_render = True; me.uv_layers['UV_recuit'].name = 'UVMap'
for im in imgs.values(): im.pack()
for o in list(hset): bpy.data.objects.remove(o)
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=92, export_yup=True)
log('écrit', OUT, os.path.getsize(OUT) // 1000, 'ko')
