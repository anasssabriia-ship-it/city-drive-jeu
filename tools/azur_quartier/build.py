"""Îlot de l'Hôtel Azur, derrière et à gauche de Bab Atlas jusqu'à la rue latérale (2026-11-08, planche de
l'utilisateur ~/Téléchargements/Planche architecturale de l'Hôtel Azur.png ; vues de gauche et de droite ignorées) :
- à l'angle, la maison blanche (deux niveaux, porte en bois, fenêtres, applique) ;
- derrière elle l'ancien bâtiment en pierre patinée, sa terrasse à balustrade, sa partie plus haute ;
- les volumes blancs bas le long de la rue latérale (petits édicules sur les toits) et le volume blanc plus haut ;
- au fond la tour blanche de l'hôtel (étages, aile plus basse, balcons, attique vitré, enseigne HOTEL AZUR ★★★★
  sur son cadre) ;
- le bloc beige, le volume rouge derrière le mur (terrasse, garde-corps noir, parasol rouge sans marque), le volume
  rouge derrière Bab Atlas ;
- les piliers et chapeaux sur le mur blanc de la corniche (le mur lui-même : tools/corniche_elargie, inchangé).
La planche fait ~37 m de façade, l'îlot 26 m : la partie blanche resserrée, les hauteurs gardées.
Repère u v : tools/azur_quartier/plan.py (plan.json). Sortie : assets/azur_quartier/azur_quartier.glb (coordonnées du
jeu, landmark à l'origine), zone.json (bâtiments des tuiles retirés), palmiers.props.json.
    blender -b --python tools/azur_quartier/build.py"""
import bpy, bmesh, json, math, os
from pathlib import Path
from mathutils import Vector, Matrix
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; OUT = ROOT / 'assets/azur_quartier'
PL = json.loads((HERE / 'plan.json').read_text())
CX, CZ = PL['C']; DX, DZ = PL['d']; NX, NZ = PL['n']
side = lambda v: PL['side_u0'] + PL['side_slope'] * v + 0.15        # (la rue latérale : u en fonction de v)
bpy.ops.wm.read_factory_settings(use_empty=True)


def W(u, v, y):
    """(u, v, hauteur) -> Blender (x, -z, y)"""
    x = CX + DX * u + NX * v; z = CZ + DZ * u + NZ * v
    return Vector((x, -z, y))


def mat(name, color=(1, 1, 1), rough=.85, metal=0., tex=None, two=False, emit=0.):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not two
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*color, 1); b.inputs['Emission Strength'].default_value = emit
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


MATS = {
    'blanc': mat('az_enduit_blanc', tex=OUT / 'enduit_blanc.jpg'),
    # (2026-11-09 : la maison d'angle et les villas qui la reprennent, d'un blanc un peu usé : « trop claires »)
    'blanc_use': mat('az_enduit_blanc_use', tex=ROOT / 'assets/villa_corniche/enduit_blanc_use.jpg'),
    'rouge': mat('az_enduit_rouge', tex=OUT / 'enduit_rouge.jpg'),
    'beige': mat('az_enduit_beige', tex=OUT / 'enduit_beige.jpg'),
    'pierre': mat('az_pierre_patinee', tex=OUT / 'pierre_patinee.jpg', rough=.95),
    'porte': mat('az_porte_bois', tex=OUT / 'porte_bois.jpg', rough=.7, two=True),
    'vitre': mat('az_fenetre_sombre', (0.07, 0.09, 0.11), .15, .5, two=True),     # (pas « vitre » : landmarkLook en ferait du verre ciel)
    'cadre': mat('az_cadre_alu', (0.62, 0.64, 0.66), .4, .6),
    'noir': mat('az_metal_anthracite', (0.06, 0.065, 0.07), .5, .4),
    'bleu': mat('az_lettres_bleues', (0.04, 0.12, 0.42), .35, .1),
    'panneau': mat('az_panneau_blanc', (0.92, 0.92, 0.9), .5),
    'toit': mat('az_toit', (0.66, 0.64, 0.6), .95),
    'parasol': mat('az_parasol_rouge', (0.62, 0.05, 0.06), .7, two=True),
    'clim': mat('az_climatiseur', (0.78, 0.78, 0.76), .5, .3),
    'rose': mat('az_trottoir_rose', tex=OUT / 'trottoir_rose.jpg', rough=.9),
    'bord_rouge': mat('az_bordure_rouge', (0.55, 0.06, 0.05), .7),
    'bord_blanc': mat('az_bordure_blanche', (0.9, 0.9, 0.88), .7),
    'applique': mat('az_applique', (1.0, 0.85, 0.6), .4, emit=1.5, two=True),
}
BM = {k: bmesh.new() for k in MATS}


