"""Bourgogne 3 (2026-11-27, #1 #9 #10) : assets/zerktouni/angle_loggias_rouges.glb découpé en ses 3 corps pour habiller TOUT
l'îlot (l'utilisateur : « remplace le bâtiment par angle loggias rouges et duplique-le comme tracé 9 et 10, je veux qu'il
occupe toute cette partie ») : l'îlot a 4 coins (125°, 78°, 92°, 66°) alors que le modèle est fait pour un angle de 120° ;
on pose donc la tour (loggias rouges sur l'arc) sur chaque coin et les ailes le long des rues.
  - alr_tour.glb       : tour d'angle (pan étroit + arc + façade + côté droit / pignon + mât) ; repère : origine au début du
                         pan (point B de la fiche), x le long de la façade blanche (rue 1), façade en z = 0, tour vers -z ;
  - alr_aile_blanche   : aile blanche (31 x 12 m, R+4) ; origine au bout gauche (A), x le long de la façade ;
  - alr_aile_beige     : aile beige (31 x 12 m, R+4) ; origine au bout gauche (P), x le long de la façade.
Tri des faces par corps (plan de la fiche tools/zerktouni/fiches/angle_loggias_rouges.py) : dedans / le plus proche ; une face
d'aile cachée DANS la tour (recouvrement des plans) est gardée dans les deux pièces si elle ne dépasse pas le toit de l'aile.
Bouts ouverts des ailes (cachés par la tour dans le modèle) : fermés par une copie en miroir du pignon de l'autre bout.
Écrit aussi assets/bourgogne3/alr_pieces.json (largeurs, profondeurs, point K = coin avant droit de la tour dans le repère tour).
    blender -b --python tools/bourgogne3/decouper_alr.py"""
import bpy, bmesh, sys, math, json
from mathutils import Matrix, Vector
sys.path.insert(0, 'C:/dev/game/tools/zerktouni/fiches'); import angle_loggias_rouges as f
R = 'C:/dev/game/'; OUT = R + 'assets/bourgogne3/'
TOUR = [tuple(p) for p in f.SOL_HAUT]
BLANC = [f.A, f.B, f.C_, f.D_]; BEIGE = [f.P_, f.Q_, f.Q2, f.P2]

def dedans(P, q):
    x, y = q; c = False
    for i in range(len(P)):
        (x1, y1), (x2, y2) = P[i - 1], P[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c
def dist(P, q):
    if dedans(P, q): return 0.0
    best = 1e9
    for i in range(len(P)):
        a, b = Vector(P[i - 1]), Vector(P[i]); p = Vector(q); ab = b - a; t = max(0, min(1, (p - a).dot(ab) / max(ab.length_squared, 1e-9)))
        best = min(best, (a + ab * t - p).length)
    return best

def classe(c, zmax):
    """pièces auxquelles appartient une face (centre c en plan, haut zmax)"""
    inT, inW, inB = dedans(TOUR, c), dedans(BLANC, c), dedans(BEIGE, c)
    s = set()
    if inT:
        s.add('tour')
        if inW and zmax <= f.HW + 0.3: s.add('blanc')
        if inB and zmax <= f.HB + 0.3: s.add('beige')
        return s
    if inW: return {'blanc'}
    if inB: return {'beige'}
    d = {'tour': dist(TOUR, c), 'blanc': dist(BLANC, c), 'beige': dist(BEIGE, c)}
    return {min(d, key=d.get)}

def repere(o, e, n):
    """matrice Blender : plan (x, y) -> local (u le long de e depuis o, v vers n) ; hauteur inchangée"""
    M = Matrix.Identity(4)
    M[0][0], M[0][1] = e[0], e[1]; M[1][0], M[1][1] = n[0], n[1]
    M[0][3] = -(o[0] * e[0] + o[1] * e[1]); M[1][3] = -(o[0] * n[0] + o[1] * n[1])
    return M

PIECES = dict(tour=(f.B, f.ew, f.nw), blanc=(f.A, f.ew, f.nw), beige=(f.P_, f.eb, f.nb))
NOMS = dict(tour='alr_tour', blanc='alr_aile_blanche', beige='alr_aile_beige')

def charger():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=R + 'assets/zerktouni/angle_loggias_rouges.glb')
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in obs:
        o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
    for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
    return obs

def couper(bm, co, no):
    """retire ce qui est du côté +no du plan (faces coupées, UV interpolées)"""
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((co[0], co[1], co[2] if len(co) > 2 else 0)),
                           plane_no=Vector((no[0], no[1], no[2] if len(no) > 2 else 0)), clear_outer=True)
V = lambda p, e, k: (p[0] + e[0] * k, p[1] + e[1] * k)
def dans_tour(c): return dedans(TOUR, c) or dist(TOUR, c) < 0.15
PLANS_C = dict(tour=[((f.B[0] - 0.03, 0), (-1, 0)), ((f.WT + 0.03, 0), (1, 0)), ((0, f.DT + 0.03), (0, 1))],
               blanc=[(V(f.A, f.ew, -0.6), (-f.ew[0], -f.ew[1])), (V(f.B, f.ew, 0.02), f.ew), (V(f.A, f.nw, f.DW + 0.05), f.nw), (V(f.A, f.nw, -3.0), (-f.nw[0], -f.nw[1]))],
               beige=[(V(f.P_, f.eb, -0.02), (-f.eb[0], -f.eb[1])), (V(f.Q_, f.eb, 0.6), f.eb), (V(f.P_, f.nb, f.DB + 0.05), f.nb), (V(f.P_, f.nb, -3.0), (-f.nb[0], -f.nb[1]))])
