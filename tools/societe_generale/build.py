"""Agence Société Générale (planche de l'utilisateur, textures par tools/societe_generale/prepare.py) —
modèle de jeu réutilisable, en un seul GLB.
    blender -b --python tools/societe_generale/build.py -- assets/societe_generale/societe_generale.glb [render_dir]

Repère : Z vers le haut, façade principale vers -Y (la rue), origin au centre de la parcelle.
z 0 = chaussée, dessus du jardin = 0,18 (bordure de granit).

Cotes lues sur la planche : la vue de face donne 19,4 px/m (167 px du sol à la corniche pour 8,60 m), d'où 20,80 m
de façade et 19,70 m de profondeur. Programme deux niveaux : RDC 0,18..3,30 (sous face 4,20), plancher 0,55,
étage 4,20..7,55, acrotère 8,60 (corps haut A) et 7,30 (corps bas C, le pas vu sur la vue de face).
    A corps haut  x -10,40..+1,00   y -9,85..+9,85
    B vide        x +1,00..+4,40   fond de niche à y = -6,10, linteau 7,90
    C corps bas   x +4,40..+10,40  y -9,85..+9,85
Matières : parement/dalle de rive/pavage/toiture/granit/jalousies en textures tuilées en mètres ; tout ce qui est
unique (enseigne, vitrages à reflets découpés dans la planche, portes, logo, pastilles de couleur) dans un atlas ;
une matière émissive (intérieur, appliques) ; une matière à alpha pour le garde-corps et les cartes de végétal.
Les palmiers viennent de assets/plants/palmier_canaries_grand.glb, en instances liées (une seule géométrie).
"""
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
out = argv[0] if argv else os.path.join(ROOT, 'assets/societe_generale/societe_generale.glb')
render_dir = argv[1] if len(argv) > 1 else None
random.seed(11)
AS = os.path.join(ROOT, 'assets/societe_generale')
AT = json.load(open(os.path.join(HERE, 'atlas.json')))
RECTS, CALQ = AT['rects'], AT['calques']['rects']
TAILLE, TC = AT['size'], AT['calques']['size']

PAVE = 0.18
A_X, B_X, C_X = -10.40, 1.00, 10.40
B2_X = 4.40
Y0, Y1 = -9.85, 9.85
HZ, DALLE_A = 8.60, 8.30
CZ, DALLE_C = 7.30, 7.00
NICHE = -6.10
PX, PY = 11.60, 11.00
GX, GY = 10.85, 10.25

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- matières
TUILEES = {'pierre': ('pierre.jpg', (6.0, 3.0)), 'coping': ('coping.jpg', (3.0, 1.5)),
           'pavage': ('pavage.jpg', (3.6, 3.6)), 'toit': ('toit.jpg', (9.0, 4.5)),
           'granit': ('granit.jpg', (6.0, 3.0)), 'jalouse': ('jalouse.jpg', (2.0, 2.0))}
MATS, IDX = [], {}

