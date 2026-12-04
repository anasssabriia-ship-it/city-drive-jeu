"""Affinage du quartier populaire (zone #24), 2026-12-02 — partie GÉOMÉTRIE (Blender).
    blender -b --python tools/zone24_affine/affiner.py -- <config.json> <dossier sortie> <glb> [<glb> ...]
Pour chaque glb (module de base ou variante) :
  1. textures retouchées (facades.py) à la place des anciennes (mêmes noms d'images) ; roses : UV de la façade
     recalées sur la découpe propre au module ;
  2. menuiseries : UV sur l'atlas « kit » du module ; portes / rideaux / vitrines du rez-de-chaussée = photos nettes
     vieillies (P20), le reste = case de matière salie (couleur d'origine). Matériaux gardés (noms), facteur blanc ;
  3. toit : vraies paraboles 3D (les demi-sphères des roses remplacées, mêmes noms de nœuds), antenne râteau,
     chauffe-eau, fil à linge ;
  4. façade : linge (plans alpha) sous une partie des fenêtres, grilles de fer forgé sur une partie des fenêtres basses ;
  5. export glb (mêmes nœuds d'origine, nouveaux nœuds suffixés _aff)."""
import bpy, bmesh, sys, os, json, math, hashlib
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; CFG = json.load(open(a[0])); OUT = a[1]; os.makedirs(OUT, exist_ok=True)
MENUIS = ('menuiseries', 'baies')
PORTES_AJOUTEES = {'v7_14f6': [('facade_avant_A', 522, 1006, 'facade_avant_B', 38, 640, 568, 439, 1024, 'porte_bois')],
                   'v7_atlas': [('facade_avant', 592, 976, 'facade_avant', 700, 772, 704, 704, 1024, 'rid_sombre')]}
PARABOLES_FACADE = {'v7_14f6': [('facade_avant_B', 97, 650, 439, 1024)]}


def h01(*k):
    return int(hashlib.md5('|'.join(str(x) for x in k).encode()).hexdigest()[:8], 16) / 0xffffffff


def mat_simple(nom, coul, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(nom) or bpy.data.materials.new(nom); m.use_nodes = True
    b = m.node_tree.nodes.get('Principled BSDF'); b.inputs['Base Color'].default_value = coul + (1,) if len(coul) == 3 else coul
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; return m


def mat_image(nom, chemin, alpha=False):
    m = bpy.data.materials.get(nom) or bpy.data.materials.new(nom); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes.get('Principled BSDF'); t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(chemin, check_existing=True)
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
    if alpha:
        nt.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP' if hasattr(m, 'blend_method') else None
        try: m.surface_render_method = 'DITHERED'
        except Exception: pass
        m.use_backface_culling = False
    return m


def objet(nom, bm, mats):
    me = bpy.data.meshes.new(nom); bm.to_mesh(me); bm.free()
    for m in mats: me.materials.append(m)
    o = bpy.data.objects.new(nom, me); bpy.context.scene.collection.objects.link(o); return o


def boite(bm, c, d, mi=0, rot=None):
    """boîte centrée c, demi-tailles d (Vector), rotation Matrix 3x3 optionnelle."""
    vs = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                p = Vector((sx * d.x, sy * d.y, sz * d.z)); p = (rot @ p) if rot else p; vs.append(bm.verts.new(c + p))
    for f in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        bm.faces.new([vs[i] for i in f]).material_index = mi


def cylindre(bm, p0, p1, r, n=6, mi=0, bouchons=True):
    ax = (p1 - p0); L = ax.length; ax.normalize(); q = ax.to_track_quat('Z', 'Y').to_matrix()
    a0 = [bm.verts.new(p0 + q @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0))) for i in range(n)]
    a1 = [bm.verts.new(p1 + q @ Vector((r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0))) for i in range(n)]
    for i in range(n):
        j = (i + 1) % n; bm.faces.new((a0[i], a0[j], a1[j], a1[i])).material_index = mi
    if bouchons:
        bm.faces.new(a0[::-1]).material_index = mi; bm.faces.new(a1).material_index = mi


def parabole(bm, base, yaw, diam=0.8, mat_disque=0, mat_metal=1, mat_seul=False, avec_mat=True):
    """parabole réelle : disque parabolique (12 x 3), bras, tête LNB, mât ; ~140 triangles. base = pied (sur le toit)."""
    R = diam / 2; f = diam * 0.42; tilt = math.radians(32)
    rot = Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(-tilt, 3, 'X')          # axe du disque : -y basculé vers le haut
    centre = base + Vector((0, 0, (1.05 if avec_mat else 0.0) + R * 0.2))
    n, k = 12, 3; anneaux = [[centre + rot @ Vector((r * math.cos(2 * math.pi * i / n), -(r * r) / (4 * f) * -1 * 0 + (r * r) / (4 * f), r * math.sin(2 * math.pi * i / n)))
                               for i in range(n)] for r in [R * (j + 1) / k for j in range(k)]]
    c = bm.verts.new(centre); prev = None
    for ring in anneaux:
        vs = [bm.verts.new(p) for p in ring]
        for i in range(n):
            j = (i + 1) % n
            fa = bm.faces.new((c, vs[i], vs[j])) if prev is None else bm.faces.new((prev[i], vs[i], vs[j], prev[j])); fa.material_index = mat_disque
        prev = vs
    # bord replié (épaisseur visuelle)
    axe = rot @ Vector((0, -1, 0)); foyer = centre + axe * f
    cylindre(bm, centre + rot @ Vector((0, 0, -R * 0.95)), foyer + rot @ Vector((0, 0, -0.03)), 0.012, 4, mat_metal, False)
    boite(bm, foyer, Vector((0.035, 0.05, 0.035)), mat_metal, rot)
    if avec_mat:
        cylindre(bm, base, centre + axe * -0.05, 0.03, 6, mat_metal)
        boite(bm, base + Vector((0, 0, 0.02)), Vector((0.18, 0.18, 0.02)), mat_metal)