def face(k, pts, tile=3.0, out=None):
    """out : un vecteur vers l'extérieur (la face est retournée s'il le faut)."""
    b = BM[k]; vs = [b.verts.new(p) for p in pts]; f = b.faces.new(vs); lay = b.loops.layers.uv.verify()
    f.normal_update()
    if out is not None and f.normal.dot(out) < 0: f.normal_flip(); f.normal_update()
    nrm = f.normal
    for l in f.loops:
        c = l.vert.co
        if abs(nrm.z) > .7: uv = (c.x / tile, c.y / tile)
        else:
            h = Vector((nrm.y, -nrm.x, 0)).normalized() if Vector((nrm.x, nrm.y, 0)).length > 1e-6 else Vector((1, 0, 0))
            uv = ((c.x * h.x + c.y * h.y) / tile, c.z / tile)
        l[lay].uv = uv
    return f


def block(k, u0, u1, v0, v1, z0, z1, top=True, tile=3.0, kt=None):
    """Un pavé dans le repère de l'îlot ; kt : matériau du dessus (toit)."""
    P = lambda u, v, z: W(u, v, z)
    c = [P(u0, v0, 0), P(u1, v0, 0), P(u1, v1, 0), P(u0, v1, 0)]
    lo = [Vector((p.x, p.y, z0)) for p in c]; hi = [Vector((p.x, p.y, z1)) for p in c]
    ctr = sum(lo + hi, Vector()) / 8
    for i in range(4):
        j = (i + 1) % 4; q = [lo[i], lo[j], hi[j], hi[i]]; face(k, q, tile, out=sum(q, Vector()) / 4 - ctr)
    if top: face(kt or k, hi, tile, out=Vector((0, 0, 1)))
    face(k, lo, tile, out=Vector((0, 0, -1)))


def quadk(k, u0, u1, v, z0, z1, out=0.03):
    """Un panneau plat sur une façade à v (côté rue si out < 0 : vers -n)."""
    face(k, [W(u0, v + out, z0), W(u1, v + out, z0), W(u1, v + out, z1), W(u0, v + out, z1)], out=W(0, math.copysign(1, out), 0) - W(0, 0, 0))


def quadu(k, u, v0, v1, z0, z1, out=0.03):
    """Un panneau plat sur une façade à u (out > 0 : vers +d, l'ouest)."""
    face(k, [W(u + out, v0, z0), W(u + out, v1, z0), W(u + out, v1, z1), W(u + out, v0, z1)], out=W(math.copysign(1, out), 0, 0) - W(0, 0, 0))


def window_v(u, v, z0, w, h, out=-1):
    """Fenêtre sur une façade à v (out -1 : face rue) : cadre alu, vitre sombre."""
    s = 0.04 * out
    block('cadre', u - w / 2 - .07, u + w / 2 + .07, v + s - .02, v + s + .02, z0 - .07, z0 + h + .07, tile=1)
    quadk('vitre', u - w / 2, u + w / 2, v, z0, z0 + h, out=.07 * out)
    block('cadre', u - .025, u + .025, v + .07 * out - .02, v + .07 * out + .02, z0, z0 + h, tile=1)       # (meneau)


def window_u(u, v, z0, w, h, out=1):
    s = 0.04 * out
    block('cadre', u + s - .02, u + s + .02, v - w / 2 - .07, v + w / 2 + .07, z0 - .07, z0 + h + .07, tile=1)
    quadu('vitre', u, v - w / 2, v + w / 2, z0, z0 + h, out=.07 * out)


