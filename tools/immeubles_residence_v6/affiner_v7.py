"""Immeubles résidentiels v7 (2026-11-24, l'utilisateur : « affine encore, la forme des garages est bizarre, je veux de vraies
fenêtres avec la même texture, le toit doit ressembler au modèle 3D donné » = base_agentic.glb).
Comme v6 : on repart des GLB d'origine (photo en façade) et TOUTE pièce de façade reçoit la photo projetée à plat (UV de la
face avant recalées par moindres carrés) ; les vitres ont la même photo en matériau brillant. Vocabulaire repris du modèle
de base (agentic_0003 : Bay * jambs / leaf / angled louvers / stiles and rails / sash glass / lintel or sill, Roller casing,
Shutter track, Corrugated metal door, Projecting cornice + Cornice undercut, Walkable roof deck, Roof access stair head...) :
  - fenêtre : baie creusée de 30 cm, fond sombre, montants, appui ET linteau en saillie de 25 cm ;
      volets fermés -> deux battants à cadre + lames inclinées (35°) ; vitrée -> châssis, vitre brillante, petits bois ;
      ouverte -> vitre au centre + battants à lames ouverts contre le tableau ;
  - porte : creusée de 15 cm, vantail à cadre et panneaux en relief, seuil ;
  - garage (rideau métallique) : rideau à 5 cm en retrait avec nervures horizontales, glissières latérales, caisson saillant ;
  - ventelle : creusée de 10 cm + cadre ;
  - corniche d'étage (détectée sur la photo) : dalle saillante 30 cm + sous-face 22 cm, retours de 30 cm ;
  - toit : dessus du volume ouvert, terrasse 1,10 m sous le haut de la façade (le haut de la photo fait acrotère), faces
    intérieures de l'acrotère, couvertine en pierre tout autour ; cage d'escalier + porte, parabole et antenne prises dans
    le modèle de base ; anciens accessoires de toit (local, antenne, parabole, garde-corps, appuis rouille) retirés.
    blender -b --python tools/immeubles_residence_v6/affiner_v7.py [-- nom]   -> assets/immeubles_residence_v7/<nom>.glb"""
import bpy, bmesh, json, sys, os, math
import numpy as np
from mathutils import Vector, Matrix
R = 'C:/dev/game/'; ICI = R + 'tools/immeubles_residence_v6/'
B = json.load(open(ICI + 'mesures_opencode.json')); CORN = json.load(open(ICI + 'corniches.json'))
seul = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv and len(sys.argv) > sys.argv.index('--') + 1 else None
OUT = R + 'assets/immeubles_residence_v7/'; os.makedirs(OUT, exist_ok=True)
KIT = ['Roof access stair head', 'Stair head capping', 'Service door', 'Service door casing', 'Service latch',
       'Spun satellite reflector', 'Receiver arm', 'Feed horn', 'Antenna mast']
RETIRER = ('toit_plat', 'toits', 'parapet', 'local_toit', 'toit_local', 'fenetres_local', 'antenne', 'parabole', 'garde_corps', 'appuis_fenetres')

def front_fit(o):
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

def boite(bm, x0, x1, y0, y1, z0, z1, rot_x=0.0):
    r = bmesh.ops.create_cube(bm, size=1.0); c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    M = Matrix.Rotation(rot_x, 3, 'X')
    for v in r['verts']:
        v.co = c + M @ Vector((v.co.x * abs(x1 - x0), v.co.y * abs(y1 - y0), v.co.z * abs(z1 - z0)))
    return list({f for v in r['verts'] for f in v.link_faces})

