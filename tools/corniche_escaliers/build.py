"""Les escaliers de la corniche vers la plage (2026-11-14, planche planche_escalier.png, l'utilisateur : « commencer à la ligne
du dernier mur végétal avant le sable, supprimer cette partie du mur végétal, 8 escaliers jusqu'au mall », le premier sur
son rectangle bleu de comparaisons/val_anfa_mall_haut_20261114/009_haut_r1_c01).
Affiné depuis assets/models_touche_claude/escalier_cloture_paysager (2026-11-11) : la promenade (0,17 m) est plus basse que
la dune (1-1,6 m) -> chaque escalier monte de la ligne de la haie au niveau du sable relevé sur place (marches de 16 cm
environ, giron 34 cm, nez plus sombres), palier jusqu'à 6 m ; à gauche un massif surélevé (arbre, arbustes fleuris devant),
à droite la jardinière de béton vieilli (haie taillée dessus, bande de gravier et agaves au pied), banc de béton devant,
clôture beige inclinée vers la mer sur tout l'arrière, palier compris (l'utilisateur : fermé après les marches).
Emplacements : au milieu entre deux bancs de la promenade (tous les 25 m), loin des pergolas et des carrefours, là où la
promenade et la plage sont assez larges ; un tous les ~370 m.
    blender -b --python tools/corniche_escaliers/build.py  ->  assets/corniche_escaliers/escalier_k.glb, sites.json
Les arbres, arbustes et haies sont des instances Unreal (sites.json -> tools/unreal/foret_mur_blanc.py), qui retire aussi
la haie de la promenade (tree_11) et ses ixoras (tree_9) devant chaque escalier."""
import bpy, bmesh, json, math, random
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/corniche_escaliers'; OUT.mkdir(exist_ok=True)
TXE = ROOT / 'assets/models_touche_claude/escalier_cloture_paysager/textures'
rnd = random.Random(1114)

# ---------------------------------------------------------------- la corniche (comme tools/build_corniche_mall.py)
PLAN = json.load(open(ROOT / 'tools/corniche_mall_plan.json'))
C = np.array(PLAN['curb']); NS = np.array(PLAN['sea']); SH = np.array(PLAN['shore']); GAPS = PLAN['gaps']
S = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(C, axis=0), axis=1))]); L = float(S[-1])
END = min([g[0] for g in GAPS if g[1] >= L - 1] + [L])
V_PROM0 = 5.5; PROM_MAX, PROM_MIN, SEA_HEDGE = 8.0, 3.0, 1.2; Z = 0.16
SH_s = np.array([SH[max(0, i - 10):i + 11].min() for i in range(len(SH))])
shore = lambda u: float(np.interp(u, S, SH_s))
def prom_w(u):
    w = min(PROM_MAX, shore(u) - V_PROM0 - SEA_HEDGE - 0.5); return w if w >= PROM_MIN else 0.0
PW = np.array([prom_w(u) for u in S]); PW = np.array([PW[max(0, i - 6):i + 7].min() for i in range(len(PW))])
W = lambda u: float(np.interp(u, S, PW))
in_gap = lambda u, pad=0.0: u > END - pad or any(a - pad <= u <= b + pad for a, b in GAPS)
def lerp(A, u):
    u = min(max(u, 0), L); i = min(int(np.searchsorted(S, u, side='right') - 1), len(C) - 2); f = (u - S[i]) / max(1e-9, S[i + 1] - S[i])
    return A[i] * (1 - f) + A[i + 1] * f
def P(u, v):
    n = lerp(NS, u); n /= np.linalg.norm(n); return lerp(C, u) + n * v
prom_end = lambda u: V_PROM0 + W(u)
PERG = []; u = 90.0
while u < END - 20:
    if all(not in_gap(x, 4) and W(x) >= 7.5 for x in np.arange(u - 9, u + 9, 1.0)): PERG.append(u); u += 170.0
    else: u += 10.0