def railing(k, pts, z, h=1.0, step=.12, post=.035):
    """Garde-corps : lisse haute, lisse basse, barreaux (pts : (u, v) en polyligne)."""
    for (ua, va), (ub, vb) in zip(pts[:-1], pts[1:]):
        L = math.hypot(ub - ua, vb - va); n = max(1, int(L / step))
        for i in range(n + 1):
            t = i / n; u, v = ua + (ub - ua) * t, va + (vb - va) * t
            block(k, u - post / 2, u + post / 2, v - post / 2, v + post / 2, z, z + h, tile=1)
        for zz, hh in ((z + h - .05, .05), (z + .08, .04)):
            du, dv = (ub - ua) / L, (vb - va) / L
            q = [W(ua - dv * .03, va + du * .03, zz), W(ub - dv * .03, vb + du * .03, zz), W(ub + dv * .03, vb - du * .03, zz), W(ua + dv * .03, va - du * .03, zz)]
            cq = sum(q, Vector()) / 4
            for i in range(4):
                j = (i + 1) % 4; face(k, [q[i], q[j], q[j] + Vector((0, 0, hh)), q[i] + Vector((0, 0, hh))], 1, out=(q[i] + q[j]) / 2 - cq)
            face(k, [p + Vector((0, 0, hh)) for p in q], 1, out=Vector((0, 0, 1)))


def parapet(k, u0, u1, v0, v1, z, h=.45, t=.18):
    for a in ((u0, u1, v0, v0 + t), (u0, u1, v1 - t, v1), (u0, u0 + t, v0, v1), (u1 - t, u1, v0, v1)):
        block(k, a[0], a[1], a[2], a[3], z, z + h)


# ---------------------------------------------------------------------------------------------------------------
# l'angle (2026-11-08, l'utilisateur : « normalement il y a une clôture et une maison derrière ») : sur la rue la clôture
# blanche à panneaux (porte en bois dans son cadre, une partie en pente, puis la clôture basse à piliers chapeautés),
# derrière elle la maison : partie gauche plus haute (corniche saillante, applique), partie droite plus basse (trois
# fenêtres au-dessus de la clôture), toits plats gris ; le long de la rue latérale, son mur aveugle
def joints(u0, u1, v, z0, z1, step=.42):
    z = z0 + step
    while z < z1 - .1:
        block('joint', u0, u1, v - .045, v - .03, z - .012, z + .012, tile=1); z += step
def cloture(u0, u1, h0, h1=None, v=0.0, t=.2):
    """Un pan de clôture de u0 à u1, sa hauteur de h0 à h1 (pente), son chaperon."""
    h1 = h0 if h1 is None else h1
    c = [W(u0, v - t, 0), W(u1, v - t, 0), W(u1, v, 0), W(u0, v, 0)]
    hs = [h0, h1, h1, h0]
    lo = c; hi = [p + Vector((0, 0, h)) for p, h in zip(c, hs)]; ctr = sum(lo, Vector()) / 4 + Vector((0, 0, 1))
    for i in range(4):
        j = (i + 1) % 4; face('blanc_use', [lo[i], lo[j], hi[j], hi[i]], out=(lo[i] + lo[j]) / 2 - sum(lo, Vector()) / 4)
    face('blanc_use', hi, out=Vector((0, 0, 1)))
    cap = [W(u0, v - t - .06, 0), W(u1, v - t - .06, 0), W(u1, v + .06, 0), W(u0, v + .06, 0)]
    lo2 = [p + Vector((0, 0, h)) for p, h in zip(cap, hs)]; hi2 = [p + Vector((0, 0, .08)) for p in lo2]
    for i in range(4):
        j = (i + 1) % 4; face('blanc_use', [lo2[i], lo2[j], hi2[j], hi2[i]], out=(lo2[i] + lo2[j]) / 2 - sum(lo2, Vector()) / 4)
    face('blanc_use', hi2, out=Vector((0, 0, 1)))
    if h1 == h0: joints(u0, u1, v - t, .15, h0)
def pilier(u, h, v=0.0):
    block('blanc_use', u - .2, u + .2, v - .3, v + .1, 0, h)
    block('blanc_use', u - .26, u + .26, v - .36, v + .16, h, h + .1)
    tip = W(u, v - .1, h + .45); base = [W(u - .2, v - .3, h + .1), W(u + .2, v - .3, h + .1), W(u + .2, v + .1, h + .1), W(u - .2, v + .1, h + .1)]
    for i in range(4):
        j = (i + 1) % 4; face('blanc_use', [base[i], base[j], tip], out=(base[i] + base[j]) / 2 - W(u, v - .1, h + .1))
