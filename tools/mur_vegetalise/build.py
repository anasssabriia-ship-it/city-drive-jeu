"""Le mur végétalisé (2026-11-14, planche reference.png, tracé plan.json) : enduit à la chaux blanc cassé écaillé
(textures.py), chaperon fin, piliers en blocs de pierre beige, portail en fer forgé noir à barreaux irréguliers,
fenêtre grillagée avec appui de pierre, interphone, coffret électrique ; au-dessus du mur, bougainvillée pourpre,
lantana jaune-orangé et feuillage vert (Ixora de la corniche teinté), lierre sur le retrait près du portail.
Les haies, petits arbres et palmiers derrière sont des instances Unreal (instances.json, tools/unreal/foret_mur_blanc.py).
    blender -b --python tools/mur_vegetalise/build.py  ->  assets/mur_vegetalise/mur.glb (coordonnées du monde)"""
import bpy, bmesh, json, math, random
from pathlib import Path
from mathutils import Vector
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/mur_vegetalise'; OUT.mkdir(exist_ok=True); TX = OUT / 'tex'; HC = ROOT / 'assets/hotel_cloture/tex'
import os
SITE = os.environ.get('MUR_SITE', 'complexe'); SUF = '' if SITE == 'complexe' else '_' + SITE   # (2026-11-14 : murs complexe / go_slow)
PL = json.loads((HERE / ('plan%s.json' % SUF)).read_text())
rnd = random.Random(14); E = .26                                  # épaisseur du mur
G = lambda x, z, h: Vector((float(x), -float(z), float(h)))
bpy.ops.wm.read_factory_settings(use_empty=True)