class Piece:
    """Un maillage de pièces ajoutées : faces -> (index matériau, mode d'UV)."""
    def __init__(s, nom): s.bm = bmesh.new(); s.nom = nom; s.lots = []
    def add(s, faces, mat, zmax=None): s.lots.append((faces, mat, zmax))
    def fin(s, mats, au, av):
        uvl = s.bm.loops.layers.uv.new()
        for faces, mi, zmax in s.lots:
            for f in faces:
                f.material_index = mi
                for l in f.loops:
                    if au is None or mi >= 2: l[uvl].uv = (l.vert.co.x / 2 + l.vert.co.y / 2, l.vert.co.z / 2)
                    else:
                        z = l.vert.co.z if zmax is None else min(l.vert.co.z, zmax)
                        l[uvl].uv = (au[0] * l.vert.co.x + au[1], av[0] * z + av[1])
        me = bpy.data.meshes.new(s.nom); s.bm.to_mesh(me); s.bm.free()
        for m in mats: me.materials.append(m)
        o = bpy.data.objects.new(s.nom, me); bpy.context.collection.objects.link(o); return o

def mat_couleur(nom, rgb, rough=0.85, metal=0.0):
    m = bpy.data.materials.get(nom) or bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m

for cfg in B:
    nom = cfg['name']
    if seul and seul not in nom: continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=R + 'assets/buildings/%s.glb' % nom)
    for o in [o for o in bpy.data.objects if o.type == 'MESH']:
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in [o for o in bpy.data.objects if o.type == 'MESH' and any(o.name.startswith(k) for k in RETIRER)]: bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action='DESELECT')
    for o in [o for o in bpy.data.objects if o.type == 'MESH']: o.select_set(True)
    bpy.context.view_layer.objects.active = [o for o in bpy.data.objects if o.type == 'MESH'][0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    M_SOMBRE = mat_couleur('fond_sombre', (0.02, 0.018, 0.016), 0.95)
    M_PIERRE = mat_couleur('pierre_couvertine', (0.62, 0.58, 0.52), 0.8)
    M_CHAPE = mat_couleur('chape_terrasse', (0.36, 0.34, 0.31), 0.95)
    vols = []
    for vi, vol in enumerate(cfg['volumes']):
        o = bpy.data.objects[vol['obj']]
        yf, fi, au, av, fx0, fx1, fz0, fz1 = front_fit(o)
        # photo nettoyée (textures.py) + version brillante pour les vitres
        mt = o.data.materials[fi]; tn = [n for n in mt.node_tree.nodes if n.type == 'TEX_IMAGE'][0]; img = tn.image
        f = R + 'assets/immeubles_residence_v6/textures/%s/%s.jpg' % (nom, img.name.split('.')[0])
        if os.path.exists(f):
            if img.packed_file: img.unpack(method='REMOVE')
            img.filepath = f; img.source = 'FILE'; img.reload(); img.pack()
        vitre = mt.copy(); vitre.name = mt.name + '_vitre'; bv = vitre.node_tree.nodes['Principled BSDF']
        bv.inputs['Roughness'].default_value = 0.06
        if 'Specular IOR Level' in bv.inputs: bv.inputs['Specular IOR Level'].default_value = 0.9
        mats = [mt, vitre, M_SOMBRE, M_PIERRE, M_CHAPE]                       # 0 photo, 1 vitre, 2 sombre, 3 pierre, 4 chape
        tw, th = vol['tex']
        X = lambda px: vol['x0'] + px / tw * (vol['x1'] - vol['x0'])
        Z = lambda py: vol['z1'] - py / th * (vol['z1'] - vol['z0'])
        sgn = -1 if yf < 0 else 1; ext = lambda d: yf + sgn * d                 # d > 0 : devant la façade
        ys = [ (o.matrix_world @ Vector(c)).y for c in o.bound_box ]; yb = max(ys) if sgn < 0 else min(ys)   # face arrière
        ouv = [op for op in cfg['openings'] if op['v'] == vi]
        PR = {'win': 0.30, 'door': 0.15, 'rolling': 0.05, 'vent': 0.10}
        # --- creusement + toit ouvert ---
        me_c = bpy.data.meshes.new('trous'); bm = bmesh.new()
        for op in ouv:
            boite(bm, X(op['px']), X(op['px'] + op['pw']), ext(0.06), ext(-PR[op['kind']]), Z(op['py'] + op['ph']), Z(op['py']))
        HT = 1.10                                                                # terrasse sous le haut de façade
        e_ac = 0.22                                                              # épaisseur de l'acrotère
        boite(bm, fx0 + e_ac, fx1 - e_ac, ext(-e_ac), yb + sgn * e_ac, fz1 - HT, fz1 + 1)
        bm.to_mesh(me_c); bm.free(); c = bpy.data.objects.new('trous', me_c); bpy.context.collection.objects.link(c)
        md = o.modifiers.new('trous', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'
        bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='trous'); bpy.data.objects.remove(c)
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); uvl = bm.loops.layers.uv.active
        lat = [i for i, m in enumerate(o.data.materials) if m and not m.name.startswith('facade_avant')]
        for fa in bm.faces:
            cc = fa.calc_center_median()
            if abs(cc.y - yf) < 0.35 and fx0 + 0.02 < cc.x < fx1 - 0.02 and fz0 + 0.02 < cc.z < fz1 - HT + 0.02:   # tableaux des baies
                fa.material_index = fi
                for l in fa.loops: l[uvl].uv = (au[0] * l.vert.co.x + au[1], av[0] * l.vert.co.z + av[1])
            elif cc.z > fz1 - HT - 0.01 and (fx0 + 0.05 < cc.x < fx1 - 0.05) and abs(cc.y - yf) > 0.05 and lat:  # faces intérieures de l'acrotère, terrasse
                fa.material_index = lat[0]
        bm.to_mesh(o.data); bm.free()
        P = Piece('reliefs_%s' % vol['obj'])
        for op in ouv:
            k = op['kind']; x0, x1, z0, z1 = X(op['px']), X(op['px'] + op['pw']), Z(op['py'] + op['ph']), Z(op['py']); w = x1 - x0
            if k == 'win':
                P.add(boite(P.bm, x0 - 0.01, x1 + 0.01, ext(-0.29), ext(-0.30), z0, z1), 2)                   # fond sombre
                P.add(boite(P.bm, x0, x0 + 0.06, ext(-0.04), ext(-0.12), z0, z1) + boite(P.bm, x1 - 0.06, x1, ext(-0.04), ext(-0.12), z0, z1)
                      + boite(P.bm, x0, x1, ext(-0.04), ext(-0.12), z1 - 0.06, z1), 0)                          # montants
                P.add(boite(P.bm, x0 - 0.12, x1 + 0.12, ext(0.25), ext(-0.02), z0 - 0.10, z0)
                      + boite(P.bm, x0 - 0.12, x1 + 0.12, ext(0.25), ext(-0.02), z1, z1 + 0.10), 0)            # appui, linteau
                st = op.get('state', 'closed')
                if st == 'closed':
                    feuilles = [(x0 + 0.06, (x0 + x1) / 2), ((x0 + x1) / 2, x1 - 0.06)]; yv = -0.10
                elif st == 'open' and op.get('glass'):
                    g = op['glass']; gx0, gx1 = X(g[0]), X(g[0] + g[2])
                    feuilles = [(x0 + 0.04, max(x0 + 0.1, gx0 - 0.02)), (min(x1 - 0.1, gx1 + 0.02), x1 - 0.04)]; yv = 0.02
                    P.add(boite(P.bm, gx0, gx1, ext(-0.16), ext(-0.17), z0 + 0.04, z1 - 0.06), 1)              # vitre
                    P.add(boite(P.bm, (gx0 + gx1) / 2 - 0.02, (gx0 + gx1) / 2 + 0.02, ext(-0.14), ext(-0.16), z0 + 0.04, z1 - 0.06), 0)
                else:
                    feuilles = []
                    P.add(boite(P.bm, x0 + 0.06, x1 - 0.06, ext(-0.16), ext(-0.17), z0 + 0.04, z1 - 0.06), 1)  # vitre
                    for xx in (x0 + w / 2,):
                        P.add(boite(P.bm, xx - 0.025, xx + 0.025, ext(-0.13), ext(-0.16), z0 + 0.04, z1 - 0.06), 0)
                    zz = z0 + (z1 - z0) * 0.62
                    P.add(boite(P.bm, x0 + 0.06, x1 - 0.06, ext(-0.13), ext(-0.16), zz - 0.02, zz + 0.02), 0)    # petits bois
                for (a, b) in feuilles:                                                                           # battants à lames
                    if b - a < 0.08: continue
                    P.add(boite(P.bm, a, a + 0.045, ext(yv + 0.02), ext(yv - 0.02), z0 + 0.02, z1 - 0.06)
                          + boite(P.bm, b - 0.045, b, ext(yv + 0.02), ext(yv - 0.02), z0 + 0.02, z1 - 0.06)
                          + boite(P.bm, a, b, ext(yv + 0.02), ext(yv - 0.02), z1 - 0.11, z1 - 0.06)
                          + boite(P.bm, a, b, ext(yv + 0.02), ext(yv - 0.02), z0 + 0.02, z0 + 0.07), 0)
                    n = max(3, int((z1 - z0 - 0.2) / 0.065))
                    for j in range(n):
                        zc = z0 + 0.09 + j * (z1 - z0 - 0.22) / max(1, n - 1)
                        P.add(boite(P.bm, a + 0.04, b - 0.04, ext(yv + 0.015), ext(yv - 0.015), zc - 0.022, zc + 0.022, rot_x=math.radians(35) * -sgn), 0)
            elif k == 'door':
                P.add(boite(P.bm, x0, x1, ext(-0.14), ext(-0.15), z0, z1), 0)                                   # vantail
                for (a, b, c0, c1) in ((x0, x0 + 0.09, z0, z1), (x1 - 0.09, x1, z0, z1), (x0, x1, z1 - 0.12, z1),
                                       (x0, x1, z0, z0 + 0.16), (x0, x1, (z0 + z1) / 2 - 0.05, (z0 + z1) / 2 + 0.05)):
                    P.add(boite(P.bm, a, b, ext(-0.11), ext(-0.14), c0, c1), 0)                                  # cadre / traverses
                P.add(boite(P.bm, x0 - 0.10, x1 + 0.10, ext(0.18), ext(-0.15), z0 - 0.02, z0 + 0.10), 3)       # seuil
                P.add(boite(P.bm, x0 - 0.10, x1 + 0.10, ext(0.12), ext(-0.02), z1, z1 + 0.10), 0)              # linteau
            elif k == 'rolling':
                n = max(6, int((z1 - z0) / 0.09))
                for j in range(n):
                    zc = z0 + 0.05 + j * (z1 - z0 - 0.1) / (n - 1)
                    P.add(boite(P.bm, x0 + 0.06, x1 - 0.06, ext(-0.03), ext(-0.05), zc - 0.015, zc + 0.015), 0)  # nervures
                P.add(boite(P.bm, x0, x0 + 0.07, ext(0.05), ext(-0.05), z0, z1) + boite(P.bm, x1 - 0.07, x1, ext(0.05), ext(-0.05), z0, z1), 0)
                P.add(boite(P.bm, x0 - 0.05, x1 + 0.05, ext(0.22), ext(-0.02), z1, z1 + 0.34), 0, zmax=z1 + 0.34)  # caisson
            elif k == 'vent':
                P.add(boite(P.bm, x0 - 0.04, x0, ext(0.03), ext(-0.01), z0 - 0.04, z1 + 0.04) + boite(P.bm, x1, x1 + 0.04, ext(0.03), ext(-0.01), z0 - 0.04, z1 + 0.04)
                      + boite(P.bm, x0, x1, ext(0.03), ext(-0.01), z0 - 0.04, z0) + boite(P.bm, x0, x1, ext(0.03), ext(-0.01), z1, z1 + 0.04), 0)
                P.add(boite(P.bm, x0, x1, ext(-0.09), ext(-0.10), z0, z1), 2)
        for z in CORN.get('%s:%d' % (nom, vi), []):                                                             # corniches
            if z > fz1 - HT - 0.2: continue
            P.add(boite(P.bm, fx0 - 0.30, fx1 + 0.30, ext(0.30), ext(-0.01), z + 0.06, z + 0.20), 0)
            P.add(boite(P.bm, fx0 - 0.22, fx1 + 0.22, ext(0.22), ext(-0.01), z - 0.02, z + 0.06), 0)
        # couvertine en pierre tout autour + terrasse
        y_av, y_ar = ext(0.06), yb - sgn * 0.06
        for (a, b, c0, c1) in ((fx0 - 0.06, fx1 + 0.06, y_av, ext(-e_ac - 0.02)), (fx0 - 0.06, fx1 + 0.06, yb + sgn * (e_ac + 0.02), y_ar),
                               (fx0 - 0.06, fx0 + e_ac + 0.02, ext(-e_ac - 0.02), yb + sgn * (e_ac + 0.02)),   # côtés sans recouvrement
                               (fx1 - e_ac - 0.02, fx1 + 0.06, ext(-e_ac - 0.02), yb + sgn * (e_ac + 0.02))):
            P.add(boite(P.bm, a, b, c0, c1, fz1, fz1 + 0.08), 3)
        P.add(boite(P.bm, fx0 + e_ac, fx1 - e_ac, ext(-e_ac), yb + sgn * e_ac, fz1 - HT - 0.02, fz1 - HT + 0.03), 4)
        vols.append((fx0, fx1, ext(-e_ac), yb + sgn * e_ac, fz1 - HT + 0.03, fz1, sgn))
        P.fin(mats, au, av)
    # --- toit : cage d'escalier, parabole, antenne du modèle de base, sur le volume le plus haut ---
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=R + 'assets/immeubles_residence_v6/source/base_agentic.glb')
    kit = [o for o in set(bpy.data.objects) - avant]
    for o in kit:
        if o.type == 'MESH' and any(o.name.startswith(k) for k in KIT): mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in kit:
        if o.name in bpy.data.objects and not (o.type == 'MESH' and any(o.name.startswith(k) for k in KIT)): bpy.data.objects.remove(o)
    kit = [o for o in bpy.data.objects if o.type == 'MESH' and any(o.name.startswith(k) for k in KIT)]
    fx0, fx1, ya, yr, zt, ztop, sg = max(vols, key=lambda v: v[5])
    # modèle de base (façade en -Y, terrasse à z 13,80) : cage d'escalier à l'angle arrière droit (x max 3,78, y max 4,10),
    # parabole + antenne à l'avant gauche (x min -2,16, y min -4,32). Façade de l'immeuble en +Y : kit tourné de 180°.
    if sg > 0:
        for o in kit: o.matrix_world = Matrix.Rotation(math.pi, 4, 'Z') @ o.matrix_world
    bpy.context.view_layer.update()
    def bornes(objs):
        p = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
        return Vector([min(q[k] for q in p) for k in range(3)]), Vector([max(q[k] for q in p) for k in range(3)])
    cage = [o for o in kit if any(o.name.startswith(k) for k in ('Roof access', 'Stair head', 'Service'))]
    antennes = [o for o in kit if o not in cage]
    lo, hi = bornes(cage)
    if sg < 0: d = Vector(((fx1 - 0.25) - hi.x, (yr - 0.15) - hi.y, zt - lo.z))        # arrière = y max
    else: d = Vector(((fx0 + 0.25) - lo.x, (yr + 0.15) - lo.y, zt - lo.z))             # arrière = y min
    for o in cage: o.location += d
    lo, hi = bornes(antennes)
    if sg < 0: d = Vector(((fx0 + 0.6) - lo.x, (ya + 0.5) - lo.y, zt - 0.0 - lo.z + 0.0))
    else: d = Vector(((fx1 - 0.6) - hi.x, (ya - 0.5) - hi.y, zt - lo.z))
    for o in antennes: o.location += d
    print('IMMEUBLE %s : %d volumes, toit à %.2f' % (nom, len(vols), ztop))
    bpy.ops.export_scene.gltf(filepath=OUT + nom + '.glb', export_format='GLB', use_selection=False)
print('AFFINER V7 OK')