MATS['joint'] = mat('az_joint_cloture', (0.8, 0.8, 0.78), .9); BM['joint'] = bmesh.new()
MATS['toit_gris'] = mat('az_toit_gris', (0.42, 0.43, 0.44), .9); BM['toit_gris'] = bmesh.new()
s0 = side(0)
cloture(s0, 2.3, 2.45)                                          # (à gauche de la porte)
block('blanc_use', 2.3, 4.35, -.28, .05, 0, 2.7); block('blanc_use', 2.22, 4.43, -.34, .1, 2.7, 2.8)    # (le cadre de la porte)
quadk('porte', 2.65, 4.0, -.28, 0.05, 2.45, out=-.012)
block('noir', 2.62, 4.03, -.33, -.26, .0, .05)                  # (le seuil)
cloture(4.35, 6.7, 2.7, 2.05)                                   # (la partie en pente)
pilier(6.85, 2.05)
cloture(7.05, 10.2, 2.0); pilier(10.35, 2.0)
for v0_, v1_ in ((0.0, 3.0),):                                  # (le retour sur la rue latérale)
    pts_ = [(side(v0_), v0_), (side(v1_), v1_)]
    c = [W(side(v0_) - .0, v0_, 0), W(side(v1_), v1_, 0), W(side(v1_) + .2, v1_, 0), W(side(v0_) + .2, v0_, 0)]
    hi = [p + Vector((0, 0, 2.45)) for p in c]
    for i in range(4):
        j = (i + 1) % 4; face('blanc_use', [c[i], c[j], hi[j], hi[i]], out=(c[i] + c[j]) / 2 - sum(c, Vector()) / 4)
    face('blanc_use', hi, out=Vector((0, 0, 1)))
# la maison derrière : à gauche plus haute (5,6 m, corniche saillante), à droite plus basse (4,3 m)
def maison(u0f, u1, v0, v1, h, cornice=True):
    pts_ = [(u0f(v0), v0), (u1, v0), (u1, v1), (u0f(v1), v1)]
    lo = [W(u, v, 0) for u, v in pts_]; hi = [W(u, v, h) for u, v in pts_]; ctr = sum(lo, Vector()) / 4
    for i in range(4):
        j = (i + 1) % 4; face('blanc_use', [lo[j], lo[i], hi[i], hi[j]], out=(lo[i] + lo[j]) / 2 - ctr)
    face('toit_gris', hi, out=Vector((0, 0, 1)))
    if cornice:                                                   # (corniche saillante, son épaisseur)
        e = .22
        c2 = [W(u0f(v0) - e, v0 - e, h - .05), W(u1 + e, v0 - e, h - .05), W(u1 + e, v1 + e, h - .05), W(u0f(v1) - e, v1 + e, h - .05)]
        t2 = [p + Vector((0, 0, .28)) for p in c2]; cc = sum(c2, Vector()) / 4
        for i in range(4):
            j = (i + 1) % 4; face('blanc_use', [c2[i], c2[j], t2[j], t2[i]], out=(c2[i] + c2[j]) / 2 - cc)
        face('toit_gris', t2, out=Vector((0, 0, 1))); face('blanc_use', c2, out=Vector((0, 0, -1)))
maison(lambda v: side(v) + .25, 5.4, 2.6, 13.4, 5.6)
maison(lambda v: 5.4, 10.4, 2.6, 13.0, 4.3, cornice=False)
parapet('blanc_use', 5.4, 10.4, 2.6, 13.0, 4.3, h=.25, t=.15)
block('noir', 3.45, 3.62, 2.42, 2.6, 3.2, 3.85); quadk('applique', 3.48, 3.59, 2.42, 3.25, 3.8, out=-.005)   # (l'applique)
for u in (6.2, 7.9, 9.7): window_v(u, 2.6, 1.55, .85, 1.4)       # (les fenêtres au-dessus de la clôture)
for v in (6.0, 10.5): window_u(side(v) + .25, v, 2.6, .8, 1.1, out=-1)

# ---------------------------------------------------------------------------------------------------------------
# l'ancien bâtiment en pierre patinée, derrière : S1 avec sa terrasse à balustrade, S2 plus haut
block('pierre', 1.6, 12.0, 14.0, 25.0, 0, 10.0, kt='toit', tile=4.0)
block('pierre', 12.0, 20.0, 11.5, 25.0, 0, 11.6, kt='toit', tile=4.0)
block('pierre', 1.4, 12.2, 13.8, 14.25, 9.9, 10.15, tile=4.0)               # (bandeau de la terrasse)
railing('pierre', [(1.7, 14.15), (11.9, 14.15)], 10.15, h=.95, step=.28, post=.13)
railing('pierre', [(1.7, 14.15), (1.7, 21.0)], 10.15, h=.95, step=.28, post=.13)
for u in (3.5, 6.5, 9.5): window_v(u, 14.0, 6.6, 1.1, 1.5)
for u in (14.0, 17.8): window_v(u, 11.5, 7.2, 1.0, 1.6)
block('clim', 13.0, 15.2, 18.0, 19.6, 11.6, 12.5); block('clim', 16.4, 18.0, 20.5, 21.6, 11.6, 12.3)