# ---------------------------------------------------------------- les emplacements
DEMI = 9.25                                    # demi-largeur d'un escalier complet (massif 4 + marches 6 + jardinière 8,5)
def valide(u):
    return (not in_gap(u, DEMI + 3) and all(abs(u - q) > 8 + DEMI + 1.5 for q in PERG)
            and all(W(x) >= 5 for x in np.arange(u - DEMI, u + DEMI + .1, 1.0)))

# ---------------------------------------------------------------- le sable (dunes_k.glb), pour la hauteur du palier
bpy.ops.wm.read_factory_settings(use_empty=True)
for k in range(8):
    f = ROOT / f'assets/corniche_mall/dunes_{k}.glb'
    if f.exists(): bpy.ops.import_scene.gltf(filepath=str(f))
dg = bpy.context.evaluated_depsgraph_get()
SABLE = [BVHTree.FromObject(o, dg) for o in bpy.context.scene.objects if o.type == 'MESH']
def sable(p):
    hs = [h[0].z for t in SABLE for h in [t.ray_cast(Vector((p[0], -p[1], 30)), Vector((0, 0, -1)))] if h[0] is not None]
    return max(hs) if hs else None


def plage(u):
    """Du sable derrière la haie sur toute la largeur : >= 0,6 m à 6,5 m et encore du sable à 14 m (la plage)."""
    n = lerp(NS, u); n = n / np.linalg.norm(n); t = P(u + .5, 0) - P(u - .5, 0); t /= np.linalg.norm(t)
    for x in np.arange(-DEMI, DEMI + .1, 3.0):
        o = P(u, prom_end(u)) + t * x
        a, b = sable(o + n * 6.5), sable(o + n * 14)
        if a is None or a < .6 or b is None or b < .2: return False
    return True
cands = [c for c in np.arange(24.5, END - 10, 25.0) if valide(c) and plage(c)]
print('candidats', [round(c) for c in cands])
sites_u = [124.5]                                                # le rectangle bleu de l'utilisateur
DERNIER = max(cands)
for k in range(1, 8):
    cible = 124.5 + k * (DERNIER - 124.5) / 7
    sites_u.append(min((c for c in cands if all(abs(c - s_) > 150 for s_ in sites_u)), key=lambda c: abs(c - cible)))
sites_u.sort()
print('PERGOLAS', [round(x) for x in PERG]); print('ESCALIERS u =', [round(x, 1) for x in sites_u])


