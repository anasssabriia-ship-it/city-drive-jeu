"""Les deux maisons des repères de l'utilisateur (tools/villa_corniche/plan.py) :
- assets/villa_corniche/villa.glb : la villa de sa planche (~/Téléchargements/Villa moderne sans véhicules.png) à l'angle
  corniche / rue latérale : mur d'enceinte BLANC (sa demande) sur un soubassement de pierre grise, piliers chapeautés et
  appliques, portail brun à deux battants ; la maison beige clair (corps principal, bloc plus haut à l'ouest, marquise
  d'entrée, fenêtres à barreaux, climatisation) ; palmiers et ixoras (villa.props.json) ;
- assets/villa_corniche/maison_opera.glb : la même maison que celle à côté de Bab Atlas (clôture, maison derrière),
  collée à l'Opéra : le code de tools/azur_quartier/build.py (section « l'angle ») exécuté dans le repère de la borne.
    blender -b --python tools/villa_corniche/build.py"""
import bpy, bmesh, json, math, os
from pathlib import Path
from mathutils import Vector
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).resolve().parent; OUTV = ROOT / 'assets/villa_corniche'
PLV = json.loads((HERE / 'plan.json').read_text())
AZ = (ROOT / 'tools/azur_quartier/build.py').read_text()
HELP = AZ[AZ.index('def W(u, v, y):'):AZ.index("# ---------------------------------------------------------------------------------------------------------------\n# l'angle")]
ANGLE = AZ[AZ.index("# l'angle (2026-11-08"):AZ.index("# ---------------------------------------------------------------------------------------------------------------\n# l'ancien")]