HAUT = dict(blanc=f.HW + 0.35, beige=f.HB + 0.35)
info = {}
for piece in ('tour', 'blanc', 'beige'):
    obs = charger(); nf = 0
    for o in obs:
        bm = bmesh.new(); bm.from_mesh(o.data)
        for co, no in PLANS_C[piece]: couper(bm, co, no)
        if piece in HAUT:                                  # (parties de la tour restées dans le rectangle de l'aile : au-dessus du
            zc = HAUT[piece]                               #  toit de l'aile, retirées ; en dessous, cachées dans l'aile)
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((0, 0, zc)), plane_no=Vector((0, 0, 1)))
            mort = [fc for fc in bm.faces if fc.calc_center_median().z > zc and dans_tour(tuple(fc.calc_center_median()[:2]))]
            bmesh.ops.delete(bm, geom=mort, context='FACES')
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
        bm.to_mesh(o.data); bm.free(); nf += len(o.data.polygons)
        if not o.data.polygons: bpy.data.objects.remove(o)
    obs = [o for o in bpy.data.objects if o.type == 'MESH']
    o_, e_, n_ = PIECES[piece]; M = repere(o_, e_, n_)
    for o in obs: o.data.transform(M)
    if piece in ('blanc', 'beige'):
        L = f.LW if piece == 'blanc' else f.LB; xs = 0.0 if piece == 'blanc' else L   # bout fermé (pignon existant)
        sg = -1 if piece == 'blanc' else 1; ncap = 0
        Mref = Matrix.Translation((L, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0))           # x -> L - x
        for o in obs:
            bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
            sel = [fc for fc in bm.faces if abs(fc.calc_center_median().x - xs) < 0.5 and fc.normal.x * sg > 0.85]
            if sel:
                r = bmesh.ops.duplicate(bm, geom=sel); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
                nfc = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
                bmesh.ops.transform(bm, matrix=Mref, verts=nv); bmesh.ops.reverse_faces(bm, faces=nfc); ncap += len(nfc)
            bm.to_mesh(o.data); bm.free()
        print(piece, 'pignon recopié :', ncap, 'faces')
    xs_ = [v.co.x for o in obs for v in o.data.vertices]; ys_ = [v.co.y for o in obs for v in o.data.vertices]; zs_ = [v.co.z for o in obs for v in o.data.vertices]
    info[NOMS[piece]] = dict(x=[round(min(xs_), 3), round(max(xs_), 3)], prof=[round(min(ys_), 3), round(max(ys_), 3)], haut=round(max(zs_), 3), faces=sum(len(o.data.polygons) for o in obs))
    for o in obs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=OUT + NOMS[piece] + '.glb', export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=90)
    print('PIECE', piece, info[NOMS[piece]])
K = Vector((f.WT, 0)); B = Vector(f.B); ew = Vector(f.ew); nw = Vector(f.nw)
info['K_tour'] = [round((K - B).dot(ew), 3), round((K - B).dot(nw), 3)]           # (u le long de la rue 1, v vers l'intérieur)
info['largeur_aile'] = {'alr_aile_blanche': f.LW, 'alr_aile_beige': f.LB}; info['profondeur_aile'] = f.DW
json.dump(info, open(OUT + 'alr_pieces.json', 'w'), indent=1)
print('ALR', info)

# ---------------------------------------------------------------------------- aile blanche courte (moitié : 15,5 m)
# (côtés d'îlot trop courts pour 2 ailes et trop longs pour 1 : on combine aile entière + demi-aile, x 0,88..1,12)
LC = f.LW / 2
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=OUT + 'alr_aile_blanche.glb')
obs = [o for o in bpy.data.objects if o.type == 'MESH']
for o in obs:
    o.data = o.data.copy(); o.data.transform(o.matrix_world); o.parent = None; o.matrix_world = Matrix.Identity(4)
for o in [o for o in bpy.data.objects if o.type != 'MESH']: bpy.data.objects.remove(o)
Mref = Matrix.Translation((LC, 0, 0)) @ Matrix.Scale(-1, 4, (1, 0, 0)); ncap = 0
for o in obs:
    bm = bmesh.new(); bm.from_mesh(o.data)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((LC, 0, 0)), plane_no=Vector((1, 0, 0)), clear_outer=True)
    bm.normal_update()
    sel = [fc for fc in bm.faces if abs(fc.calc_center_median().x) < 0.5 and fc.normal.x < -0.85]
    if sel:
        r = bmesh.ops.duplicate(bm, geom=sel); nv = [g for g in r['geom'] if isinstance(g, bmesh.types.BMVert)]
        nfc = [g for g in r['geom'] if isinstance(g, bmesh.types.BMFace)]
        bmesh.ops.transform(bm, matrix=Mref, verts=nv); bmesh.ops.reverse_faces(bm, faces=nfc); ncap += len(nfc)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
    bm.to_mesh(o.data); bm.free()
    if not o.data.polygons: bpy.data.objects.remove(o)
for o in [o for o in bpy.data.objects if o.type == 'MESH']: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT + 'alr_aile_blanche_courte.glb', export_format='GLB', use_selection=True, export_image_format='JPEG', export_jpeg_quality=90)
print('COURTE', LC, 'pignon', ncap)
