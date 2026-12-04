"""Quartier rose (2026-11-24) : rangée de 13 immeubles d'après la planche de l'utilisateur (assets/quartier_rose/source/reference.png).
Façades côté rue = élévation de la planche projetée (facades.jpg, plan.json de prep.py, 12 px = 1 m) ; côtés/arrière enduit de la
couleur de chaque immeuble ; toits plats avec acrotère, édicules, climatiseurs, paraboles, citernes ; stores bordeaux en relief ;
trottoir pavé + bordure, chaussée avec axe en tirets, trottoir d'en face ; ficus (assets/plants/ficus_villa.glb) devant les arbres
de la photo et sur le trottoir d'en face. Repère : façades sur y = 0 tournées vers -Y, rue de x 0 à 106 m.
    blender -b --python tools/quartier_rose/build.py   -> assets/quartier_rose/quartier_rose.glb
v7 (2026-11-25, l'utilisateur : « fais la même chose qu'aux bâtiments ») : build_v7.py, mêmes pièces que
tools/immeubles_residence_v6/affiner_v7.py, toutes texturées par la photo projetée : fenêtres creusées de 30 cm (fond
sombre, montants, appui + linteau saillants, volets à lames si la baie est brune sur la photo, sinon vitre brillante +
petits bois) ; rez-de-chaussée relevé sur la planche (plan.json 'rdc' : portes à cadre + seuil, rideaux nervurés +
glissières + caisson, garages à deux vantaux, vitrines). Chaque immeuble est aussi exporté seul
(assets/quartier_rose/modules/rose_<i>.glb, origine au pied avant gauche, façade vers -Y) pour la zone #24.
    blender -b --python tools/quartier_rose/build_v7.py   -> assets/quartier_rose/quartier_rose_v7.glb + modules
v8 (2026-11-25, « de vraies portes, de vraies fenêtres ») : build_v8.py, baies et rez-de-chaussée en MENUISERIES
MODÉLISÉES (tools/menuiseries/menuiseries.py), couleur relevée sur la planche.
    blender -b --python tools/quartier_rose/build_v8.py   -> assets/quartier_rose/quartier_rose_v8.glb + modules"""
import bpy, bmesh, json, math, random, os, sys
sys.path.insert(0, 'C:/dev/game/tools/menuiseries'); import menuiseries as mn
import numpy as np
from mathutils import Vector, Matrix
R = 'C:/dev/game/'
P = json.load(open(R + 'tools/quartier_rose/plan.json'))
PX, SOL, (CX0, CY0, CX1, CY1), XR = P['px_m'], P['sol'], P['crop'], P['x_ref']
bpy.ops.wm.read_factory_settings(use_empty=True)
rnd = random.Random(7)

def mat(nom, rgb=None, img=None, rough=0.9):
    m = bpy.data.materials.new(nom); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    if img:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(R + img)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    else:
        b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in rgb], 1)
    return m

M_FAC = mat('facades_photo', img='assets/quartier_rose/facades.jpg', rough=0.85)
M_TOIT = mat('toit_beton', (168, 160, 150)); M_STORE = mat('store_bordeaux', (110, 38, 48), rough=0.7)
M_CLIM = mat('climatiseur', (225, 225, 220), rough=0.5); M_PARAB = mat('parabole', (235, 235, 235), rough=0.4)
M_CIT = mat('citerne', (60, 60, 62), rough=0.6); M_METAL = mat('metal', (90, 90, 90), rough=0.5)
M_PAVE = mat('trottoir_pave', img='assets/quartier_rose/pave.png'); M_BORD = mat('bordure', (190, 188, 182))
M_ASPH = mat('asphalte', (62, 62, 64), rough=0.95); M_LIGNE = mat('marquage', (235, 235, 230), rough=0.6)
M_FOSSE = mat('fosse_arbre', (70, 58, 46))

def uv_facade(x, z):  # point de façade (m) -> UV dans facades.jpg
    px, py = XR + x * PX, SOL - z * PX
    return ((px - CX0) / (CX1 - CX0), 1 - (py - CY0) / (CY1 - CY0))