def mat(name, color=(255, 255, 255), rough=.9, metal=0., tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[c / 255 for c in color], 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


M = {'enduit': mat('mv_enduit_chaux_ecaille', tex=TX / 'enduit_ecaille.jpg', rough=.93),
     'chaperon': mat('mv_chaperon', (236, 230, 220), .88),
     'pierre': mat('mv_pierre_beige_blocs', tex=HC / 'pierre_ocre_blocs.jpg', rough=.85),
     'fer': mat('mv_fer_forge_noir', (24, 24, 23), .55, .7),
     'vitre': mat('mv_vitre_sombre', (30, 38, 40), .2, .1),
     'boitier': mat('mv_boitier_blanc_casse', (222, 220, 212), .5),
     'ombre': mat('mv_embrasure', (60, 56, 50), 1.)}
B = {k: bmesh.new() for k in M}


def quad(k, pts, uvs, out):
    b = B[k]; f = b.faces.new([b.verts.new(p) for p in pts]); lay = b.loops.layers.uv.verify()
    for l, uv in zip(f.loops, uvs): l[lay].uv = uv
    f.normal_update()
    if f.normal.dot(out) < 0: f.normal_flip()


class Rep:
    """Repère d'un tronçon droit : s le long (de a vers b), w vers l'extérieur (rue), h vers le haut."""
    def __init__(s, a, b, s0):
        s.a = np.array(a, float); s.t = (np.array(b) - s.a) / np.linalg.norm(np.array(b) - s.a); s.n = np.array([-s.t[1], s.t[0]]) * EXT; s.s0 = s0
    def __call__(s, u, w, h):
        p = s.a + s.t * (u - s.s0) + s.n * w; return G(p[0], p[1], h)
    def v(s, u, w, h):
        p = s.t * u + s.n * w; return Vector((p[0], -p[1], h))


def boite(k, R, u0, u1, w0, w1, h0, h1, su=4., sv=3., bouts=True):
    """Prisme dans R ; UV de l'enduit : u = abscisse / su, v = hauteur / sv (la texture fait 4 x 3 m)."""
    U0, U1 = u0 / su, u1 / su
    quad(k, [R(u0, w1, h0), R(u1, w1, h0), R(u1, w1, h1), R(u0, w1, h1)], [(U0, h0 / sv), (U1, h0 / sv), (U1, h1 / sv), (U0, h1 / sv)], R.v(0, 1, 0))
    quad(k, [R(u0, w0, h0), R(u1, w0, h0), R(u1, w0, h1), R(u0, w0, h1)], [(U0, h0 / sv), (U1, h0 / sv), (U1, h1 / sv), (U0, h1 / sv)], R.v(0, -1, 0))
    quad(k, [R(u0, w0, h1), R(u1, w0, h1), R(u1, w1, h1), R(u0, w1, h1)], [(U0, 0), (U1, 0), (U1, (w1 - w0) / sv), (U0, (w1 - w0) / sv)], Vector((0, 0, 1)))
    quad(k, [R(u0, w0, h0), R(u1, w0, h0), R(u1, w1, h0), R(u0, w1, h0)], [(U0, 0), (U1, 0), (U1, .05), (U0, .05)], Vector((0, 0, -1)))
    if bouts:
        for u, sg in ((u0, -1), (u1, 1)):
            quad(k, [R(u, w0, h0), R(u, w1, h0), R(u, w1, h1), R(u, w0, h1)], [(0, h0 / sv), ((w1 - w0) / su, h0 / sv), ((w1 - w0) / su, h1 / sv), (0, h1 / sv)], R.v(sg, 0, 0))


def barre(k, R, p, q, w, d, wc=0.):
    """Barre plate dans le plan du mur, de p = (u, h) à q, largeur w (dans le plan), épaisseur d (centrée sur wc)."""
    p, q = np.array(p, float), np.array(q, float); t = (q - p) / max(1e-6, np.linalg.norm(q - p)); n = np.array([-t[1], t[0]]) * w / 2
    c = [p + n, q + n, q - n, p - n]
    for ww, sg in ((wc + d / 2, 1), (wc - d / 2, -1)):
        quad(k, [R(c[i][0], ww, c[i][1]) for i in range(4)], [(0, 0), (1, 0), (1, 1), (0, 1)], R.v(0, sg, 0))
    for i in range(4):
        a_, b_ = c[i], c[(i + 1) % 4]; m_ = (a_ + b_) / 2 - (p + q) / 2
        quad(k, [R(a_[0], wc - d / 2, a_[1]), R(b_[0], wc - d / 2, b_[1]), R(b_[0], wc + d / 2, b_[1]), R(a_[0], wc + d / 2, a_[1])], [(0, 0), (1, 0), (1, .1), (0, .1)], R.v(m_[0], 0, m_[1]))


# ---------------------------------------------------------------- le tracé, découpé en tronçons droits
ligne = np.array(PL['ligne']); cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(ligne, axis=0).T))])
zone = np.array(PL['zone']); cz = zone.mean(0)
EXT = 1


EXCLUS = PL.get('exclus', [])                                   # (parties dans les bâtiments de la carte : pas de mur)


def morceaux(s0, s1):
    """Les tronçons droits (a, b, abscisse de a) entre s0 et s1, hors des bâtiments."""
    cs = sorted(set([s0] + [c for c in cum if s0 < c < s1] + [x for e in EXCLUS for x in e if s0 < x < s1] + [s1])); out = []
    for u0, u1 in zip(cs[:-1], cs[1:]):
        if any(e0 <= (u0 + u1) / 2 <= e1 for e0, e1 in EXCLUS): continue
        i = min(max(int(np.searchsorted(cum, (u0 + u1) / 2)) - 1, 0), len(ligne) - 2)
        a, b = ligne[i], ligne[i + 1]; t = (b - a) / np.linalg.norm(b - a)
        out.append((a + t * (u0 - cum[i]), a + t * (u1 - cum[i]), u0, u1))
    return out


def exterieur(a, b):
    """+1 si la normale gauche du tronçon a -> b pointe hors de l'îlot."""
    t = (b - a) / np.linalg.norm(b - a); n = np.array([-t[1], t[0]]); m = (a + b) / 2
    return -1 if dedans(m + n * .8) else 1