def materiau(nom, fich, emisif=False, alpha=False, rug=.82, metal=0.):
    m = bpy.data.materials.new('sg_' + nom)
    m.use_nodes = True
    nt, b = m.node_tree, m.node_tree.nodes['Principled BSDF']
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(os.path.join(AS, fich), check_existing=True)
    nt.links.new(tex.outputs['Color'], b.inputs['Base Color'])
    if alpha:
        nt.links.new(tex.outputs['Alpha'], b.inputs['Alpha'])
        try:
            m.blend_method = 'CLIP'
        except Exception:
            pass
    if emisif:
        nt.links.new(tex.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = 1.5
    b.inputs['Roughness'].default_value = rug
    b.inputs['Metallic'].default_value = metal
    MATS.append(m); IDX[nom] = len(MATS) - 1
    return m

for k in TUILEES:
    materiau(k, TUILEES[k][0])
materiau('atlas', 'atlas.jpg')
materiau('lumieres', 'atlas.jpg', emisif=True, rug=.9)
materiau('calque', 'calques.png', alpha=True)

bm = bmesh.new()
UV = bm.loops.layers.uv.new('UVMap')

def uv_rect(table, cle, s, t):
    x, y, w, h = table[cle]
    T = TAILLE if table is RECTS else TC
    s, t = min(max(s, 0.), 1.), min(max(t, 0.), 1.)
    return ((x + s * w) / T, 1 - (y + (1 - t) * h) / T)

def face(pts, mat, rect=None, table=RECTS, uv01=None, tile=None):
    """Face plane : UV dans un rect d'atlas si `rect`, sinon tuilage métrique aligné sur le plan de la face."""
    vs = [bm.verts.new(Vector(p)) for p in pts]
    f = bm.faces.new(vs)
    f.material_index = IDX[mat]
    if rect:
        st = uv01 or [(0, 0), (1, 0), (1, 1), (0, 1)]
        for l, (s, t) in zip(f.loops, st):
            l[UV].uv = uv_rect(table, rect, s, t)
    else:
        t = tile or TUILEES.get(mat, (None, (1., 1.)))[1]
        q = [Vector(v) for v in pts]
        n = (q[1] - q[0]).cross(q[3] - q[0])          # BMFace n'a pas de calc_normal() : normale prise sur les sommets
        if n.length > 1e-9:
            n.normalize()
        else:
            n = Vector((0, 0, 1))
        e = Vector(vs[1].co) - Vector(vs[0].co)
        ua = e.normalized() if e.length > 1e-6 else n.cross(Vector((0, 0, 1))).normalized()
        va = n.cross(ua).normalized()
        for l in f.loops:
            p = l.vert.co
            l[UV].uv = (p.dot(ua) / t[0], p.dot(va) / t[1])
    return f

def plat(p0, p1, p2, p3, sw):
    """Quad d'une couleur plate de l'atlas (pastille 32x32 échantillonnée en son centre)."""
    return face([p0, p1, p2, p3], 'atlas', rect='sw_' + sw, uv01=[(.5, .5)] * 4)

def box(x0, x1, y0, y1, z0, z1, mat='pierre', dessus=None, bas=False, cot=None, rect=None):
    c = cot or mat
    if rect:
        plat((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1), rect)
        plat((x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1), rect)
        plat((x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1), rect)
        plat((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1), rect)
    else:
        face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], c)
        face([(x1, y1, z0), (x0, y1, z0), (x0, y1, z1), (x1, y1, z1)], c)
        face([(x0, y1, z0), (x0, y0, z0), (x0, y0, z1), (x0, y1, z1)], c)
        face([(x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)], c)
    face([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], dessus or mat)
    if bas:
        face([(x0, y1, z0), (x1, y1, z0), (x1, y0, z0), (x0, y0, z0)], mat)