def boite(nom, x0, x1, y0, y1, z0, z1, m_autres, m_avant=None, uv_m=None):
    """Pavé ; face avant (-Y) en m_avant projetée sur la photo, les autres en m_autres (UV en mètres si uv_m)."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new()
    v = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    F = [(0, 4, 5, 1), (2, 3, 7, 6), (0, 1, 3, 2), (4, 6, 7, 5), (1, 5, 7, 3), (0, 2, 6, 4)]  # avant(-Y), arrière, -X, +X, haut, bas
    mats = [m_avant or m_autres, m_autres]; me.materials.append(mats[0])
    if m_avant: me.materials.append(m_autres)
    uv = bm.loops.layers.uv.new()
    for k, f in enumerate(F):
        fa = bm.faces.new([v[i] for i in f]); avant = k == 0 and m_avant is not None
        fa.material_index = 0 if (avant or not m_avant) else 1
        n = fa.normal
        for l in fa.loops:
            c = l.vert.co
            if avant: l[uv].uv = uv_facade(c.x, c.z)
            else:
                s = uv_m or 1.0
                l[uv].uv = ((c.x if abs(n.x) < 0.5 else c.y) / s, (c.z if abs(n.z) < 0.5 else c.y) / s)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); return o

def cylindre(nom, x, y, z, r, h, m, n=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=n, radius=r, depth=h, location=(x, y, z + h / 2)); o = bpy.context.object
    o.name = nom; o.data.materials.append(m); return o

# --- v7 : pièces de baie texturées par la photo (2026-11-25) ---
M_SOMBRE = mat('fond_sombre', (6, 5, 5), rough=0.95)
M_VITRE = M_FAC.copy(); M_VITRE.name = 'facades_photo_vitre'; M_VITRE.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.06
_im = [n for n in M_FAC.node_tree.nodes if n.type == 'TEX_IMAGE'][0].image; _W, _H = _im.size
_PX = np.empty(_W * _H * 4, np.float32); _im.pixels.foreach_get(_PX); _PX = _PX.reshape(_H, _W, 4)

def couleur_baie(x0, x1, z0, z1):
    u0, v0 = uv_facade(x0, z0); u1, v1 = uv_facade(x1, z1)
    a = _PX[int(min(v0, v1) * _H):int(max(v0, v1) * _H) + 1, int(u0 * _W):int(u1 * _W) + 1, :3]
    return a.reshape(-1, 3).mean(0)

def volet(x0, x1, z0, z1):
    r, g, b = couleur_baie(x0, x1, z0, z1); return r > g * 1.12 and r > b * 1.25 and (r + g + b) / 3 < 0.5

def pieces(nom, lots):
    """lots = [(liste de boîtes (x0,x1,y0,y1,z0,z1,rot_x), matériau)] -> un objet ; photo projetée sur M_FAC / M_VITRE."""
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); mats = []
    for bx, m in lots:
        if m not in mats: mats.append(m)
        for (a0, a1, b0, b1, c0, c1, rx) in bx:
            r = bmesh.ops.create_cube(bm, size=1.0); c = Vector(((a0 + a1) / 2, (b0 + b1) / 2, (c0 + c1) / 2)); M = Matrix.Rotation(rx, 3, 'X')
            for v in r['verts']: v.co = c + M @ Vector((v.co.x * abs(a1 - a0), v.co.y * abs(b1 - b0), v.co.z * abs(c1 - c0)))
            for f in {f for v in r['verts'] for f in v.link_faces}:
                f.material_index = mats.index(m)
                for l in f.loops:
                    l[uvl].uv = uv_facade(l.vert.co.x, l.vert.co.z) if m in (M_FAC, M_VITRE) else (l.vert.co.x / 2 + l.vert.co.y / 2, l.vert.co.z / 2)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o); return o

def details_fenetre(x0, x1, z0, z1, ya):
    e = lambda d: ya - d                                                   # d > 0 : devant la façade (vers -Y)
    L = [([(x0 - 0.01, x1 + 0.01, e(-0.29), e(-0.30), z0, z1, 0)], M_SOMBRE)]
    L.append(([(x0, x0 + 0.06, e(-0.04), e(-0.12), z0, z1, 0), (x1 - 0.06, x1, e(-0.04), e(-0.12), z0, z1, 0), (x0, x1, e(-0.04), e(-0.12), z1 - 0.06, z1, 0),
               (x0 - 0.12, x1 + 0.12, e(0.22), e(-0.02), z0 - 0.09, z0, 0), (x0 - 0.12, x1 + 0.12, e(0.22), e(-0.02), z1, z1 + 0.09, 0)], M_FAC))
    if volet(x0, x1, z0, z1):
        for (a, b) in ((x0 + 0.06, (x0 + x1) / 2), ((x0 + x1) / 2, x1 - 0.06)):
            if b - a < 0.08: continue
            bx = [(a, a + 0.045, e(-0.08), e(-0.12), z0 + 0.02, z1 - 0.06, 0), (b - 0.045, b, e(-0.08), e(-0.12), z0 + 0.02, z1 - 0.06, 0),
                  (a, b, e(-0.08), e(-0.12), z1 - 0.11, z1 - 0.06, 0), (a, b, e(-0.08), e(-0.12), z0 + 0.02, z0 + 0.07, 0)]
            n = max(3, int((z1 - z0 - 0.2) / 0.065))
            for j in range(n):
                zc = z0 + 0.09 + j * (z1 - z0 - 0.22) / max(1, n - 1)
                bx.append((a + 0.04, b - 0.04, e(-0.085), e(-0.115), zc - 0.022, zc + 0.022, math.radians(35)))
            L.append((bx, M_FAC))
    else:
        L.append(([(x0 + 0.06, x1 - 0.06, e(-0.16), e(-0.17), z0 + 0.04, z1 - 0.06, 0)], M_VITRE))
        zz = z0 + (z1 - z0) * 0.62; xm = (x0 + x1) / 2
        L.append(([(xm - 0.025, xm + 0.025, e(-0.13), e(-0.16), z0 + 0.04, z1 - 0.06, 0), (x0 + 0.06, x1 - 0.06, e(-0.13), e(-0.16), zz - 0.02, zz + 0.02, 0)], M_FAC))
    return L

def details_rdc(k, x0, x1, z0, z1):
    e = lambda d: -d; L = []
    if k in ('door', 'garage'):
        bx = [(x0, x1, e(-0.14), e(-0.15), z0, z1, 0), (x0, x0 + 0.09, e(-0.11), e(-0.14), z0, z1, 0), (x1 - 0.09, x1, e(-0.11), e(-0.14), z0, z1, 0),
              (x0, x1, e(-0.11), e(-0.14), z1 - 0.12, z1, 0), (x0, x1, e(-0.11), e(-0.14), z0, z0 + 0.16, 0),
              (x0, x1, e(-0.11), e(-0.14), (z0 + z1) / 2 - 0.05, (z0 + z1) / 2 + 0.05, 0),
              (x0 - 0.10, x1 + 0.10, e(0.18), e(-0.15), z0 - 0.02, z0 + 0.10, 0), (x0 - 0.10, x1 + 0.10, e(0.12), e(-0.02), z1, z1 + 0.10, 0)]
        if k == 'garage': bx.append(((x0 + x1) / 2 - 0.05, (x0 + x1) / 2 + 0.05, e(-0.10), e(-0.14), z0, z1, 0))
        L.append((bx, M_FAC))
    elif k == 'rolling':
        n = max(6, int((z1 - z0) / 0.09)); bx = []
        for j in range(n):
            zc = z0 + 0.05 + j * (z1 - z0 - 0.1) / (n - 1); bx.append((x0 + 0.06, x1 - 0.06, e(-0.03), e(-0.05), zc - 0.015, zc + 0.015, 0))
        bx += [(x0, x0 + 0.07, e(0.05), e(-0.05), z0, z1, 0), (x1 - 0.07, x1, e(0.05), e(-0.05), z0, z1, 0), (x0 - 0.05, x1 + 0.05, e(0.22), e(-0.02), z1, z1 + 0.34, 0)]
        L.append((bx, M_FAC))
    elif k == 'vitrine':
        L.append(([(x0 + 0.06, x1 - 0.06, e(-0.20), e(-0.21), z0 + 0.12, z1 - 0.06, 0)], M_VITRE))
        L.append(([(x0, x0 + 0.07, e(-0.12), e(-0.20), z0, z1, 0), (x1 - 0.07, x1, e(-0.12), e(-0.20), z0, z1, 0),
                   ((x0 + x1) / 2 - 0.03, (x0 + x1) / 2 + 0.03, e(-0.14), e(-0.20), z0, z1, 0), (x0, x1, e(-0.12), e(-0.20), z0, z0 + 0.12, 0),
                   (x0 - 0.10, x1 + 0.10, e(0.18), e(-0.20), z0 - 0.02, z0 + 0.10, 0)], M_FAC))
    return L

PRDC = {'door': 0.15, 'garage': 0.15, 'rolling': 0.05, 'vitrine': 0.21}

M_APPUI = mat('appui_clair', (225, 220, 210)); M_LAMP = mat('lampadaire', (70, 72, 75), rough=0.4)
M_LUM = mat('lanterne', (240, 236, 220), rough=0.3)
ENCORB = {1: 0.8, 2: 0.8}                                                # avancées des étages (immeubles roses), m
Z_RDC, PROF = 4.3, 0.18                                                  # haut du rez-de-chaussée, profondeur des tableaux

def retexturer(o, m_e):
    """Après les découpes : faces tournées vers la rue = photo, le reste (tableaux, côtés, dessous) = enduit."""
    me = o.data; mats = [m.name for m in me.materials]
    for m in (M_FAC, m_e):
        if m.name not in mats: me.materials.append(m); mats.append(m.name)
    i_f, i_e = mats.index(M_FAC.name), mats.index(m_e.name)
    bm = bmesh.new(); bm.from_mesh(me); uv = bm.loops.layers.uv.active or bm.loops.layers.uv.new()
    for f in bm.faces:
        n = f.normal
        if n.y < -0.9:
            f.material_index = i_f
            for l in f.loops: l[uv].uv = uv_facade(l.vert.co.x, l.vert.co.z)
        else:
            f.material_index = i_e
            for l in f.loops:
                c = l.vert.co; l[uv].uv = ((c.x if abs(n.x) < 0.5 else c.y) / 3, (c.z if abs(n.z) < 0.5 else c.y) / 3)
    bm.to_mesh(me); bm.free()

def creuser(o, trous):
    if not trous: return
    me = bpy.data.meshes.new('trous'); bm = bmesh.new()
    for (x0, x1, y0, y1, z0, z1) in trous:
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r['verts']:
            v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), (y0 + y1) / 2 + v.co.y * (y1 - y0), (z0 + z1) / 2 + v.co.z * (z1 - z0)))
    bm.to_mesh(me); bm.free(); c = bpy.data.objects.new('trous', me); bpy.context.collection.objects.link(c)
    md = o.modifiers.new('trous', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.object = c; md.solver = 'EXACT'
    bpy.context.view_layer.objects.active = o; bpy.ops.object.modifier_apply(modifier='trous'); bpy.data.objects.remove(c)

# --- immeubles ---
for b in P['immeubles']:
    i, x0, x1, h = b['i'], b['x0'], b['x1'], b['h']
    D = 12.0 + (i * 1.7) % 4; ac = 0.9; ya = -ENCORB.get(i, 0.0)          # profondeur 12..16 m, acrotère 0,9 m
    M_E = mat('enduit_%02d' % i, b['couleur']); M_B = mat('bandeau_%02d' % i, [int(c * 0.86) for c in b['couleur']])
    rdc = boite('rdc_%02d' % i, x0, x1, 0, D, 0, Z_RDC, M_E, M_FAC, uv_m=3.0)
    rd = [r for r in P.get('rdc', []) if r[0] == i]
    creuser(rdc, [(r[2], r[3], -0.06, PRDC[r[1]], r[4] - 0.01, r[5]) for r in rd])
    haut = boite('immeuble_%02d' % i, x0, x1, ya, D, Z_RDC, h - ac, M_E, M_FAC, uv_m=3.0)
    fen = [f for f in P['fenetres'] if f[0] == i]
    creuser(haut, [(f[1], f[2], ya - 0.05, ya + 0.30, f[3], f[4]) for f in fen if f[3] > Z_RDC + 0.1])
    retexturer(rdc, M_E); retexturer(haut, M_E)
    A = mn.Atelier('baies_%02d' % i)
    for f in fen:
        if f[3] > Z_RDC + 0.1:
            c = tuple(float(v) for v in couleur_baie(f[1], f[2], f[3], f[4]))
            mn.fenetre(A, f[1], f[2], f[3], f[4], (lambda d, ya=ya: ya - d), -1, etat='closed' if volet(f[1], f[2], f[3], f[4]) else 'glass', c_volet=c)
    for r in rd:
        k, x0, x1, z0, z1 = r[1], r[2], r[3], r[4], r[5]; c = tuple(float(v) for v in couleur_baie(x0, x1, z0 + 0.3, z1 - 0.2)); e_ = (lambda d: -d)
        if k == 'door': mn.porte(A, x0, x1, z0, z1, e_, -1, matiere='bois' if mn.est_bois(c) else 'metal', c=c)
        elif k == 'garage': mn.porte(A, x0, x1, z0, z1, e_, -1, matiere='metal', c=c)
        elif k == 'rolling': mn.rideau(A, x0, x1, z0, z1, e_, -1, c=c)
        elif k == 'vitrine': mn.vitrine(A, x0, x1, z0, z1, e_, -1)
    A.fin()
    boite('bandeau_%02d' % i, x0, x1, ya - 0.12, ya, Z_RDC - 0.1, Z_RDC + 0.12, M_B, uv_m=3.0)
    boite('acrotere_av_%02d' % i, x0, x1, ya, ya + 0.2, h - ac, h, M_E, M_FAC, uv_m=3.0)
    boite('couvertine_%02d' % i, x0, x1, ya - 0.05, D, h, h + 0.05, M_B, uv_m=3.0)
    boite('acrotere_ar_%02d' % i, x0, x1, D - 0.2, D, h - ac, h, M_E, uv_m=3.0)
    boite('acrotere_g_%02d' % i, x0, x0 + 0.2, ya + 0.2, D - 0.2, h - ac, h, M_E, uv_m=3.0)
    boite('acrotere_d_%02d' % i, x1 - 0.2, x1, ya + 0.2, D - 0.2, h - ac, h, M_E, uv_m=3.0)
    boite('toit_%02d' % i, x0 + 0.2, x1 - 0.2, ya + 0.2, D - 0.2, h - ac, h - ac + 0.05, M_TOIT, uv_m=2.0)
    zt = h - ac + 0.05; W = x1 - x0
    if W > 5:                                                            # édicule d'escalier
        ex = x0 + W * rnd.uniform(0.3, 0.6)
        boite('edicule_%02d' % i, ex, ex + 2.8, D * 0.45, D * 0.45 + 3.2, zt, zt + max(2.4, b['edicule'] + 1.5), M_E, uv_m=3.0)
    for k in range(max(1, int(W / 3))):                                  # climatiseurs
        cx, cy = rnd.uniform(x0 + 0.8, x1 - 1.6), rnd.uniform(1.0, D - 1.5)
        boite('clim_%02d_%d' % (i, k), cx, cx + 0.85, cy, cy + 0.35, zt, zt + 0.6, M_CLIM)
    for k in range(rnd.randint(1, 3)):                                   # paraboles sur mât
        cx, cy = rnd.uniform(x0 + 0.8, x1 - 0.8), rnd.uniform(0.8, 3.0)
        cylindre('mat_%02d_%d' % (i, k), cx, cy, zt, 0.03, 1.1, M_METAL, 6)
        d = cylindre('parabole_%02d_%d' % (i, k), cx, cy - 0.1, zt + 1.0, 0.45, 0.06, M_PARAB, 14)
        d.rotation_euler = (math.radians(70), 0, math.radians(rnd.uniform(-30, 30)))
    if rnd.random() < 0.6:                                               # citerne
        cylindre('citerne_%02d' % i, rnd.uniform(x0 + 1, x1 - 1), D - 1.5, zt, 0.6, 1.3, M_CIT)

# --- stores (2026-11-25, « corrige ce faux bâche ») : vraies bâches modélisées aux places mesurées sur la planche (la bâche
# peinte à plat sur la photo est repeinte en enduit par nettoyer_arbres.py) : coffre, toile bombée en lés (texture
# toile_store.jpg, couleur relevée sur la photo), lambrequin festonné avec liseré crème, joues, bras et barre de charge
M_TOILE = mat('toile_store', img='assets/quartier_rose/toile_store.jpg', rough=0.8)
M_LISERE = mat('liseré_store', (232, 224, 208), rough=0.7); M_FER = mat('fer_store', (48, 48, 52), rough=0.45)
def store_banne(nom, a, c, zh=3.95, L=1.15, chute=0.8, lamb=0.28):
    me = bpy.data.meshes.new(nom); bm = bmesh.new(); uv = bm.loops.layers.uv.new()
    me.materials.append(M_TOILE); me.materials.append(M_LISERE); me.materials.append(M_FER)
    def face(pts, uvs, mi):
        f = bm.faces.new([bm.verts.new(p) for p in pts]); f.material_index = mi
        for l, t in zip(f.loops, uvs): l[uv].uv = t
    NS = 8; prof = []                                                    # toile : profil bombé (léger ventre vers le bas)
    for t in [k / NS for k in range(NS + 1)]:
        prof.append((-L * t, zh - chute * t - 0.05 * math.sin(math.pi * t)))
    s_ = [0.0]
    for (y0, z0), (y1, z1) in zip(prof, prof[1:]): s_.append(s_[-1] + math.hypot(y1 - y0, z1 - z0))
    for k in range(NS):
        (y0, z0), (y1, z1) = prof[k], prof[k + 1]
        face([(a, y0, z0), (a, y1, z1), (c, y1, z1), (c, y0, z0)], [(0, s_[k] / 2), (0, s_[k + 1] / 2), ((c - a) / 2, s_[k + 1] / 2), ((c - a) / 2, s_[k] / 2)], 0)
        face([(a, y0, z0 - 0.012), (c, y0, z0 - 0.012), (c, y1, z1 - 0.012), (a, y1, z1 - 0.012)], [(0, 0), (1, 0), (1, 0.1), (0, 0.1)], 0)   # dessous
    yf, zf = prof[-1]; n = max(2, round((c - a) / 0.26)); dx = (c - a) / n
    for j in range(n):                                                   # lambrequin : festons (demi-ovales) + liseré
        xs = [a + dx * (j + q / 6) for q in range(7)]
        for q in range(6):
            xa, xc = xs[q], xs[q + 1]
            za = zf - lamb - 0.07 * math.sin(math.pi * q / 6); zc = zf - lamb - 0.07 * math.sin(math.pi * (q + 1) / 6)
            face([(xa, yf - 0.004, zf), (xa, yf - 0.004, za + 0.03), (xc, yf - 0.004, zc + 0.03), (xc, yf - 0.004, zf)],
                 [((xa - a) / 2, 0.6), ((xa - a) / 2, 0.6 + (zf - za) / 2), ((xc - a) / 2, 0.6 + (zf - zc) / 2), ((xc - a) / 2, 0.6)], 0)
            face([(xa, yf - 0.007, za + 0.035), (xa, yf - 0.007, za), (xc, yf - 0.007, zc), (xc, yf - 0.007, zc + 0.035)], [(0, 0)] * 4, 1)
            face([(xa, yf + 0.002, zf), (xc, yf + 0.002, zf), (xc, yf + 0.002, zc), (xa, yf + 0.002, za)], [(0.2, 0.2)] * 4, 0)   # envers
    for x_, sg in ((a, -1), (c, 1)):                                     # joues triangulaires
        face([(x_, 0, zh), (x_, yf, zf), (x_, yf, zf - lamb)] if sg < 0 else [(x_, 0, zh), (x_, yf, zf - lamb), (x_, yf, zf)], [(0, 0), (0.5, 0.4), (0.5, 0.55)], 0)
    def barre(p0, p1, r, mi=2):                                          # tube carré
        v = Vector(p1) - Vector(p0); w = v.cross(Vector((0, 0, 1)) if abs(v.z) < 0.9 * v.length else Vector((1, 0, 0))).normalized() * r
        u2 = v.cross(w).normalized() * r; P0, P1 = Vector(p0), Vector(p1)
        cs = [w + u2, w - u2, -w - u2, -w + u2]
        for k in range(4):
            face([P0 + cs[k], P1 + cs[k], P1 + cs[(k + 1) % 4], P0 + cs[(k + 1) % 4]], [(0, 0)] * 4, mi)
    barre((a, yf - 0.02, zf - 0.02), (c, yf - 0.02, zf - 0.02), 0.022)    # barre de charge
    for xb_ in [a + 0.25, c - 0.25] + ([0.5 * (a + c)] if c - a > 4 else []):
        barre((xb_, -0.03, zh - chute - 0.45), (xb_, yf + 0.06, zf - 0.03), 0.014)   # bras
    for p in [(a - 0.02, 0, zh - 0.02), (c + 0.02, 0, zh + 0.14)]: pass
    face([(a - 0.03, -0.16, zh + 0.12), (c + 0.03, -0.16, zh + 0.12), (c + 0.03, 0, zh + 0.12), (a - 0.03, 0, zh + 0.12)], [(0, 0)] * 4, 2)   # coffre
    face([(a - 0.03, -0.16, zh - 0.02), (a - 0.03, -0.16, zh + 0.12), (a - 0.03, 0, zh + 0.12), (a - 0.03, 0, zh - 0.02)][::-1], [(0, 0)] * 4, 2)
    face([(c + 0.03, -0.16, zh - 0.02), (c + 0.03, -0.16, zh + 0.12), (c + 0.03, 0, zh + 0.12), (c + 0.03, 0, zh - 0.02)], [(0, 0)] * 4, 2)
    face([(a - 0.03, -0.16, zh - 0.02), (c + 0.03, -0.16, zh - 0.02), (c + 0.03, -0.16, zh + 0.12), (a - 0.03, -0.16, zh + 0.12)][::-1], [(0, 0)] * 4, 2)
    bm.normal_update(); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(o)
    for f in me.polygons: f.use_smooth = False
    return o
_vus = {}
for (a_, c_) in json.load(open(R + 'tools/quartier_rose/stores.json'))['stores']:
    i_ = next(b['i'] for b in P['immeubles'] if b['x0'] <= (a_ + c_) / 2 < b['x1']); k_ = _vus.get(i_, 0); _vus[i_] = k_ + 1
    store_banne('store_%02d' % i_ + ('_%d' % k_ if k_ else ''), a_, c_)

# --- rue ---
XA, XB = -2.0, 131.0
boite('trottoir', XA, XB, -4.0, 0.0, 0, 0.15, M_PAVE, uv_m=1.0)
boite('bordure', XA, XB, -4.2, -4.0, 0, 0.17, M_BORD, uv_m=1.0)
boite('chaussee', XA, XB, -13.4, -4.2, -0.02, 0.0, M_ASPH, uv_m=4.0)
boite('bordure_face', XA, XB, -13.6, -13.4, 0, 0.17, M_BORD, uv_m=1.0)
boite('trottoir_face', XA, XB, -17.2, -13.6, 0, 0.15, M_PAVE, uv_m=1.0)
x = XA + 1
while x < XB - 3:                                                        # axe en tirets 3 m / 6 m
    boite('tiret_%d' % int(x), x, x + 3, -8.88, -8.72, 0.0, 0.005, M_LIGNE); x += 9

# --- lampadaires (côté immeubles, entre les arbres) ---
for n, lx in enumerate([12, 33, 60, 77, 96]):
    cylindre('lampadaire_mat_%d' % n, lx, -3.6, 0.15, 0.07, 7.0, M_LAMP, 8)
    boite('lampadaire_bras_%d' % n, lx - 0.04, lx + 0.04, -5.0, -3.6, 6.95, 7.05, M_LAMP)
    boite('lampadaire_tete_%d' % n, lx - 0.18, lx + 0.18, -5.5, -4.9, 6.8, 7.0, M_LUM)

# --- arbres : ficus devant les arbres de la photo + trottoir d'en face ---
avant = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=R + 'assets/plants/ficus_villa.glb')
nouv = [o for o in set(bpy.data.objects) - avant]; racine = [o for o in nouv if o.parent is None]
bpy.context.view_layer.update()
zs = [(o.matrix_world @ Vector(c)).z for o in nouv if o.type == 'MESH' for c in o.bound_box]
k_arbre = 5.5 / (max(zs) - min(zs))
for o in racine: o.scale = [s * k_arbre for s in o.scale]
pos = [((px - XR) / PX, -2.2) for px in P['arbres_px']] + [(x, -15.2) for x in range(4, 128, 11)] + [(112.0, -2.2), (124.0, -2.2)]
for n, (ax, ay) in enumerate(pos):
    boite('fosse_%d' % n, ax - 0.6, ax + 0.6, ay - 0.6, ay + 0.6, 0.15, 0.16, M_FOSSE)
    if n == 0:
        for o in racine: o.location = (ax, ay, 0.15)
        continue
    for o in racine:
        c = o.copy(); bpy.context.collection.objects.link(c); c.location = (ax, ay, 0.15)
        for e in o.children_recursive:
            ce = e.copy(); bpy.context.collection.objects.link(ce); ce.parent = c if e.parent == o else ce.parent
# --- bloc de rue de l'utilisateur (moroccan_street_block, allégé : bloc_rue_lite.glb), au bout de la rangée ---
# source : façade vers -X, 1,06 x 0,28 x 0,57 unités -> tourné de 90° (façade vers -Y), échelle 21 (≈ 12 m de haut, 22 m de long)
avant = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=R + 'assets/quartier_rose/bloc_rue_lite.glb')
bloc = [o for o in set(bpy.data.objects) - avant]
pivot = bpy.data.objects.new('bloc_rue_utilisateur', None); bpy.context.collection.objects.link(pivot)
for o in bloc:
    if o.parent is None: o.parent = pivot
pivot.rotation_euler = (0, 0, math.radians(90)); pivot.scale = (21, 21, 21); bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in bloc if o.type == 'MESH' for c in o.bound_box]
mn = Vector([min(p[k] for p in pts) for k in range(3)])
pivot.location = (106.3 - mn.x, -mn.y, -mn.z); bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in bloc if o.type == 'MESH' for c in o.bound_box]
print('BLOC x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f' % tuple(v for k in range(3) for v in (min(p[k] for p in pts), max(p[k] for p in pts))))
M_OCRE = mat('enduit_ocre_bloc', (205, 160, 110))                       # arrière du bloc prolongé (le modèle n'a que 6 m de profondeur)
boite('bloc_arriere', 106.4, 128.4, 5.9, 14.0, 0, 10.6, M_OCRE, uv_m=3.0)
boite('bloc_arriere_toit', 106.6, 128.2, 6.0, 13.8, 10.6, 10.65, M_TOIT, uv_m=2.0)
print('ARBRES', len(pos), 'echelle %.3f' % k_arbre)
bpy.ops.export_scene.gltf(filepath=R + 'assets/quartier_rose/quartier_rose_v8.glb', export_format='GLB', use_selection=False)
# modules : un immeuble par fichier (objets suffixés _<i> ou _<i>_<k>), origine au pied avant gauche
import re
os.makedirs(R + 'assets/quartier_rose/modules', exist_ok=True); modules = {}
for b in P['immeubles']:
    i = b['i']; objs = [o for o in bpy.data.objects if re.match(r'(rdc|immeuble|acrotere_(av|ar|g|d)|couvertine|toit|edicule|clim|mat|parabole|citerne|baies|bandeau|store)_%02d(_\d+)?$' % i, o.name)]   # préfixes d'immeuble seulement (pas les tirets/fosses de la rue)
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True); o.location.x -= b['x0']
    bpy.ops.export_scene.gltf(filepath=R + 'assets/quartier_rose/modules/rose_%02d.glb' % i, export_format='GLB', use_selection=True)
    for o in objs: o.location.x += b['x0']
    modules['rose_%02d' % i] = dict(largeur=round(b['x1'] - b['x0'], 2), hauteur=round(b['h'], 2), profondeur=round(12.0 + (i * 1.7) % 4, 2), objets=len(objs))
json.dump(modules, open(R + 'assets/quartier_rose/modules/modules.json', 'w'), indent=1)
print('MODULES', len(modules))
print('QUARTIER OK')
