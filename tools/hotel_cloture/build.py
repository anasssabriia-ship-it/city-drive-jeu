"""Le site au sud-ouest du rond-point Val d'Anfa (2026-11-11, traits de l'utilisateur -> plan.json) :
- rouge : l'hôtel (refine de Codex, hotel_balcons_reference_refine), étiré sur l'emprise tracée, façade vers la corniche ;
- bleu : l'immeuble courbe (refine de Codex), son bloc blanc contre le bout de l'immeuble blanc, la lame courbe au sud-ouest ;
- jaune : le mur méditerranéen fortifié, AFFINÉ (l'utilisateur : « pas bien généré ») et posé le long du tracé : soubassement,
  enduit à la chaux vieilli (coulures, bas sali, écaillures de la planche), bandeau et merlons arrondis, piliers d'angle,
  côté corniche la tour-porte crénelée (claveaux et piédroits en blocs de pierre ocre, porte de bois en retrait), le mur au
  coffret électrique, le portail charretier sous un toit de tuiles canal vernissées (tuiles en relief), le haut mur à la
  bougainvillée ; derrière, les arbustes et palmiers de la corniche ;
- vert : la clôture modulaire de la planche (muret béton 1,00 m + panneau grillagé 0,80 m dans un cadre, poteaux
  0,30 x 0,30 à chapeau tous les 3 m au plus) et derrière une masse d'arbustes (l'Ixora de la corniche, en grand) et des
  palmiers dattiers (ceux de la corniche, en props).
Sorties : assets/hotel_cloture/{hotel,immeuble,mur,cloture}.glb (coordonnées du monde), zone.json, palmiers.props.json.
    blender -b --python tools/hotel_cloture/build.py [-- hotel immeuble mur cloture zone]"""
import bpy, bmesh, json, math, sys, random, os
from pathlib import Path
from mathutils import Vector, Matrix
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/hotel_cloture'; TX = OUT / 'tex'; MED = ROOT / 'assets/models_touche_claude/mur_mediterraneen_fortifie/textures'
PL = json.loads((HERE / 'plan.json').read_text())
ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else ['hotel', 'immeuble', 'mur', 'cloture', 'zone']
rnd = random.Random(7)
A = lambda p: np.array(p, float)


def G(x, z, h):
    return Vector((float(x), -float(z), float(h)))           # jeu (x, z), hauteur -> Blender