def dedans(q):
    x, y = q; c = False
    for (x1, y1), (x2, y2) in zip(zone, np.roll(zone, -1, 0)):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): c = not c
    return c


PLANTES = []          # (s, hauteur du chaperon, sorte) : végétation au-dessus du mur
for s0, s1, h, sorte in PL['travees']:
    for a, b, u0, u1 in morceaux(s0, s1):
        if np.linalg.norm(b - a) < .03: continue
        EXT = exterieur(a, b); R = Rep(a, b, u0)
        if sorte == 'pilier':
            boite('pierre', R, u0, u1, -.3, .3, -.15, h, 1.2, .6)
            boite('pierre', R, u0 - .04, u1 + .04, -.34, .34, h, h + .08, 1.2, .6)
            continue
        if sorte == 'portail':
            # deux vantaux : cadre, barreaux irréguliers (« branches » de la planche), un peu en retrait
            boite('fer', R, u0, u1, -.04, .04, .02, .1)
            # (2026-11-16, l'utilisateur : « qu'on ne voie pas ce qui est derrière ») tôle pleine derrière les barreaux
            boite('fer', R, u0 + .02, u1 - .02, -.075, -.055, .1, h - .04)
            for v0, v1 in ((u0, (u0 + u1) / 2 - .01), ((u0 + u1) / 2 + .01, u1)):
                for p, q in (((v0, .05), (v1, .05)), ((v0, h - .05), (v1, h - .05)), ((v0 + .03, .05), (v0 + .03, h - .05)), ((v1 - .03, .05), (v1 - .03, h - .05))):
                    barre('fer', R, p, q, .06, .05)
                r2 = random.Random(int(v0 * 10))
                pts = [(v0 + .06 + (v1 - v0 - .12) * x, .1 + (h - .2) * y) for x, y in [(r2.random(), r2.random()) for _ in range(80)]]
                for i, p in enumerate(pts):                      # chaque point relié à un ou deux voisins proches
                    vois = sorted(pts, key=lambda q: (q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2)[1:4]; vois = vois[i % 2:i % 2 + 2]
                    for q in vois[:2]:
                        barre('fer', R, p, q, .025, .03)
                for _ in range(26):                              # longues barres de bord à bord, qui se croisent
                    def bord(r_):
                        c = r_.random() * 2 * (v1 - v0 + h)
                        L_ = v1 - v0 - .12
                        if c < L_: return (v0 + .06 + c, .1)
                        c -= L_
                        if c < h - .2: return (v1 - .06, .1 + c)
                        c -= h - .2
                        if c < L_: return (v1 - .06 - c, h - .1)
                        return (v0 + .06, min(h - .1, .1 + c - L_))
                    p, q = bord(r2), bord(r2)
                    if abs(p[0] - q[0]) + abs(p[1] - q[1]) > .5: barre('fer', R, p, q, .022, .028)
                for x in np.linspace(v0 + .06, v1 - .06, 5):    # montants droits (rigidité), comme les grands traits verticaux
                    barre('fer', R, (x, .1), (x + r2.uniform(-.08, .08), h - .1), .03, .035)
            PLANTES += [(u, 2.6, 'fleurs') for u in np.arange(u0 + .3, u1, .9)]
            continue
        if sorte == 'retrait':
            boite('pierre', R, u0, u1, -.12, .12, -.15, h, 1.2, .6)
            PLANTES += [(u, h, 'lierre') for u in np.arange(u0 + .2, u1, .5)]
            continue
        if sorte == 'uni':                                         # (2026-11-16) mur uni, sans plantes
            boite('enduit', R, u0, u1, -E / 2, E / 2, -.15, h); boite('chaperon', R, u0 - .02, u1 + .02, -E / 2 - .03, E / 2 + .03, h, h + .05, 4, 3)
            continue
        boite('enduit', R, u0, u1, -E / 2, E / 2, -.15, h)
        boite('chaperon', R, u0 - .02, u1 + .02, -E / 2 - .03, E / 2 + .03, h, h + .05, 4, 3)
        PLANTES += [(u, h, sorte) for u in np.arange(u0 + .6, u1 - .3, 3.2 if sorte == 'sobre' else 1.15)]   # (« sobre » : long mur, moins de plantes)
        if sorte == 'haut' and u1 - u0 > 6:
            um = (u0 + u1) / 2 - 2.0                               # fenêtre grillagée 0,75 x 1,0, appui de pierre
            boite('ombre', R, um - .38, um + .38, E / 2 - .12, E / 2 + .002, 1.25, 2.25, 1, 1, False)
            boite('vitre', R, um - .36, um + .36, E / 2 - .1, E / 2 - .09, 1.27, 2.23, 1, 1, False)
            for p, q in (((um - .375, 1.25), (um + .375, 1.25)), ((um - .375, 2.25), (um + .375, 2.25)), ((um - .375, 1.25), (um - .375, 2.25)), ((um + .375, 1.25), (um + .375, 2.25))):
                barre('fer', R, p, q, .05, .04, E / 2 - .03)
            r3 = random.Random(5)
            for _ in range(9):
                p = (um - .34 + .68 * r3.random(), 1.29 + .92 * r3.random()); q = (um - .34 + .68 * r3.random(), 1.29 + .92 * r3.random())
                barre('fer', R, p, q, .018, .02, E / 2 - .03)
            boite('pierre', R, um - .48, um + .48, -.0, E / 2 + .07, 1.17, 1.25, 1.2, .6)
            boite('boitier', R, um + .9, um + 1.38, E / 2, E / 2 + .1, 1.0, 1.42)          # coffret électrique
            boite('ombre', R, um + 1.13, um + 1.15, E / 2 + .1, E / 2 + .105, 1.02, 1.4)
    # interphone sur le pilier gauche du portail
for s0, s1, h, sorte in PL['travees']:
    if sorte == 'portail':
        (a, b, u0, u1), = morceaux(s0 - .6, s0)[:1]; EXT = exterieur(a, b); R = Rep(a, b, u0)
        boite('boitier', R, u0 + .17, u0 + .43, .3, .36, 1.3, 1.65); boite('ombre', R, u0 + .22, u0 + .38, .36, .365, 1.42, 1.58)
        break

for k, b in B.items():
    bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=.001); bmesh.ops.triangulate(b, faces=b.faces[:])
    me = bpy.data.meshes.new('mur_vegetalise_' + k); b.normal_update(); b.to_mesh(me); me.materials.append(M[k])
    bpy.context.collection.objects.link(bpy.data.objects.new('mur_vegetalise_' + k, me))