def antenne(bm, base, yaw, mi):
    h = 1.9; cylindre(bm, base, base + Vector((0, 0, h)), 0.02, 5, mi)
    rot = Matrix.Rotation(yaw, 3, 'Z'); top = base + Vector((0, 0, h - 0.1))
    boite(bm, top, Vector((0.55, 0.012, 0.012)), mi, rot)
    for i in range(6):
        x = -0.5 + i * 0.2; L = 0.42 - i * 0.04; boite(bm, top + rot @ Vector((x, 0, 0)), Vector((0.008, L / 2, 0.008)), mi, rot)


def chauffe_eau(bm, base, yaw, mb, mp, mm):
    rot = Matrix.Rotation(yaw, 3, 'Z')
    p0 = base + rot @ Vector((-0.75, 0, 0.75)); p1 = base + rot @ Vector((0.75, 0, 0.75)); cylindre(bm, p0, p1, 0.27, 10, mb)
    for x in (-0.5, 0.5): boite(bm, base + rot @ Vector((x, 0, 0.25)), Vector((0.04, 0.3, 0.25)), mm, rot)
    pr = rot @ Matrix.Rotation(math.radians(35), 3, 'X'); boite(bm, base + rot @ Vector((0, -1.0, 0.55)), Vector((0.95, 0.5, 0.025)), mp, pr)
    for x in (-0.85, 0.85): boite(bm, base + rot @ Vector((x, -1.35, 0.2)), Vector((0.025, 0.025, 0.2)), mm, rot)


def vetement(bm, uvl, haut_centre, w, h, case, yaw=0.0, mi=0):
    """plan vertical (normale -y) suspendu par le haut, UV sur la case de l'atlas accessoires (1024 x 512)."""
    rot = Matrix.Rotation(yaw, 3, 'Z'); x0, y0, x1, y1 = case
    pts = [haut_centre + rot @ Vector((dx, 0, dz)) for dx, dz in ((-w / 2, -h), (w / 2, -h), (w / 2, 0), (-w / 2, 0))]
    uv = [(x0 / 1024, 1 - y1 / 512), (x1 / 1024, 1 - y1 / 512), (x1 / 1024, 1 - y0 / 512), (x0 / 1024, 1 - y0 / 512)]
    f = bm.faces.new([bm.verts.new(p) for p in pts]); f.material_index = mi
    for l, t in zip(f.loops, uv): l[uvl].uv = t


def remplacer_images(E):
    for nom, chemin in E.get('images', {}).items():
        old = bpy.data.images.get(nom)
        if not old: print('  image absente', nom); continue
        old.name = nom + '__ancien'; new = bpy.data.images.load(chemin); new.name = nom
        for m in bpy.data.materials:
            if m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == 'TEX_IMAGE' and n.image == old: n.image = new


def image_du(m):
    if not m or not m.use_nodes: return None
    return next((n.image for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image), None)


def recadrer(E, objs):
    r = E.get('recadrage')
    if not r: return
    u0, u1, v0, v1 = r['u0'], r['u1'], r['v0'], r['v1']; n = 0
    for o in objs:
        uvl = o.data.uv_layers.active
        if not uvl: continue
        for p in o.data.polygons:
            im = image_du(o.material_slots[p.material_index].material) if o.material_slots else None
            if im and im.name == r['image']:
                for li in p.loop_indices:
                    u, v = uvl.data[li].uv; uvl.data[li].uv = ((u - u0) / (u1 - u0), (v - v0) / (v1 - v0)); n += 1
    print('  recadrage', n, 'coins UV')


