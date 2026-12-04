"""Immeubles résidentiels v6 (2026-11-24, l'utilisateur : OpenCode a fait 6 modèles qui « ont éclaté » ; « refine à partir des
images de référence et de ce modèle qui représente une base [agentic_0003_pack_glb_model (2).glb : encadrements, appuis,
corniches en vrai relief] ; il faut le même rendu visuel que les références »).
Principe : on repart des GLB d'origine (assets/buildings/immeuble_residence_*.glb, façade = photo de la planche) et on donne
du relief SANS jamais masquer la photo : toute pièce ajoutée ou creusée en façade reçoit la même photo, projetée à plat
(mêmes UV que la face avant, recalées par moindres carrés sur ses sommets). De face on retrouve donc exactement la photo de
référence, avec la profondeur et les ombres en plus.
  - ouvertures (mesurées au pixel par OpenCode : resultas_opencode/refine_v5.py -> mesures_opencode.json) creusées dans le
    mur (fenêtres 18 cm, volets fermés 12 cm, portes 22 cm, rideaux 25 cm, ventelles 8 cm), tableaux compris ;
  - encadrements en saillie (7 cm de large, 3 cm), appuis (6 cm, saillie 8 cm) sous les fenêtres ;
  - corniches d'étage en saillie (20 cm, 20 cm de haut) aux corniches détectées sur la photo (bande claire + ombre dessous, détection
    par profil vertical : corniches.json), couvertine du toit (débord 8 cm) ;
  - normales des volumes remises vers l'extérieur (elles étaient tournées vers l'intérieur dans les GLB d'origine).
Les murs latéraux, toits et accessoires d'origine sont gardés.
    blender -b --python tools/immeubles_residence_v6/affiner.py [-- nom]   -> assets/immeubles_residence_v6/<nom>.glb"""
import bpy, bmesh, json, sys, os
import numpy as np
from mathutils import Vector
R = 'C:/dev/game/'; ICI = R + 'tools/immeubles_residence_v6/'
B = json.load(open(ICI + 'mesures_opencode.json')); CORN = json.load(open(ICI + 'corniches.json'))
seul = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1 else None
OUT = R + 'assets/immeubles_residence_v6/'; os.makedirs(OUT, exist_ok=True)
PROF = {'win': 0.18, 'win_closed': 0.12, 'door': 0.22, 'rolling': 0.25, 'vent': 0.08}

def front_fit(o):
    """Faces de la photo (matériau facade_avant*) : y du plan, index du matériau, UV = a*x + b, c*z + d."""
    me = o.data; mats = [m.name if m else '' for m in me.materials]
    fi = next(i for i, n in enumerate(mats) if n.startswith('facade_avant'))
    uv = me.uv_layers.active.data; X = []
    for p in me.polygons:
        if p.material_index != fi: continue
        for li in p.loop_indices:
            c = me.vertices[me.loops[li].vertex_index].co; X.append((c.x, c.y, c.z, uv[li].uv.x, uv[li].uv.y))
    X = np.array(X); A = np.c_[X[:, 0], np.ones(len(X))]; Cz = np.c_[X[:, 2], np.ones(len(X))]
    au = np.linalg.lstsq(A, X[:, 3], rcond=None)[0]; av = np.linalg.lstsq(Cz, X[:, 4], rcond=None)[0]
    return float(np.median(X[:, 1])), fi, au, av, X[:, 0].min(), X[:, 0].max(), X[:, 2].min(), X[:, 2].max()