# ---------------------------------------------------------------- matières, primitives
def mat(name, color=(255, 255, 255), rough=.9, metal=0., tex=None, two=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; m.use_backface_culling = not two
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*[c / 255 for c in color], 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex:
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack()
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m


def tex_vieilli():
    return OUT / 'tex_beton_vieilli.jpg'          # (python tools/corniche_escaliers/textures.py : PIL n'est pas dans Blender)


M = {'beton': mat('ce_beton_clair', tex=TXE / 'beton.jpg', rough=.88),
     'vieilli': mat('ce_beton_vieilli', tex=tex_vieilli(), rough=.92),
     'nez': mat('ce_nez_de_marche', (128, 124, 116), .8),
     'gravier': mat('ce_gravier', (150, 136, 112), 1.),
     'terre': mat('ce_terre', (92, 74, 56), 1.),
     'acier': mat('ce_acier_laque_beige', (190, 166, 124), .45, .55),
     'agave': mat('ce_agave', (122, 152, 104), .55, two=True),
     'haie': mat('ce_haie_taillee', tex=TXE / 'haie.jpg', rough=.95)}


class Site:
    def __init__(s, u):
        s.u = u; s.O = P(u, prom_end(u)); t = P(u - .5, 0) - P(u + .5, 0); s.t = t / np.linalg.norm(t)   # (x vers la droite, vu de la promenade face à la mer)
        n = lerp(NS, u); n /= np.linalg.norm(n); s.n = n
        s.B = {k: bmesh.new() for k in M}
    def w(s, x, y): return s.O + s.t * x + s.n * y
    def V(s, x, y, z): p = s.w(x, y); return Vector((float(p[0]), float(-p[1]), float(z)))
    def dirv(s, x, y, z): p = s.t * x + s.n * y; return Vector((float(p[0]), float(-p[1]), float(z)))
    def quad(s, k, pts, uvs, out):
        b = s.B[k]; f = b.faces.new([b.verts.new(p) for p in pts]); lay = b.loops.layers.uv.verify()
        for l, uv in zip(f.loops, uvs): l[lay].uv = uv
        f.normal_update()
        if f.normal.dot(out) < 0: f.normal_flip()
    def boite(s, k, x0, x1, y0, y1, z0, z1, sc=2.0, faces='tout'):
        """Boîte dans le repère du site ; UV au mètre / sc (côtés : x ou y, z ; dessus : x, y)."""
        V = s.V
        if 'dessus' in faces or faces == 'tout': s.quad(k, [V(x0, y0, z1), V(x1, y0, z1), V(x1, y1, z1), V(x0, y1, z1)], [(x0 / sc, y0 / sc), (x1 / sc, y0 / sc), (x1 / sc, y1 / sc), (x0 / sc, y1 / sc)], Vector((0, 0, 1)))
        if faces == 'tout':
            s.quad(k, [V(x0, y0, z0), V(x1, y0, z0), V(x1, y0, z1), V(x0, y0, z1)], [(x0 / sc, z0 / sc), (x1 / sc, z0 / sc), (x1 / sc, z1 / sc), (x0 / sc, z1 / sc)], s.dirv(0, -1, 0))
            s.quad(k, [V(x0, y1, z0), V(x1, y1, z0), V(x1, y1, z1), V(x0, y1, z1)], [(x0 / sc, z0 / sc), (x1 / sc, z0 / sc), (x1 / sc, z1 / sc), (x0 / sc, z1 / sc)], s.dirv(0, 1, 0))
            s.quad(k, [V(x0, y0, z0), V(x0, y1, z0), V(x0, y1, z1), V(x0, y0, z1)], [(y0 / sc, z0 / sc), (y1 / sc, z0 / sc), (y1 / sc, z1 / sc), (y0 / sc, z1 / sc)], s.dirv(-1, 0, 0))
            s.quad(k, [V(x1, y0, z0), V(x1, y1, z0), V(x1, y1, z1), V(x1, y0, z1)], [(y0 / sc, z0 / sc), (y1 / sc, z0 / sc), (y1 / sc, z1 / sc), (y0 / sc, z1 / sc)], s.dirv(1, 0, 0))
    def barre(s, k, a, b, ep):
        """Barre carrée de a à b (points (x, y, z) du site), côté ep."""
        a, b = np.array(a, float), np.array(b, float); d = b - a; d /= np.linalg.norm(d)
        u = np.cross(d, [0, 0, 1.]); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1., 0, 0]); v = np.cross(u, d)
        c = [u * ep / 2 + v * ep / 2, -u * ep / 2 + v * ep / 2, -u * ep / 2 - v * ep / 2, u * ep / 2 - v * ep / 2]
        for i in range(4):
            p, q = c[i], c[(i + 1) % 4]; m_ = (p + q) / 2
            s.quad(k, [s.V(*(a + p)), s.V(*(b + p)), s.V(*(b + q)), s.V(*(a + q))], [(0, 0), (1, 0), (1, .05), (0, .05)], s.dirv(*m_))
    def agave(s, x, y, z, r):
        """Rosette de feuilles effilées, arquées vers l'extérieur (planche : agaves au pied de la jardinière)."""
        nf = rnd.randint(13, 18)
        for i in range(nf):
            a = 2 * math.pi * i / nf + rnd.uniform(-.2, .2); up = rnd.uniform(.35, 1.25); l = r * rnd.uniform(.7, 1.05)
            pts = []
            for j in range(6):
                f = j / 5; el = up * (1 - .9 * f * f) ; d = l * f
                pts.append(np.array([x + math.cos(a) * d * math.cos(el * .3), y + math.sin(a) * d * math.cos(el * .3), z + d * math.sin(el) * .9]))
            lat = np.array([-math.sin(a), math.cos(a), 0])
            for j in range(5):
                w0, w1 = .055 * (1 - j / 5) + .004, .055 * (1 - (j + 1) / 5) + .004
                s.quad('agave', [s.V(*(pts[j] - lat * w0)), s.V(*(pts[j] + lat * w0)), s.V(*(pts[j + 1] + lat * w1)), s.V(*(pts[j + 1] - lat * w1))], [(0, j / 5), (1, j / 5), (1, (j + 1) / 5), (0, (j + 1) / 5)], Vector((0, 0, 1)))
    def cloture(s, x0, x1, y, z):
        """Clôture beige inclinée de 15° vers la mer (+y) : poteaux plats tous les ~2 m, lisses haute et basse, barreaux."""
        hh, inc = 1.15, math.tan(math.radians(15)); top = lambda x: (x, y + hh * inc, z + hh)
        n = max(1, round((x1 - x0) / 2.0)); xs = np.linspace(x0, x1, n + 1)
        for x in xs:
            s.barre('acier', (x, y, z - .05), top(x), .07); s.barre('acier', (x + .04, y, z - .05), (x + .04, y + hh * inc, z + hh), .05)
        s.barre('acier', (x0, y + .1 * inc, z + .1), (x1, y + .1 * inc, z + .1), .045)
        s.barre('acier', (x0, y + (hh - .02) * inc, z + hh - .02), (x1, y + (hh - .02) * inc, z + hh - .02), .055)
        for x in np.arange(x0 + .12, x1 - .05, .12):
            s.barre('acier', (x, y + .1 * inc, z + .1), (x + .05, y + (hh - .02) * inc, z + hh - .02), .022)

    def objets(s, nom):
        objs = []
        for k, b in s.B.items():
            if not b.faces: continue
            bmesh.ops.remove_doubles(b, verts=b.verts[:], dist=.0005); bmesh.ops.triangulate(b, faces=b.faces[:])
            me = bpy.data.meshes.new(f'{nom}_{k}'); b.normal_update(); b.to_mesh(me); me.materials.append(M[k])
            o = bpy.data.objects.new(f'{nom}_{k}', me); bpy.context.collection.objects.link(o); objs.append(o)
        return objs