def groupes(o, tol=0.03):
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world); bm.faces.ensure_lookup_table(); seen = set(); comps = []
    for f0 in bm.faces:
        if f0.index in seen: continue
        st = [f0]; seen.add(f0.index); fs = []
        while st:
            fa = st.pop(); fs.append(fa.index)
            for e in fa.edges:
                for fb in e.link_faces:
                    if fb.index not in seen: seen.add(fb.index); st.append(fb)
        vs = [v.co for i in fs for v in bm.faces[i].verts]
        comps.append(dict(f=fs, mn=Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs))), mx=Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))))
    n = len(comps); par = list(range(n))
    def fd(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    for i in range(n):
        for j in range(i + 1, n):
            A, B = comps[i], comps[j]
            if A['mn'].x <= B['mx'].x + tol and B['mn'].x <= A['mx'].x + tol and A['mn'].z <= B['mx'].z + tol and B['mn'].z <= A['mx'].z + tol:
                par[fd(i)] = fd(j)
    gs = {}
    for i in range(n): gs.setdefault(fd(i), []).append(i)
    out = []
    for ids in gs.values():
        fs = [f for i in ids for f in comps[i]['f']]
        mn = Vector((min(comps[i]['mn'].x for i in ids), min(comps[i]['mn'].y for i in ids), min(comps[i]['mn'].z for i in ids)))
        mx = Vector((max(comps[i]['mx'].x for i in ids), max(comps[i]['mx'].y for i in ids), max(comps[i]['mx'].z for i in ids)))
        out.append(dict(f=fs, mn=mn, mx=mx))
    # aires de face avant par matériau
    for g in out:
        ar = {}
        for i in g['f']:
            f = bm.faces[i]
            if f.normal.y < -0.5:
                m = o.material_slots[f.material_index].material.name if o.material_slots and o.material_slots[f.material_index].material else '?'; ar[m] = ar.get(m, 0) + f.calc_area()
        g['aires'] = ar
    bm.free(); return out


def part(ar, cle):
    t = sum(ar.values()) or 1; return sum(v for k, v in ar.items() if cle in k.lower()) / t


def kit(E, objs, base):
    if 'kit' not in E: return [], []
    cases = E['cases']; img = bpy.data.images.load(E['kit']); img.name = 'kit_' + base
    mens = [o for o in objs if o.name.startswith(MENUIS)]
    if not mens: return [], []
    usage = {}
    for o in objs:
        for s in o.material_slots:
            if s.material: usage.setdefault(s.material.name, set()).add(o.name.startswith(MENUIS))
    texturer = {m for m, u in usage.items() if u == {True} and image_du(bpy.data.materials[m]) is None}
    couleur_orig = {m.name: tuple(m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value) for m in bpy.data.materials if m.use_nodes and m.node_tree.nodes.get('Principled BSDF')}
    for mn in texturer:
        m = bpy.data.materials[mn]; nt = m.node_tree; b = nt.nodes.get('Principled BSDF')
        if not b: continue
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img; nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    fenetres = []; portes = []; marches = []; zb = min(min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in objs)
    for o in mens:
        me = o.data
        uvl = me.uv_layers.active or me.uv_layers.new(name='UVMap')
        gs = groupes(o); M = o.matrix_world
        for g in gs:
            w = g['mx'].x - g['mn'].x; h = g['mx'].z - g['mn'].z; ar = g['aires']; cle = (base, round(g['mn'].x, 1), round(g['mn'].z, 1))
            porte = (g['mn'].z - zb) < 1.45 and h > 1.3 and w > 0.55
            crop = None
            if porte:
                if part(ar, 'rideau') > 0.3:
                    ks = sorted([k for k in ar if 'rideau' in k.lower() and k in bpy.data.materials], key=lambda k: -ar[k])
                    c = couleur_orig.get(ks[0], (0.1, 0.1, 0.1, 1)) if ks else (0.1, 0.1, 0.1, 1)
                    crop = 'rid_brun' if (c[0] > c[2] * 2.2 and c[0] > 0.05) else ('rid_sombre' if max(c[:3]) < 0.035 else ('rid_gris1' if h01(*cle) < 0.5 else 'rid_gris2'))
                elif part(ar, 'verre') > 0.12 and w > 1.3: crop = ['vitrine', 'vitrine2', 'vitrine3', 'vitrine4'][int(h01('vit', *cle) * 4) % 4]
                else:
                    ks = sorted([k for k in ar if 'porte' in k.lower() and k in bpy.data.materials], key=lambda k: -ar[k])
                    c = couleur_orig.get(ks[0], (0.02, 0.02, 0.02, 1)) if ks else (0.02, 0.02, 0.02, 1)
                    if w > 1.5: crop = ['porte_bleue2', 'rid_gris2', 'rid_brun', 'porte_bleue2', 'rid_gris1'][int(h01('large', *cle) * 5) % 5]
                    elif c[0] > c[2] * 1.8 and c[0] > 0.04: crop = 'porte_bois'
                    else: crop = ['porte_bleue1', 'porte_fer1', 'porte_fer_blanche'][int(h01(*cle) * 3) % 3]
                portes.append(dict(g=g, crop=crop))
                if g['mn'].z - zb > 0.25 and 'mat:marche' in cases:
                    marches.append((g['mn'].x - 0.12, g['mx'].x + 0.12, g['mn'].y, g['mn'].z))
            else:
                fenetres.append(g)
            rint = 'vitre:%d' % (int(h01('vitre', *cle) * 8) % 8)
            for fi in g['f']:
                p = me.polygons[fi]; mname = o.material_slots[p.material_index].material.name if o.material_slots[p.material_index].material else ''
                if mname not in texturer: continue
                if crop: x0, y0, x1, y1 = cases[crop]; ins = 2
                else:
                    k = rint if (rint and 'verre' in mname.lower()) else 'mat:' + mname
                    if k not in cases: k = 'mat:' + mname
                    if k not in cases: continue
                    x0, y0, x1, y1 = cases[k]; ins = 4 if k.startswith('mat:') else 3
                for li in p.loop_indices:
                    co = M @ me.vertices[me.loops[li].vertex_index].co
                    s = (co.x - g['mn'].x) / max(w, 1e-3); t = (co.z - g['mn'].z) / max(h, 1e-3)
                    px = x0 + ins + s * (x1 - x0 - 2 * ins); py = y1 - ins - t * (y1 - y0 - 2 * ins)
                    uvl.data[li].uv = (px / 2048, 1 - py / 1024)
    if marches:
        bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); x0, y0, x1, y1 = cases['mat:marche']
        for xa, xb, yf, zp in marches:
            boite(bm, Vector(((xa + xb) / 2, yf - 0.17, zp - 0.09)), Vector(((xb - xa) / 2, 0.17, 0.09)), 0)
        for f in bm.faces:
            for l in f.loops:
                co = l.vert.co; u = (co.x * 2) % 1 if abs(f.normal.x) < 0.5 else (co.y * 2) % 1; v = (co.z * 2) % 1 if abs(f.normal.z) < 0.5 else (co.y * 2) % 1
                l[uvl].uv = ((x0 + 3 + u * 58) / 2048, 1 - (y1 - 3 - v * 58) / 1024)
        mm = bpy.data.materials.new('marche_aff'); mm.use_nodes = True; tt = mm.node_tree.nodes.new('ShaderNodeTexImage'); tt.image = img
        mm.node_tree.links.new(tt.outputs['Color'], mm.node_tree.nodes['Principled BSDF'].inputs['Base Color']); objet('marches_aff', bm, [mm])
    print('  kit : %d matériaux texturés, %d portes/rideaux, %d fenêtres, %d marches' % (len(texturer), len(portes), len(fenetres), len(marches)))
    return portes, fenetres