def nettoyer_photo(img):
    """Fond blanc de la photo (bords gauche/droit et haut, ciel au-dessus des volumes bas) rempli en miroir du mur voisin."""
    w, h = img.size; a = np.empty(w * h * 4, np.float32); img.pixels.foreach_get(a); a = a.reshape(h, w, 4)
    rgb = a[:, :, :3]; blanc = (rgb.min(2) > 0.86) & (rgb.max(2) - rgb.min(2) < 0.06); n = 0
    # espace blanc vertical entre l'immeuble et un bout de voisin (colonne blanche à plus de 50 %) : tout ce qui est
    # au-delà est remplacé par le mur en miroir
    fr = blanc.mean(0)
    dr = [x for x in range(int(w * 0.6), w) if fr[x] > 0.5]
    if dr:
        e = dr[0]
        for x in range(e, w): a[:, x] = a[:, max(0, 2 * e - x - 1)]; n += h
    ga = [x for x in range(int(w * 0.4), -1, -1) if fr[x] > 0.5]
    if ga:
        e = ga[0]
        for x in range(0, e + 1): a[:, x] = a[:, min(w - 1, 2 * e - x + 1)]; n += h
    rgb = a[:, :, :3]; blanc = (rgb.min(2) > 0.86) & (rgb.max(2) - rgb.min(2) < 0.06)
    for y in range(h):                                                       # depuis la droite puis la gauche
        for sens in (1, -1):
            xs = range(w - 1, -1, -1) if sens == 1 else range(w)
            run = 0
            for x in xs:
                if blanc[y, x]: run += 1
                else: break
            if 0 < run < w * 0.45:
                e = w - run if sens == 1 else run - 1                         # dernier pixel blanc côté intérieur
                for k in range(run):
                    x = (w - 1 - k) if sens == 1 else k
                    src = (e - 1 - (x - e)) if sens == 1 else (e + 1 + (e - x))
                    src = min(max(src, 0), w - 1); a[y, x] = a[y, src]; n += 1
    rgb = a[:, :, :3]; blanc = (rgb.min(2) > 0.86) & (rgb.max(2) - rgb.min(2) < 0.06)
    for x in range(w):                                                       # depuis le haut (ciel)
        run = 0
        for y in range(h - 1, -1, -1):                                       # (pixels Blender : y = 0 en bas)
            if blanc[y, x]: run += 1
            else: break
        if 0 < run < h * 0.5:
            e = h - run
            for k in range(run):
                y = h - 1 - k; src = min(max(e - 1 - (y - e), 0), h - 1); a[y, x] = a[src, x]; n += 1
    for x in range(w):                                                       # depuis le bas (sol blanc)
        run = 0
        for y in range(h):
            if blanc[y, x]: run += 1
            else: break
        if 0 < run < h * 0.2:
            for y in range(run): a[y, x] = a[min(2 * run - y, h - 1), x]; n += 1
    img.pixels.foreach_set(a.ravel()); img.pack(); return n

def projeter(bm, faces, idx, au, av, zmax=None):
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    for f in faces:
        f.material_index = idx
        for l in f.loops:
            z = l.vert.co.z if zmax is None else min(l.vert.co.z, zmax)
            l[uvl].uv = (au[0] * l.vert.co.x + au[1], av[0] * z + av[1])

def boite(bm, x0, x1, y0, y1, z0, z1):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    return list({f for v in r['verts'] for f in v.link_faces})