# ---------------------------------------------------------------------------------------------------------------
# les volumes blancs bas le long de la rue latérale (v 25 .. 46), petits édicules sur les toits ; le volume blanc haut
for v0, v1, h in ((25.0, 33.0, 6.2), (33.0, 39.5, 5.4), (39.5, 46.0, 6.6)):
    pts2 = [(side(v0), v0), (8.8, v0), (8.8, v1), (side(v1), v1)]
    lo = [W(u, v, 0) for u, v in pts2]; hi = [W(u, v, h) for u, v in pts2]; ctr = sum(lo, Vector()) / 4
    for i in range(4):
        j = (i + 1) % 4; face('blanc', [lo[j], lo[i], hi[i], hi[j]], out=(lo[i] + lo[j]) / 2 - ctr)
    face('toit', hi, out=Vector((0, 0, 1))); parapet('blanc', side(v1) + .05, 8.8, v0, v1, h, h=.4)
    block('blanc', 3.0, 5.2, v0 + 1.5, v0 + 3.4, h, h + 2.1, kt='toit')
    for v in (v0 + 2, v1 - 2): window_u(side(v), v, 2.6, .8, 1.0, out=-1)
block('blanc', 1.8, 10.8, 25.2, 33.8, 0, 16.4, kt='toit')
parapet('blanc', 1.8, 10.8, 25.2, 33.8, 16.4, h=.5)
for u in (3.6, 8.2): window_v(u, 25.2, 12.6, 1.6, 1.3)
for u in (4.2, 7.6): window_v(u, 25.2, 9.4, .7, 1.2)

# ---------------------------------------------------------------------------------------------------------------
# la tour de l'hôtel : corps principal T (24,8 m), aile T2 plus basse (21,5 m), balcons, attique vitré, enseigne
TU0, TU1, TV0, TV1, TH = 11.0, 21.0, 28.0, 42.0, 24.8      # (8 niveaux : la tour domine, comme la planche)
block('blanc', TU0, TU1, TV0, TV1, 0, TH, kt='toit')
block('blanc', TU1, 29.0, 27.0, 40.0, 0, 21.5, kt='toit')
block('blanc', 15.2, 18.4, TV0 - 1.2, TV0, 0, TH - .01)                      # (la cage d'escalier en saillie)
parapet('blanc', TU0, TU1, TV0, TV1, TH, h=.55); parapet('blanc', TU1, 29.0, 27.0, 40.0, 21.5, h=.55)
for k in range(7):                                                         # (les étages : fenêtres en bandes)
    z = 2.0 + k * 3.05
    for u in (12.6, 14.2): window_v(u, TV0, z, 1.2, 1.5)
    for u in (19.6,): window_v(u, TV0, z, 1.0, 1.5)
    window_v(16.8, TV0 - 1.2, z + .2, .45, 1.2)
    if k < 6:
        for u in (22.6, 25.0, 27.4): window_v(u, 27.0, z, 1.6, 1.5)
    for v in (31.0, 34.5, 38.0): window_u(TU0, v, z, 1.4, 1.5, out=-1)
z = 2.0 + 7 * 3.05
for u in (12.6, 14.2, 19.6): window_v(u, TV0, z, 1.2, 1.4)
railing('cadre', [(21.2, 26.7), (28.9, 26.7)], 21.5, h=1.0)
# attique vitré en retrait, sa terrasse et son garde-corps verre/inox
block('blanc', 12.0, 20.0, 31.0, 40.0, TH, TH + 3.0, kt='toit')
for u in (13.8, 16.0, 18.2): window_v(u, 31.0, TH + .5, 1.9, 2.0)
railing('cadre', [(11.2, 28.3), (20.8, 28.3)], TH, h=1.05, step=.6, post=.04)
quadk('vitre', 11.2, 20.8, 28.3, TH + .1, TH + 1.0, out=-.0)
block('clim', 13.0, 14.6, 37.0, 38.6, TH + 3.0, TH + 3.8); block('clim', 17.6, 19.0, 37.4, 38.8, TH + 3.0, TH + 3.7)
# l'enseigne : cadre en tubes, panneau, HOTEL / AZUR en lettres bleues, quatre étoiles
SU, SV, SZ = 16.0, 31.4, TH + 3.0
for u in (SU - 3.0, SU + 3.0):
    for v in (SV, SV + 1.2):
        block('cadre', u - .05, u + .05, v - .05, v + .05, SZ, SZ + 4.6, tile=1)