def mur(x0, x1, z0, z1, axe, pos, ouvertures=(), mat='pierre', ep=0.16):
    """Façade percée en cellules. axe='y' : la face est un plan y=pos, l'abscisse court sur x ;
    axe='x' : plan x=pos, l'abscisse court sur y. Chaque ouverture : vitrage en retrait de `ep`, cadre rapporté,
    et fond sombre si `interieur`."""
    xs = sorted({round(v, 4) for v in [x0, x1] + [c for o in ouvertures for c in (o['a'], o['b'])]})
    zs = sorted({round(v, 4) for v in [z0, z1] + [c for o in ouvertures for c in (o['z0'], o['z1'])]})

    def ext(pts):
        """Le polygone dans le sens qui regarde vers l'extérieur de la paroi (EEVEE ne rend qu'une face)."""
        return pts[::-1] if (axe == 'y') == (pos > 0) else pts

    for i in range(len(xs) - 1):
        for k in range(len(zs) - 1):
            a, b, c, d = xs[i], xs[i + 1], zs[k], zs[k + 1]
            ca, cc = (a + b) / 2, (c + d) / 2
            if b - a < 1e-4 or d - c < 1e-4:
                continue
            if any(o['a'] < ca < o['b'] and o['z0'] < cc < o['z1'] for o in ouvertures):
                continue
            pts = ([(a, pos, c), (b, pos, c), (b, pos, d), (a, pos, d)] if axe == 'y'
                   else [(pos, a, c), (pos, b, c), (pos, b, d), (pos, a, d)])
            face(ext(pts), mat)
    for o in ouvertures:
        a, b, c, d = o['a'], o['b'], o['z0'], o['z1']
        e = o.get('ep', ep)
        e_f = o.get('cadre', .07)
        sw_cadre = 'alu' if o.get('mat_cadre') == 'alu' else 'black'
        if axe == 'y':
            gz = pos + e if pos < 0 else pos - e                  # vitrage en retrait dans l'épaisseur du mur
            fb = gz + .12 if pos < 0 else gz - .12                # puis le fond sombre
            vit = [(a, gz, c), (b, gz, c), (b, gz, d), (a, gz, d)]
            fon = [(a, fb, c), (b, fb, c), (b, fb, d), (a, fb, d)]
            fy = pos - .02
            for (px0, px1, pz0, pz1) in ((a, b, c, c + e_f), (a, b, d - e_f, d), (a, a + e_f, c, d), (b - e_f, b, c, d)):
                plat(*ext([(px0, fy, pz0), (px1, fy, pz0), (px1, fy, pz1), (px0, fy, pz1)]), sw_cadre)
        else:
            gx = pos - e if pos > 0 else pos + e
            fb = gx - .12 if pos > 0 else gx + .12
            vit = [(gx, a, c), (gx, b, c), (gx, b, d), (gx, a, d)]
            fon = [(fb, a, c), (fb, b, c), (fb, b, d), (fb, a, d)]
            fx = pos + .02
            for (py0, py1, pz0, pz1) in ((a, b, c, c + e_f), (a, b, d - e_f, d), (a, a + e_f, c, d), (b - e_f, b, c, d)):
                plat(*ext([(fx, py0, pz0), (fx, py1, pz0), (fx, py1, pz1), (fx, py0, pz1)]), sw_cadre)
        if o.get('interieur'):
            face(ext(fon), 'lumieres', rect='interior')
        if o.get('rect'):
            face(ext(vit), 'atlas', rect=o['rect'], uv01=o.get('uv'))
        else:
            face(ext(vit), o.get('verre', 'jalouse'))

# ---------------------------------------------------------------- massifs
# noyaux en retrait de 0,35 derrière les panneaux de façade : posés au nu, ils bouchaient les ouvertures (panneau
# percé et face du massif au même plan). Le noyau A s'arrête au fond de la niche, sinon le vide central serait plein.
NOY = 0.35
box(A_X + NOY, B_X - NOY, Y0 + NOY, Y1 - NOY, PAVE, DALLE_A, 'pierre', bas=True)      # aile gauche, jusqu'au nu
box(B_X - NOY, B2_X + NOY, NICHE + NOY, Y1 - NOY, PAVE, DALLE_A, 'pierre', bas=True)  # derrière la niche
box(B2_X - NOY, C_X - NOY, Y0 + NOY, Y1 - NOY, PAVE, DALLE_C, 'pierre', bas=True)     # corps bas
box(A_X + .06, B2_X - .06, NICHE + .06, Y1 - .06, DALLE_A - .02, DALLE_A, 'toit')
box(B2_X + .02, C_X - .06, Y0 + .06, Y1 - .06, DALLE_C - .02, DALLE_C, 'toit')
# corniches (dalle de rive)
box(A_X - .06, B2_X + .06, Y0 - .06, Y1 + .06, HZ, HZ + .12, 'coping')
box(B2_X - .06, C_X + .06, Y0 - .06, Y1 + .06, CZ, CZ + .12, 'coping')
# local technique et machines
box(-3.6, .2, 2.4, 6.4, DALLE_A, 9.90, 'pierre', dessus='toit')
box(-3.78, .38, 2.22, 6.58, 9.90, 10.02, 'coping')
for (mx0, mx1, my0, my1) in ((-9.0, -7.3, -8.0, -6.9), (-4.6, -2.9, -8.0, -6.9)):
    box(mx0, mx1, my0, my1, DALLE_A, DALLE_A + .22, 'granit')
    box(mx0 + .08, mx1 - .08, my0 + .08, my1 - .08, DALLE_A + .22, DALLE_A + 1.15, 'toit', dessus='jalouse')