for o in list(bpy.context.scene.objects): bpy.data.objects.remove(o)
SITES = []; INST = {'arbres': [], 'buissons': [], 'poses': [], 'retirer': []}
z0 = Z + .01
HAIE_PIED = .55     # (la haie haute de la corniche, tree_11, commence ~0,55 m au-dessus de son origine : mesuré en jeu)
for k, uc in enumerate(sites_u):
    s = Site(uc)
    hs = [h for x in np.arange(-DEMI, DEMI + .1, 1.5) for y in (5.5, 6.5, 7.5) for h in [sable(s.w(x, y))] if h is not None]
    H = float(np.clip(np.median(hs) if hs else 1.2, .8, 1.9))
    n = max(4, round((H - z0) / .16)); r = (H - z0) / n; g = .34; D = max(6.0, n * g + 2.2)
    X0, X1 = -5.25, .75                                                   # les marches
    # -- marches (pleines jusqu'au fond), nez sombres, contremarches
    for j in range(1, n + 1):
        y0 = (j - 1) * g
        s.boite('beton', X0, X1, y0, D, z0 + (j - 1) * r - (.15 if j == 1 else 0), z0 + j * r, 1.0)
        s.boite('nez', X0 + .02, X1 - .02, y0 - .005, y0 + .05, z0 + j * r, z0 + j * r + .006, 1.0, 'dessus')
    # -- joues des marches (murets fins, chaperon) et massif de gauche : arbre, sol de terre
    s.boite('vieilli', -9.25, X0, 1.4, D, z0 - .15, H + .45)
    s.boite('beton', -9.3, X0 + .05, 1.35, D + .05, H + .45, H + .52)
    s.boite('terre', -9.1, X0 - .15, 1.55, D - .15, H + .52, H + .53, 2.0, 'dessus')
    s.boite('vieilli', X0 - .25, X0, 0, 1.4, z0 - .15, z0 + .62)                # muret bas devant le massif (côté marches)
    # -- jardinière de droite : béton vieilli, chaperon, terre ; gravier + agaves au pied
    s.boite('vieilli', X1, 9.25, 1.15, D, z0 - .15, H + .38)
    s.boite('beton', X1 - .05, 9.3, 1.1, D + .05, H + .38, H + .45)
    s.boite('terre', X1 + .15, 9.1, 1.3, D - .15, H + .45, H + .46, 2.0, 'dessus')
    s.boite('gravier', X1 + .1, 9.2, .05, 1.12, z0, z0 + .035, 1.0, 'dessus')
    for x in np.arange(X1 + .7, 9.0, rnd.uniform(.85, 1.0)):
        s.agave(x + rnd.uniform(-.15, .15), .55 + rnd.uniform(-.12, .12), z0 + .035, rnd.uniform(.6, .9))
    # -- palier : clôture inclinée sur l'arrière de la jardinière et du massif (ouverte au droit des marches)
    s.cloture(X1 + .1, 9.2, D - .25, H + .45)
    s.cloture(-9.2, X0 - .1, D - .25, H + .52)
    s.cloture(X0 - .1, X1 + .1, D - .25, H)                             # (l'utilisateur : fermé après les marches, comme la planche)
    # -- banc de béton (assise épaisse sur deux flasques) devant le massif, sur la promenade
    for xb in (-8.1, -6.1):
        s.boite('beton', xb, xb + .16, -1.55, -1.05, z0, z0 + .4, 1.0)
    s.boite('beton', -8.2, -5.84, -1.6, -1.0, z0 + .4, z0 + .5, 1.0)
    objs = s.objets(f'escalier_{k}')
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(OUT / f'escalier_{k}.glb'), export_format='GLB', use_selection=True)
    for o in objs: bpy.data.objects.remove(o)
    # -- instances Unreal : arbre sur le massif, arbustes fleuris devant, haie taillée sur la jardinière ; on retire la
    #    haie de la promenade et ses ixoras sur toute la largeur
    a = s.w(-7.2, (1.4 + D) / 2); INST['poses'].append(['tree_0', *np.round(a, 2).tolist(), H + .52, round(rnd.uniform(0, 6.28), 3), .62])
    for x in np.arange(X1 + 1.0, 9.0, 1.15):                      # (2026-11-15 : buissons fleuris sur la jardinière, plus de blocs)
        for yy in ((1.3 + D) / 2 - .5, (1.3 + D) / 2 + .5):
            c = s.w(x + rnd.uniform(-.2, .2), yy + rnd.uniform(-.15, .15)); INST['poses'].append(['tree_9', *np.round(c, 2).tolist(), H + .45, round(rnd.uniform(0, 6.28), 3), round(rnd.uniform(.9, 1.15), 2)])
    for x in (-8.6, -7.3, -6.0):
        b = s.w(x + rnd.uniform(-.2, .2), .7); INST['poses'].append(['tree_9', *np.round(b, 2).tolist(), z0, round(rnd.uniform(0, 6.28), 3), round(rnd.uniform(1.0, 1.3), 2)])
    emprise = [s.w(-DEMI, -.3), s.w(DEMI, -.3), s.w(DEMI, D), s.w(-DEMI, D)]
    INST['retirer'].append({'sortes': ['tree_11', 'tree_9'], 'poly': [np.round(e, 2).tolist() for e in [s.w(-DEMI - .6, -.4), s.w(DEMI + .6, -.4), s.w(DEMI + .6, 2.0), s.w(-DEMI - .6, 2.0)]]})
    SITES.append({'u': round(uc, 1), 'palier': round(H, 2), 'marches': n, 'hauteur_marche': round(r, 3), 'profondeur': round(D, 2),
                  'centre': np.round(s.w(0, D / 2), 2).tolist(), 'emprise': [np.round(e, 2).tolist() for e in emprise]})
    print('escalier %d : u=%.1f palier %.2f m, %d marches de %.3f m, profondeur %.1f m' % (k, uc, H, n, r, D))
json.dump({'_doc': __doc__.split('\n')[0], 'sites': SITES}, open(HERE / 'sites.json', 'w'), indent=1)
json.dump(INST, open(HERE / 'instances.json', 'w'))
print('écrit', len(SITES), 'escaliers')