def export(g, path, prefix):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    for k, b in g['BM'].items():
        if not b.faces: continue
        me = bpy.data.meshes.new(prefix + k); b.normal_update(); b.to_mesh(me); me.materials.append(g['MATS'][k])
        bpy.context.collection.objects.link(bpy.data.objects.new(prefix + k, me))
    for o in bpy.context.scene.objects: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format='GLB', use_selection=True, export_image_format='JPEG')
    print('written', path, os.path.getsize(path) // 1024, 'ko')


def namespace(f, side):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    g = {'__name__': 'maison', 'bpy': bpy, 'bmesh': bmesh, 'json': json, 'math': math, 'os': os, 'Vector': Vector,
         'ROOT': ROOT, 'OUT': ROOT / 'assets/azur_quartier', 'CX': f['K'][0], 'CZ': f['K'][1], 'DX': f['d'][0], 'DZ': f['d'][1],
         'NX': f['n'][0], 'NZ': f['n'][1], 'side': side}
    exec(HELP, g)
    # (2026-11-09, l'utilisateur : « les petites villas sont trop claires : un blanc un peu usé comme les murs, mais pas
    # exactement ») : enduit blanc légèrement grisé avec de faibles traces reprises du vieux mur (enduit_blanc_use.jpg)
    g['MATS']['blanc'] = g['mat']('vi_enduit_blanc_use', tex=ROOT / 'assets/villa_corniche/enduit_blanc_use.jpg')
    return g


# --- la maison collée à l'Opéra ------------------------------------------------------------------------------------
O = PLV['opera']
g = namespace(O, lambda v: O['side_u0'] + O['side_slope'] * v + 0.15)
exec(ANGLE, g)
export(g, OUTV / 'maison_opera.glb', 'op_')

# --- la villa ----------------------------------------------------------------------------------------------------------
V = PLV['villa']; U, VV = V['U'], V['V']; sv = lambda v: V['side_slope'] * v
g = namespace(V, sv)
VILLA = r'''
MATS['villa'] = mat('vi_enduit_beige_use', tex=ROOT / 'assets/villa_corniche/enduit_beige_use.jpg'); BM['villa'] = bmesh.new()
MATS['pierre_g'] = mat('vi_pierre_grise', tex=ROOT / 'assets/villa_corniche/pierre_grise.jpg', rough=.92); BM['pierre_g'] = bmesh.new()
MATS['portail'] = mat('vi_portail_brun', tex=ROOT / 'assets/villa_corniche/portail_brun.jpg', rough=.55, metal=.4, two=True); BM['portail'] = bmesh.new()
MATS['brun'] = mat('vi_metal_brun', (0.2, 0.11, 0.07), .5, .4); BM['brun'] = bmesh.new()
def seg(p, q, z0, z1, k, t=.26, cap=0.0):
    """Un mur droit de p à q (u, v), épaisseur t."""
    (ua, va), (ub, vb) = p, q; L = math.hypot(ub - ua, vb - va); du, dv = (ub - ua) / L, (vb - va) / L; nu, nv = -dv * t / 2, du * t / 2
    c = [W(ua + nu, va + nv, 0), W(ub + nu, vb + nv, 0), W(ub - nu, vb - nv, 0), W(ua - nu, va - nv, 0)]
    lo = [x + Vector((0, 0, z0)) for x in c]; hi = [x + Vector((0, 0, z1)) for x in c]; ctr = sum(lo, Vector()) / 4
    for i in range(4):
        j = (i + 1) % 4; face(k, [lo[i], lo[j], hi[j], hi[i]], out=(lo[i] + lo[j]) / 2 - ctr)
    face(k, hi, out=Vector((0, 0, 1)))
def mur(p, q, gate=None):
    """Le mur d'enceinte : soubassement de pierre grise 0,9 m, enduit blanc jusqu'à 2,3 m, chaperon ; piliers ≤ 4,5 m."""
    (ua, va), (ub, vb) = p, q; L = math.hypot(ub - ua, vb - va)
    cuts = [(0.0, L)] if gate is None else [(0.0, gate[0]), (gate[1], L)]
    for s0, s1 in cuts:
        if s1 - s0 < .05: continue
        P0 = (ua + (ub - ua) * s0 / L, va + (vb - va) * s0 / L); P1 = (ua + (ub - ua) * s1 / L, va + (vb - va) * s1 / L)
        seg(P0, P1, 0, .9, 'pierre_g', t=.3); seg(P0, P1, .9, 2.3, 'blanc', t=.26); seg(P0, P1, 2.3, 2.4, 'blanc', t=.36)
    n = max(1, round(L / 4.4)); stops = [L * i / n for i in range(n + 1)]
    if gate: stops = [s for s in stops if not (gate[0] - 1.2 < s < gate[1] + 1.2)] + [gate[0] - .3, gate[1] + .3]
    for s in stops:
        u, v = ua + (ub - ua) * s / L, va + (vb - va) * s / L; tall = gate and abs(s - gate[0] + .3) < .01 or gate and abs(s - gate[1] - .3) < .01
        h = 2.95 if tall else 2.75
        block('pierre_g', u - .32, u + .32, v - .32, v + .32, 0, .9); block('blanc', u - .3, u + .3, v - .3, v + .3, .9, h)
        block('blanc', u - .38, u + .38, v - .38, v + .38, h, h + .12); block('blanc', u - .3, u + .3, v - .3, v + .3, h + .12, h + .2)
        if va == vb == 0.0 and (tall or int(s) % 9 < 1):                       # (appliques côté rue)
            block('noir', u - .08, u + .08, v - .42, v - .3, 1.8, 2.15); quadk('applique', u - .05, u + .05, v - .42, 1.85, 2.1, out=-.005)
# le portail sur la façade (u 14,6 .. 17,6), deux battants bruns
GA, GB = 14.6, 17.6
mur((0.0, 0.0), (U, 0.0), gate=(GA, GB))
quadk('portail', GA, GB, 0.0, 0.0, 2.45, out=-.02); block('brun', GA, GB, -.06, .06, 2.45, 2.55)
mur((U, 0.0), (U, VV)); mur((U, VV), (sv(VV), VV)); mur((sv(VV), VV), (0.0, 0.0))
# la maison : corps principal (4,5 m), bloc plus haut à l'ouest (6,4 m) en avant, marquise d'entrée
block('villa', 3.5, 16.0, 8.0, 19.0, 0, 4.5, kt='toit'); parapet('villa', 3.5, 16.0, 8.0, 19.0, 4.5, h=.4, t=.2)
block('villa', 3.3, 16.2, 7.8, 19.2, 4.35, 4.5)
block('villa', 15.0, 21.5, 6.0, 14.0, 0, 6.4, kt='toit'); parapet('villa', 15.0, 21.5, 6.0, 14.0, 6.4, h=.4, t=.2)
block('villa', 14.8, 21.7, 5.8, 14.2, 6.25, 6.4)
block('villa', 10.6, 14.2, 6.6, 8.0, 2.6, 2.78)                                 # (la marquise)
quadk('portail', 11.9, 13.2, 8.0, 0.0, 2.35, out=-.03)                          # (la porte d'entrée, brune)
block('villa', 2.0, 6.0, 12.0, 17.0, 4.5, 6.2, kt='toit')                        # (l'édicule du toit, à l'est)
block('clim', 8.0, 9.4, 12.5, 13.6, 4.5, 5.3)
def barreaux(u, v, z0, w, h, out=-1):
    window_v(u, v, z0, w, h, out)
    s = .11 * out
    for k in range(int(w / .12) + 1):
        x = u - w / 2 + k * w / int(w / .12); block('noir', x - .012, x + .012, v + s - .012, v + s + .012, z0, z0 + h, tile=1)
    for z in (z0 + .05, z0 + h - .05): block('noir', u - w / 2, u + w / 2, v + s - .015, v + s + .015, z - .015, z + .015, tile=1)
for u in (5.6, 8.9): barreaux(u, 8.0, 1.0, 1.8, 1.4)
barreaux(18.2, 6.0, 1.0, 1.8, 1.4); barreaux(18.2, 6.0, 4.1, 1.4, .9)
for v in (11.0, 15.5): window_u(3.5, v, 1.2, 1.2, 1.2, out=-1)
for v in (9.0, 12.0): window_u(21.5, v, 1.2, 1.2, 1.2, out=1)
'''
g.update({'U': U, 'VV': VV, 'sv': sv}); exec(VILLA, g); GA, GB = g['GA'], g['GB']
export(g, OUTV / 'villa.glb', 'vi_')
# --- la villa collée à KōSakura (2026-11-09) : l'angle de l'îlot Azur (clôture, porte, maison) contre KōSakura, une aile
# de plus, la clôture basse à piliers jusqu'au mur de la rue latérale avec un portail, la clôture du fond ; jardin
KK = PLV['kosakura']; endu = lambda v: KK['end_u0'] + KK['end_slope'] * v - 0.4
g = namespace(KK, lambda v: KK['side_u0'] + KK['side_slope'] * v + 0.15)
exec(ANGLE, g)
g.update({'endu': endu, 'VK': KK['V']})
exec(r'''
MATS['portail'] = mat('vk_portail_brun', tex=ROOT / 'assets/villa_corniche/portail_brun.jpg', rough=.55, metal=.4, two=True); BM['portail'] = bmesh.new()
# l'aile : même enduit, toit gris, trois fenêtres sur le jardin
block('blanc', 10.4, 19.5, 5.5, 13.0, 0, 4.3, top=False); face('toit_gris', [W(10.4, 5.5, 4.3), W(19.5, 5.5, 4.3), W(19.5, 13.0, 4.3), W(10.4, 13.0, 4.3)], out=Vector((0, 0, 1)))
parapet('blanc', 10.4, 19.5, 5.5, 13.0, 4.3, h=.25, t=.15)
for u in (12.4, 15.0, 17.6): window_v(u, 5.5, 1.3, .9, 1.4)
# la clôture basse continue jusqu'au mur de la rue latérale, piliers tous les ~3,6 m, un portail brun
UE = endu(0.0); GA, GB = 31.0, 34.2
u = 10.55
for a_, b_ in ((10.55, GA - .25), (GB + .25, UE)):
    n_ = max(1, round((b_ - a_) / 3.6)); xs = [a_ + (b_ - a_) * i / n_ for i in range(n_ + 1)]
    for x0, x1 in zip(xs[:-1], xs[1:]): cloture(x0 + .2, x1 - .2, 2.0); pilier(x1, 2.0)
pilier(GA - .25, 2.6); pilier(GB + .25, 2.6)
quadk('portail', GA, GB, -.2, 0.0, 2.4, out=-.02)
# la clôture du fond (v = VK) et le retour au sud jusqu'au mur de la rue latérale
s0, s1 = side(VK) + .1, endu(VK)
n_ = max(1, round((s1 - s0) / 3.6)); xs = [s0 + (s1 - s0) * i / n_ for i in range(n_ + 1)]
for x0, x1 in zip(xs[:-1], xs[1:]): cloture(x0 + .2, x1 - .2, 2.0, v=VK + .2); pilier(x1, 2.0, v=VK)
''', g)
export(g, OUTV / 'villa_kosakura.glb', 'vk_')

# objets : palmiers et ixoras de la villa ; les zones
P = lambda u, v: [round(V['K'][0] + V['d'][0] * u + V['n'][0] * v, 2), round(V['K'][1] + V['d'][1] * u + V['n'][1] * v, 2)]
props = []
for u, v, k in ((3.0, 3.0, 'palm_date_free'), (24.6, 3.2, 'palm_date_free'), (23.5, 19.5, 'palm_date_free'), (1.5, -1.6, 'palm_date_free'), (26.0, -1.6, 'palm_date_free')):
    x, z = P(u, v); props.append([k, x, 0.2 if v < 0 else 0.05, z, 0.0])
for u in [x * 1.4 + 1.2 for x in range(19)]:
    if GA - .6 < u < GB + .6 or 10.0 < u < 14.6: continue
    x, z = P(u, 1.0); props.append(['bush_ixora_free', x, 0.05, z, (u * 37) % 6.28])
for v in [x * 1.5 + 2.0 for x in range(13)]:
    for uu in (sv(v) + 1.0, U - 1.0):
        x, z = P(uu, v); props.append(['bush_ixora_free', x, 0.05, z, (v * 53) % 6.28])
Pk = lambda u, v: [round(KK['K'][0] + KK['d'][0] * u + KK['n'][0] * v, 2), round(KK['K'][1] + KK['d'][1] * u + KK['n'][1] * v, 2)]
for u, v in ((24.0, 8.0), (38.0, 14.0), (47.0, 6.0), (22.0, 18.0), (52.0, 16.0), (28.0, 3.0)):
    x, z = Pk(u, v); props.append(['palm_date_free', x, 0.05, z, 0.0])
for u in [11.5 + 1.6 * i for i in range(30)]:
    if u > endu(1.0) - 1 or 30.4 < u < 34.8: continue
    x, z = Pk(u, 1.0); props.append(['bush_ixora_free', x, 0.05, z, (u * 41) % 6.28])
json.dump(props, open(OUTV / 'villa.props.json', 'w'))
Z = PLV['zones']
json.dump({'_doc': 'tools/villa_corniche : la villa et la maison collée à l\'Opéra : arbres et objets de la carte dessous retirés',
           'replace': Z, 'clearProps': Z, 'closedRoads': [], 'noTrees': True}, open(OUTV / 'zone.json', 'w'))   # (pas de clearTrees : il retire aussi nos palmiers placés)
print('objets', len(props))