box(.4, 1.3, -4.6, -3.5, DALLE_C, DALLE_C + .55, 'toit')

# ---------------------------------------------------------------- façades
mur(A_X, B_X, PAVE, HZ, 'y', Y0, ouvertures=[
    dict(a=-9.30, b=-2.30, z0=6.55, z1=7.90, rect='enseigne', cadre=.04, mat_cadre='alu', ep=.05),
    dict(a=-7.40, b=-3.20, z0=4.00, z1=6.00, rect='verre_haut', interieur=True),
    dict(a=-7.90, b=-3.00, z0=1.05, z1=3.05, rect='win_alu', interieur=True, cadre=.10, mat_cadre='alu')])
mur(B2_X, C_X, PAVE, CZ, 'y', Y0, ouvertures=[
    dict(a=5.40, b=9.60, z0=1.00, z1=2.90, rect='win_bande', interieur=True, cadre=.10, mat_cadre='alu'),
    dict(a=5.90, b=8.10, z0=4.30, z1=6.00, rect='win_noir', interieur=True)])
mur(Y0, Y1, PAVE, CZ, 'x', C_X, ouvertures=[
    dict(a=-9.20, b=-5.20, z0=5.75, z1=6.60, rect='enseigne_petite', cadre=.04, mat_cadre='alu', ep=.05),
    dict(a=-2.00, b=-1.10, z0=3.90, z1=6.90, rect='win_slot', interieur=True),
    dict(a=2.40, b=5.00, z0=4.30, z1=6.00, rect='win_noir', interieur=True),
    dict(a=1.00, b=6.40, z0=1.00, z1=2.90, rect='win_bande', interieur=True, cadre=.10, mat_cadre='alu')])
mur(Y0, Y1, PAVE, HZ, 'x', A_X, ouvertures=[
    dict(a=-4.20, b=-2.40, z0=4.30, z1=6.00, rect='win_noir', interieur=True),
    dict(a=2.40, b=4.20, z0=4.30, z1=6.00, rect='win_noir', interieur=True),
    dict(a=-5.00, b=-3.20, z0=0.40, z1=2.40),
    dict(a=3.20, b=5.00, z0=0.40, z1=2.40)])
mur(A_X, C_X, PAVE, HZ, 'y', Y1, ouvertures=[
    dict(a=-6.50, b=-5.60, z0=4.20, z1=7.00, rect='win_slot', interieur=True),
    dict(a=-3.60, b=-2.00, z0=4.60, z1=6.00, rect='win_noir'),
    dict(a=.40, b=2.80, z0=4.40, z1=6.20, rect='verre_haut'),
    dict(a=-6.00, b=-3.60, z0=0.30, z1=2.50),
    dict(a=-1.20, b=1.20, z0=0.30, z1=2.50),
    dict(a=6.60, b=8.20, z0=0.30, z1=2.30)])

# ---------------------------------------------------------------- niche d'entrée (le « central open frame » de la planche)
mur(B_X + .25, B2_X - .25, PAVE, 7.85, 'y', NICHE, ouvertures=[
    dict(a=1.30, b=4.10, z0=3.58, z1=7.70, rect='verre_vide', interieur=True, cadre=.06),
    dict(a=1.75, b=3.65, z0=PAVE, z1=3.05, rect='porte', interieur=True, cadre=.09, mat_cadre='alu', ep=.03)])
box(B_X + .25, B2_X - .25, NICHE - .10, NICHE + .10, 3.05, 3.58, 'pierre')   # allège saillante entre portes et vitrage
# logo rouge/noir : l'allège est vers NICHE, donc le logo se pose **devant** (y plus négatif), sinon il est dans le mur
face([(2.40, NICHE - .12, 3.10), (3.00, NICHE - .12, 3.10), (3.00, NICHE - .12, 3.59), (2.40, NICHE - .12, 3.59)],
     'atlas', rect='logo')
