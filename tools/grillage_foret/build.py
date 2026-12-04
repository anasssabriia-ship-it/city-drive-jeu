"""Le grillage vert le long du tracé (plan.json), d'après assets/models_touche_claude/grillage_vert_paysager : soubassement
béton 0,5 m, barreaux 20 mm tous les 11 cm recourbés vers l'extérieur en haut, poteaux 60 x 60 tous les 2,5 m sur
platines, deux lisses plates ; pas de blocs de haie (la forêt est en instances). Par morceaux de ~600 m.
    blender -b --python tools/grillage_foret/build.py  ->  assets/grillage_foret/grillage_k.glb (coordonnées du monde)"""
import bpy, json, math
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent
OUT = ROOT / 'assets/grillage_foret'; OUT.mkdir(exist_ok=True)
TX = ROOT / 'assets/models_touche_claude/grillage_vert_paysager/textures'
PL = json.load(open(HERE / 'plan.json')); lg = np.array(PL['ligne'])
aire = sum(lg[i, 0] * lg[i + 1, 1] - lg[i + 1, 0] * lg[i, 1] for i in range(len(lg) - 1))
H, T, F = .5, .25, 2.05

def mat(name, rgb, rough, metal=0., tex=None):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[(c / 255) ** 2.2 for c in rgb], 1); b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal
    if tex and Path(tex).exists():
        t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(str(tex)); t.image.pack(); m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    return m

class Lot:
    """Boîtes orientées (centre, axes) accumulées en tableaux, un objet par matière."""
    def __init__(s): s.V, s.F, s.UV = [], [], []
    def boite(s, a, b, up, w, d):
        """Prisme de section w x d (w le long de 'side', d le long de 'up x dir') de a à b (points 3D, Blender)."""
        a, b = np.array(a, float), np.array(b, float); ax = b - a; L = np.linalg.norm(ax); ax /= L
        u = np.cross(ax, up); u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1., 0, 0]); v = np.cross(u, ax)
        c = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; o = len(s.V)
        for p in (a, b):
            for cu, cv in c: s.V.append(p + u * cu * w / 2 + v * cv * d / 2)
        for i in range(4):
            j = (i + 1) % 4; s.F.append((o + i, o + j, o + 4 + j, o + 4 + i))
        s.F.append((o + 3, o + 2, o + 1, o)); s.F.append((o + 4, o + 5, o + 6, o + 7))
    def objet(s, nom, m):
        me = bpy.data.meshes.new(nom); me.from_pydata([tuple(v) for v in s.V], [], s.F); me.update()
        uv = me.uv_layers.new(name='UVMap')
        for poly in me.polygons:                                           # UV planaires au mètre / 2
            n = poly.normal; ax = max(range(3), key=lambda i: abs(n[i])); a2 = [i for i in range(3) if i != ax]
            for li in poly.loop_indices: co = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (co[a2[0]] / 2, co[a2[1]] / 2)
        ob = bpy.data.objects.new(nom, me); bpy.context.collection.objects.link(ob); me.materials.append(m); return ob

B3 = lambda p, h: np.array([p[0], -p[1], h])          # jeu (x, z) -> Blender
UP = np.array([0, 0, 1.])
cum = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(lg, axis=0).T))]); Ltot = cum[-1]
nch = max(1, round(Ltot / 600)); bornes = np.linspace(0, Ltot, nch + 1)
def point(s):
    # (2026-11-15 : side='right', sinon le début d'un tronçon prenait la direction du précédent : béton en travers de la route)
    i = min(max(int(np.searchsorted(cum, s, side='right')) - 1, 0), len(lg) - 2); t = (lg[i + 1] - lg[i]) / np.linalg.norm(lg[i + 1] - lg[i])
    no = np.array([t[1], -t[0]]) if aire > 0 else np.array([-t[1], t[0]])          # vers l'extérieur
    return lg[i] + t * (s - cum[i]), t, no
for k in range(nch):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = {'beton': mat('gf_beton_soubassement', (220, 218, 210), .85, tex=TX / 'beton_soubassement.jpg'), 'vert': mat('gf_acier_vert_ral6005', (18, 58, 40), .45, .55)}
    beton, vert = Lot(), Lot()
    s0, s1 = bornes[k], bornes[k + 1]
    cs = [s0] + [c for c in cum if s0 < c < s1] + [s1]
    for a_, b_ in zip(cs[:-1], cs[1:]):                                       # soubassement + couvertine + lisses par tronçon
        pa, t, no = point(a_); pb = pa + t * (b_ - a_)
        for (h0, h1, w) in ((-.2, H, T), (H, H + .02, T + .02)):          # soubassement, couvertine
            beton.boite(B3(pa, (h0 + h1) / 2), B3(pb, (h0 + h1) / 2), UP, w, h1 - h0)
        o = np.array([no[0], -no[1], 0]) * .04
        for z in (H + .22, H + 1.62):                                       # lisses plates
            vert.boite(B3(pa, z) + o, B3(pb, z) + o, UP, .012, .045)
    for s in np.arange(np.ceil(s0 / 2.5) * 2.5, s1, 2.5):                     # poteaux et platines
        p, t, no = point(s)
        vert.boite(B3(p, H), B3(p, H + F + .08), np.array([t[0], -t[1], 0]), .06, .06)
        vert.boite(B3(p, H), B3(p, H + .012), np.array([t[0], -t[1], 0]), .16, .16)
    for s in np.arange(np.ceil(s0 / .11) * .11, s1, .11):                     # barreaux coudés vers l'extérieur
        if abs((s / 2.5) - round(s / 2.5)) * 2.5 < .05: continue
        p, t, no = point(s); o = np.append(no, 0); o[1] = -o[1]
        base = B3(p, H + .05) + o * .04; top = B3(p, H + 1.82) + o * .04; tip = top + o * .13 + UP * .225
        side = np.array([t[0], -t[1], 0])
        vert.boite(base, top, side, .02, .02); vert.boite(top, tip, side, .02, .02)
    obs = [beton.objet('grillage_beton', M['beton']), vert.objet('grillage_acier', M['vert'])]
    for o in obs: o.select_set(True)
    f = OUT / ('grillage_%d.glb' % k); bpy.ops.export_scene.gltf(filepath=str(f), export_format='GLB', use_selection=True)
    print('GRILLAGE', k, '%.0f-%.0f m' % (s0, s1), f.stat().st_size // 1024, 'ko')
