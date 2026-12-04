"""Palmier dattier (Phoenix dactylifera) d'apres la planche PNG fournie.
Reference mesuree : C:\\Users\\anass\\Pictures\\pngtree-date-palm-tree-on-transparent-background-png-image_12747333.png
  360 x 360 px — couronne sur ~70 % de la hauteur, largeur de couronne = 0,82 x hauteur totale,
  fut 0,62 m de diametre pour ~3,5 m visibles (0,178 x H), pied evase a 0,15 x H ;
  teintes relevees : feuillage (89,94,72) -> (103,104,77), fut (105,86,60) en haut -> (136,113,84) au pied.
Textures dessinees par preparer.py : assets/plants/palmier_dattier/{tronc.jpg, palmes.png}.

    blender -b --python tools/palmier_dattier/build.py -- assets/plants/palmier_dattier.glb [hauteur] [dossier_controle]

Origine au pied, Z vers le haut, hauteur totale 6,8 m par defaut (la planche montre un sujet a fut court et couronne
tres large). Trois niveaux de detail dans le meme fichier, nommes comme les palmiers deja en place dans assets/plants :
  lod0  30 palmes retombantes x 2 rubans vrilles + 6 jeunes palmes dressees + armure de bases de feuilles
  lod1  18 palmes x 1 ruban, armure a 10
  lod2  10 palmes x 1 ruban court (grandes distances ; l'imposteur se emballe avec tools/plants/pack_billboards.py)
"""
import bpy, bmesh, math, os, sys, random
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
TOOLS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(TOOLS)
out = os.path.abspath(argv[0]) if argv else os.path.join(ROOT, 'assets/plants/palmier_dattier.glb')
H = float(argv[1]) if len(argv) > 1 else 6.8
controle = os.path.abspath(argv[2]) if len(argv) > 2 else None
TEX = os.path.join(ROOT, 'assets/plants/palmier_dattier')

# proportions relevees, exprimees dans la HAUTEUR FINALE H (et non dans une echelle intermediaire que la
# normalisation multipliait ensuite de 1,37 : le tronc devenait trop gros et la couronne trop large).
# La planche donne : sommet du fût a ~0,58 H, jeunes palmes qui montent jusqu'au sommet (0,42 H au-dessus du fût),
# palmes externes retombant a ~0,30 H, largeur de couronne 0,82 H, diametre du fût 0,089 H, pied 0,15 H.
H_APEX = 0.58 * H          # sommet du fût
R_MILIEU = 0.0445 * H      # diametre releve 0,089 H (29 px sur 327)
R_PIED = 0.075 * H         # pied evase : diametre 0,15 H
R_SOMMET = 0.040 * H
R_COURONNE = 0.41 * H      # rayon de couronne = 0,82 H / 2
D_RETOMBE = 0.30 * H       # les palmes externes pendent de 0,58 H a ~0,28 H
L_PALME = 0.095 * H        # demi-envergure d'une palme : la planche montre des palmes larges et jointives
EPS = random.Random(5)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

# ---------------------------------------------------------------- matieres
def mat_img(nom, fich, alpha=False):
    m = bpy.data.materials.new(nom)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    t = m.node_tree.nodes.new('ShaderNodeTexImage')
    t.image = bpy.data.images.load(os.path.join(TEX, fich), check_existing=True)
    m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .85
    if alpha:
        m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha'])
        try:
            m.blend_method = 'CLIP'
            m.show_transparent_back = False
        except Exception:
            pass
    return m


MATS = [mat_img('palmier_dattier_tronc', 'tronc.jpg'), mat_img('palmier_dattier_palmes', 'palmes.png', alpha=True)]
PW, PH, COLS, ROWS = 512, 1024, 2, 3        # palmes.png : 6 cellules, chaque palme court du bas vers le haut
EMPRISE = 0.44                              # demi-envergure des pinnes dans une cellule, dessinee par preparer.py