# jouées évasées de la niche : du nu de la façade au fond, légèrement resserrées
face([(B_X, Y0, PAVE), (B_X + .25, NICHE, PAVE), (B_X + .25, NICHE, 7.85), (B_X, Y0, 7.85)], 'pierre')
face([(B2_X - .25, NICHE, PAVE), (B2_X, Y0, PAVE), (B2_X, Y0, 7.85), (B2_X - .25, NICHE, 7.85)], 'pierre')
# soffite du linteau, face vers le bas
face([(B2_X, Y0 + .02, 7.85), (B_X, Y0 + .02, 7.85), (B_X, NICHE, 7.85), (B2_X, NICHE, 7.85)], 'pierre')
# tableau de maçonnerie au-dessus du vide, au nu de la façade : sans ce bandeau, la dalle de rive flottait dans le vide
mur(B_X, B2_X, 7.85, HZ, 'y', Y0)
# jouée haute (le tableau au-dessus du vitrage) et appliques au-dessus des portes
face([(B_X + .25, NICHE + .06, 7.70), (B2_X - .25, NICHE + .06, 7.70), (B2_X - .25, NICHE + .06, 7.85),
      (B_X + .25, NICHE + .06, 7.85)], 'coping')
for xa in (1.62, 3.78):
    box(xa - .09, xa + .09, NICHE - .14, NICHE - .02, 3.10, 3.26, 'atlas', rect='lght')

# ---------------------------------------------------------------- parcelle
face([(-PX, -PY, PAVE), (PX, -PY, PAVE), (PX, PY, PAVE), (-PX, PY, PAVE)], 'pavage')
for (x0, x1, y0, y1) in ((-PX, PX, -PY, -PY + .45), (-PX, PX, PY - .45, PY),
                         (-PX, -PX + .45, -PY + .45, PY - .45), (PX - .45, PX, -PY + .45, PY - .45)):
    box(x0, x1, y0, y1, .02, PAVE + .02, 'granit', bas=True)
box(-PX - .8, PX + .8, -PY - .8, PY + .8, -.02, .02, 'atlas', rect='bitume')
# muret de jardin et ses poteaux
for (x0, x1, y0, y1) in ((-GX, GX, -GY, -GY + .40), (-GX, GX, GY - .40, GY),
                         (-GX, -GX + .40, -GY + .40, GY - .40), (GX - .40, GX, -GY + .40, GY - .40)):
    box(x0, x1, y0, y1, PAVE, PAVE + .55, 'pierre', dessus='coping')
    box(x0 - .04, x1 + .04, y0 - .04, y1 + .04, PAVE + .55, PAVE + .66, 'coping')
POTS = [(-GX + .2, -GY + .2), (A_X - .2, -GY + .2), (B2_X + .6, -GY + .2), (GX - .2, -GY + .2),
        (-GX + .2, GY - .2), (GX - .2, GY - .2), (-GX + .2, 0.), (GX - .2, 0.),
        (-GX + .2, -6.), (GX - .2, -6.), (-5., GY - .2), (5., GY - .2)]
for (px, py) in POTS:
    box(px - .26, px + .26, py - .26, py + .26, PAVE, PAVE + 1.05, 'pierre', dessus='coping')
# portail de service à l'arrière
for px in (-.75, .75):
    box(px - .25, px + .25, GY - .5, GY + .1, PAVE, PAVE + 1.35, 'pierre', dessus='coping')