for z in (SZ + .2, SZ + 2.2, SZ + 4.55):
    block('cadre', SU - 3.05, SU + 3.05, SV - .05, SV + .05, z, z + .08, tile=1)
    block('cadre', SU - 3.05, SU + 3.05, SV + 1.15, SV + 1.25, z, z + .08, tile=1)


def lettering(text, u, v, z, size, key='bleu', width=None):
    cu = bpy.data.curves.new(text, 'FONT'); cu.body = text; cu.size = size; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.extrude = .09; cu.font = bpy.data.fonts.load('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf')
    ob = bpy.data.objects.new(text, cu); bpy.context.collection.objects.link(ob)
    p = W(u, v, z); ob.location = p
    fwd = Vector((-NX, NZ, 0))                       # (la face rue : -n, en Blender (x, -z))
    ob.rotation_euler = (math.pi / 2, 0, math.atan2(fwd.y, fwd.x) + math.pi / 2)
    if width:
        bpy.context.view_layer.update(); s = width / max(ob.dimensions.x, 1e-3); ob.scale = (s, s, s) if s < 1 else (1, 1, 1)
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    ob2 = bpy.data.objects.new(text + '_m', me); bpy.context.collection.objects.link(ob2); ob2.matrix_world = ob.matrix_world
    me.materials.append(MATS[key]); bpy.data.objects.remove(ob, do_unlink=True)
    return ob2


letters = [lettering('HOTEL', SU, SV - .12, SZ + 3.45, 1.35, width=5.6), lettering('AZUR', SU, SV - .12, SZ + 1.95, 1.55, width=5.4)]
for k in range(4):                                                         # (les étoiles)
    cu_ = SU - 1.35 + k * .9; pts = []
    for i in range(10):
        r = .32 if i % 2 == 0 else .13; a = math.pi / 2 + i * math.pi / 5
        pts.append(W(cu_ + r * math.cos(a), SV - .14, SZ + .75 + r * math.sin(a)))
    face('bleu', pts, out=W(0, -1, 0) - W(0, 0, 0))

# ---------------------------------------------------------------------------------------------------------------
# le bloc beige, entre le volume rouge et la tour ; le volume rouge derrière le mur ; le volume rouge derrière Bab Atlas
block('beige', 20.4, 25.8, 11.2, 17.2, 0, 11.0, kt='toit')
parapet('beige', 20.4, 25.8, 11.2, 17.2, 11.0, h=.35)
window_v(23.1, 11.2, 8.0, .8, 1.1)
block('rouge', 13.6, 25.9, 1.0, 11.2, 0, 7.4, kt='toit')
parapet('rouge', 13.6, 25.9, 1.0, 11.2, 7.4, h=.3)
railing('noir', [(13.8, 1.2), (25.7, 1.2)], 7.7, h=1.0, step=.14)
for u in (16.0, 19.5): window_v(u, 1.0, 4.4, 1.4, 1.5)
quadk('noir', 22.0, 23.3, 1.0, 3.8, 6.2, out=-.04)                           # (porte de la terrasse)
# parasol rouge (sans marque) sur la terrasse
pu, pv = 21.0, 6.0
block('cadre', pu - .03, pu + .03, pv - .03, pv + .03, 7.4, 9.8, tile=1)
ring = [W(pu + 1.4 * math.cos(a), pv + 1.4 * math.sin(a), 9.25) for a in [i * math.tau / 12 for i in range(12)]]
top = W(pu, pv, 9.9)
for i in range(12):
    face('parasol', [ring[i], ring[(i + 1) % 12], top], out=Vector((0, 0, 1)))