def uv_palme(t, cellule, cote):
    """UV d'un bord de ruban : t = 0 au pied de la palme, 1 a la pointe ; cote = -1 ou +1."""
    r, c = divmod(cellule, COLS)
    u = (c + 0.5 + cote * EMPRISE) / COLS
    v = 1 - (r + 0.97 - 0.94 * t) / ROWS
    return (u, v)


def uv_fut(p):
    return ((math.atan2(p.y, p.x) / (2 * math.pi)) % 1.0, p.z / H)


def construire_fut(bm, nb_anneaux=26, nb_pts=16):
    """Fut legerement courbe, pied evase, renflements des couronnes de bases ; UV u sur le tour, v sur la hauteur."""
    anneaux = []
    for i in range(nb_anneaux + 1):
        u = i / nb_anneaux
        z = u * H_APEX
        if u < .10:
            r = R_PIED + (R_MILIEU - R_PIED) * (u / .10) ** .5
        else:
            r = R_MILIEU + (R_SOMMET - R_MILIEU) * (u - .10) / .90
        r *= 1 + .05 * math.sin(u * 21.0)
        if u > .78:                                       # renflement sous la couronne : l'accumulation des bases
            r *= 1 + .22 * (u - .78) / .22
        porte = 0.020 * H * math.sin(min(u, 1.0) * math.pi * .8)
        anneau = []
        for k in range(nb_pts):
            a = 2 * math.pi * k / nb_pts
            p = Vector((r * math.cos(a), r * math.sin(a), z)) + Vector((porte, 0, 0))
            anneau.append(bm.verts.new(p))
        anneaux.append(anneau)
    uvl = bm.loops.layers.uv.active
    for a0, a1 in zip(anneaux, anneaux[1:]):
        for k in range(nb_pts):
            j = (k + 1) % nb_pts
            f = bm.faces.new((a0[k], a0[j], a1[j], a1[k]))
            f.material_index = 0
            for l in f.loops:
                l[uvl].uv = uv_fut(l.vert.co)
    bm.faces.new(tuple(reversed(anneaux[0]))).material_index = 0
    bm.faces.new(anneaux[-1]).material_index = 0
    return anneaux[-1][0].co, anneaux[-1][0].co.z


def armure(bm, z0, r, n=14, h=0.30):
    """Bases de feuilles persistantes : le collet elargi et dechire du sommet, comme sur la planche."""
    uvl = bm.loops.layers.uv.active
    for k in range(n):
        a = 2 * math.pi * (k + .5) / n + EPS.uniform(-.06, .06)
        rr = r * 1.12
        pts = [Vector((rr * math.cos(a), rr * math.sin(a), z0 - h * .15)),
               Vector((rr * .72 * math.cos(a + .30), rr * .72 * math.sin(a + .30), z0 - h * .15)),
               Vector((rr * .55 * math.cos(a + .15), rr * .55 * math.sin(a + .15), z0 + h))]
        vs = [bm.verts.new(p) for p in pts]
        f = bm.faces.new(vs)
        f.material_index = 0
        for l in f.loops:
            l[uvl].uv = uv_fut(l.vert.co)


