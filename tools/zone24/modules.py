"""Zone #24 (2026-11-25, l'utilisateur : « supprime tout ce qu'il y a dans la zone 24 et remplace-la avec les 6 derniers
immeubles, le quartier rose, les façades de rue + 3 nouveaux modèles allégés ; jouer sur les couleurs et les hauteurs ;
les faces gauche/droite non cachées en rose comme moroccan_urban_apartment »).
Prépare des MODULES normalisés (un GLB par module) : façade vers -Y (Blender) = vers la rue, plan de façade en y = 0,
pied avant gauche à l'origine (x = 0 à gauche, z = 0 au sol), échelle réelle. Pignons et arrière (grandes faces latérales
ou arrière, à plus de 0,5 m derrière la façade) en enduit rose (assets/zone24/enduit_rose.png, couleur prise sur le pignon de
moroccan_urban_apartment). Variantes de teinte « rose » et « ocre » des 6 immeubles v7 (matériaux photo multipliés).
    blender -b --python tools/zone24/modules.py   -> assets/zone24/modules/<nom>.glb + modules.json"""
import bpy, bmesh, json, math, os
import numpy as np
from mathutils import Vector, Matrix
R = 'C:/dev/game/'; OUT = os.environ.get('CASA_MODULES_OUT', R + 'assets/zone24/modules/'); os.makedirs(OUT, exist_ok=True)
SOURCES = []                                                          # (nom, fichier, rotation z°, échelle, hauteur visée)
for n in ('bbc', '6e85', '14f6', '974a', '9fd5', 'atlas'):
    SOURCES.append(('v7_' + n, 'assets/immeubles_residence_v8/immeuble_residence_%s.glb' % n, None, 1.0, None))   # (v8 : menuiseries modélisées)
for i in (0, 2, 3, 6):                                                   # (2026-11-25, liste de l'utilisateur : n° 7, 9, 10, 13 gardés)
    SOURCES.append(('rose_%02d' % i, 'assets/quartier_rose/modules/rose_%02d.glb' % i, 0, 1.0, None))
SOURCES += [('facades_rue', 'assets/facades_rue/facades_rue.glb', 0, 1.0, None),
            ('base_beige', 'assets/zone24/base_agentic/base_beige.glb', 0, 1.0, None),   # modèle de base texturé (tools/zone24/base_agentic.py)
            ('base_blanc', 'assets/zone24/base_agentic/base_blanc.glb', 0, 1.0, None),
            ('base_ocre', 'assets/zone24/base_agentic/base_ocre.glb', 0, 1.0, None),
            ('facade_mixte', 'assets/zone24/facade_mixte_lite.glb', 0, None, 10.5),
            ('maison', 'assets/zone24/maison_lite.glb', 0, None, 10.5),
            ('appartement_urbain', 'assets/zone24/appartement_urbain_lite.glb', 'pca', None, 16.5)]
IA = ('facade_mixte', 'maison', 'appartement_urbain', 'bloc_rue')
TEINTES = {'ocre': (1.0, 0.92, 0.74), 'clair': (1.12, 1.10, 1.06)}   # (2026-11-25 : « pas de rose sur les immeubles » -> plus de variante rose)

def meshes(): return [o for o in bpy.data.objects if o.type == 'MESH']
def bornes():
    p = [o.matrix_world @ Vector(c) for o in meshes() for c in o.bound_box]
    return Vector([min(q[k] for q in p) for k in range(3)]), Vector([max(q[k] for q in p) for k in range(3)])
def appliquer(M):
    for o in [o for o in bpy.data.objects if o.parent is None]: o.matrix_world = M @ o.matrix_world
    bpy.context.view_layer.update()
def faces_monde():
    """(objet, index face, centre, normale, aire) en coordonnées monde."""
    out = []
    for o in meshes():
        mw = o.matrix_world; R3 = mw.to_3x3()
        for p in o.data.polygons:
            n = (R3 @ p.normal); a = p.area * max(1e-9, n.length) ; n = n.normalized()
            out.append((o, p.index, mw @ p.center, n, a))
    return out