def vide():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def exporte(path):
    for o in bpy.context.scene.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='AUTO')
    print('écrit', path.name, path.stat().st_size // 1024, 'ko')


# ============================================================================== les deux bâtiments de Codex
def pose(src, coin_local, C, F, n, s=(1, 1, 1)):
    """Le modèle (façade vers -Y, x le long de la façade) : +x local -> F, +y local -> n (jeu), coin_local -> C."""
    bpy.ops.import_scene.gltf(filepath=str(src))
    f3 = Vector((F[0], -F[1], 0)); s3 = Vector((n[0], -n[1], 0))
    R = Matrix(((f3.x, s3.x, 0), (f3.y, s3.y, 0), (0, 0, 1))); assert R.determinant() > .99, R.determinant()
    S = Matrix.Diagonal((*s, 1))
    c = R @ (S.to_3x3() @ Vector((*coin_local, 0)))
    T = Matrix.Translation(G(C[0], C[1], 0) - c) @ R.to_4x4() @ S
    for o in bpy.context.scene.objects:
        if o.parent is None: o.matrix_world = T @ o.matrix_world


def rep(p, q):
    d = A(q) - A(p); return d / np.linalg.norm(d)


if 'hotel' in ARGS:
    vide(); H = PL['hotel']; S_, E_, W_ = A(H['S']), A(H['E']), A(H['W'])
    L, D = np.linalg.norm(E_ - S_), np.linalg.norm(W_ - S_)
    sx, sy = L / 25.6, D / 18.8                                 # (fondations 25,6 x 18,8 m sur l'emprise tracée)
    print('hôtel', round(L, 1), 'x', round(D, 1), 'm ; échelles', round(sx, 3), round(sy, 3))
    pose(ROOT / 'assets/models_touche_claude/hotel_balcons_reference_refine/hotel_balcons_reference_refine.glb',
         (-12.8, -2.5), S_, rep(S_, E_), rep(S_, W_), (sx, sy, sy))
    exporte(OUT / 'hotel.glb')

if 'immeuble' in ARGS:
    vide(); I = PL['immeuble']; C = A(I['C']); F = A(I['F'])
    n = A(I['Cs']) - C; n -= F * (n @ F); n /= np.linalg.norm(n)
    pose(ROOT / 'assets/models_touche_claude/immeuble_courbe_contemporain_refine/immeuble_courbe_contemporain_refine.glb',
         (-15.5, -3.0), C, F, n)
    exporte(OUT / 'immeuble.glb')


# ============================================================================== maillages par matière
def mat(name, color=(1, 1, 1), rough=.85, metal=0., tex=None, alpha=False, two=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not two
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[c / 255 if max(color) > 1 else c for c in color], 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP'
    return m


class Mesh:
    def __init__(s, mats): s.M = mats; s.B = {k: bmesh.new() for k in mats}

    def quad(s, k, pts, uvs, out=None):
        b = s.B[k]; vs = [b.verts.new(p) for p in pts]; f = b.faces.new(vs); lay = b.loops.layers.uv.verify()
        for l, uv in zip(f.loops, uvs): l[lay].uv = uv
        f.normal_update()
        if out is not None and f.normal.dot(out) < 0: f.normal_flip()
        return f

    def objets(s, name):
        for k, b in s.B.items():
            if not b.faces: continue
            bmesh.ops.triangulate(b, faces=b.faces[:])
            me = bpy.data.meshes.new(f'{name}_{k}'); b.normal_update(); b.to_mesh(me); me.materials.append(s.M[k])
            bpy.context.collection.objects.link(bpy.data.objects.new(f'{name}_{k}', me))


class Rep:
    """Repère d'un tronçon : u le long (de P vers Q), w vers l'extérieur (o), h vers le haut."""
    def __init__(s, P, Q, o):
        s.P = A(P); s.t = rep(P, Q); s.o = A(o); s.L = float(np.linalg.norm(A(Q) - A(P)))

    def __call__(s, u, w, h):
        p = s.P + s.t * u + s.o * w; return G(p[0], p[1], h)

    def dirv(s, u, w, h):
        p = s.t * u + s.o * w; return Vector((p[0], -p[1], h))


def boite(M, k, R, u0, u1, w0, w1, h0, h1, su=1., sv=1., faces='all', kh=None):
    """Boîte dans le repère R ; UV au mètre (u ou w -> U / su, h -> V / sv ; dessus : u, w)."""
    c = R((u0 + u1) / 2, (w0 + w1) / 2, (h0 + h1) / 2)
    def q(kk, pts, uvs):
        cen = sum(pts, Vector()) / 4; M.quad(kk, pts, uvs, out=cen - c)
    for w in (w0, w1):                                          # faces longues
        q(k, [R(u0, w, h0), R(u1, w, h0), R(u1, w, h1), R(u0, w, h1)], [(u0 / su, h0 / sv), (u1 / su, h0 / sv), (u1 / su, h1 / sv), (u0 / su, h1 / sv)])
    for u in (u0, u1):                                          # bouts
        q(k, [R(u, w0, h0), R(u, w1, h0), R(u, w1, h1), R(u, w0, h1)], [(w0 / su, h0 / sv), (w1 / su, h0 / sv), (w1 / su, h1 / sv), (w0 / su, h1 / sv)])
    q(kh or k, [R(u0, w0, h1), R(u1, w0, h1), R(u1, w1, h1), R(u0, w1, h1)], [(u0 / su, w0 / sv), (u1 / su, w0 / sv), (u1 / su, w1 / sv), (u0 / su, w1 / sv)])
    if faces == 'all':
        q(kh or k, [R(u0, w0, h0), R(u1, w0, h0), R(u1, w1, h0), R(u0, w1, h0)], [(0, 0), (1, 0), (1, 1), (0, 1)])


def prisme_profil(M, k, R, prof, w0, w1, su=1., sv=1.):
    """Profil (u, h) fermé (convexe), extrudé de w0 à w1 (merlons arrondis, claveaux)."""
    c = sum((R(u, (w0 + w1) / 2, h) for u, h in prof), Vector()) / len(prof)
    n = len(prof)
    for w in (w0, w1):
        b = M.B[k]; vs = [b.verts.new(R(u, w, h)) for u, h in prof]; f = b.faces.new(vs); lay = b.loops.layers.uv.verify()
        for l, (u, h) in zip(f.loops, prof): l[lay].uv = (u / su, h / sv)
        f.normal_update()
        if f.normal.dot(R(0, w, 0) - R(0, (w0 + w1) / 2, 0)) < 0: f.normal_flip()
    for i in range(n):
        (ua, ha), (ub, hb) = prof[i], prof[(i + 1) % n]
        pts = [R(ua, w0, ha), R(ub, w0, hb), R(ub, w1, hb), R(ua, w1, ha)]
        cen = sum(pts, Vector()) / 4; s = math.hypot(ub - ua, hb - ha)
        M.quad(k, pts, [(0, w0 / sv), (s / su, w0 / sv), (s / su, w1 / sv), (0, w1 / sv)], out=cen - c)


def demi_tube(M, k, a, b, up, r0, r1, seg=7, uv0=0.):
    """Tuile canal : demi-cylindre de a à b (Vector), bombé vers 'up', rayon r0 en a, r1 en b."""
    d = (b - a); L = d.length; d.normalize(); s = d.cross(up).normalized(); u2 = s.cross(d).normalized()
    if u2.dot(up) < 0: u2 = -u2
    ring = lambda p, r: [p + (s * math.cos(math.pi * i / seg) + u2 * math.sin(math.pi * i / seg)) * r for i in range(seg + 1)]
    ra, rb = ring(a, r0), ring(b, r1)
    for i in range(seg):
        pts = [ra[i], ra[i + 1], rb[i + 1], rb[i]]; cen = sum(pts, Vector()) / 4
        M.quad(k, pts, [(i / seg, uv0), ((i + 1) / seg, uv0), ((i + 1) / seg, uv0 + L), (i / seg, uv0 + L)], out=cen - (a + b) / 2)


# ============================================================================== les plantes de la corniche
def plantes():
    """L'Ixora de la corniche (assets/plants/ixora.glb) : gabarits joints par LOD, avec ou sans fleurs."""
    avant = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/plants/ixora.glb'))
    new = [o for o in bpy.data.objects if o not in avant]
    for o in new:
        if o.type == 'MESH':
            mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
    gab = {}
    for lod in ('lod1', 'lod2'):
        for fleurs in (False, True):
            parts = [o for o in new if o.type == 'MESH' and o.name.startswith(lod + '_') and (fleurs or 'bud' not in o.name)]
            cp = [o.copy() for o in parts]
            for o in cp: o.data = o.data.copy(); bpy.context.collection.objects.link(o)
            bpy.ops.object.select_all(action='DESELECT')
            for o in cp: o.select_set(True)
            bpy.context.view_layer.objects.active = cp[0]; bpy.ops.object.join()
            j = bpy.context.object; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            j.name = f'ixora_{lod}_{"fleurs" if fleurs else "vert"}'; gab[(lod, fleurs)] = j
    for o in new: bpy.data.objects.remove(o)
    # (2026-11-14) bougainvillée : l'Ixora en fleurs n'a que de petits boutons rouges, invisibles de loin -> une copie dont
    # deux feuillages sur trois sont teintés magenta (les bractées de la bougainvillée), facteur de couleur glTF (multiply)
    b = gab[('lod1', True)].copy(); b.data = b.data.copy(); bpy.context.collection.objects.link(b); b.name = 'ixora_lod1_bouga'
    for i, m in enumerate(b.data.materials):
        if m and 'leaf' in m.name.lower() and m.name.lower().endswith('01d'):      # un feuillage sur trois : le vert reste mêlé
            c = m.copy(); c.name = m.name + '_bouga'; nt = c.node_tree
            for nd in nt.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image:
                    im = nd.image.copy(); im.name = nd.image.name + '_bouga'
                    px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
                    lum = px[:, :3] @ np.array([.3, .59, .11], np.float32)
                    k = np.clip(.45 + 1.3 * lum, 0, 1.1)[:, None]
                    # (2026-11-14, l'utilisateur : « trop rose », planche du mur fortifié) bractées pourpre-magenta plus
                    # sombres et en grappes (masque de taches), le reste du feuillage reste vert
                    W, H = nd.image.size; rg = np.random.default_rng(3)
                    tache = rg.random((max(2, H // 24), max(2, W // 24))).astype(np.float32)
                    tache = np.kron(tache, np.ones((24, 24), np.float32))[:H, :W]
                    tache = np.pad(tache, ((0, max(0, H - tache.shape[0])), (0, max(0, W - tache.shape[1]))), mode='edge').ravel()
                    pourpre = np.clip(np.array([.62, .10, .40], np.float32) * k, 0, 1)
                    mel = np.clip((tache - .45) * 4, 0, 1)[:, None]
                    px[:, :3] = px[:, :3] * (1 - mel) + pourpre * mel
                    im.pixels = px.ravel().tolist(); im.pack(); nd.image = im
            b.data.materials[i] = c
    gab[('lod1', 'bouga')] = b
    return gab


def instance(g, x, z, h, s, yaw=None, nom='arbuste'):
    o = g.copy(); bpy.context.collection.objects.link(o); o.name = nom
    o.location = G(x, z, h); o.rotation_euler = (0, 0, rnd.uniform(0, 6.283) if yaw is None else yaw)
    o.scale = s if isinstance(s, tuple) else (s, s, s * rnd.uniform(.82, .95))
    return o


PALMIERS = []


def palmier(x, z):
    PALMIERS.append(['palm_date_free', round(float(x), 2), 0, round(float(z), 2), round(rnd.uniform(0, 6.283), 3)])


def interieur(P):
    """Centre du polygone fermé par la polyligne (pour savoir de quel côté est le terrain)."""
    P = A(P); x, z = P[:, 0], P[:, 1]; a = x * np.roll(z, -1) - np.roll(x, -1) * z
    return np.array([((x + np.roll(x, -1)) * a).sum(), ((z + np.roll(z, -1)) * a).sum()]) / (3 * a.sum())


# ============================================================================== le mur méditerranéen (affiné)
if 'mur' in ARGS:
    vide()
    M = Mesh({'enduit': mat('mm_enduit_chaux_vieilli', tex=TX / 'enduit_vieilli.jpg', rough=.92),
              'socle': mat('mm_soubassement', (205, 198, 184), .95),
              'blanc': mat('mm_enduit_bandeau', (238, 234, 224), .9),
              'ocre': mat('mm_pierre_ocre', tex=TX / 'pierre_ocre_blocs.jpg', rough=.88),
              'porte': mat('mm_bois_porte_blanchi', tex=MED / 'bois_porte.jpg', rough=.8),
              'ombre': mat('mm_ombre_embrasure', (70, 64, 56), 1.),
              'tuile': mat('mm_tuiles_vernissees_olive', tex=TX / 'tuile_olive.jpg', rough=.45),
              'tuile_f': mat('mm_tuiles_fond', (84, 92, 56), .7),
              'metal': mat('mm_coffret_metal', (165, 167, 165), .45, .5),
              'fer': mat('mm_ferrures', (40, 38, 36), .6, .6)})
    P = [A(p) for p in PL['mur']]                    # A (contre l'hôtel) -> K -> B -> S (angle de l'hôtel, côté corniche)
    ci = interieur(P + [A(PL['hotel']['W'])])
    T = .40; E = .30                                # épaisseur du mur ; profondeur du soubassement sous le sol

    def merlons(R, u0, u1, h, w, hm, gap, w0=-T / 2 - .01, w1=T / 2 + .01, k='blanc'):
        n = int((u1 - u0 + gap) / (w + gap));
        if n < 1: return
        off = (u1 - u0 - (n * w + (n - 1) * gap)) / 2
        for i in range(n):
            cx = u0 + off + w / 2 + i * (w + gap); hc = h + hm - w / 2
            prof = [(cx - w / 2, h), (cx + w / 2, h)] + [(cx + w / 2 * math.cos(a), hc + w / 2 * math.sin(a)) for a in [math.pi * j / 10 for j in range(1, 10)]] + [(cx - w / 2, hc)]
            prisme_profil(M, k, R, prof, w0, w1, .5, .5)

    def mur_simple(R, u0, u1, H, mer):
        if u1 - u0 < .05: return
        boite(M, 'socle', R, u0, u1, -T / 2 - .04, T / 2 + .04, -E, .32, 1, 1)
        boite(M, 'enduit', R, u0, u1, -T / 2, T / 2, .32, H, 6., 3., kh='blanc')
        boite(M, 'blanc', R, u0 - .02, u1 + .02, -T / 2 - .06, T / 2 + .06, H, H + .1)            # bandeau
        merlons(R, u0 + .05, u1 - .05, H + .1, *mer)

    def pilier(R, u, H, cote=.62):
        boite(M, 'socle', R, u - cote / 2 - .04, u + cote / 2 + .04, -cote / 2 - .04, cote / 2 + .04, -E, .32)
        boite(M, 'enduit', R, u - cote / 2, u + cote / 2, -cote / 2, cote / 2, .32, H, 6., 3., kh='blanc')
        boite(M, 'blanc', R, u - cote / 2 - .06, u + cote / 2 + .06, -cote / 2 - .06, cote / 2 + .06, H, H + .12)
        boite(M, 'blanc', R, u - cote / 2 + .05, u + cote / 2 - .05, -cote / 2 + .05, cote / 2 - .05, H + .12, H + .2)

    def tour(R, u0):
        """Tour-porte 4 m : arc en plein cintre (claveaux de pierre), piédroits en blocs, porte en retrait, corniche et
        créneaux ocre ; plus épaisse que le mur (w de -0,38 à +0,38)."""
        W0, W1, Ht = -.38, .38, 4.15; uc = u0 + 2.0; ro = .86; hs = 2.55; ha = hs + ro
        boite(M, 'socle', R, u0 - .04, u0 + 4.04, W0 - .04, W1 + .04, -E, .32)
        for a, b in ((u0, uc - ro), (uc + ro, u0 + 4)):
            boite(M, 'enduit', R, a, b, W0, W1, .32, Ht, 6., 3., kh='blanc')
        boite(M, 'enduit', R, uc - ro, uc + ro, W0, W1, ha, Ht, 6., 3., kh='blanc')
        arc = [(uc + ro * math.cos(math.pi * i / 18), hs + ro * math.sin(math.pi * i / 18)) for i in range(19)]
        for (ua, ha_), (ub, hb_) in zip(arc, arc[1:]):            # écoinçons (devant, derrière) et intrados
            for w in (W0, W1):
                M.quad('enduit', [R(ua, w, ha_), R(ub, w, hb_), R(ub, w, ha), R(ua, w, ha)], [(ua / 6, ha_ / 3), (ub / 6, hb_ / 3), (ub / 6, ha / 3), (ua / 6, ha / 3)], out=R.dirv(0, w, 0))
            mid = R((ua + ub) / 2, 0, (ha_ + hb_) / 2); cen = R(uc, 0, hs)
            M.quad('blanc', [R(ua, W0, ha_), R(ub, W0, hb_), R(ub, W1, hb_), R(ua, W1, ha_)], [(0, 0), (1, 0), (1, 1), (0, 1)], out=cen - mid)
        for u in (uc - ro, uc + ro):                                # tableaux de la baie (sous la naissance)
            M.quad('blanc', [R(u, W0, .32), R(u, W1, .32), R(u, W1, hs), R(u, W0, hs)], [(0, 0), (1, 0), (1, 1), (0, 1)], out=R.dirv(uc - u, 0, 0))
        # claveaux : 13 blocs séparés par des joints, saillie 5 cm, anneau 0,30 m ; clé un peu plus haute
        nv = 13; Wf = W1 + .05
        for i in range(nv):
            a0 = math.pi * (i + .03) / nv; a1 = math.pi * (i + .97) / nv; ext = .30 + (.06 if i == nv // 2 else 0)
            prof = [(uc + ro * math.cos(a0), hs + ro * math.sin(a0)), (uc + ro * math.cos(a1), hs + ro * math.sin(a1)),
                    (uc + (ro + ext) * math.cos(a1), hs + (ro + ext) * math.sin(a1)), (uc + (ro + ext) * math.cos(a0), hs + (ro + ext) * math.sin(a0))]
            prisme_profil(M, 'ocre', R, prof[::-1], W1 - .02, Wf, 1., .5)
        for s_ in (-1, 1):                                          # piédroits : blocs alternés 0,30 / 0,42
            h = .32; i = 0
            while h < hs - .05:
                hh = min(.42 if i % 2 else .36, hs - h); larg = .30 if i % 2 else .40
                u_in = uc + s_ * ro; u_out = u_in + s_ * larg
                boite(M, 'ocre', R, min(u_in, u_out), max(u_in, u_out), W1 - .02, Wf, h + .012, h + hh - .012, 1., .5)
                h += hh; i += 1
        boite(M, 'ocre', R, uc - ro - .2, uc + ro + .2, W1 - .1, W1 + .3, 0, .14)            # seuil
        # porte de bois en retrait (planches de la planche), demi-lune pleine au-dessus
        Wp = -.02
        M.quad('porte', [R(uc - ro, Wp, .14), R(uc + ro, Wp, .14), R(uc + ro, Wp, hs), R(uc - ro, Wp, hs)], [(0, 0), (1, 0), (1, .82), (0, .82)], out=R.dirv(0, 1, 0))
        for (ua, ha_), (ub, hb_) in zip(arc, arc[1:]):
            M.quad('porte', [R(uc, Wp, hs), R(ua, Wp, ha_), R(ub, Wp, hb_), R(uc, Wp, hs + .001)], [(.5, .82), ((ua - uc + ro) / (2 * ro), .82 + .18 * (ha_ - hs) / ro), ((ub - uc + ro) / (2 * ro), .82 + .18 * (hb_ - hs) / ro), (.5, .82)], out=R.dirv(0, 1, 0))
        M.quad('ombre', [R(uc - ro, Wp - .01, .14), R(uc + ro, Wp - .01, .14), R(uc + ro, Wp - .01, ha), R(uc - ro, Wp - .01, ha)], [(0, 0), (1, 0), (1, 1), (0, 1)], out=R.dirv(0, -1, 0))
        for hh in (.9, 1.9):                                        # pentures
            for s_ in (-1, 1): boite(M, 'fer', R, uc + s_ * ro - (.5 if s_ > 0 else 0), uc + s_ * ro + (0 if s_ > 0 else .5), Wp, Wp + .03, hh, hh + .05)
        boite(M, 'fer', R, uc + .1, uc + .16, Wp, Wp + .06, 1.2, 1.32)
        # corniche ocre (deux ressauts) et cinq créneaux carrés
        boite(M, 'ocre', R, u0 - .08, u0 + 4.08, W0 - .08, W1 + .1, Ht, Ht + .14, 1., .5)
        boite(M, 'ocre', R, u0 - .03, u0 + 4.03, W0 - .03, W1 + .05, Ht + .14, Ht + .24, 1., .5)
        for i in range(5):
            cu = u0 + .32 + i * (3.36 / 4)
            boite(M, 'ocre', R, cu - .3, cu + .3, W0, W1 + .02, Ht + .24, Ht + .78, 1., .5)

    def portail(R, u0):
        """Portail charretier 5 m : piliers, linteau, deux vantaux à écharpes (planche), toit à deux pans de tuiles canal."""
        Hp = 3.35
        boite(M, 'socle', R, u0 - .04, u0 + 5.04, -T / 2 - .1, T / 2 + .14, -E, .32)
        for a, b in ((u0, u0 + .72), (u0 + 4.28, u0 + 5)):
            boite(M, 'enduit', R, a, b, -T / 2 - .06, T / 2 + .1, .32, Hp, 6., 3., kh='blanc')
        boite(M, 'enduit', R, u0 + .72, u0 + 4.28, -T / 2, T / 2, 2.78, Hp, 6., 3., kh='blanc')
        for u in (u0 + .72, u0 + 4.28):
            M.quad('blanc', [R(u, -T / 2, .32), R(u, T / 2, .32), R(u, T / 2, 2.78), R(u, -T / 2, 2.78)], [(0, 0), (1, 0), (1, 1), (0, 1)], out=R.dirv(u0 + 2.5 - u, 0, 0))
        M.quad('blanc', [R(u0 + .72, -T / 2, 2.78), R(u0 + 4.28, -T / 2, 2.78), R(u0 + 4.28, T / 2, 2.78), R(u0 + .72, T / 2, 2.78)], [(0, 0), (1, 0), (1, 1), (0, 1)], out=Vector((0, 0, -1)))
        for i, (a, b) in enumerate(((u0 + .74, u0 + 2.5), (u0 + 2.5, u0 + 4.26))):
            boite(M, 'porte', R, a + .005, b - .005, .02, .09, .08, 2.76, 1.76, 2.68, faces='no')
            for f in M.B['porte'].faces[-5:]:                       # (UV : le vantail entier, moitié de la planche)
                for l in f.loops:
                    p = l.vert.co; uu = (Vector(p) - R(a, 0, 0)).dot(R.dirv(1, 0, 0)) / (b - a)
                    l[M.B['porte'].loops.layers.uv.verify()].uv = (i * .5 + .5 * min(max(uu, 0), 1), (p.z - .08) / 2.68)
            for hh in (.5, 2.35): boite(M, 'porte', R, a + .06, b - .06, .09, .13, hh - .06, hh + .06, 1.76, 2.68)
        boite(M, 'ombre', R, u0 + .72, u0 + 4.28, -.02, .02, .08, 2.78)
        # le toit : avant-toit 0,85 m côté rue, 0,6 m côté terrain, faîtage à 3,98 m
        we, wb, wr, he, hr = T / 2 + .85, -T / 2 - .6, .05, Hp + .02, 3.98
        ua, ub = u0 - .25, u0 + 5.25
        for w0_ in (we, wb):
            pts = [R(ua, w0_, he), R(ub, w0_, he), R(ub, wr, hr), R(ua, wr, hr)]
            M.quad('tuile_f', pts, [(0, 0), (1, 0), (1, 1), (0, 1)], out=Vector((0, 0, 1)))
            M.quad('blanc', [R(ua, w0_, he - .02), R(ub, w0_, he - .02), R(ub, wr, hr - .02), R(ua, wr, hr - .02)], [(0, 0), (1, 0), (1, 1), (0, 1)], out=Vector((0, 0, -1)))
            up = (R(ua, wr, hr) - R(ua, w0_, he)).cross(R(ub, w0_, he) - R(ua, w0_, he)).normalized()
            if up.z < 0: up = -up
            nrow = int((ub - ua) / .21)
            for j in range(nrow):                                   # tuiles canal en 3 rangs qui se recouvrent
                u = ua + .1 + j * (ub - ua - .2) / (nrow - 1); cov = j % 2 == 0
                for kk in range(3):
                    f0, f1 = kk / 3, (kk + 1) / 3 + .04
                    a = R(u, w0_ + (wr - w0_) * f0, he + (hr - he) * f0) + up * (.035 if cov else .0)
                    b = R(u, w0_ + (wr - w0_) * f1, he + (hr - he) * f1) + up * (.035 if cov else .0)
                    if cov: demi_tube(M, 'tuile', a, b, up, .085, .072, 7, rnd.random())
                    else: demi_tube(M, 'tuile', a, b, -up, .1, .088, 7, rnd.random())
        demi_tube(M, 'tuile', R(ua, wr, hr + .03), R(ub, wr, hr + .03), Vector((0, 0, 1)), .11, .11, 9)

    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; t = rep(a, b); o = np.array([t[1], -t[0]])
        if (((a + b) / 2 + o) - ci) @ o < 0: o = -o               # (o : vers l'extérieur du terrain)
        R = Rep(a, b, o); L = R.L
        # (2026-11-14, l'utilisateur : « collé à l'hôtel ») les deux bouts entrent de 0,3 m dans la façade (écarts 0,5 et 1,5 m avant)
        if i == 0: u0, u1 = -.3, L
        elif i == len(P) - 2: u0, u1 = 0, L + .3
        else: u0, u1 = 0, L
        pilier(R, u0 if i else u0 + .3, 3.3 if i == len(P) - 2 else 2.9)
        if i < len(P) - 2:
            mur_simple(R, u0 + .31, u1 - .31, 2.6, (.42, .44, .3))
            for k in range(int(L / 9)):                             # arbustes derrière, palmier de temps en temps
                u = (k + .5) * L / int(L / 9) + rnd.uniform(-1, 1); p = R.P + R.t * u - R.o * rnd.uniform(1.6, 2.4)
                if k % 3 == 1: palmier(*(R.P + R.t * u - R.o * 4.0))
            continue
        # --- côté corniche, de B vers S : mur bas, tour-porte, mur au coffret, portail, haut mur à la bougainvillée
        TR0 = 16.0; GA0 = TR0 + 4 + 6.0; HM0 = GA0 + 5
        mur_simple(R, u0 + .31, TR0, 2.4, (.32, .36, .22))
        tour(R, TR0)
        mur_simple(R, TR0 + 4, GA0, 3.0, (.46, .46, .34))
        boite(M, 'metal', R, TR0 + 5.0, TR0 + 5.36, T / 2, T / 2 + .07, 1.85, 2.35)
        boite(M, 'fer', R, TR0 + 5.32, TR0 + 5.34, T / 2 + .07, T / 2 + .09, 2.06, 2.14)
        boite(M, 'blanc', R, TR0 + 4.7, TR0 + 5.12, T / 2, T / 2 + .03, .4, .95)
        boite(M, 'ombre', R, TR0 + 4.68, TR0 + 5.14, T / 2 - .01, T / 2 + .02, .38, .97)
        portail(R, GA0)
        mur_simple(R, HM0, u1 - .31, 3.2, (.66, .62, .5))
        pilier(R, u1, 4.0, .7)
        BOUGA = (HM0 + .5, u1 - 1.5)
        SECTIONS = (R, TR0, GA0, HM0, u1)
    M.objets('mur_mediterraneen')
    # --- plantes : arbustes de la corniche derrière tout le mur, bougainvillée (Ixora en fleurs) sur le haut mur
    gab = plantes()
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; t = rep(a, b); o = np.array([t[1], -t[0]])
        if (((a + b) / 2 + o) - ci) @ o < 0: o = -o
        R = Rep(a, b, o); road = i == len(P) - 2
        u = 1.2
        while u < R.L - 1.2:
            s = rnd.uniform(3.4, 4.3) if road else rnd.uniform(3.0, 3.8)
            p = R.P + R.t * u - R.o * (.68 * s + .45)                # (le feuillage ne traverse pas le mur)
            instance(gab[('lod1', False)], p[0], p[1], 0, s)
            if rnd.random() < .5:
                s2 = rnd.uniform(4.0, 5.0); p2 = R.P + R.t * (u + 1.4) - R.o * (.68 * s2 + 1.6); instance(gab[('lod2', False)], p2[0], p2[1], 0, s2)
            u += rnd.uniform(2.6, 3.2)
        if road:
            for k in range(3): palmier(*(R.P + R.t * (2 + k * 5.5) - R.o * 3.2))
            palmier(*(R.P + R.t * (SECTIONS[1] - 1.5) - R.o * 3.0))
    R, TR0, GA0, HM0, U1 = SECTIONS
    yaw = math.atan2(-R.t[1], R.t[0])                                # (Blender : z jeu inversé)
    u = BOUGA[0]
    while u < BOUGA[1]:
        p = R.P + R.t * u - R.o * .2; instance(gab[('lod1', 'bouga') if rnd.random() < .6 else ('lod1', False)], p[0], p[1], 2.45 + rnd.uniform(0, .3), rnd.uniform(2.3, 2.9), nom='bougainvillee')
        u += rnd.uniform(1.0, 1.4)
    # (2026-11-14, l'utilisateur : « les fleurs sur tout le mur, pas une seule partie ») bougainvillée le long de toutes les
    # travées, au-dessus du chaperon, sauf sur la tour-porte et le portail
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; t = rep(a, b); o = np.array([t[1], -t[0]])
        if (((a + b) / 2 + o) - ci) @ o < 0: o = -o
        Ri = Rep(a, b, o); road = i == len(P) - 2
        def haut(u):
            if not road: return 2.6
            if u < TR0: return 2.4
            if u < TR0 + 4 or GA0 <= u < HM0: return None
            if u < GA0: return 3.0
            return None                                              # (le haut mur a déjà sa bougainvillée, BOUGA)
        u = .8
        while u < Ri.L - .8:
            hh = haut(u)
            if hh: p = Ri.P + Ri.t * u - Ri.o * .2; instance(gab[('lod1', 'bouga') if rnd.random() < .5 else ('lod1', False)], p[0], p[1], hh - .15 + rnd.uniform(0, .25), rnd.uniform(2.2, 2.8), nom='bougainvillee')
            u += rnd.uniform(1.0, 1.4)
    for k in range(4):                                               # un peu au-dessus de la tour aussi (planche)
        s = rnd.uniform(3.6, 4.2); p = R.P + R.t * (TR0 - 2.5 - k * 1.3) - R.o * (.68 * s + .45); instance(gab[('lod1', False)], p[0], p[1], 0, s)
    for g in gab.values(): bpy.data.objects.remove(g)
    exporte(OUT / 'mur.glb')
    json.dump({'palmiers_mur': PALMIERS}, open(OUT / '_palmiers_mur.json', 'w'))


# ============================================================================== le mur de Gusto, version photo (2026-11-15)
# (l'utilisateur, photo de la corniche : « le mur collé à Gusto doit ressembler à ça ») : muret bas de béton clair (0,75 m)
# surmonté d'une grille grise à barreaux droits (poteaux tous les ~2,4 m, ~2 m en tout), et juste derrière une masse
# serrée d'arbres hauts et élancés (tree_0 étiré : ~10-13 m, couronne étroite) sur des buissons (tree_9) ; remplace le
# mur méditerranéen fortifié (même tracé PL['mur']). Végétation : _vegetation_mur.json (tools/unreal/foret_mur_blanc.py).
#   blender -b --python tools/hotel_cloture/build.py -- mur_grille
def grille_photo(cle, sortie, veg_json, ci_extra=None):
    vide(); PALMIERS.clear()
    M = Mesh({'beton': mat('mg_muret_beton', tex=TX / 'beton_cloture.jpg', rough=.9),
              'grille': mat('mg_grille_acier_gris', (128, 132, 134), .45, .6)})
    P = [A(p) for p in PL[cle]]
    ci = interieur(P + ([A(ci_extra)] if ci_extra is not None else []))
    VEG = {'arbres': [], 'buissons': []}
    HM, HG, TM = .75, 1.95, .25
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; t = rep(a, b); o = np.array([t[1], -t[0]])
        if (((a + b) / 2 + o) - ci) @ o < 0: o = -o
        R = Rep(a, b, o); L = R.L
        if L < .4: continue
        boite(M, 'beton', R, 0, L, -TM / 2, TM / 2, -.25, HM, 2., 2.)
        boite(M, 'beton', R, -.02, L + .02, -TM / 2 - .03, TM / 2 + .03, HM, HM + .06, 2., 2.)          # chaperon
        nb = max(1, math.ceil(L / 2.4)); pas = L / nb
        for j in range(nb + 1):                                                                       # poteaux 80 x 80
            u = min(max(j * pas, .05), L - .05)
            boite(M, 'grille', R, u - .04, u + .04, -.04, .04, HM + .06, HG + .05)
        for hh in (HM + .16, HG - .05):                                                               # lisses
            boite(M, 'grille', R, 0, L, -.02, .02, hh, hh + .04)
        for u in np.arange(.1, L - .05, .12):                                                         # barreaux 16 mm
            boite(M, 'grille', R, u - .008, u + .008, -.008, .008, HM + .06, HG, faces='top')
        # (2026-11-16, l'utilisateur : « les arbres de mur, longs et épais, qui cachent ce qu'il y a derrière ») deux rangs
        # serrés de grands arbres touffus (tree_0 : ~11-14 m, couronne pleine), buissons verts sans fleurs au pied
        u = .4
        while u < L - .3:
            q = R.P + R.t * (u + rnd.uniform(-.25, .25)) - R.o * rnd.uniform(.9, 1.5)
            VEG['arbres'].append([round(float(q[0]), 2), round(float(q[1]), 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.26, .34), 2)])
            p = R.P + R.t * (u + rnd.uniform(-.3, .3)) - R.o * rnd.uniform(1.8, 2.6)
            VEG['arbres'].append([round(float(p[0]), 2), round(float(p[1]), 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.55, .68), 2), round(rnd.uniform(1.05, 1.3), 2)])
            if rnd.random() < .7:
                p = R.P + R.t * (u + .6 + rnd.uniform(-.3, .3)) - R.o * rnd.uniform(3.3, 4.6)
                VEG['arbres'].append([round(float(p[0]), 2), round(float(p[1]), 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.62, .78), 2), round(rnd.uniform(1.15, 1.4), 2)])
            u += rnd.uniform(1.0, 1.3)
    M.objets('mur_grille')
    exporte(OUT / sortie)
    # (2026-11-16, l'utilisateur : « coupe les troncs » ; « pas de palmiers à l'intérieur de cette clôture ») couronnes au sol,
    # et tout ce qui était posé dans l'enclos retiré (palmiers, plantes de la carte)
    VEG['arbres_sans_tronc'] = VEG.pop('arbres'); VEG['arbres'] = []
    VEG['retirer'] = [{'sortes': ['*'], 'poly': [[round(float(x), 2), round(float(z), 2)] for x, z in P]}]
    json.dump(VEG, open(OUT / veg_json, 'w'))
    print('grille photo', cle, ':', len(VEG['arbres']), 'arbres élancés,', len(VEG['buissons']), 'buissons')



# (2026-11-16, l'utilisateur : le mur « collé à Gusto, sur le rond-point devant l'hôtel Suisse » est la CLÔTURE, pas le
# mur méditerranéen, remis comme avant) : la clôture prend le style de la photo
if 'cloture' in ARGS and os.environ.get('CLOTURE_STYLE', 'photo') == 'photo':
    grille_photo('cloture', 'cloture.glb', '_vegetation_cloture.json')
    json.dump({'palmiers_cloture': []}, open(OUT / '_palmiers_cloture.json', 'w'))
    ARGS = [x for x in ARGS if x != 'cloture']
if 'mur_grille' in ARGS:
    grille_photo('mur', 'mur.glb', '_vegetation_mur.json', PL['hotel']['W'])

# ============================================================================== la clôture végétalisée modulaire
if 'cloture' in ARGS:
    vide(); PALMIERS.clear()
    M = Mesh({'beton': mat('cl_beton', tex=TX / 'beton_cloture.jpg', rough=.9),
              'cadre': mat('cl_cadre_acier_galva', (150, 153, 152), .4, .7),
              'grillage': mat('cl_panneau_perfore', tex=TX / 'panneau_perfore.png', rough=.55, metal=.5, two=True)})
    P = [A(p) for p in PL['cloture']]
    ci = interieur(P)
    gab = plantes()
    VEG = {'arbres': [], 'buissons': []}
    HM, HP, HT = 1.38, 2.4, 2.5   # (planche : muret 1,0 / panneau 0,8 sur 1,8 m, gardé à 2,5 m de haut)                      # muret, haut du panneau, haut des poteaux (2026-11-14 : 2,5 m, l'utilisateur)
    TM = .22
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; t = rep(a, b); o = np.array([t[1], -t[0]])
        if (((a + b) / 2 + o) - ci) @ o < 0: o = -o
        R = Rep(a, b, o); L = R.L
        if L < .4: continue
        boite(M, 'beton', R, 0, L, -TM / 2, TM / 2, -.25, HM, 2., 2.)
        boite(M, 'beton', R, -.02, L + .02, -TM / 2 - .035, TM / 2 + .035, HM, HM + .07, 2., 2.)          # chaperon du muret
        nb = max(1, math.ceil(L / 3.0)); pas = L / nb
        for j in range(nb + 1):
            u = j * pas
            boite(M, 'beton', R, u - .15, u + .15, -.15, .15, -.25, HT, 2., 2.)
            boite(M, 'beton', R, u - .19, u + .19, -.19, .19, HT, HT + .06, 2., 2.)                         # chapeau
            boite(M, 'beton', R, u - .12, u + .12, -.12, .12, HT + .06, HT + .1, 2., 2.)
        for j in range(nb):
            u0, u1 = j * pas + .15, (j + 1) * pas - .15
            if u1 - u0 < .3: continue
            h0, h1 = HM + .1, HP
            for hh in (h0, h1 - .06): boite(M, 'cadre', R, u0, u1, -.035, .035, hh, hh + .06)
            for k in range(4):                                       # montants : bouts + deux intermédiaires
                uu = u0 + k * (u1 - u0) / 3; ua_ = min(max(uu - .03, u0), u1 - .06)
                boite(M, 'cadre', R, ua_, ua_ + .06, -.035, .035, h0 + .05, h1 - .05)
            M.quad('grillage', [R(u0, 0, h0 + .05), R(u1, 0, h0 + .05), R(u1, 0, h1 - .05), R(u0, 0, h1 - .05)],
                   [(u0 / .5, (h0 + .05) / .5), (u1 / .5, (h0 + .05) / .5), (u1 / .5, (h1 - .05) / .5), (u0 / .5, (h1 - .05) / .5)])
        # derrière : la masse d'arbustes (Ixora de la corniche en grand, deux rangs) et des palmiers dattiers
        # (2026-11-14, l'utilisateur, photo de référence : végétation à ~6 m derrière le mur) : l'Ixora agrandi x7 ne faisait
        # plus que quelques grandes feuilles -> petits arbres (tree_0, ~6 m) et buissons (tree_10/11) posés par Unreal
        # (instances : tools/unreal/foret_mur_blanc.py lit _vegetation_cloture.json)
        # (2026-11-14, planche de la clôture modulaire) une haie pleine, pas des troncs : deux rangs de buissons serrés
        # (~3,5-4,5 m) juste derrière, un petit arbre de temps en temps au fond
        u = .9
        while u < L - .5:
            for d, k0, k1 in ((3.0, 2.0, 2.4), (4.7, 2.5, 3.0)):   # (rayon du buisson ~0,75 x échelle : ne passe pas devant le muret)
                q = R.P + R.t * (u + rnd.uniform(-.4, .4)) - R.o * (d + rnd.uniform(-.3, .3))
                VEG['buissons'].append([round(float(q[0]), 2), round(float(q[1]), 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(k0, k1), 2), rnd.choice(('tree_10', 'tree_11'))])
            if rnd.random() < .22:
                p = R.P + R.t * u - R.o * 5.2; VEG['arbres'].append([round(float(p[0]), 2), round(float(p[1]), 2), round(rnd.uniform(0, 6.283), 3), round(rnd.uniform(.5, .6), 2)])
            u += rnd.uniform(1.5, 1.9)
    s_tot = 0.
    for i in range(len(P) - 1):                                      # palmiers : tous les ~13 m, 3 m derrière la clôture
        a, b = P[i], P[i + 1]; t = rep(a, b); o = np.array([t[1], -t[0]])
        if (((a + b) / 2 + o) - ci) @ o < 0: o = -o
        L = float(np.linalg.norm(b - a)); u = (13 - s_tot % 13) % 13
        while u < L:
            palmier(*(a + t * u - o * 3.0)); u += 13
        s_tot += L
    M.objets('cloture_vegetalisee')
    for g in gab.values(): bpy.data.objects.remove(g)
    exporte(OUT / 'cloture.glb')
    json.dump(VEG, open(OUT / '_vegetation_cloture.json', 'w'))
    json.dump({'palmiers_cloture': PALMIERS}, open(OUT / '_palmiers_cloture.json', 'w'))


# ============================================================================== la zone
if 'zone' in ARGS:
    sys.path.insert(0, str(ROOT / 'tools/pylib')); from shapely.geometry import Polygon, LineString
    H = PL['hotel']; I = PL['immeuble']
    r2 = lambda Q: [[round(float(x), 2), round(float(y), 2)] for x, y in Q]
    hotel = Polygon([H['S'], H['E'], H['N'], H['W']]).buffer(1.0, join_style=2)
    C = A(I['C']); F = A(I['F']); n = A(I['Cs']) - C; n -= F * (n @ F); n /= np.linalg.norm(n)
    imm = Polygon([C - F * .5 - n * 3.5, C + F * 31 - n * 3.5, C + F * 31 + n * 19, C - F * .5 + n * 19])
    lot = Polygon(PL['mur'])                                         # (le terrain du mur, fermé par l'hôtel)
    enclos = Polygon(PL['cloture'])
    vus = []; retirer = []
    for p in PL['retirer']:
        q = Polygon(p)
        if any(q.symmetric_difference(v).area < 1 for v in vus): continue
        vus.append(q); retirer.append(r2(q.exterior.coords[:-1]))
    bandes = [LineString(PL['mur']).buffer(1.2), LineString(PL['cloture']).buffer(1.2)]
    ext = lambda g: r2(g.exterior.coords[:-1])
    pal = sum((json.load(open(OUT / f))[k] for f, k in (('_palmiers_mur.json', 'palmiers_mur'), ('_palmiers_cloture.json', 'palmiers_cloture'))), [])
    json.dump(pal, open(OUT / 'palmiers.props.json', 'w'))
    json.dump({'_doc': "tools/hotel_cloture/build.py : hôtel, immeuble courbe, mur méditerranéen, clôture végétalisée (2026-11-11) ; "
                       "les bâtiments de la carte qu'ils croisent sont retirés (l'utilisateur)",
               'replace': retirer + [ext(hotel), ext(imm), ext(lot), ext(enclos)],
               'clearProps': [ext(hotel), ext(imm), ext(lot), ext(enclos)] + [ext(b) for b in bandes],
               'closedRoads': [], 'noTrees': True}, open(OUT / 'zone.json', 'w'), ensure_ascii=False)
    print('zone.json', len(retirer), 'bâtiments retirés ;', len(pal), 'palmiers')