def toit(objs):
    """plan du toit : plus grande face horizontale haute ; obstacles = objets posés dessus."""
    best = None
    for o in objs:
        M = o.matrix_world; me = o.data
        for p in me.polygons:
            n = (M.to_3x3() @ p.normal).normalized()
            if n.z < 0.9: continue
            vs = [M @ me.vertices[i].co for i in p.vertices]; z = sum(v.z for v in vs) / len(vs)
            ar = p.area
            if ar > 8 and (best is None or ar > best[0] * 1.3 or (ar > best[0] * 0.7 and z > best[1])):
                best = (ar, z, min(v.x for v in vs), max(v.x for v in vs), min(v.y for v in vs), max(v.y for v in vs))
    return best


def placer_toit(base, objs, mats, est_rose):
    T = toit(objs)
    if not T: print('  pas de toit'); return
    ar, z, x0, x1, y0, y1 = T; obst = []
    for o in objs:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        if min(p.z for p in pts) > z - 0.3 and max(p.z for p in pts) > z + 0.2 and (max(p.x for p in pts) - min(p.x for p in pts)) < (x1 - x0) * 0.8:
            obst.append((min(p.x for p in pts) - 0.4, max(p.x for p in pts) + 0.4, min(p.y for p in pts) - 0.4, max(p.y for p in pts) + 0.4))
    m = 0.55; libre = lambda x, y, r: x0 + m + r < x < x1 - m - r and y0 + m + r < y < y1 - m - r and all(not (a - r < x < b + r and c - r < y < d + r) for a, b, c, d in obst)
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); n_ok = []
    def prendre(x, y, r):
        if libre(x, y, r): obst.append((x - r, x + r, y - r, y + r)); return True
        return False
    pas = 0.25; grille = [(x0 + m + i * pas, y0 + m + j * pas) for i in range(int((x1 - x0 - 2 * m) / pas) + 1) for j in range(int((y1 - y0 - 2 * m) / pas) + 1)]
    def chercher(r, cle, avant=False):
        ok = [(x, y) for x, y in grille if libre(x, y, r)]
        if not ok: return None
        if avant: ok.sort(key=lambda c: c[1]); ok = ok[:max(1, len(ok) // 3)]          # moitié avant (côté rue)
        return ok[int(h01(base, cle) * len(ok)) % len(ok)]
    k = 2 + int(h01(base, 'np') * 2)
    for i in range(k):
        c = chercher(0.5, 'p%d' % i, avant=(i % 2 == 0))
        if c and prendre(c[0], c[1], 0.5):
            parabole(bm, Vector((c[0], c[1], z)), math.radians(-40 + 80 * h01(base, 'yaw', i)), 0.7 + 0.25 * h01(base, 'd', i), 0, 1); n_ok.append('p')
    if 'p' not in n_ok:                                  # petit toit : au moins une parabole, plus serrée
        c = chercher(0.3, 'p_secours')
        if c and prendre(c[0], c[1], 0.3): parabole(bm, Vector((c[0], c[1], z)), math.radians(-20), 0.6, 0, 1); n_ok.append('p')
    if h01(base, 'ant') < 0.7:
        c = chercher(0.35, 'ant')
        if c and prendre(c[0], c[1], 0.35): antenne(bm, Vector((c[0], c[1], z)), h01(base, 'ya') * 3, 1); n_ok.append('a')
    if h01(base, 'ce') < 0.65:
        c = chercher(1.2, 'ce')
        if c and prendre(c[0], c[1], 1.2): chauffe_eau(bm, Vector((c[0], c[1], z)), 0.0, 2, 3, 1); n_ok.append('c')
    for i in range(1 + int(h01(base, 'ncuve') * 2)):
        c = chercher(0.65, 'cuve%d' % i)
        if c and prendre(c[0], c[1], 0.65): cylindre(bm, Vector((c[0], c[1], z)), Vector((c[0], c[1], z + 1.15)), 0.5, 10, 5); n_ok.append('u')
    for i in range(2):
        c = chercher(0.45, 'bac%d' % i)
        if c and prendre(c[0], c[1], 0.45): boite(bm, Vector((c[0], c[1], z + 0.16)), Vector((0.4, 0.16, 0.16)), 6); n_ok.append('b')
    # fil à linge sur le toit (très marocain)
    if h01(base, 'fil') < 0.75:
        L = min(3.2, (x1 - x0) - 2.2)
        for yy in [y0 + m + 0.6 + 0.5 * j for j in range(int((y1 - y0) / 0.5))]:
            xa = (x0 + x1) / 2 - L / 2
            if L > 1.5 and all(libre(xa + t * L, yy, 0.25) for t in (0, 0.5, 1)):
                for t in (0, 1): cylindre(bm, Vector((xa + t * L, yy, z)), Vector((xa + t * L, yy, z + 1.7)), 0.025, 5, 1)
                boite(bm, Vector((xa + L / 2, yy, z + 1.65)), Vector((L / 2, 0.006, 0.006)), 1)
                fr = list(CFG['acc_cases'].items())[:8]; x = xa + 0.3
                for i in range(4):
                    nom, case = fr[int(h01(base, 'v', i) * 8) % 8]; w = 0.4 + 0.25 * h01(base, 'w', i); hh = w * (1.4 + 0.5 * h01(base, 'h', i))
                    if x + w > xa + L - 0.1: break
                    vetement(bm, uvl, Vector((x + w / 2, yy, z + 1.65)), w, min(hh, 1.2), case, 0, 4); x += w + 0.12
                n_ok.append('f'); break
    o = objet('toit_equipements_aff', bm, [mats['disque'], mats['metal'], mats['blanc'], mats['panneau'], mats['linge'], mats['cuve'], mats['terre']])
    dalle(objs, z)
    if est_rose: acrotere(objs, z, x0, x1, y0, y1)
    print('  toit z %.2f : %s' % (z, ''.join(n_ok)))


def dalle(objs, z):
    """texture de dalle (2 m, raccordable) sur les faces du toit : faces hautes horizontales au niveau z (et le fond des
    acrotères des roses) ; v7 : le matériau chape_terrasse reçoit la texture."""
    m = bpy.data.materials.get('dalle_toit_aff') or mat_image('dalle_toit_aff', CFG['dalle_toit']); n = 0
    ch = bpy.data.materials.get('chape_terrasse')
    if ch and image_du(ch) is None:
        t = ch.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(CFG['dalle_toit'], check_existing=True)
        ch.node_tree.links.new(t.outputs['Color'], ch.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    for o in objs:
        me = o.data; M = o.matrix_world; uvl = me.uv_layers.active or me.uv_layers.new(name='UVMap'); idx = None
        for p in me.polygons:
            nrm = (M.to_3x3() @ p.normal).normalized()
            if nrm.z < 0.9: continue
            mat = o.material_slots[p.material_index].material if o.material_slots else None
            zf = sum((M @ me.vertices[i].co).z for i in p.vertices) / len(p.vertices)
            chape = mat is not None and mat.name == 'chape_terrasse'
            if not chape:
                if not (o.name.startswith(('toit_', 'immeuble_')) and abs(zf - z) < 0.6 and p.area > 1.5 and (mat is None or image_du(mat) is None)): continue
                if idx is None:
                    if m.name not in [s_.material.name for s_ in o.material_slots if s_.material]: me.materials.append(m)
                    idx = [s_.material.name if s_.material else '' for s_ in o.material_slots].index(m.name)
                p.material_index = idx
            for li in p.loop_indices:
                co = M @ me.vertices[me.loops[li].vertex_index].co; uvl.data[li].uv = (co.x / 2.0, co.y / 2.0)
            n += 1
    print('  dalle de toit : %d faces' % n)


def acrotere(objs, z, x0, x1, y0, y1):
    """roses : acrotère (0,85 m) avec rebord autour du grand toit, sauf là où l'acrotère d'origine existe déjà."""
    occ = []
    for o in objs:
        if o.name.startswith(('acrotere_', 'couvertine_')):
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]; occ.append((min(p.x for p in pts), max(p.x for p in pts)))
    enduit = next((s_.material for o in objs if o.name.startswith('immeuble_') for s_ in o.material_slots if s_.material and s_.material.name.startswith('enduit')), None)
    bandeau = next((s_.material for o in objs if o.name.startswith('bandeau_') for s_ in o.material_slots if s_.material), None)
    if not enduit: return
    libres = [(x0, x1)]
    for a, b in occ:
        nl = []
        for u, v in libres:
            if b <= u or a >= v: nl.append((u, v))
            else:
                if a > u: nl.append((u, a))
                if b < v: nl.append((b, v))
        libres = nl
    bm = bmesh.new(); e, hgt = 0.15, 0.85; n = 0
    for u, v in libres:
        if v - u < 0.5: continue
        for yy in (y1 - e / 2,):                       # pas à l'avant : la photo de façade porte déjà l'acrotère
            boite(bm, Vector(((u + v) / 2, yy, z + hgt / 2)), Vector(((v - u) / 2, e / 2, hgt / 2)), 0)
            boite(bm, Vector(((u + v) / 2, yy, z + hgt + 0.03)), Vector(((v - u) / 2 + 0.02, e / 2 + 0.05, 0.03)), 1); n += 1
        for xx in (u, v):
            if abs(xx - x0) < 0.05 or abs(xx - x1) < 0.05:
                xc = xx + e / 2 if abs(xx - x0) < 0.05 else xx - e / 2
                boite(bm, Vector((xc, (y0 + y1) / 2, z + hgt / 2)), Vector((e / 2, (y1 - y0) / 2, hgt / 2)), 0)
                boite(bm, Vector((xc, (y0 + y1) / 2, z + hgt + 0.03)), Vector((e / 2 + 0.05, (y1 - y0) / 2 + 0.02, 0.03)), 1); n += 1
    objet('acrotere_aff', bm, [enduit, bandeau or enduit]); print('  acrotère : %d pans' % n)


def remplacer_demi_spheres(objs, mats):
    """passe 2 : les demi-sphères blanches des roses (et leurs mâts) sont vidées (nœuds gardés, sans géométrie) ;
    les vraies paraboles sont posées sur le toit par placer_toit."""
    n = 0
    for o in objs:
        if (o.name.startswith('parabole_') or o.name.startswith('mat_')) and not o.name.endswith('_aff'):
            me = o.data; me.clear_geometry(); n += 1
    for cle, nom, coul in (('disque', 'parabole', (0.58, 0.59, 0.58, 1)), ('metal', 'metal', (0.16, 0.16, 0.17, 1))):
        m = bpy.data.materials.get(nom)                     # matériaux d'origine gardés : portés par les nouvelles paraboles
        if n and m and m.use_nodes and m.node_tree.nodes.get('Principled BSDF'):
            b = m.node_tree.nodes['Principled BSDF']
            for l in list(m.node_tree.links):
                if l.to_node == b and l.to_socket.name == 'Base Color': m.node_tree.links.remove(l)
            b.inputs['Base Color'].default_value = coul; m.use_backface_culling = False; mats[cle] = m
    if n: print('  %d demi-sphères / mâts vidés' % n)


def vetement_plie(bm, uvl, x, yfil, zfil, w, hd, hr, case, ondule, mi=0):
    """vêtement plié sur un fil (parallèle à la façade) : pan avant (côté rue, hd) et pan arrière (côté mur, hr),
    3 bandes verticales ondulées (un peu de mouvement), UV sur la case de l'atlas accessoires."""
    x0c, y0c, x1c, y1c = case
    for pan, (dy, hh, v0, v1) in enumerate(((-1, hd, 0.0, 1.0), (1, hr, 0.0, hr / max(hd, 1e-3)))):
        n = 3; cols = []
        for i in range(n + 1):
            t = i / n; col = []
            for j in range(3):
                q = j / 2; zz = zfil - q * hh; yy = yfil + dy * (0.02 + 0.07 * q) + ondule * math.sin(t * math.pi * 2 + pan) * 0.03 * q
                col.append(bm.verts.new(Vector((x - w / 2 + t * w, yy, zz + 0.012 * math.sin(t * 6.0)))))
            cols.append(col)
        for i in range(n):
            for j in range(2):
                f = bm.faces.new((cols[i][j], cols[i + 1][j], cols[i + 1][j + 1], cols[i][j + 1])); f.material_index = mi
                for l, (ti, qj) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                    u = x0c + (ti / n) * (x1c - x0c); vv = y0c + (v0 + (qj / 2) * (v1 - v0)) * (y1c - y0c)
                    l[uvl].uv = (u / 1024, 1 - vv / 512)


def etendoir(bm, uvl, base, nl, g, vet):
    """étendoir de fenêtre (comme l'image 40) : deux potences sous l'appui + 4 fils parallèles à la façade ;
    2 à 4 vêtements pliés sur les fils."""
    yf = g['mn'].y; zs = g['mn'].z - 0.06; xa, xb = g['mn'].x - 0.05, g['mx'].x + 0.05; prof = 0.55
    for xx in (xa, xb):
        boite(bm, Vector((xx, yf - prof / 2, zs)), Vector((0.012, prof / 2, 0.012)), 1)                         # bras
        p0 = Vector((xx, yf - 0.01, zs - 0.32)); p1 = Vector((xx, yf - prof * 0.8, zs - 0.01)); cylindre(bm, p0, p1, 0.008, 4, 1, False)   # jambe de force
    fils = [yf - 0.16 - 0.12 * k for k in range(4)]
    for yy in fils: boite(bm, Vector(((xa + xb) / 2, yy, zs + 0.014)), Vector(((xb - xa) / 2, 0.003, 0.003)), 1)
    x = xa + 0.08; i = 0
    while i < 6:
        case = vet[int(h01(base, 'vv', nl, i) * len(vet)) % len(vet)]; w = 0.28 + 0.2 * h01(base, 'ww', nl, i)
        if x + w > xb - 0.05: break
        k = int(h01(base, 'fil', nl, i) * 4) % 4; hd = min(0.85, w * (1.2 + 0.6 * h01(base, 'hh', nl, i)))
        vetement_plie(bm, uvl, x + w / 2, fils[k], zs + 0.03, w, hd, hd * 0.45, case, 0.6 + h01(base, 'o', nl, i), 0)
        x += w + 0.05 + 0.1 * h01(base, 'esp', nl, i); i += 1


def facade_linge_grilles(base, fenetres, mats, objs):
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap'); acc = CFG['acc_cases']
    vet = [c for k, c in acc.items() if not k.startswith('grille')]; gr = [c for k, c in acc.items() if k.startswith('grille')]
    zb = min(min((o.matrix_world @ Vector(c)).z for c in o.bound_box) for o in objs)
    fen = [g for g in fenetres if 0.5 < g['mx'].x - g['mn'].x < 2.6 and 0.6 < g['mx'].z - g['mn'].z < 2.4 and part(g['aires'], 'verre') + part(g['aires'], 'volet') + part(g['aires'], 'interieur') > 0.15]
    hauts = sorted([g for g in fen if g['mn'].z - zb > 2.8], key=lambda g: h01(base, 'l', round(g['mn'].x, 1), round(g['mn'].z, 1)))
    nl = 0
    for g in hauts:
        if nl >= 3 or h01(base, 'L', round(g['mn'].x, 1), round(g['mn'].z, 1)) > 0.45: continue
        etendoir(bm, uvl, base, nl, g, vet); nl += 1
    ng = 0
    for g in fen:
        if any('fer' in k.lower() or 'grille' in k.lower() for k in g['aires']): continue
        dz = g['mn'].z - zb; cle = (base, 'g', round(g['mn'].x, 1), round(g['mn'].z, 1))
        if not (dz < 2.8 or (dz < 6.5 and h01(*cle) < 0.3)): continue
        case = gr[int(h01(*cle, 'c') * len(gr)) % len(gr)]; x0, y0, x1, y1 = case
        w = g['mx'].x - g['mn'].x; h = g['mx'].z - g['mn'].z; y = g['mn'].y - 0.035
        pts = [Vector((g['mn'].x + 0.02, y, g['mn'].z + 0.02)), Vector((g['mx'].x - 0.02, y, g['mn'].z + 0.02)), Vector((g['mx'].x - 0.02, y, g['mx'].z - 0.04)), Vector((g['mn'].x + 0.02, y, g['mx'].z - 0.04))]
        uv = [(x0 / 1024, 1 - y1 / 512), (x1 / 1024, 1 - y1 / 512), (x1 / 1024, 1 - y0 / 512), (x0 / 1024, 1 - y0 / 512)]
        f = bm.faces.new([bm.verts.new(p) for p in pts]); f.material_index = 0
        for l, t in zip(f.loops, uv): l[uvl].uv = t
        ng += 1
    if nl or ng: objet('facade_linge_grilles_aff', bm, [mats['linge'], mats['metal']])
    else: bm.free()
    print('  linge %d fenêtres, grilles %d' % (nl, ng))


def ajuster_facade(objs, cle):
    """(x, z) <- (u, v) aux moindres carrés sur les faces avant qui portent l'image cle ; renvoie (cx, cz, y avant)."""
    import numpy as np
    P = []
    for o in objs:
        uvl = o.data.uv_layers.active; M = o.matrix_world
        if not uvl: continue
        for p in o.data.polygons:
            im = image_du(o.material_slots[p.material_index].material) if o.material_slots else None
            if im and cle in im.name and (M.to_3x3() @ p.normal).y < -0.9:
                for li in p.loop_indices: P.append((M @ o.data.vertices[o.data.loops[li].vertex_index].co, uvl.data[li].uv.copy()))
    if len(P) < 3: return None
    X = np.array([[uv.x, uv.y, 1] for _, uv in P])
    return np.linalg.lstsq(X, np.array([v.x for v, _ in P]), rcond=None)[0], np.linalg.lstsq(X, np.array([v.z for v, _ in P]), rcond=None)[0], min(v.y for v, _ in P)


def portes_ajoutees(base, E, objs):
    L = PORTES_AJOUTEES.get(base)
    if not L or 'kit' not in E: return
    import numpy as np
    bm = bmesh.new(); uvl = bm.loops.layers.uv.new('UVMap')
    for ia, pxa, pya, ib, pxb, pyb, Wa, Wb, H, crop in L:
        fa, fb = ajuster_facade(objs, ia), ajuster_facade(objs, ib)
        if not fa or not fb: continue
        xa = fa[0] @ [pxa / Wa, 1 - pya / H, 1]; z0 = fa[1] @ [pxa / Wa, 1 - pya / H, 1]; xb = fb[0] @ [pxb / Wb, 1 - pyb / H, 1]; z1 = fa[1] @ [pxa / Wa, 1 - pyb / H, 1]   # haut de la porte lu sur A
        y = min(fa[2], fb[2]); x0c, y0c, x1c, y1c = E['cases'][crop]
        c = Vector(((xa + xb) / 2, y - 0.03, (z0 + z1) / 2)); d = Vector((abs(xb - xa) / 2, 0.04, abs(z1 - z0) / 2)); boite(bm, c, d, 0)
        for f in bm.faces:
            for l in f.loops:
                s_ = (l.vert.co.x - (c.x - d.x)) / (2 * d.x); t = (l.vert.co.z - (c.z - d.z)) / (2 * d.z)
                l[uvl].uv = ((x0c + 2 + s_ * (x1c - x0c - 4)) / 2048, 1 - (y1c - 2 - t * (y1c - y0c - 4)) / 1024)
        print('  porte ajoutée x %.2f-%.2f z %.2f-%.2f' % (xa, xb, z0, z1))
        for o in objs:                                   # petits morceaux 3D orphelins de l'ancienne porte (poignée)
            if not o.name.startswith(MENUIS): continue
            suppr = [f for g in groupes(o) if (g['mx'].x - g['mn'].x) < 0.45 and (g['mx'].z - g['mn'].z) < 0.45
                     and g['mx'].x > min(xa, xb) - 0.7 and g['mn'].x < max(xa, xb) + 0.7 and g['mn'].z < max(z0, z1) for f in g['f']]
            if suppr:
                bm2 = bmesh.new(); bm2.from_mesh(o.data); bm2.faces.ensure_lookup_table()
                bmesh.ops.delete(bm2, geom=[bm2.faces[i] for i in suppr], context='FACES'); bm2.to_mesh(o.data); bm2.free()
                print('  %d faces orphelines retirées (%s)' % (len(suppr), o.name))
    m = bpy.data.materials.new('porte_entree_aff'); m.use_nodes = True; t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.get('kit_' + base)
    m.node_tree.links.new(t.outputs['Color'], m.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
    objet('porte_entree_aff', bm, [m])


def paraboles_facade(base, E, objs, mats):
    L = PARABOLES_FACADE.get(base)
    if not L: return
    bm = bmesh.new()
    for cle, px, py, W, H in L:
        for o in objs:
            uvl = o.data.uv_layers.active; M = o.matrix_world; P = []
            if not uvl: continue
            for p in o.data.polygons:
                im = image_du(o.material_slots[p.material_index].material) if o.material_slots else None
                if im and cle in im.name and (M.to_3x3() @ p.normal).y < -0.9:
                    for li in p.loop_indices: P.append((M @ o.data.vertices[o.data.loops[li].vertex_index].co, uvl.data[li].uv.copy()))
            if len(P) < 3: continue
            import numpy as np
            X = np.array([[uv.x, uv.y, 1] for _, uv in P]); cx = np.linalg.lstsq(X, np.array([v.x for v, _ in P]), rcond=None)[0]; cz = np.linalg.lstsq(X, np.array([v.z for v, _ in P]), rcond=None)[0]
            u, v = px / W, 1 - py / H; x = cx @ [u, v, 1]; z = cz @ [u, v, 1]; y = min(v_.y for v_, _ in P)
            parabole(bm, Vector((x, y - 0.45, z - 0.55)), math.radians(15), 0.65, 0, 1, avec_mat=False)
            boite(bm, Vector((x, y - 0.22, z - 0.45)), Vector((0.02, 0.23, 0.02)), 1); print('  parabole de façade', round(x, 2), round(z, 2)); break
    objet('facade_parabole_aff', bm, [mats['disque'], mats['metal']])


for f in a[2:]:
    nom = os.path.basename(f)[:-4]; E = CFG['modules'].get(nom, {}); base = E.get('base', nom)
    for suf in ('_angle_d', '_angle_g', '_clair', '_ocre'):
        if base == nom and nom.endswith(suf): base = nom[:-len(suf)]
    print('==', nom, '(base', base + ')')
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=os.path.abspath(f))
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    mats = {'disque': mat_simple('parabole_aff', (0.58, 0.59, 0.58), 0.5, 0.35), 'cuve': mat_simple('cuve_aff', (0.05, 0.09, 0.16), 0.55, 0.0), 'terre': mat_simple('bac_aff', (0.42, 0.18, 0.09), 0.8, 0.0), 'metal': mat_simple('metal_aff', (0.16, 0.16, 0.17), 0.5, 0.6),
            'blanc': mat_simple('chauffe_eau_aff', (0.82, 0.82, 0.80), 0.35, 0.2), 'panneau': mat_simple('panneau_solaire_aff', (0.03, 0.05, 0.10), 0.25, 0.4),
            'linge': mat_image('linge_aff', CFG['accessoires'], alpha=True)}
    mats['disque'].use_backface_culling = False
    remplacer_images(E); recadrer(E, objs)
    portes, fenetres = kit(E, objs, base)
    remplacer_demi_spheres(objs, mats)
    placer_toit(base, objs, mats, base.startswith('rose'))
    if fenetres: facade_linge_grilles(base, fenetres, mats, objs)
    paraboles_facade(base, E, objs, mats)
    portes_ajoutees(base, E, objs)
    for im in list(bpy.data.images):
        if im.name.endswith('__ancien') and im.users == 0: bpy.data.images.remove(im)
    tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.context.scene.objects if o.type == 'MESH')
    sortie = os.path.join(OUT, nom + '.glb')
    bpy.ops.export_scene.gltf(filepath=sortie, export_format='GLB', export_yup=True, export_image_format='AUTO', export_jpeg_quality=88, export_apply=False, export_extras=True)
    print('EXPORT', nom, tris, 'triangles', os.path.getsize(sortie) // 1024, 'Ko')