def palmes(bm, apex, nb, seg=14, vrille=(.62, -.62), jeunes=6, pendantes=0):
    """Rubans de palmes en courbe parametree (rayon, hauteur) et non en tangente qui tourne : c'est ce qui donne
    le dome de la planche — les palmes sortent, s'etendent au maximum un peu sous le sommet, puis pendent.
    La version « direction qui balaie un angle » faisait des coudes recroquevilles sur le fut.
    `pendantes` : palmes courtes qui retombent contre le fut — sans elles le tronc reste nu au milieu, ce que la
    planche ne montre pas (la masse de feuillage descend tout contre l'arbre jusqu'a ~0,30 H)."""
    uvl = bm.loops.layers.uv.active
    ax, ay, az_ = apex
    for i in range(nb + pendantes):
        az = 2 * math.pi * (i * 0.61803398875) + EPS.uniform(-.09, .09)     # angle d'or : couronne régulière
        if i >= nb:                                                          # palmes pendantes contre le fût
            q = (i - nb) / max(pendantes - 1, 1)
            Rf = R_COURONNE * (0.20 + 0.16 * q)
            Df = D_RETOMBE * (0.72 + 0.30 * q)
            Wf = L_PALME * .72
            cellule = EPS.choice([1, 3, 5])                                  # les plus sombres, elles sont dessous
            coud = .05
        elif i < jeunes:                                                     # jeunes palmes : elles arrondissent le
            q = (i % 7) / 6.0                                                # sommet et l'atteignent — sur la planche le
            Rf = R_COURONNE * (0.20 + 0.46 * q)                              # feuillage monte 0,42 H au-dessus du fut,
            Df = -H * (0.42 - 0.16 * q)                                      # et forme un bosselage dense, pas des
            Wf = L_PALME * (0.72 + 0.30 * q)                                 # pointes espacees qui laissent voir le fut
            cellule = (2, 4, 0, 2)[i % 4]                                    # claires, avec deux moyennes
            coud = .1
        else:
            # toute la gamme d'inclinaison, sinon la couronne est une ombrelle a pointe : la planche montre un dome
            # large et assez plat — les palmes du milieu sortent presque a l'horizontale, seules les externes pendent
            et = (i - jeunes) / max(nb - jeunes - 1, 1)
            Rf = R_COURONNE * (0.62 + 0.38 * et ** 0.70) * (1 + EPS.uniform(-.04, .04))
            Df = D_RETOMBE * (-0.45 + 1.45 * et ** 0.85)
            Wf = L_PALME * (0.82 + 0.30 * et)
            # tons par étage : le dessus de la planche est pâle et son intérieur est sombre — les cellules claires
            # vont aux palmes hautes, les sombres aux palmes externes et basses
            cellule = EPS.choice([2, 4]) if et < .45 else EPS.choice([0, 1, 3, 5])
            coud = 0.30 - 0.08 * et
        pts, demis = [], []
        for k in range(seg + 1):
            t = k / seg
            r = Rf * math.sin(1.5708 * min(t / .85, 1.0)) ** .62 * (1 - coud * max(t - .80, 0.) / .20)
            # voute : la palme s'eleve d'abord (0,10 H), puis retombe. Sans ce terme les palmes partent a plat et la
            # couronne est un parasol ; la planche montre un dome qui depasse le sommet du fut.
            voute = (0.10 * H if Df > 0 else 0.04 * H) * math.sin(math.pi * min(t * 1.12, 1.0))
            z = az_ + voute - Df * (t ** 1.7)
            pts.append(Vector((ax + r * math.cos(az), ay + r * math.sin(az), z)))
            demis.append(Wf * math.sin(math.pi * min(.06 + .92 * t, 1.)) ** .5 * (1 - .38 * t ** 3))
        for phi in vrille:
            gauche, droite = [], []
            for k in range(seg + 1):
                tang = pts[min(k + 1, seg)] - pts[max(k - 1, 0)]
                if tang.length < 1e-6:
                    tang = Vector((1, 0, 0))
                tang.normalize()
                base = tang.cross(Vector((0, 0, 1)))
                if base.length < 1e-4:
                    base = Vector((math.cos(az + 1.5708), math.sin(az + 1.5708), 0))
                base.normalize()
                axe = Matrix.Rotation(phi, 4, tang) @ base                   # le ruban pivote autour du rachis
                gauche.append(bm.verts.new(pts[k] + axe * demis[k]))
                droite.append(bm.verts.new(pts[k] - axe * demis[k]))
            for k in range(seg):
                f = bm.faces.new((gauche[k], gauche[k + 1], droite[k + 1], droite[k]))
                f.material_index = 1
                uv = [uv_palme(k / seg, cellule, 1), uv_palme((k + 1) / seg, cellule, 1),
                      uv_palme((k + 1) / seg, cellule, -1), uv_palme(k / seg, cellule, -1)]
                for l, q in zip(f.loops, uv):
                    l[uvl].uv = q