# ---------------------------------------------------------------- la végétation au-dessus du mur (Ixora teinté)
avant = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=str(ROOT / 'assets/plants/ixora.glb'))
new = [o for o in bpy.data.objects if o not in avant]
for o in new:
    if o.type == 'MESH': mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
parts = [o for o in new if o.type == 'MESH' and o.name.startswith('lod1_')]
bpy.ops.object.select_all(action='DESELECT')
for o in parts: o.select_set(True)
noms = [o.name for o in new]
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); vert = bpy.context.object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); garde = vert.name
for n_ in noms:
    o = bpy.data.objects.get(n_)
    if o is not None and n_ != garde: bpy.data.objects.remove(o)
vert.name = 'ixora_vert'


def teinte(nom, couleur, part):
    """Copie de l'Ixora dont un feuillage sur trois porte des taches de fleurs (couleur), part = fraction couverte."""
    g = vert.copy(); g.data = vert.data.copy(); bpy.context.collection.objects.link(g); g.name = nom
    for i, m in enumerate(g.data.materials):
        if m and 'leaf' in m.name.lower() and m.name.lower().endswith('01d'):
            c = m.copy(); c.name = m.name + '_' + nom; nt = c.node_tree
            for nd in nt.nodes:
                if nd.type == 'TEX_IMAGE' and nd.image:
                    im = nd.image.copy(); im.name = nd.image.name + '_' + nom
                    W, H = im.size; px = np.array(im.pixels[:], np.float32).reshape(-1, 4)
                    lum = px[:, :3] @ np.array([.3, .59, .11], np.float32); k = np.clip(.5 + 1.3 * lum, 0, 1.15)[:, None]
                    rg = np.random.default_rng(len(nom)); t = rg.random((max(2, H // 20), max(2, W // 20))).astype(np.float32)
                    t = np.kron(t, np.ones((20, 20), np.float32)); t = np.pad(t, ((0, max(0, H - t.shape[0])), (0, max(0, W - t.shape[1]))), mode='edge')[:H, :W].ravel()
                    mel = np.clip((t - (1 - part)) * 5, 0, 1)[:, None]
                    px[:, :3] = px[:, :3] * (1 - mel) + np.clip(np.array(couleur, np.float32) * k, 0, 1) * mel
                    im.pixels = px.ravel().tolist(); im.pack(); nd.image = im
            g.data.materials[i] = c
    return g


GAB = {'vert': vert, 'bouga': teinte('bougainvillee', (.92, .12, .46), .7), 'lantana': teinte('lantana', (.98, .72, .12), .6),
       'orange': teinte('lantana_orange', (.95, .42, .1), .55)}
inst = []


def pose(g, p, h, s, yaw=None, sz=None):
    o = g.copy(); bpy.context.collection.objects.link(o); inst.append(o)
    o.location = G(p[0], p[1], h); o.rotation_euler = (0, 0, rnd.uniform(0, 6.283) if yaw is None else yaw)
    o.scale = (s, s, s * (sz or rnd.uniform(.8, .95)))


for s, h, sorte in PLANTES:
    if any(e0 - .5 <= s <= e1 + .5 for e0, e1 in EXCLUS): continue
    i = min(max(int(np.searchsorted(cum, s, side='right')) - 1, 0), len(ligne) - 2); a, b = ligne[i], ligne[i + 1]
    t = (b - a) / np.linalg.norm(b - a); p = a + t * (s - cum[i]); n = np.array([-t[1], t[0]]) * exterieur(a, b)
    if sorte == 'lierre':                                     # rideau de lierre sur le retrait (Ixora vert aplati)
        for hh in (.2, .9, 1.6):
            pose(GAB['vert'], p + n * .18, hh, rnd.uniform(1.3, 1.6), sz=.9)
        continue
    if sorte in ('mur', 'haut', 'sobre') and rnd.random() < .45: continue
    if sorte in ('bas', 'fleurs'):
        choix = rnd.choices(['bouga', 'lantana', 'orange', 'vert'], [.4, .2, .12, .28])[0]
    else:
        choix = rnd.choices(['vert', 'bouga'], [.75, .25])[0]
    q = p - n * rnd.uniform(.05, .35)
    pose(GAB[choix], q, h - .35 + rnd.uniform(0, .2), rnd.uniform(2.0, 2.7))
    if sorte in ('bas', 'fleurs') and rnd.random() < .3:      # retombées sur la face côté rue
        pose(GAB[choix], p + n * .25, h - 1.1 + rnd.uniform(0, .3), rnd.uniform(1.2, 1.6), sz=1.3)
for g in GAB.values(): bpy.data.objects.remove(g)
print(len(inst), 'plantes sur le mur')
for o in bpy.context.scene.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT / ('mur%s.glb' % SUF)), export_format='GLB', use_selection=True)
print('écrit mur%s.glb' % SUF, (OUT / ('mur%s.glb' % SUF)).stat().st_size // 1024, 'ko')