def enduit_rose():
    """Couleur du pignon rose de moroccan_urban_apartment -> texture d'enduit (bruit + panneaux) 1024 px = 3 m."""
    f = R + 'assets/zone24/enduit_rose.png'                                   # (créée par le Python normal : pas de PIL dans Blender)
    if os.path.exists(f): return f
    from PIL import Image as PI
    rng = np.random.default_rng(4); base = np.array([0.80, 0.52, 0.45])            # repli si l'échantillon échoue
    try: base = np.array(json.load(open(R + 'assets/zone24/rose_pignon.json'))['rgb'])
    except Exception: pass
    a = np.ones((1024, 1024, 3)) * base
    n = rng.random((64, 64)); n = np.kron(n, np.ones((16, 16))); a *= (0.93 + 0.1 * n)[..., None]
    a *= (0.96 + 0.06 * rng.random((1024, 1024)))[..., None]
    for x in (0, 512): a[:, x:x + 4] *= 0.88                                         # panneaux d'enduit (1,5 m)
    for y in (0, 341, 682): a[y:y + 4] *= 0.88
    PI.fromarray((np.clip(a, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)).save(f); return f

cat = {}
for nom, fich, rot, ech, haut in SOURCES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=R + fich)
    for o in meshes():
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
    if nom.startswith('v7_'):                                                    # (2026-11-25) anciennes fenêtres plates des pignons et
        for o in [o for o in meshes() if o.name.startswith('fenetres_pignons') or o.name.startswith('frise') or (o.name.startswith('bandeau') and not o.name.startswith('bandeaux_bleus'))]:
            bpy.data.objects.remove(o)                                           # bandeaux d'origine (lignes sombres sur les côtés) retirés
    bpy.context.view_layer.update()
    if rot == 'pca':                                                             # bâtiment posé en biais : axes principaux
        P = np.array([(o.matrix_world @ v.co)[:2] for o in meshes() for v in o.data.vertices])
        P -= P.mean(0); w, V = np.linalg.eigh(P.T @ P); ang = math.atan2(V[1, 1], V[0, 1])
        appliquer(Matrix.Rotation(-ang, 4, 'Z'))
    elif rot: appliquer(Matrix.Rotation(math.radians(rot), 4, 'Z'))
    if ech: appliquer(Matrix.Scale(ech, 4))
    elif haut:
        lo, hi = bornes(); appliquer(Matrix.Scale(haut / (hi.z - lo.z), 4))
    # façade = côté dont les grandes faces verticales portent le plus de « photo » : ici côté -Y par convention des sources ;
    # pour les v7 : faces du matériau facade_avant* ; si elles regardent +Y, on tourne de 180°
    F = faces_monde()
    if nom.startswith('v7_'):
        fy = [c.y for (o, i, c, n, a) in F if o.data.materials[o.data.polygons[i].material_index] and o.data.materials[o.data.polygons[i].material_index].name.startswith('facade_avant') and a > 0.5]
        lo, hi = bornes()
        if np.median(fy) > (lo.y + hi.y) / 2: appliquer(Matrix.Rotation(math.pi, 4, 'Z')); F = faces_monde()
        yf = float(np.median([c.y for (o, i, c, n, a) in F if o.data.materials[o.data.polygons[i].material_index] and o.data.materials[o.data.polygons[i].material_index].name.startswith('facade_avant') and a > 0.5]))
    elif nom == 'appartement_urbain':                                            # façade = côté aux balcons (le moins plat)
        lo, hi = bornes(); best = None
        for k in range(4):
            if k: appliquer(Matrix.Rotation(math.pi / 2, 4, 'Z'))
            F = faces_monde(); lo, hi = bornes()
            av = [a for (o, i, c, n, a) in F if n.y < -0.9 and c.y < lo.y + 2.0]
            plat = max(av) / max(sum(av), 1e-6) if av else 1                       # façade à balcons = beaucoup de petites faces
            if best is None or plat < best[0]: best = (plat, k)
        appliquer(Matrix.Rotation(math.pi / 2 * ((best[1] + 1) % 4), 4, 'Z'))
        appliquer(Matrix.Rotation(math.pi, 4, 'Z')); F = faces_monde()          # (contrôle app_cotes.jpg : les balcons étaient à l'arrière)
        lo, hi = bornes(); yf = lo.y + 0.6
    else:
        av = [(c.y, a) for (o, i, c, n, a) in F if n.y < -0.9 and a > 0.3]
        ys = np.array(av); yf = float(np.average(ys[:, 0], weights=ys[:, 1])) if len(ys) else bornes()[0].y
        if nom.startswith('rose_'): yf = 0.0
    lo, hi = bornes(); appliquer(Matrix.Translation(Vector((-lo.x, -yf, -lo.z))))
    lo, hi = bornes()
    if nom in ('maison', 'facade_mixte'):                                        # (2026-11-25, « il faut fermer ces côtés ») :
        # enveloppe en escalier derrière la façade (bandes de 1 m, hauteur = 95e centile du modèle dans la bande) : bouche les
        # trous des côtés / de l'arrière / des toits du maillage allégé ; ses murs reçoivent l'enduit des planches plus bas
        P_ = np.array([tuple(o.matrix_world @ v.co) for o in meshes() for v in o.data.vertices]); W_e, D_e = hi.x, hi.y
        bandes = []
        for x in np.arange(0, W_e, 1.0):
            sel = P_[(P_[:, 0] >= x) & (P_[:, 0] < x + 1.0) & (P_[:, 1] > 0.4 * D_e)]   # partie arrière seulement
            h_ = float(np.percentile(sel[:, 2], 95)) if len(sel) > 20 else (bandes[-1][2] if bandes else 3.0)
            if bandes and abs(bandes[-1][2] - h_) < 0.4: bandes[-1][1] = min(W_e, x + 1.0)
            else: bandes.append([x, min(W_e, x + 1.0), h_])
        me_e = bpy.data.meshes.new('enveloppe'); bm_e = bmesh.new()
        for (x0e, x1e, he) in bandes:
            r_ = bmesh.ops.create_cube(bm_e, size=1.0); a0 = max(0.03, x0e); a1 = min(W_e - 0.03, x1e)
            y0e = 0.4 * D_e
            for v in r_['verts']: v.co = Vector(((a0 + a1) / 2 + v.co.x * (a1 - a0), (y0e + D_e - 0.03) / 2 + v.co.y * (D_e - 0.03 - y0e), (he - 0.05) / 2 + v.co.z * (he - 0.05)))
        uv_e = bm_e.loops.layers.uv.new()
        for f_ in bm_e.faces:                                                    # enduit sur les faces verticales (UV en mètres), toit dessus
            f_.material_index = 0 if abs(f_.normal.z) > 0.5 else 1
            for l in f_.loops:
                c_ = l.vert.co; l[uv_e].uv = ((c_.x + c_.y) / 4, c_.z / 4) if abs(f_.normal.z) < 0.5 else (c_.x / 4, c_.y / 4)
        bm_e.to_mesh(me_e); bm_e.free(); m_t = bpy.data.materials.new('toit_enveloppe'); m_t.use_nodes = True
        m_t.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.36, 0.33, 0.29, 1); me_e.materials.append(m_t)
        m_m = bpy.data.materials.new('enduit_enveloppe'); m_m.use_nodes = True; t_ = m_m.node_tree.nodes.new('ShaderNodeTexImage')
        t_.image = bpy.data.images.load(R + 'assets/zone24/base_agentic/enduit_beige.jpg')
        m_m.node_tree.links.new(t_.outputs['Color'], m_m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); me_e.materials.append(m_m)
        o_e = bpy.data.objects.new('enveloppe', me_e); bpy.context.collection.objects.link(o_e); bpy.context.view_layer.update()
        print('  enveloppe', nom, len(bandes), 'bandes')
    # pignons et arrière en enduit rose
    # (2026-11-25, « les côtés des immeubles comme cette dernière image ») : pignons et arrière en ENDUIT USÉ pris dans les
    # planches de l'utilisateur (tools/immeubles_residence_v6/cotes.py) ; les 6 immeubles ont leurs propres côtés / arrière,
    # les autres modules un côté et un arrière tirés au sort parmi ceux des planches (sans les soubassements rosés de 974a).
    # Une image par mur, étirée (u : façade -> arrière, bord « façade » de l'image côté rue ; v : sol -> haut du mur).
    CJ = json.load(open(R + 'assets/immeubles_residence_v6/cotes/cotes.json'))
    POOL_C = ['14f6_g', '9fd5_d', 'atlas_d', 'atlas_g', 'bbc_g', '9fd5_g']; POOL_A = ['9fd5_arriere', 'atlas_arriere', 'bbc_arriere', '14f6_arriere']
    if nom.startswith('v7_'):
        b_ = nom.split('_')[1]; own = b_ if b_ in ('9fd5', 'atlas', '974a', 'bbc', '14f6') else 'bbc'
        tg, ta = own + '_g', own + '_arriere'; td = own + '_d' if own + '_d' in CJ else tg
    else:
        h_ = sum(ord(ch) for ch in nom); tg, td, ta = POOL_C[h_ % 6], POOL_C[(h_ + 3) % 6], POOL_A[h_ % 4]
    mats_c = {}; ASP = {k: v['taille'][0] / v['taille'][1] for k, v in CJ.items()}
    def mat_cote(tn):
        if tn not in mats_c:
            m = bpy.data.materials.new('cote_' + tn); m.use_nodes = True
            t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(R + 'assets/immeubles_residence_v6/cotes/%s.jpg' % tn)
            t.extension = 'REPEAT'; m.node_tree.links.new(t.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
            m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.92; mats_c[tn] = m
        return mats_c[tn]
    W_, D_ = hi.x, hi.y
    # hauteur du mur : haut des grandes faces latérales en limite du module (sans édicule ni accessoires)
    hz = [0.0]
    for o in meshes():
        mw = o.matrix_world; R3 = mw.to_3x3()
        for p in o.data.polygons:
            n = (R3 @ p.normal).normalized(); c = mw @ p.center
            if p.area * (R3.determinant() ** (2 / 3)) > 0.4 and ((abs(n.x) > 0.85 and (c.x < 0.6 or c.x > W_ - 0.6)) or (n.y > 0.85 and c.y > D_ - 0.6)):
                hz += [(mw @ o.data.vertices[v].co).z for v in p.vertices]
    H_mur = max(3.0, np.percentile(hz, 98))
    n_rose = 0
    # (2026-11-25, « sur la droite / gauche de quelques bâtiments la couleur n'est pas uniforme ») : le modèle de base est déjà
    # entièrement texturé (base_agentic.py) ; les côtés des planches n'y prenaient qu'une partie des triangles (coupure en
    # diagonale) -> pas de côtés de planche sur base_*
    for o in (meshes() if not nom.startswith('base_') else []):
        me = o.data; names = [m.name if m else '' for m in me.materials]
        for tn in (tg, td, ta):
            if 'cote_' + tn not in names: me.materials.append(mat_cote(tn)); names.append('cote_' + tn)
        bm = bmesh.new(); bm.from_mesh(me); uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new(); mw = o.matrix_world; R3 = mw.to_3x3()
        for f in bm.faces:
            n = (R3 @ f.normal).normalized(); c = mw @ f.calc_center_median(); a = f.calc_area() * (R3.determinant() ** (2 / 3))
            bord = (abs(n.x) > 0.85 and (c.x < 0.6 or c.x > W_ - 0.6)) or (n.y > 0.85 and c.y > D_ - 0.6)   # mur en limite du module
            if (a < (0.0 if nom in IA else 0.4) and not bord) or c.y < 0.5: continue   # (murs en limite : toutes les faces, même fines)
            if abs(n.x) > 0.85:
                tn = tg if n.x < 0 else td; fr = CJ[tn]['front']
                f.material_index = names.index('cote_' + tn); n_rose += 1
                for l in f.loops:
                    p = mw @ l.vert.co; u = p.y / (H_mur * ASP[tn]); u = u if fr == 0 else 1 - u   # (proportions de l'image : plus d'étirement)
                    l[uvl].uv = (u, min(max(p.z / H_mur, 0.0), 0.999))
            elif n.y > 0.85:
                f.material_index = names.index('cote_' + ta); n_rose += 1
                for l in f.loops:
                    p = mw @ l.vert.co; l[uvl].uv = (1 - p.x / (H_mur * ASP[ta]), min(max(p.z / H_mur, 0.0), 0.999))
        bm.to_mesh(me); bm.free()
    SOL = {'v7_' + b['name'].split('_')[-1]: b['volumes'][0]['z0'] for b in json.load(open(R + 'tools/immeubles_residence_v6/mesures_opencode.json'))}
    cat[nom] = dict(largeur=round(hi.x - lo.x, 2), profondeur=round(hi.y, 2), hauteur=round(hi.z, 2), faces_roses=n_rose,
                    sol=SOL.get(nom, 0.0) + (0.40 if nom == 'v7_6e85' else 0.0), avance=round(min(0.6, max(0.0, -lo.y)), 2))   # (avancée des corniches / balcons, plafonnée : auvents exclus)   # (2026-11-25) hauteur du bas de la façade photo : le placement descend le module d'autant (portes au sol)
    bpy.ops.export_scene.gltf(filepath=OUT + nom + '.glb', export_format='GLB', use_selection=False)
    # (2026-11-25) immeubles d'angle : le côté gauche (x ~ 0) ou droit (x ~ largeur) reçoit la façade photo (même matériau,
    # UV de la face avant recalées par moindres carrés, x -> profondeur 1:1 en miroir) au lieu des briques
    if nom not in IA:
        W_ = hi.x - lo.x; etat = {}
        for o in meshes():
            me = o.data; uv = me.uv_layers.active
            if not uv: continue
            X = []; fm = {}
            for p in me.polygons:
                n = (o.matrix_world.to_3x3() @ p.normal).normalized(); c = o.matrix_world @ p.center
                mn = me.materials[p.material_index].name if me.materials[p.material_index] else ''
                if n.y < -0.9 and c.y < 0.4 and not mn.startswith('cote_') and p.area > 0.3:
                    fm[p.material_index] = fm.get(p.material_index, 0) + p.area
                    for li in p.loop_indices:
                        v = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co; X.append((v.x, v.z, uv.data[li].uv[0], uv.data[li].uv[1]))
            if len(X) < 6: continue
            X = np.array(X); au = np.linalg.lstsq(np.c_[X[:, 0], np.ones(len(X))], X[:, 2], rcond=None)[0]; av = np.linalg.lstsq(np.c_[X[:, 1], np.ones(len(X))], X[:, 3], rcond=None)[0]
            etat[o.name] = (max(fm, key=fm.get), au, av, [tuple(l.uv) for l in uv.data], [p.material_index for p in me.polygons])
        for cote in ('g', 'd'):
            for o in meshes():
                if o.name not in etat: continue
                fi, au, av, uv0, mi0 = etat[o.name]; me = o.data; uv = me.uv_layers.active
                for p in me.polygons:
                    n = (o.matrix_world.to_3x3() @ p.normal).normalized(); c = o.matrix_world @ p.center
                    if p.area < 0.3 or not ((cote == 'g' and n.x < -0.85 and c.x < 0.6) or (cote == 'd' and n.x > 0.85 and c.x > W_ - 0.6)): continue
                    p.material_index = fi
                    for li in p.loop_indices:
                        v = o.matrix_world @ me.vertices[me.loops[li].vertex_index].co
                        xe = v.y if cote == 'g' else W_ - v.y
                        xe = xe % (2 * W_); xe = xe if xe <= W_ else 2 * W_ - xe            # miroir si plus profond que large
                        uv.data[li].uv = (au[0] * xe + au[1], av[0] * v.z + av[1])
            bpy.ops.export_scene.gltf(filepath=OUT + nom + '_angle_' + cote + '.glb', export_format='GLB', use_selection=False)
            cat[nom + '_angle_' + cote] = dict(cat[nom], angle=cote, base=nom)
            for o in meshes():                                                        # retour à l'état sans angle
                if o.name not in etat: continue
                fi, au, av, uv0, mi0 = etat[o.name]; me = o.data
                for p, m_ in zip(me.polygons, mi0): p.material_index = m_
                for l, u in zip(me.uv_layers.active.data, uv0): l.uv = u
    if nom.startswith('v7_'):                                                    # variantes de teinte : photos teintées sur disque
        os.makedirs(R + 'assets/zone24/teintes', exist_ok=True)
        photo = [m for m in bpy.data.materials if m.name.startswith('facade_avant') and m.node_tree]
        orig = {m.name: [x for x in m.node_tree.nodes if x.type == 'TEX_IMAGE'][0].image for m in photo if [x for x in m.node_tree.nodes if x.type == 'TEX_IMAGE']}
        for tn, tc in TEINTES.items():
            for m in photo:
                if m.name not in orig: continue
                im = orig[m.name]; w, h = im.size; a_ = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a_); a_ = a_.reshape(-1, 4)
                a_[:, :3] = np.clip(a_[:, :3] * np.array(tc, np.float32), 0, 1)
                f = R + 'assets/zone24/teintes/%s_%s_%s.png' % (nom, m.name.split('.')[0], tn)
                im2 = bpy.data.images.new('%s_%s' % (m.name, tn), w, h); im2.pixels.foreach_set(a_.ravel()); im2.filepath_raw = f; im2.file_format = 'PNG'; im2.save()
                im3 = bpy.data.images.load(f); [x for x in m.node_tree.nodes if x.type == 'TEX_IMAGE'][0].image = im3
            bpy.ops.export_scene.gltf(filepath=OUT + nom + '_' + tn + '.glb', export_format='GLB', use_selection=False)
            cat[nom + '_' + tn] = dict(cat[nom])
        for m in photo:
            if m.name in orig: [x for x in m.node_tree.nodes if x.type == 'TEX_IMAGE'][0].image = orig[m.name]
    print('MODULE', nom, cat[nom])
json.dump(cat, open(OUT + 'modules.json', 'w'), indent=1)
print('MODULES OK', len(cat))