def objet(nom, bm):
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    for m in MATS:
        me.materials.append(m)
    o = bpy.data.objects.new(nom, me)
    sc.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- trois niveaux de detail
lod0 = bmesh.new(); lod0.loops.layers.uv.new('UVMap')
apex, z_apex = construire_fut(lod0)
armure(lod0, z_apex - .28, R_SOMMET, n=16, h=.34)
palmes(lod0, apex, nb=46, seg=14, vrille=(.95, 0., -.95), jeunes=14, pendantes=14)

lod1 = bmesh.new(); lod1.loops.layers.uv.new('UVMap')
apex1, z1 = construire_fut(lod1, nb_anneaux=14, nb_pts=10)
armure(lod1, z1 - .28, R_SOMMET, n=10, h=.30)
palmes(lod1, apex1, nb=20, seg=9, vrille=(.7, -.7), jeunes=12, pendantes=8)

lod2 = bmesh.new(); lod2.loops.layers.uv.new('UVMap')
apex2, z2 = construire_fut(lod2, nb_anneaux=8, nb_pts=8)
palmes(lod2, apex2, nb=12, seg=6, vrille=(0.0,), jeunes=3)

O = [objet('lod0_palmier_dattier', lod0), objet('lod1_palmier_dattier', lod1), objet('lod2_palmier_dattier', lod2)]

# L'argument [hauteur] doit designer la HAUTEUR REELLE du palmier, pas l'echelle des formules : on mesure la
# silhouette rendue (fût + palmes dressees) et on ramene l'ensemble a cette hauteur, pied pose au z = 0.
zs = [v.co.z for v in O[0].data.vertices]
K = H / (max(zs) - min(zs))
for o in O:
    o.scale = (K, K, K)
    o.location = (0, 0, -min(zs) * K)
print('échelle %.4f : silhouette %.2f m -> %.2f m' % (K, max(zs) - min(zs), H))

# ---------------------------------------------------------------- export
os.makedirs(os.path.dirname(out), exist_ok=True)
bpy.ops.object.select_all(action='SELECT')
# cuire l'echelle et le decalage dans les sommets : sinon le GLB porte un node scale/translation, et les outils qui
# lisent les accessors (contrôle de dimensions, placement au sol du jeu) voient un palmier de 4,97 m au lieu de 6,80 m
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', export_image_format='AUTO', use_selection=True,
                          export_apply=True, export_yup=True)
for o in O:
    print('%-24s %5d tris' % (o.name, sum(len(p.vertices) - 2 for p in o.data.polygons)))
print('ecrit', out, '%.0f ko' % (os.path.getsize(out) / 1e3))

# ---------------------------------------------------------------- images de controle
if controle:
    os.makedirs(controle, exist_ok=True)
    moteurs = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items]
    sc.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in moteurs else 'BLENDER_EEVEE_NEXT'
    sc.render.resolution_x, sc.render.resolution_y = 900, 900
    sc.render.film_transparent = True
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (.94, .95, .96, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = .75
    for o in O[1:]:
        o.hide_render = True
    # cadrage : avec un 50 mm (champ vertical ~40 deg), il faut reculer de ~2 hauteurs pour cadrer un
    # palmier dont la couronne fait deja 0,82 H de large. A 3 m, la camera etait dans les palmes.
    for nom, oeil in (('face', (0, -2.0 * H, .50 * H)),
                      ('trois_quarts', (-1.55 * H, -1.55 * H, .62 * H))):
        cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
        sc.collection.objects.link(cam); sc.camera = cam
        cam.location = oeil; cam.data.lens = 50
        cible = Vector((0, 0, .48 * H))
        cam.rotation_euler = (cible - Vector(oeil)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(controle, 'palmier_%s.png' % nom)
        bpy.ops.render.render(write_still=True)
        bpy.data.objects.remove(cam, do_unlink=True)
    print('controles', controle)