for cfg in B:
    nom = cfg['name']
    if seul and seul not in nom: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=R + 'assets/buildings/%s.glb' % nom)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:                 # transformations appliquées (coordonnées monde)
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    bpy.ops.object.select_all(action='DESELECT')
    for o in [o for o in bpy.data.objects if o.type == 'MESH']: o.select_set(True)
    bpy.context.view_layer.objects.active = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    n_ouv = n_corn = 0
    for vi, vol in enumerate(cfg['volumes']):
        o = bpy.data.objects[vol['obj']]
        yf, fi, au, av, fx0, fx1, fz0, fz1 = front_fit(o)
        mt = o.data.materials[fi]; im_n = [n for n in mt.node_tree.nodes if n.type == 'TEX_IMAGE']
        if im_n:                                                             # photo nettoyée du fond blanc (textures.py)
            img = im_n[0].image; f = R + 'assets/immeubles_residence_v6/textures/%s/%s.jpg' % (nom, img.name.split('.')[0])
            if os.path.exists(f): img.unpack(method='REMOVE') if img.packed_file else None; img.filepath = f; img.source = 'FILE'; img.reload(); img.pack()
            else: print('  !! photo nettoyée absente', f)
        tw, th = vol['tex']
        X = lambda px: vol['x0'] + px / tw * (vol['x1'] - vol['x0'])
        Z = lambda py: vol['z1'] - py / th * (vol['z1'] - vol['z0'])
        sgn = -1 if yf < 0 else 1                                                # côté extérieur de la façade (y)
        ext = lambda d: yf + sgn * d                                             # d > 0 : devant la façade
        ouv = [op for op in cfg['openings'] if op['v'] == vi]
        # --- creusement (une seule opération booléenne) ---
        me_c = bpy.data.meshes.new('trous'); bm = bmesh.new()
        for op in ouv:
            k = op['kind']; d = PROF['win_closed'] if (k == 'win' and op.get('state') == 'closed') else PROF[k]
            boite(bm, X(op['px']), X(op['px'] + op['pw']), ext(0.06), ext(-d), Z(op['py'] + op['ph']), Z(op['py']))
        bm.to_mesh(me_c); bm.free(); c = bpy.data.objects.new('trous', me_c); bpy.context.collection.objects.link(c)
        md = o.modifiers.new('trous', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='trous'); bpy.data.objects.remove(c)
        bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        neuves = [f for f in bm.faces if abs(f.calc_center_median().y - yf) < 0.3 and fx0 + 0.02 < f.calc_center_median().x < fx1 - 0.02
                  and fz0 + 0.02 < f.calc_center_median().z < fz1 - 0.02]
        projeter(bm, neuves, fi, au, av); bm.to_mesh(o.data); bm.free(); n_ouv += len(ouv)
        # --- reliefs : encadrements, appuis, corniches, couvertine (photo projetée) ---
        me_r = bpy.data.meshes.new('reliefs_%s' % vol['obj']); bm = bmesh.new(); F = []
        for op in ouv:
            x0, x1, z0, z1 = X(op['px']), X(op['px'] + op['pw']), Z(op['py'] + op['ph']), Z(op['py'])
            if op['kind'] in ('win', 'door') and (x1 - x0) > 0.4:
                e = 0.07
                F += boite(bm, x0 - e, x0, ext(0.03), ext(-0.01), z0, z1 + e) + boite(bm, x1, x1 + e, ext(0.03), ext(-0.01), z0, z1 + e)
                F += boite(bm, x0 - e, x1 + e, ext(0.03), ext(-0.01), z1, z1 + e)
            if op['kind'] == 'win':
                F += boite(bm, x0 - 0.10, x1 + 0.10, ext(0.08), ext(-0.02), z0 - 0.06, z0)
        for z in CORN.get('%s:%d' % (nom, vi), []):
            if z > fz1 - 0.3: continue
            F += boite(bm, fx0 - 0.05, fx1 + 0.05, ext(0.20), ext(-0.01), z, z + 0.20); n_corn += 1
        projeter(bm, F, 0, au, av)
        Fc = boite(bm, fx0 - 0.08, fx1 + 0.08, ext(0.08), ext(-0.3), fz1 - 0.02, fz1 + 0.07)     # couvertine : enduit pris 30 cm sous le haut
        projeter(bm, Fc, 0, au, av, zmax=fz1 - 0.3); bm.to_mesh(me_r); bm.free()
        me_r.materials.append(o.data.materials[fi])
        r = bpy.data.objects.new('reliefs_%s' % vol['obj'], me_r); bpy.context.collection.objects.link(r)
    print('IMMEUBLE %s : %d ouvertures creusées, %d corniches' % (nom, n_ouv, n_corn))
    bpy.ops.export_scene.gltf(filepath=OUT + nom + '.glb', export_format='GLB', use_selection=False)
print('AFFINER OK')
