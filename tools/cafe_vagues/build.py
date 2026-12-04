"""Le café Les Vagues, le bâtiment Tío Paco, le mur végétal et le vieux mur blanc (2026-11-09, plan.py -> plan.json).
- café (planche « UNION TOWN / CAFE LES VAGUES ») : un niveau, acrotère 4,6 m, enduit blanc, bloc de pierre au coin sud,
  façade vitrée (la salle de la planche derrière les montants bleus), terrasse en terre cuite de 3,2 m sous quatre stores
  bleu profond sur poteaux et consoles cintrées, enseigne CAFE LES VAGUES (arabe), panneau brun UNION TOWN, carré bleu
  aux vagues, tables et chaises, potelets inox ; l'angle nord-ouest arrondi comme le trait bleu ;
- Tío Paco (planche « TIO PEPE », nom et logo non repris) : 4,8 m, enduit bleu pâle, soubassement beige, bloc d'entrée
  gris foncé plus haut (lettres rouges, porte roulante en bois, appliques), longues fenêtres à trois vitres et leurs
  appliques, petites fenêtres au coin, grilles d'aération, garde-corps sur le toit, climatiseurs ;
- mur végétal : celui de la Cascade (enduit et chaperon du cimetière, 4,4 m, panneau végétal côté rue) sur le trait jaune ;
- vieux mur blanc : 4 m, enduit taché (assets/cemetery_parts/wall.png) et chaperon, sur le trait vert.
Sortie : assets/cafe_vagues/{cafe,tio_paco,mur_vegetal,mur_blanc}.glb (coordonnées du monde), zone.json.
    blender -b --python tools/cafe_vagues/build.py"""
import bpy, bmesh, json, math, os
from pathlib import Path
from mathutils import Vector
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; OUT = ROOT / 'assets/cafe_vagues'
PL = json.loads((HERE / 'plan.json').read_text())
TX = OUT


def G(x, z, h):
    return Vector((float(x), -float(z), float(h)))           # jeu (x, z), hauteur -> Blender