# garde-corps : cartes alpha à barreaux. La face doit regarder vers l'extérieur de la parcelle, sinon la carte est
# invisible du côté où l'on regarde (EEVEE ne rend qu'une face).
def rambarde(x0, y0, x1, y1, h=.52, z=None):
    zz = (PAVE + .66) if z is None else z
    pts = [(x0, y0, zz), (x1, y1, zz), (x1, y1, zz + h), (x0, y0, zz + h)]
    n = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[3]) - Vector(pts[0]))
    milieu = Vector(((x0 + x1) / 2, (y0 + y1) / 2, 0))
    if n.dot(milieu) < 0:
        pts = pts[::-1]
    face(pts, 'calque', rect='barreaux', table=CALQ)

FACADE = [(-GX + .46, -GY + .22, .90, -GY + .22), (4.55, -GY + .22, GX - .46, -GY + .22)]
FLANC = [(-GX + .22, -GY + .46, -GX + .22, GY - .46), (GX - .22, -GY + .46, GX - .22, GY - .46)]
FOND = [(-GX + .46, GY - .22, -.95, GY - .22), (.95, GY - .22, GX - .46, GY - .22)]
for seg in FACADE + FLANC + FOND:
    rambarde(*seg)
# porte piétonne du service, au fond
rambarde(-.95, GY - .22, .95, GY - 1.05, h=1.05, z=PAVE)

# ---------------------------------------------------------------- végétal
def carte(cx, cy, z, h, w, rect='feuillage', n=2, decal=24):
    for k in range(n):
        a = math.radians(180 * k / n + decal)
        dx, dy = math.cos(a) * w / 2, math.sin(a) * w / 2
        pts = [(cx - dx, cy - dy, z), (cx + dx, cy + dy, z), (cx + dx, cy + dy, z + h), (cx - dx, cy - dy, z + h)]
        nm = (Vector(pts[1]) - Vector(pts[0])).cross(Vector(pts[3]) - Vector(pts[0]))
        if nm.x == 0 and nm.y == 0:
            nm = Vector((0, 0, 1))
        if nm.dot(Vector((cx, cy, 0))) < 0:            # carte tournée vers le dehors
            pts = pts[::-1]
        face(pts, 'calque', rect=rect, table=CALQ)

def haie(segs, h=.95, pas=.55):
    """Ruban continu : cartes largement chevauchantes (pas 0,55 pour une carte de 1,30 m) et base un peu sous la
    dalle de rive, sinon on voit un jour entre le muret et la haie."""
    for (x0, y0, x1, y1) in segs:
        L = math.hypot(x1 - x0, y1 - y0)
        for k in range(int(L / pas) + 1):
            s = k * pas / L
            carte(x0 + (x1 - x0) * s, y0 + (y1 - y0) * s, PAVE + .50, h, 1.30)

R = .72                                            # retrait de la haie par rapport au garde-corps
haie([(-GX + R, -GY + .42, .80, -GY + .42), (4.65, -GY + .42, GX - R, -GY + .42)])
haie([(-GX + .42, -GY + R, -GX + .42, GY - R), (GX - .42, -GY + R, GX - .42, GY - R)])
haie([(-GX + R, GY - .42, GX - R, GY - .42)])
# Les plants sont dans l'anneau de jardin, et lui seul : la planche ne laisse que ~1,10 m entre le bâti et la bordure
# (façade 403 px pour 449 px d'emprise), donc un palmier placé à l'intérieur de l'emprise perce le toit.
for (px, py, h) in ((-10.95, -7.6, 1.5), (-10.95, 5.4, 1.6), (10.95, -5.2, 1.5), (10.95, 6.6, 1.6),
                    (-3.6, 10.45, 1.5), (6.4, 10.45, 1.6), (-6.8, -10.35, 1.3), (6.2, -10.35, 1.4)):
    carte(px, py, PAVE + .05, h, 1.35, rect='dracaena', n=3, decal=0)
# pots et yuccas de l'entrée
for px in (1.30, 4.20):
    py = -GY + 1.25
    box(px - .30, px + .30, py - .30, py + .30, PAVE, PAVE + .45, 'atlas', rect='pot')
    carte(px, py, PAVE + .42, 1.40, 1.15, rect='dracaena', n=3, decal=0)

