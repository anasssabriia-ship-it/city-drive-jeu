"""Zone #24 : données des façades v8 pour les immeubles d'angle (2026-11-25, l'utilisateur : « les nouveaux immeubles n'ont
pas la texture, je veux qu'ils aient exactement la même texture »). Pour chacun des 6 immeubles (mêmes sources que
tools/immeubles_residence_v6/affiner_v8.py) : photo nettoyée de la façade et son calage en mètres (moindres carrés sur les UV
d'origine), bornes de la façade, ouvertures en mètres (fenêtres / portes / rideaux / ventelles, états, grilles, vitrage) avec
la couleur relevée sur la photo (comme v8), corniches, couleur moyenne du mur (tableaux) -> tools/zone24/sources_facades.json
    blender -b --python tools/zone24/sources_facades.py"""
import bpy, json, os
import numpy as np
R = 'C:/dev/game/'; ICI = R + 'tools/immeubles_residence_v6/'
B = json.load(open(ICI + 'mesures_opencode.json')); CORN = json.load(open(ICI + 'corniches.json'))
SOL_PLUS = {'6e85': 0.40}                                                   # (2026-11-25) bas de photo en miroir (nettoyage) : sous le trottoir
RETIRER = ('toit_plat', 'toits', 'parapet', 'local_toit', 'toit_local', 'fenetres_local', 'antenne', 'parabole', 'garde_corps', 'appuis_fenetres')

def front_fit(o):                                                                # (repris d'affiner_v8.py)
    me = o.data; mats = [m.name if m else '' for m in me.materials]
    fi = next(i for i, n in enumerate(mats) if n.startswith('facade_avant'))
    uv = me.uv_layers.active.data; X = []
    for p in me.polygons:
        if p.material_index != fi: continue
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co; X.append((c.x, c.y, c.z, uv[li].uv.x, uv[li].uv.y))
    X = np.array(X)
    au = np.linalg.lstsq(np.c_[X[:, 0], np.ones(len(X))], X[:, 3], rcond=None)[0]
    av = np.linalg.lstsq(np.c_[X[:, 2], np.ones(len(X))], X[:, 4], rcond=None)[0]
    return float(np.median(X[:, 1])), fi, au, av, X[:, 0].min(), X[:, 0].max(), X[:, 2].min(), X[:, 2].max()

out = {}
for cfg in B:
    nom = cfg['name']; court = nom.split('_')[-1]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=R + 'assets/buildings/%s.glb' % nom)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    vi = max(range(len(cfg['volumes'])), key=lambda i: cfg['volumes'][i]['x1'] - cfg['volumes'][i]['x0'])   # volume le plus large
    vol = cfg['volumes'][vi]; o = bpy.data.objects[vol['obj']]
    yf, fi, au, av, fx0, fx1, fz0, fz1 = front_fit(o)
    img = o.data.materials[fi].node_tree.nodes['Image Texture'].image if 'Image Texture' in o.data.materials[fi].node_tree.nodes else \
        [n for n in o.data.materials[fi].node_tree.nodes if n.type == 'TEX_IMAGE'][0].image
    base = img.name.split('.')[0]; f = R + 'assets/immeubles_residence_v6/textures/%s/%s.jpg' % (nom, base)
    if os.path.exists(f):
        if img.packed_file: img.unpack(method='REMOVE')
        img.filepath = f; img.source = 'FILE'; img.reload()
    _w, _h = img.size; _px = np.empty(_w * _h * 4, np.float32); img.pixels.foreach_get(_px); _px = _px.reshape(_h, _w, 4)[:, :, :3]
    def couleur(x0, x1, z0, z1):
        u0, u1 = sorted((au[0] * x0 + au[1], au[0] * x1 + au[1])); v0, v1 = sorted((av[0] * z0 + av[1], av[0] * z1 + av[1]))
        a_ = _px[int(max(0, v0) * _h):int(min(1, v1) * _h) + 1, int(max(0, u0) * _w):int(min(1, u1) * _w) + 1].reshape(-1, 3)
        return [float(v) for v in np.median(a_, 0)] if len(a_) else [0.5, 0.45, 0.4]
    tw, th = vol['tex']
    X = lambda px: vol['x0'] + px / tw * (vol['x1'] - vol['x0'])
    Z = lambda py: vol['z1'] - py / th * (vol['z1'] - vol['z0'])
    ouv = []
    for op in [op for op in cfg['openings'] if op['v'] == vi]:
        x0, x1, z0, z1 = X(op['px']), X(op['px'] + op['pw']), Z(op['py'] + op['ph']), Z(op['py'])
        d = dict(kind=op['kind'], x0=x0, x1=x1, z0=z0, z1=z1, c=couleur(x0, x1, z0, z1))
        if op['kind'] == 'win':
            d['state'] = op.get('state', 'closed'); d['bars'] = bool(op.get('bars'))
            if d['state'] == 'open' and op.get('glass'):
                g = op['glass']; d['vx'] = [X(g[0]), X(g[0] + g[2])]; d['c'] = couleur(x0, max(x0 + 0.05, d['vx'][0]), z0, z1)
        elif op['kind'] == 'door':
            d['mat'] = 'bois' if op.get('mat') == 'joinery' else 'metal'; d['vitree'] = op.get('door') == 'glass'
        ouv.append(d)
    out['v7_' + court] = dict(nom=nom, tex=f, tex_base=base, au=[float(v) for v in au], av=[float(v) for v in av],
                              fx0=float(fx0), fx1=float(fx1), fz0=float(fz0), fz1=float(fz1), ouvertures=ouv,
                              corniches=CORN.get('%s:%d' % (nom, vi), []), c_mur=couleur(fx0, fx1, fz0 + 1, fz1 - 1),
                              fz_sol=float(fz0) + SOL_PLUS.get(court, 0.0))
    print('SOURCE', court, 'façade %.2f x %.2f m' % (fx1 - fx0, fz1 - fz0), len(ouv), 'ouvertures', len(out['v7_' + court]['corniches']), 'corniches')
json.dump(out, open(R + 'tools/zone24/sources_facades.json', 'w'), indent=1)
print('SOURCES OK', len(out))