def mat(name, color=(1, 1, 1), rough=.85, metal=0., tex=None, two=False, alpha=False, emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not two
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
        if alpha: m.node_tree.links.new(t.outputs['Alpha'], b.inputs['Alpha']); m.blend_method = 'CLIP'
    if emit:
        b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    return m


class Mesh:
    """Des bmesh par matière ; face() oriente la normale vers 'out' et pose des UV au mètre (tile)."""
    def __init__(s, mats): s.M = mats; s.B = {k: bmesh.new() for k in mats}

    def face(s, k, pts, tile=3.0, out=None):
        b = s.B[k]; f = b.faces.new([b.verts.new(p) for p in pts]); lay = b.loops.layers.uv.verify()
        f.normal_update()
        if out is not None and f.normal.dot(out) < 0: f.normal_flip(); f.normal_update()
        n = f.normal
        for l in f.loops:
            c = l.vert.co
            if abs(n.z) > .7: uv = (c.x / tile, c.y / tile)
            else:
                h = Vector((n.y, -n.x, 0)).normalized(); uv = ((c.x * h.x + c.y * h.y) / tile, c.z / tile)
            l[lay].uv = uv
        return f

    def quad_uv(s, k, pts, uvs, out=None):
        b = s.B[k]; vs = [b.verts.new(p) for p in pts]; f = b.faces.new(vs); lay = b.loops.layers.uv.verify()
        for l in f.loops: l[lay].uv = uvs[vs.index(l.vert)]
        f.normal_update()
        if out is not None and f.normal.dot(out) < 0:
            f.normal_flip(); f.normal_update()
        return f

    def prism(s, k, poly, h0, h1, ktop=None, kbot=None, tile=3.0, top=True, bottom=False):
        """poly : sommets (x, z) monde ; les faces latérales vers l'extérieur."""
        P = np.array(poly, float); c = P.mean(0)
        area = 0.5 * sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in range(len(P)))
        for i in range(len(P)):
            a, b = P[i], P[(i + 1) % len(P)]; t = b - a
            n = np.array([t[1], -t[0]]) * (1 if area > 0 else -1)     # (normale extérieure, sens selon l'orientation)
            s.face(k, [G(*a, h0), G(*b, h0), G(*b, h1), G(*a, h1)], tile, out=G(n[0], n[1], 0))
        if top: s.face(ktop or k, [G(*p, h1) for p in P], tile, out=Vector((0, 0, 1)))
        if bottom: s.face(kbot or k, [G(*p, h0) for p in P], tile, out=Vector((0, 0, -1)))

    def panneau(s, k, pa, pb, h0, h1, nout, uv=(0, 0, 1, 1)):
        """Une image posée à plat sur un mur, lisible depuis dehors (nout) : pa, pb (x, z) bas gauche / droite."""
        pa, pb, nout = np.array(pa, float), np.array(pb, float), np.array(nout, float)
        r = np.array([nout[1], -nout[0]])                       # (la droite de qui regarde le mur)
        if (pb - pa) @ r < 0: pa, pb = pb, pa
        u0, v0, u1, v1 = uv
        s.quad_uv(k, [G(*pa, h0), G(*pb, h0), G(*pb, h1), G(*pa, h1)], [(u0, v0), (u1, v0), (u1, v1), (u0, v1)], out=G(*nout, 0))

    def write(s, name, path):
        for o in list(bpy.data.objects): bpy.data.objects.remove(o)
        for k, b in s.B.items():
            if not b.faces: continue
            bmesh.ops.triangulate(b, faces=b.faces[:])
            me = bpy.data.meshes.new(f'{name}_{k}'); b.normal_update(); b.to_mesh(me); me.materials.append(s.M[k])
            bpy.context.collection.objects.link(bpy.data.objects.new(f'{name}_{k}', me))
        for o in bpy.context.scene.objects: o.select_set(True)
        bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='JPEG')
        print('written', path.name, os.path.getsize(path) // 1024, 'ko')


def offset(P, d, closed=True):
    """Décalage d'une polyligne (x, z) : normale gauche (-tz, tx) * d, sommets en onglet."""
    P = np.asarray(P, float); n = len(P); out = []
    for i in range(n):
        ts = []
        if closed or i > 0: ts.append(P[i] - P[i - 1])
        if closed or i < n - 1: ts.append(P[(i + 1) % n] - P[i])
        ns = [np.array([-t[1], t[0]]) / np.linalg.norm(t) for t in ts]; m = sum(ns); m /= np.linalg.norm(m)
        out.append(P[i] + m * d / max(.35, float(m @ ns[0])))
    return np.array(out)


def box_at(M, k, o, ex, ey, h0, h1, tile=1.0, kfront=None, front_uv=None):
    """Boîte orientée : o (x, z) centre de la face arrière, ex (vecteur x, z) demi-largeur, ey profondeur (vers l'avant)."""
    o, ex, ey = np.array(o, float), np.array(ex, float), np.array(ey, float)
    poly = [o - ex, o + ex, o + ex + ey, o - ex + ey]
    M.prism(k, poly, h0, h1, tile=tile, bottom=True)
    if kfront:                                                  # (la face avant texturée, 1 cm devant)
        e = ey / max(np.linalg.norm(ey), 1e-6) * .01
        M.panneau(kfront, o - ex + ey + e, o + ex + ey + e, h0, h1, ey)


bpy.ops.wm.read_factory_settings(use_empty=True)
PARTS = ROOT / 'assets/cemetery_parts'; CAS = ROOT / 'assets/cascade_amenagement'

# =====================================================================================================================
# le café Les Vagues
# =====================================================================================================================
CF = PL['cafe']; C0 = np.array(CF['C']); FU = np.array(CF['F']); NV = np.array(CF['N'])
W = lambda u, v: C0 + FU * u + NV * v                          # (u le long de la façade, v vers l'intérieur)
GW = lambda u, v, h: G(*W(u, v), h)
OUTF = G(*(-NV), 0)                                             # (la façade regarde la grande rue : -v)
M = Mesh({'stuc': mat('cv_enduit_blanc', tex=TX / 'cafe_stuc.jpg'),
          'pierre': mat('cv_parement_pierre', tex=TX / 'cafe_pierre.jpg', rough=.95),
          'terre': mat('cv_terrasse_terre_cuite', tex=TX / 'cafe_terre_cuite.jpg', rough=.9),
          'dalle': mat('cv_bordure_beton', tex=TX / 'tio_dalles.jpg', rough=.9),
          'salle': mat('cv_salle_derriere_vitres', tex=TX / 'cafe_salle.jpg', rough=.2, emit=0.0),
          'bleu': mat('cv_montants_bleus', (0.03, 0.07, 0.30), .4, .6),
          'store': mat('cv_store_bleu', (0.035, 0.085, 0.42), .8, two=True),
          'enseigne': mat('cv_enseigne', tex=TX / 'cafe_enseigne.jpg', rough=.5),
          'union': mat('cv_union_town', tex=TX / 'cafe_union_town.jpg', rough=.5),
          'brun': mat('cv_panneau_brun', (0.18, 0.09, 0.05), .6),
          'logo': mat('cv_logo_vagues', tex=TX / 'cafe_logo.jpg', rough=.4),
          'cadre': mat('cv_cadre_blanc', (0.86, 0.86, 0.84), .5),
          'fenetre': mat('cv_fenetre_sombre', (0.05, 0.07, 0.09), .15, .5),
          'toit': mat('cv_toit', (0.46, 0.44, 0.41), .95),
          'bois': mat('cv_plateau_bois', (0.42, 0.25, 0.12), .6),
          'osier': mat('cv_chaise_osier', (0.13, 0.09, 0.07), .8),
          'inox': mat('cv_potelet_inox', (0.72, 0.72, 0.72), .3, .9),
          'gris': mat('cv_metal_gris', (0.55, 0.56, 0.57), .5, .6)})
loc = CF['local']                                              # C, D, A, arrondi (2), W1
TER = 3.2; HP = 4.6
# terrasse (dalle de 18 cm, terre cuite) jusqu'à la façade ; corps du café au-delà de v = 3,2
def u_on(a, b, v):
    a, b = np.array(a), np.array(b); t = (v - a[1]) / (b[1] - a[1]); return float(a[0] + t * (b[0] - a[0]))
uS = u_on(loc[0], loc[1], TER)                                  # (le bord sud à v = 3,2)
uN = u_on(loc[4], loc[3], TER)                                  # (l'arrondi à v = 3,2)
terr = [W(0, 0), W(loc[5][0], 0), W(*loc[4]), W(uN, TER), W(uS, TER)]
M.prism('terre', terr, -.1, .18, ktop='terre', tile=1.6)
corps = [(uS, TER), (uN, TER), tuple(loc[3]), tuple(loc[2]), tuple(loc[1])]
# (l'arrondi : un arc plus doux entre (uN, 3,2) et le coin A)
arc = []
p0, p1, p2 = np.array([uN, TER]), np.array(loc[3]), np.array(loc[2])
for t in np.linspace(0, 1, 6)[1:-1]:
    arc.append(tuple((1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2))
corps = [(uS, TER), (uN, TER)] + arc + [tuple(loc[2]), tuple(loc[1])]
CW = [W(*p) for p in corps]
M.prism('stuc', CW, 0, HP, ktop='toit', tile=2.5)
# acrotère (rebord de 25 cm vers l'intérieur, au-dessus du toit)
inner = offset(CW, .25 if (0.5 * sum(CW[i - 1][0] * CW[i][1] - CW[i][0] * CW[i - 1][1] for i in range(len(CW)))) > 0 else .25)
for i in range(len(CW)):
    a, b, ai, bi = CW[i], CW[(i + 1) % len(CW)], inner[i], inner[(i + 1) % len(CW)]
    M.face('stuc', [G(*a, HP), G(*b, HP), G(*b, HP + .3), G(*a, HP + .3)], 2.5, out=G(*(((a + b) / 2) - np.mean(CW, 0)), 0))
    M.face('stuc', [G(*ai, HP), G(*bi, HP), G(*bi, HP + .3), G(*ai, HP + .3)], 2.5, out=G(*(np.mean(CW, 0) - (ai + bi) / 2), 0))
    M.face('cadre', [G(*a, HP + .3), G(*b, HP + .3), G(*bi, HP + .3), G(*ai, HP + .3)], 1, out=Vector((0, 0, 1)))
# bloc de pierre au coin sud (u 0 .. 4,6), parement 6 cm devant l'enduit, de 0 à 4,0 m, sur la façade et le côté sud
UP = 4.6
def plaque(k, u0, u1, v, h0, h1, d=.06, out=OUTF, tile=1.2):
    M.face(k, [GW(u0, v - d, h0), GW(u1, v - d, h0), GW(u1, v - d, h1), GW(u0, v - d, h1)], tile, out=out)
plaque('pierre', uS, UP, TER, 0, 4.0)
for u0, u1 in ((uS - .06, uS), (UP, UP + .06)):               # (les chants du parement)
    M.face('pierre', [GW(u0, TER - .06, 0), GW(u1, TER - .06, 0), GW(u1, TER - .06, 4.0), GW(u0, TER - .06, 4.0)], 1.2, out=OUTF)
M.face('pierre', [GW(uS, TER - .06, 4.0), GW(UP, TER - .06, 4.0), GW(UP, TER, 4.0), GW(uS, TER, 4.0)], 1.2, out=Vector((0, 0, 1)))
# côté sud (de C à D) : la pierre de v 3,2 à 8,0
def sud(v):
    return np.array([u_on(loc[0], loc[1], v), v])
OUTS = G(*(-FU), 0)
a, b = sud(TER), sud(8.0)
M.face('pierre', [G(*(W(*a) - FU * .06), 0), G(*(W(*b) - FU * .06), 0), G(*(W(*b) - FU * .06), 4.0), G(*(W(*a) - FU * .06), 4.0)], 1.2, out=OUTS)
M.face('pierre', [G(*(W(*b) - FU * .06), 0), G(*W(*b), 0), G(*W(*b), 4.0), G(*(W(*b) - FU * .06), 4.0)], 1.2, out=G(*NV, 0))
M.face('pierre', [G(*(W(*a) - FU * .06), 4.0), G(*(W(*b) - FU * .06), 4.0), G(*W(*b), 4.0), G(*W(*a), 4.0)], 1.2, out=Vector((0, 0, 1)))


def fenetre_mur(p, t, n, w, h0, h1, d=.08):
    """Fenêtre à cadre blanc posée sur un mur : p centre (x, z) au nu du mur, t le long du mur, n vers dehors."""
    p, t, n = np.array(p), np.array(t), np.array(n)
    o = G(*n, 0)
    for (a0, a1, z0, z1) in ((-w / 2 - .12, w / 2 + .12, h0 - .14, h0), (-w / 2 - .12, w / 2 + .12, h1, h1 + .12),
                             (-w / 2 - .12, -w / 2, h0, h1), (w / 2, w / 2 + .12, h0, h1)):
        q0, q1 = p + t * a0 + n * d, p + t * a1 + n * d
        M.face('cadre', [G(*q0, z0), G(*q1, z0), G(*q1, z1), G(*q0, z1)], 1, out=o)
        for qa, qb in ((p + t * a0, q0), (p + t * a1, q1)):
            pass
    q0, q1 = p - t * w / 2 + n * .01, p + t * w / 2 + n * .01
    M.face('fenetre', [G(*q0, h0), G(*q1, h0), G(*q1, h1), G(*q0, h1)], 1, out=o)
    m0, m1 = p - t * .03 + n * .04, p + t * .03 + n * .04
    M.face('cadre', [G(*m0, h0), G(*m1, h0), G(*m1, h1), G(*m0, h1)], 1, out=o)


fenetre_mur(W((uS + UP) / 2 + .1, TER - .06), FU, -NV, 1.3, 1.1, 2.7)                    # (fenêtre du bloc de pierre)
mid = sud(5.6); fenetre_mur(W(*mid) - FU * .06, NV, -FU, 1.2, 1.1, 2.6)                   # (et sur le côté sud)
mid2 = sud(10.6); fenetre_mur(W(*mid2), NV, -FU, 1.6, 1.6, 2.4)                          # (côté sud, partie enduite)
# la façade vitrée (u 4,9 .. 21) : la salle de la planche derrière, montants bleus tous les 2 m, traverse à 2,55 m
UG0, UG1 = 4.95, min(uN - .3, 21.0)
segs = int(round((UG1 - UG0) / 2.0)); step = (UG1 - UG0) / segs
rep = 8.6
M.panneau('salle', W(UG0, TER - .02), W(UG1, TER - .02), .18, 3.05, -NV, (0, 0, (UG1 - UG0) / rep, 1))
def barre(u0, u1, h0, h1, v=TER, d=.09, k='bleu'):
    M.prism(k, [W(u0, v - d), W(u1, v - d), W(u1, v), W(u0, v)], h0, h1, tile=1, bottom=True)
for i in range(segs + 1):
    u = UG0 + i * step; barre(u - .05, u + .05, .18, 3.05)
barre(UG0, UG1, 2.5, 2.58); barre(UG0, UG1, .18, .3); barre(UG0, UG1, 2.98, 3.08)
# les portes vitrées au milieu (montant central de plus)
for u in (UG0 + step * (segs // 2) + step / 2,):
    barre(u - .03, u + .03, .18, 2.5)
# enseigne CAFE LES VAGUES (10 x 1,36 m, 20 cm devant), panneau UNION TOWN au-dessus, carré bleu à droite
EU0, EU1 = 6.6, 16.6
box_at(M, 'cadre', W((EU0 + EU1) / 2, TER), FU * (EU1 - EU0) / 2, -NV * .2, 3.25, 4.61, kfront='enseigne')
box_at(M, 'brun', W((EU0 + EU1) / 2, TER + .2), FU * 2.1, -NV * .12, 4.66, 5.36, kfront='union')
for du in (-1.4, 1.4):
    box_at(M, 'gris', W((EU0 + EU1) / 2 + du, TER + .25), FU * .04, -NV * .08, 4.4, 4.7)
box_at(M, 'logo', W(19.4, TER), FU * .42, -NV * .1, 3.55, 4.4, kfront='logo')
# les stores bleus : de la façade (3,25 m) au bord avant (2,6 m, v 0,3), lambrequin de 25 cm ; poteaux et consoles bleus
AW = [UG0 + i * (UG1 - UG0) / 4 for i in range(5)]
for a, b in zip(AW[:-1], AW[1:]):
    M.face('store', [GW(a + .03, TER, 3.25), GW(b - .03, TER, 3.25), GW(b - .03, .3, 2.6), GW(a + .03, .3, 2.6)], 2, out=Vector((0, 0, 1)))
    M.face('store', [GW(a + .03, .3, 2.6), GW(b - .03, .3, 2.6), GW(b - .03, .3, 2.33), GW(a + .03, .3, 2.33)], 2, out=OUTF)
    for u in (a + .03, b - .03):
        M.face('store', [GW(u, TER, 3.25), GW(u, .3, 2.6), GW(u, .3, 2.33)], 2, out=G(*FU, 0))
# petit store au-dessus de la fenêtre du bloc de pierre
M.face('store', [GW(uS + .4, TER - .06, 3.0), GW(UP - .2, TER - .06, 3.0), GW(UP - .2, TER - 1.1, 2.7), GW(uS + .4, TER - 1.1, 2.7)], 2, out=Vector((0, 0, 1)))
for u in AW:
    M.prism('bleu', [W(u - .06, .26), W(u + .06, .26), W(u + .06, .38), W(u - .06, .38)], .18, 2.6, tile=1)
    pts = [(TER, 1.7), (TER - .5, 1.95), (TER - 1.2, 2.2), (TER - 2.0, 2.4), (.4, 2.55)]     # (console cintrée)
    for (v0, h0), (v1, h1) in zip(pts[:-1], pts[1:]):
        M.face('bleu', [GW(u - .04, v0, h0), GW(u - .04, v1, h1), GW(u - .04, v1, h1 + .1), GW(u - .04, v0, h0 + .1)], 1, out=G(*(-FU), 0))
        M.face('bleu', [GW(u + .04, v0, h0), GW(u + .04, v1, h1), GW(u + .04, v1, h1 + .1), GW(u + .04, v0, h0 + .1)], 1, out=G(*FU, 0))
        M.face('bleu', [GW(u - .04, v0, h0 + .1), GW(u + .04, v0, h0 + .1), GW(u + .04, v1, h1 + .1), GW(u - .04, v1, h1 + .1)], 1, out=Vector((0, 0, 1)))
        M.face('bleu', [GW(u - .04, v0, h0), GW(u + .04, v0, h0), GW(u + .04, v1, h1), GW(u - .04, v1, h1)], 1, out=Vector((0, 0, -1)))
# tables et chaises : deux tables par travée de store
def table(u, v):
    box_at(M, 'bois', W(u, v - .4), FU * .4, NV * .8, .9, .94)
    box_at(M, 'osier', W(u, v - .04), FU * .04, NV * .08, .18, .9)
    for du, dv, f in ((-.62, 0, FU), (.62, 0, -FU), (0, -.62, NV), (0, .62, -NV)):
        c = W(u + du, v + dv); f = np.array(f)
        g = np.array([-f[1], f[0]])
        box_at(M, 'osier', c - f * .22, g * .22, f * .44, .62, .68)                       # (assise)
        box_at(M, 'osier', c - f * .22, g * .22, f * .06, .68, 1.1)                       # (dossier, du côté opposé à la table)
        for sg in (-1, 1):
            box_at(M, 'osier', c - f * .2 + g * .19 * sg, g * .025, f * .05, .18, .62)
            box_at(M, 'osier', c + f * .17 + g * .19 * sg, g * .025, f * .05, .18, .62)
for a, b in zip(AW[:-1], AW[1:]):
    for t in (.28, .72):
        table(a + (b - a) * t, 1.65)
# potelets inox au bord de la terrasse
for u in np.arange(.8, uN - .5, 3.4):
    c = W(u, -.25); ring = [c + .11 * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
    M.prism('inox', ring, 0, .9, tile=1)
    M.prism('gris', [c + .115 * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], .62, .7, tile=1, top=False)
# arrière (est) : deux fenêtres basses, porte de service, climatiseur ; toit : climatiseur, deux ventilations
A_, D_ = np.array(loc[2]), np.array(loc[1]); tB = (D_ - A_) / np.linalg.norm(D_ - A_)
nB = np.array([tB[1], -tB[0]])
if nB @ ((A_ + D_) / 2 - np.mean([p for p in corps], 0)) < 0: nB = -nB
tBw = FU * tB[0] + NV * tB[1]; nBw = FU * nB[0] + NV * nB[1]
for s_, w_, h0, h1 in ((5.0, 2.2, 1.9, 2.5), (10.5, 2.2, 1.9, 2.5)):
    p = W(*(A_ + tB * s_)); fenetre_mur(p, tBw, nBw, w_, h0, h1)
pd = W(*(A_ + tB * 16.5)); box_at(M, 'gris', pd - tBw * .5, tBw * .5, nBw * .05, 0, 2.2)
pc = W(*(A_ + tB * 19.0)); box_at(M, 'cadre', pc, tBw * .45, nBw * .35, 2.6, 3.25)
rc = W(17.0, 9.5); box_at(M, 'cadre', rc, FU * .6, NV * .9, HP, HP + .75)
for u, v in ((8.0, 10.5), (11.0, 10.8)):
    c = W(u, v); M.prism('gris', [c + .09 * np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0, 2 * math.pi, 9)[:-1]], HP, HP + 1.3, tile=1)
M.write('cafe_vagues', OUT / 'cafe.glb')

# =====================================================================================================================
# Tío Paco
# =====================================================================================================================
TP = np.array(PL['tio']); H = 4.8
M = Mesh({'bleu': mat('tp_enduit_bleu_pale', tex=TX / 'tio_bleu_pale.jpg'),
          'beige': mat('tp_soubassement_beige', tex=TX / 'tio_beige.jpg', rough=.95),
          'gris': mat('tp_bloc_gris_fonce', tex=TX / 'tio_gris.jpg', rough=.9),
          'lettres': mat('tp_lettres_rouges', tex=TX / 'tio_lettres.png', rough=.5, alpha=True, two=True),
          'rideau': mat('tp_porte_roulante_bois', tex=TX / 'tio_rideau.jpg', rough=.7),
          'baie': mat('tp_baie_trois_vitres', tex=TX / 'tio_fenetre.jpg', rough=.2),
          'cadre': mat('tp_cadre_clair', (0.82, 0.82, 0.8), .5),
          'fenetre': mat('tp_fenetre_sombre', (0.05, 0.06, 0.08), .15, .5),
          'metal': mat('tp_garde_corps', (0.32, 0.33, 0.34), .45, .8),
          'toit': mat('tp_toit', (0.40, 0.38, 0.35), .95),
          'applique': mat('tp_applique', (0.25, 0.25, 0.26), .4, .7),
          'lampe': mat('tp_lampe', (1.0, 0.85, 0.6), .4, emit=2.0),
          'plaque': mat('tp_plaque_bleue', (0.05, 0.18, 0.55), .4),
          'inox': mat('tp_potelet', (0.6, 0.6, 0.6), .35, .8),
          'clim': mat('tp_climatiseur', (0.8, 0.8, 0.78), .5, .3)})
area = 0.5 * sum(TP[i - 1][0] * TP[i][1] - TP[i][0] * TP[i - 1][1] for i in range(len(TP)))
M.prism('bleu', TP, 0, H, ktop='toit', tile=2.5)
M.prism('beige', offset(TP, .03 if area < 0 else -.03), 0, 1.1, top=False, tile=1.5)       # (soubassement 3 cm devant)
inner = offset(TP, -.25 if area < 0 else .25)
cen = TP.mean(0)
for i in range(len(TP)):
    a, b, ai, bi = TP[i], TP[(i + 1) % len(TP)], inner[i], inner[(i + 1) % len(TP)]
    t = b - a; no = np.array([t[1], -t[0]]) * (1 if area > 0 else -1)
    M.face('bleu', [G(*a, H), G(*b, H), G(*b, H + .25), G(*a, H + .25)], 2.5, out=G(*no, 0))
    M.face('bleu', [G(*ai, H), G(*bi, H), G(*bi, H + .25), G(*ai, H + .25)], 2.5, out=G(*(-no), 0))
    M.face('cadre', [G(*a, H + .25), G(*b, H + .25), G(*bi, H + .25), G(*ai, H + .25)], 1, out=Vector((0, 0, 1)))
def cote(i):
    """Le côté i (de TP[i] à TP[i+1]) : origine, direction, normale extérieure, longueur."""
    a, b = TP[i], TP[(i + 1) % len(TP)]; L = float(np.linalg.norm(b - a)); t = (b - a) / L
    n = np.array([t[1], -t[0]]) * (1 if area > 0 else -1); return a, t, n, L
# garde-corps du toit (0,9 m) le long des côtés vus de la rue : P7 -> P1 -> P2 -> P3 -> P4
for i in (6, 0, 1, 2):
    a, t, n, L = cote(i); a2 = inner[i]; b2 = inner[(i + 1) % len(TP)]; L2 = float(np.linalg.norm(b2 - a2)); t2 = (b2 - a2) / L2
    for s_ in np.linspace(0, L2, max(2, int(L2 / 1.6) + 1)):
        p = a2 + t2 * s_ + n * .12
        M.prism('metal', [p - t2 * .03 - n * .03, p + t2 * .03 - n * .03, p + t2 * .03 + n * .03, p - t2 * .03 + n * .03], H + .25, H + 1.15, tile=1)
    for hh in (H + .55, H + .85, H + 1.12):
        q0, q1 = a2 + n * .12, b2 + n * .12
        M.prism('metal', [q0 - n * .025, q1 - n * .025, q1 + n * .025, q0 + n * .025], hh, hh + .04, tile=1, bottom=True)
# (2026-11-09, l'utilisateur : « le coin vers la route principale doit ressembler à l'image de référence ») : l'angle P3,
# vu de la grande route, est la vue principale de la planche : à gauche le petit côté (P3 -> P4) aux trois fenêtres
# groupées et ses appliques, à droite le bloc d'entrée gris foncé collé à l'angle, puis la longue façade aux baies de
# trois vitres et leurs appliques (P2 -> P3, puis tout P1 -> P2).
def fen(p, tt, nn, w, h0, h1, k='fenetre'):
    o = G(*nn, 0)
    for (a0, a1, z0, z1) in ((-w / 2 - .1, w / 2 + .1, h0 - .12, h0), (-w / 2 - .1, w / 2 + .1, h1, h1 + .1),
                             (-w / 2 - .1, -w / 2, h0, h1), (w / 2, w / 2 + .1, h0, h1)):
        r0, r1 = p + tt * a0 + nn * .06, p + tt * a1 + nn * .06
        M.prism('cadre', [r0, r1, r1 + nn * -.06, r0 + nn * -.06], z0, z1, tile=1, bottom=True)
    r0, r1 = p - tt * w / 2 + nn * .01, p + tt * w / 2 + nn * .01
    M.face(k, [G(*r0, h0), G(*r1, h0), G(*r1, h1), G(*r0, h1)], 1, out=o)
def applique(p, tt, nn, h):
    """Applique cylindrique inclinée vers le mur (les spots de la planche)."""
    M.prism('applique', [p - tt * .06, p + tt * .06, p + tt * .06 + nn * .08, p - tt * .06 + nn * .08], h - .05, h + .15, tile=1, bottom=True)
    q = p + nn * .08
    M.prism('applique', [q - tt * .07, q + tt * .07, q + tt * .07 + nn * .28, q - tt * .07 + nn * .28], h + .05, h + .2, tile=1, bottom=True)
    M.prism('lampe', [q - tt * .05 + nn * .18, q + tt * .05 + nn * .18, q + tt * .05 + nn * .27, q - tt * .05 + nn * .27], h, h + .05, tile=1, top=False, bottom=True)
def baie(Fr, sc, tt, nn, w=3.6, h0=1.85, h1=3.3):
    """Baie à trois vitres : cadre clair, photo de la planche, applique au-dessus."""
    for (s0, s1, z0, z1) in ((-w / 2 - .15, w / 2 + .15, h0 - .15, h0), (-w / 2 - .15, w / 2 + .15, h1, h1 + .12),
                             (-w / 2 - .15, -w / 2, h0, h1), (w / 2, w / 2 + .15, h0, h1)):
        M.prism('cadre', [Fr(sc + s0, 0), Fr(sc + s1, 0), Fr(sc + s1, .08), Fr(sc + s0, .08)], z0, z1, tile=1, bottom=True)
    M.panneau('baie', Fr(sc - w / 2, .02), Fr(sc + w / 2, .02), h0, h1, nn, (0, .05, 1, .88))
    applique(Fr(sc, 0), tt, nn, 3.95)
def grille(i, s_, h=3.5):
    a, t_, n_, L_ = cote(i); p = a + t_ * s_
    M.prism('applique', [p - t_ * .4, p + t_ * .4, p + t_ * .4 + n_ * .05, p - t_ * .4 + n_ * .05], h, h + .38, tile=1)
    for j in range(4):
        hh = h + .06 + j * .08
        M.prism('fenetre', [p - t_ * .34 + n_ * .05, p + t_ * .34 + n_ * .05, p + t_ * .34 + n_ * .07, p - t_ * .34 + n_ * .07], hh, hh + .03, tile=1)
# les repères : N(s, d) sur P2 -> P3 depuis l'angle P3 ; E(s, d) sur P3 -> P4 depuis P3 ; F(s, d) sur P1 -> P2 depuis P2
a1, t1, n1, L1 = cote(1); a2_, t2_, n2_, L2_ = cote(2); a0_, t0_, n0_, L0_ = cote(0)
P3 = TP[2]; P2 = TP[1]
N_ = lambda s_, d=0.: P3 - t1 * s_ + n1 * d
E_ = lambda s_, d=0.: P3 + t2_ * s_ + n2_ * d
F_ = lambda s_, d=0.: P2 - t0_ * s_ + n0_ * d
# le petit côté sur la grande route : trois fenêtres groupées (cadre commun) et deux appliques à gauche
for s_ in (3.4, 4.5, 5.6):
    fen(E_(s_), t2_, n2_, .82, 1.75, 3.05)
for s_ in (1.4, 2.3):
    applique(E_(s_), t2_, n2_, 3.55)
# le bloc d'entrée gris foncé, collé à l'angle (s 0,05 .. 5,4), 35 cm en avant, jusqu'à 6,0 m, au-dessus du garde-corps
S0, S1, HB = 0.05, 5.4, 6.5
M.prism('gris', [N_(S0, 0), N_(S1, 0), N_(S1, .35), N_(S0, .35)], 0, HB, tile=2.0)
M.prism('gris', [N_(S0, -.3), N_(S1, -.3), N_(S1, 0), N_(S0, 0)], H, HB, tile=2.0)
M.prism('gris', [N_(S0 - .02, -.3), N_(S0 - .02, .35), N_(S0 + .3, .35), N_(S0 + .3, -.3)], 0, HB, tile=2.0)   # (le chant sur l'angle)
sm = (S0 + S1) / 2
M.panneau('lettres', N_(sm - 2.55, .37), N_(sm + 2.55, .37), 4.95, 5.95, n1)
M.panneau('rideau', N_(sm - .9, .36), N_(sm + .9, .36), 0, 2.9, n1)
for (s0, s1, h0, h1) in ((sm - 1.08, sm - .9, 0, 3.08), (sm + .9, sm + 1.08, 0, 3.08), (sm - 1.08, sm + 1.08, 2.9, 3.08)):
    M.prism('applique', [N_(s0, .35), N_(s1, .35), N_(s1, .45), N_(s0, .45)], h0, h1, tile=1, bottom=True)
for ds in (-1.55, 1.55):
    p = N_(sm + ds, .35)
    M.prism('applique', [p - t1 * .1, p + t1 * .1, p + t1 * .1 + n1 * .16, p - t1 * .1 + n1 * .16], 3.55, 3.8, tile=1, bottom=True)
    M.prism('lampe', [p - t1 * .07 + n1 * .03, p + t1 * .07 + n1 * .03, p + t1 * .07 + n1 * .13, p - t1 * .07 + n1 * .13], 3.5, 3.55, tile=1, top=False, bottom=True)
# la longue façade : une baie sur P2 -> P3 après le bloc, puis tout P1 -> P2 au pas de 4,6 m
baie(N_, S1 + .5 + (L1 - S1 - .5) / 2, -t1, n1, w=min(3.6, L1 - S1 - 2.0))
pp = N_(S1 + .55, 0); M.prism('plaque', [pp - t1 * .2, pp - t1 * .6, pp - t1 * .6 + n1 * .03, pp - t1 * .2 + n1 * .03], 1.45, 1.75, tile=1)
nb = int((L0_ - 2.0) // 4.6)
for k_ in range(nb):
    baie(F_, 2.0 + 2.3 + k_ * 4.6, -t0_, n0_)
# grilles d'aération au fond (côté ouest P7 -> P1)
a6, t6, n6, L6 = cote(6)
grille(6, L6 - 3.0); grille(6, L6 - 4.4)
# potelets : devant le bloc d'entrée et le long de la façade
for c in [N_(s_, .95) for s_ in (.6, 2.7, 4.8, 7.5, 10.5)] + [F_(s_, .95) for s_ in np.arange(3.0, L0_ - 1, 7.0)]:
    M.prism('inox', [c + .11 * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(0, 2 * math.pi, 9)[:-1]], 0, .85, tile=1)
    M.prism('applique', [c + .115 * np.array([math.cos(q), math.sin(q)]) for q in np.linspace(0, 2 * math.pi, 9)[:-1]], .62, .7, tile=1, top=False)
# climatiseurs sur le toit
for s_, d in ((10, 6), (16, 7), (22, 8), (30, 7)):
    c = F_(s_, -d); M.prism('clim', [c - t0_ * .55 - n0_ * .4, c + t0_ * .55 - n0_ * .4, c + t0_ * .55 + n0_ * .4, c - t0_ * .55 + n0_ * .4], H, H + .8, tile=1)
M.write('tio_paco', OUT / 'tio_paco.glb')


# =====================================================================================================================
# les murs : végétal (jaune) et vieux mur blanc (vert)
# =====================================================================================================================
def mur(path, P, Hm, T_, vegetal_side=None, name='mur'):
    """Mur ouvert sur la polyligne P (x, z) : enduit (wall.png) des deux côtés, chaperon, bouts fermés ; panneau
    végétal sur le côté vegetal_side (+1 = normale gauche (-tz, tx), -1 = droite)."""
    M2 = Mesh({'wall': mat(name + '_enduit', tex=PARTS / 'wall.png'), 'coping': mat(name + '_chaperon', tex=PARTS / 'coping.png'),
               'vegetal': mat(name + '_vegetal', rough=.95, tex=CAS / 'mur_vegetal.jpg')})
    P = np.asarray(P, float)
    L_ = offset(P, T_ / 2, closed=False); R_ = offset(P, -T_ / 2, closed=False)
    Lc = offset(P, T_ / 2 + .08, closed=False); Rc = offset(P, -T_ / 2 - .08, closed=False)
    U = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    y0, y1, yc = -.3, Hm, Hm + .18
    VEG_H = Hm - .25; VEG_L = VEG_H * 2216 / 416
    for i in range(len(P) - 1):
        t = P[i + 1] - P[i]; nl = np.array([-t[1], t[0]])
        u1, u2 = U[i] / 9.0, U[i + 1] / 9.0
        for S, sg in ((L_, 1), (R_, -1)):
            M2.quad_uv('wall', [G(*S[i], y0), G(*S[i + 1], y0), G(*S[i + 1], y1), G(*S[i], y1)], [(u1, -.07), (u2, -.07), (u2, 1), (u1, 1)], out=G(*(nl * sg), 0))
        for S, sg in ((Lc, 1), (Rc, -1)):
            M2.quad_uv('coping', [G(*S[i], y1), G(*S[i + 1], y1), G(*S[i + 1], yc), G(*S[i], yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)], out=G(*(nl * sg), 0))
        M2.quad_uv('coping', [G(*Lc[i], yc), G(*Lc[i + 1], yc), G(*Rc[i + 1], yc), G(*Rc[i], yc)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)], out=Vector((0, 0, 1)))
        M2.quad_uv('coping', [G(*Lc[i], y1), G(*Lc[i + 1], y1), G(*Rc[i + 1], y1), G(*Rc[i], y1)], [(u1, 0), (u2, 0), (u2, 1), (u1, 1)], out=Vector((0, 0, -1)))
        if vegetal_side:
            V_ = offset(P, vegetal_side * (T_ / 2 + .04), closed=False)
            v1, v2 = U[i] / VEG_L, U[i + 1] / VEG_L
            M2.quad_uv('vegetal', [G(*V_[i], 0), G(*V_[i + 1], 0), G(*V_[i + 1], VEG_H), G(*V_[i], VEG_H)], [(v1, 0), (v2, 0), (v2, 1), (v1, 1)], out=G(*(nl * vegetal_side), 0))
    for j, sg in ((0, -1), (len(P) - 1, 1)):                    # (les bouts)
        t = (P[1] - P[0]) if j == 0 else (P[-1] - P[-2]); t = t / np.linalg.norm(t)
        M2.quad_uv('wall', [G(*L_[j], y0), G(*R_[j], y0), G(*R_[j], y1), G(*L_[j], y1)], [(0, -.07), (T_ / 9, -.07), (T_ / 9, 1), (0, 1)], out=G(*(t * sg), 0))
        M2.quad_uv('coping', [G(*Lc[j], y1), G(*Rc[j], y1), G(*Rc[j], yc), G(*Lc[j], yc)], [(0, 0), (.05, 0), (.05, 1), (0, 1)], out=G(*(t * sg), 0))
    M2.write(name, path)
    return float(U[-1])


# le côté rue du trait jaune : à droite de la polyligne (espace_rue.npz : la normale droite tombe sur la chaussée)
print('mur végétal', round(mur(OUT / 'mur_vegetal.glb', PL['jaune'], 4.4, .45, vegetal_side=-1, name='cv_mur_vegetal'), 1), 'm')
# le vieux mur blanc : sa face côté rue au nu de la façade d'Eurolux (décalé d'une demi-épaisseur vers le terrain)
VP = np.array(PL['vert']); VP = offset(VP, -.15, closed=False)
# (2026-11-09, l'utilisateur : « le mur à côté d'Eurolux doit être un peu plus grand, 3 mètres de plus » : 4 -> 7 m)
print('vieux mur blanc', round(mur(OUT / 'mur_blanc.glb', VP, 7.0, .3, name='cv_vieux_mur_blanc'), 1), 'm')

# =====================================================================================================================
# la zone : l'immeuble de la tuile sous le café, rien de la carte sous le café ni sous Tío Paco
# =====================================================================================================================
r2 = lambda P: [[round(float(a), 2), round(float(b), 2)] for a, b in P]
cafe_poly = [W(*p) for p in PL['cafe']['local']]
cafe_big = [W(-.6, -.6), W(19.0, -.6), W(25.0, 11.4), W(.7, 13.3)]
imm = np.array(PL['immeuble']); imm = imm + (imm - imm.mean(0)) * .04
json.dump({'_doc': "tools/cafe_vagues/build.py : le café Les Vagues (à la place de l'immeuble de la tuile) et Tío Paco",
           'replace': [r2(imm), r2(cafe_big), r2(TP)], 'clearProps': [r2(cafe_big), PL['banc'], r2(offset(TP, .8 if area < 0 else -.8))],
           'closedRoads': [], 'noTrees': True}, open(OUT / 'zone.json', 'w'), ensure_ascii=False)
print('zone.json')