# ---------------------------------------------------------------- palmiers (instances de l'asset du jeu)
palm = None
avant_import = set(bpy.data.objects)
try:
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, 'assets/plants/palmier_canaries_grand.glb'))
    apports = [o for o in bpy.data.objects if o not in avant_import and o.type == 'MESH']
    parts = [o for o in apports if 'lod0' in o.name.lower()]
    if parts:
        bpy.ops.object.select_all(action='DESELECT')
        for o in parts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]
        if len(parts) > 1:
            bpy.ops.object.join()
        p = bpy.context.view_layer.objects.active
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        p.name = 'palmier_ref'
        palm = p
        # les LOD1 et LOD2 de l'asset restentait dans la scène et partaient à l'export : des palmiers fantômes
        # au droit de l'origine, sous le bâtiment (2026-11-23, diagnostic du GLB : 7 132 tris au lieu de 4 900)
        for o in apports:
            if o is not palm and 'lod0' not in o.name.lower():
                bpy.data.objects.remove(o, do_unlink=True)
except Exception as exc:
    print('palmiers absents :', exc)

PALS = [(-10.9, -10.2, 1.02, 10), (-10.9, 2.8, .93, 42), (10.9, -10.0, 1.0, 205), (10.9, 10.0, .96, 150),
        (-2.4, 10.4, .88, 300), (1.6, 10.6, 1.05, 62)]
if palm:
    palm.location = (0, 0, -50)                 # la source reste hors champ, seules les instances comptent
    for (px, py, s, rot) in PALS:
        o = bpy.data.objects.new('palmier', palm.data)
        sc.collection.objects.link(o)
        o.location = (px, py, PAVE - .12)
        o.scale = (s, s, s)
        o.rotation_euler = (0, 0, math.radians(rot))

# ---------------------------------------------------------------- export
# Les LOD1/LOD2 de l'asset palmier restent dans la scène après l'import : sans ce nettoyage ils partent à l'export
# et des palmiers fantômes se retrouvent au droit de l'origine, sous la dalle.
deposes = 0
for o in list(bpy.data.objects):
    if o.type == 'MESH' and any(k in o.name.lower() for k in ('lod1', 'lod2')):
        bpy.data.objects.remove(o, do_unlink=True)
        deposes += 1
print('lod 1/2 deposés :', deposes)
me = bpy.data.meshes.new('societe_generale')
bm.to_mesh(me); bm.free()
for m in MATS:
    me.materials.append(m)
bati = bpy.data.objects.new('societe_generale', me)
sc.collection.objects.link(bati)
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO', use_selection=True)
print('written', out, os.path.getsize(out) // 1024, 'ko ; tris', sum(len(p.vertices) - 2 for p in me.polygons),
      'materiaux', len(me.materials), 'palmiers', len(PALS) if palm else 0)

# ---------------------------------------------------------------- images de contrôle
if render_dir:
    os.makedirs(render_dir, exist_ok=True)
    moteurs = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in moteurs else ('BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in moteurs else 'CYCLES')
    sc.render.resolution_x, sc.render.resolution_y = 1400, 900
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.92, .95, .98, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .8
    sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN')); sc.collection.objects.link(sun)
    sun.data.energy = 3.4; sun.rotation_euler = (math.radians(42), 0, math.radians(-28))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    VUES = (('heros', (-15., -22., 5.), (-1., -2., 3.6), 30),
            ('face', (0., -36., 3.6), (0., -4., 4.0), 34),
            ('cote', (36., -1., 3.6), (2., -1., 4.0), 34),
            ('arriere', (-2., 36., 3.8), (0., 4., 4.0), 34),
            ('aerien', (-18., -22., 22.), (0., 0., 1.6), 34),
            ('entree', (2.7, -17., 2.2), (2.7, -6., 3.4), 38))
    for nom, oeil, look, focale in VUES:
        cam.location = oeil; cam.data.lens = focale; cam.data.clip_end = 400
        cam.rotation_euler = (Vector(look) - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(render_dir, 'sg_%s.png' % nom)
        bpy.ops.render.render(write_still=True)
    print('controles', render_dir)