block('rouge', 26.6, 46.5, 13.4, 30.0, 0, 7.0, kt='toit')
parapet('rouge', 26.6, 46.5, 13.4, 30.0, 7.0, h=.3)
railing('noir', [(26.8, 13.6), (46.3, 13.6)], 7.3, h=1.0, step=.14)
block('rouge', 30.0, 34.0, 18.0, 22.0, 7.0, 9.6, kt='toit')                  # (édicule d'escalier)
for u in (29.0, 33.0, 37.0, 41.0, 44.5): window_v(u, 30.0, 3.6, 1.3, 1.4, out=1)
block('beige', 29.0, 46.5, 30.0, 40.0, 0, 5.2, kt='toit')                    # (le fond, bas, jusqu'à la tour)

# ---------------------------------------------------------------------------------------------------------------
# les piliers et chapeaux sur le mur blanc de la corniche (face rue, v 0) entre la maison et Bab Atlas
u = 11.2
while u < 25.8:
    block('blanc', u - .22, u + .22, -.32, -.05, 0, 2.75)
    block('blanc', u - .3, u + .3, -.4, .0, 2.75, 2.92)
    u += 3.6
block('blanc', 10.6, 26.0, -.16, .0, 2.55, 2.66)                               # (son chaperon côté rue)

# ---------------------------------------------------------------------------------------------------------------
# le trottoir : carrelage rose de la bordure au mur (devant Bab Atlas : au fond du trottoir), bordure rouge / blanche
T_ = PL['trottoir']; up = Vector((0, 0, 1))
def G(xz, y): return Vector((xz[0], -xz[1], y))
def UVof(xz): return ((xz[0] - CX) * DX + (xz[1] - CZ) * DZ, (xz[0] - CX) * NX + (xz[1] - CZ) * NZ)
k_ = 0
for a in range(len(T_['i']) - 1):
    if T_['gap'][a] or T_['gap'][a + 1]: continue
    ca, cb = T_['curb'][a], T_['curb'][a + 1]
    ba, bb = T_['back'][a], T_['back'][a + 1]
    def back(bxz):
        u, v = UVof(bxz)
        return [CX + DX * u, CZ + DZ * u] if u <= 26.0 else bxz          # (devant la maison et le mur : jusqu'au mur, v 0)
    qa, qb = back(ba), back(bb)
    face('rose', [G(ca, .214), G(cb, .214), G(qb, .214), G(qa, .214)], tile=2.0, out=up)
    key = 'bord_rouge' if k_ % 2 == 0 else 'bord_blanc'; k_ += 1
    na = Vector((ca[0] - ba[0], -(ca[1] - ba[1]), 0)).normalized() * .012
    face(key, [G(ca, .04) + na, G(cb, .04) + na, G(cb, .217) + na, G(ca, .217) + na], tile=1.0, out=na)
    ia = Vector((ba[0] - ca[0], -(ba[1] - ca[1]), 0)).normalized() * .16
    face(key, [G(ca, .217), G(cb, .217), G(cb, .217) + ia, G(ca, .217) + ia], tile=1.0, out=up)

objs = []
for k, b in BM.items():
    if not b.faces: continue
    me = bpy.data.meshes.new('az_' + k); b.normal_update(); b.to_mesh(me); me.materials.append(MATS[k])
    o = bpy.data.objects.new('azur_' + k, me); bpy.context.collection.objects.link(o); objs.append(o)
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT / 'azur_quartier.glb'), export_format='GLB', use_selection=True, export_image_format='JPEG')
print('written', OUT / 'azur_quartier.glb', os.path.getsize(OUT / 'azur_quartier.glb') // 1024, 'ko')

# la zone : les bâtiments des tuiles sous l'îlot retirés, pas de voiture garée dedans
R = lambda u, v: [round(CX + DX * u + NX * v, 2), round(CZ + DZ * u + NZ * v, 2)]
poly = [R(side(-.3) - .5, -.3), R(26.0, -.3), R(26.0, 12.8), R(47.0, 12.8), R(47.0, 56.0), R(side(56) - .5, 56.0)]
json.dump({'_doc': "tools/azur_quartier/build.py : l'îlot de l'Hôtel Azur (planche de l'utilisateur) : les bâtiments de la carte dessous retirés",
           'replace': [poly], 'clearProps': [poly], 'closedRoads': [], 'noTrees': True}, open(OUT / 'zone.json', 'w'))
# trois palmiers devant le mur (côté trottoir)
P3 = []
for u in (13.4, 18.0, 22.6):
    x, z = R(u, -1.25); P3.append(['palm_date_free', x, 0.2, z, 0.0])
json.dump(P3, open(OUT / 'palmiers.props.json', 'w'))
print('zone', poly)
