"""Reconstruction d'une rangée d'immeubles d'après une FICHE relevée à la main (algorithme Gemini, phases 3-5) :
volumes, enduit PBR teinté (couleurs du relevé automatique layout.json), éléments 3D : volets persiennes fermés,
fenêtres en vrai verre avec volets ouverts, vitrages, loggias (creux + porte-fenêtre + garde-corps), rideaux métalliques,
portes à panneaux, bandeaux / appuis / linteaux, pans peints, auvents, climatiseurs, parabole ; les seuls éléments
'image' (enseignes, grilles décoratives, aérations) sont recadrés nets dans la vue orthographique (atlas). Patine, export.
    blender -b --python tools/facade_kit/construire.py -- <dossier kit> <sortie.glb>   (fiche : <dossier kit>/fiche.py)"""
import bpy, sys, json, math, importlib.util
import numpy as np
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
a = sys.argv[sys.argv.index('--') + 1:]; DK, OUT = a[0], a[1]
sp = importlib.util.spec_from_file_location('fiche', DK + '/fiche.py'); F = importlib.util.module_from_spec(sp); sp.loader.exec_module(F)
LAY = json.load(open(DK + '/layout.json')); INFO = json.load(open(DK + '/orthos/orthos.json')); Lt, P, PXM = INFO['L'], INFO['P'], INFO['px_m']
SEGS = LAY['vues']['avant']['immeubles']
lin = lambda c: tuple(max(0.0, min(1.0, v)) ** 2.2 for v in c)
# ---- atlas des éléments 'image' (recadrés dans la vue avant, 100 px/m)
ims = [(i, e) for i, b in enumerate(F.IMMEUBLES) for e in b['elements'] if e[0] == 'image']
src = bpy.data.images.load(DK + '/orthos/avant.png'); W0, H0 = src.size
px = np.array(src.pixels[:], np.float32).reshape(H0, W0, 4)                 # (ligne 0 = bas de l'image)
A = 2048; atlas = np.ones((A, A, 4), np.float32) * 0.4; x = y = hl = 0; UV = {}
for k_, (i, e) in enumerate(ims):
    _, u0, z0, u1, z1 = e[:5]; c0, c1, r0, r1 = int(u0 * PXM), int(u1 * PXM), int(z0 * PXM), int(z1 * PXM)
    cr = px[r0:r1, c0:c1]; h, w = cr.shape[:2]
    if x + w + 2 > A: x = 0; y += hl + 2; hl = 0
    atlas[y:y + h, x:x + w] = cr; UV[k_] = (x / A, y / A, (x + w) / A, (y + h) / A); x += w + 2; hl = max(hl, h)
at = bpy.data.images.new('atlas_elements', A, A); at.pixels[:] = atlas.ravel(); at.filepath_raw = DK + '/atlas_elements.png'; at.file_format = 'PNG'; at.save()
k = K.Kit('immeubles')
k.image('atlas', DK + '/atlas_elements.png', rough=0.7)
k.verre('verre', (0.03, 0.05, 0.06)); k.couleur('cadre', (0.78, 0.78, 0.76), rough=0.4, metal=0.2)
k.couleur('alu', (0.55, 0.56, 0.58), rough=0.35, metal=0.8); k.couleur('clim', (0.82, 0.82, 0.8), rough=0.5)
k.couleur('grille_clim', (0.3, 0.3, 0.3), rough=0.6); k.couleur('parabole', (0.85, 0.5, 0.2), rough=0.5)
k.mur('toit', (0.75, 0.74, 0.72), texture='toit', taille=4.0, patine=False)
cache = {}
def peint(c):
    key = tuple(round(v * 20) for v in c)
    if key not in cache: cache[key] = 'peint_%d' % len(cache); k.couleur(cache[key], lin(c), rough=0.55)
    return cache[key]
ik = 0
for bi, b in enumerate(F.IMMEUBLES):
    seg = SEGS[b['seg']]; cm = seg['couleur']; m = 'mur_%d' % bi; k.mur(m, lin(cm), texture='enduit', taille=2.0)
    mb = 'moulure_%d' % bi; k.mur(mb, lin(tuple(min(1, v * 1.04) for v in cm)), texture='enduit', taille=2.0)
    x0, x1, h = b['u0'] - Lt / 2, b['u1'] - Lt / 2, b['haut']; Lw = x1 - x0; o = (x0, 0); d = (1, 0); U = lambda u: u - b['u0']
    trous = []
    for e in b['elements']:
        t = e[0]
        if t in ('volets', 'fenetre_volets', 'verre', 'rideau', 'porte', 'loggia', 'image'):
            u0, z0, u1, z1 = U(e[1]), e[2], U(e[3]), e[4]; trous.append((u0, z0, u1, z1))
            if t == 'volets': k.volets_fermes(o, d, u0, z0, u1, z1, m, peint(e[5]))
            elif t == 'fenetre_volets':
                # volets compris dans la cote relevée : vitrage au milieu, volets ouverts dans les deux quarts
                q = (u1 - u0) * 0.22; trous[-1] = (u0 + q, z0, u1 - q, z1)
                k.fenetre(o, d, u0 + q, z0, u1 - q, z1, m, prof=0.16, nv=1, nh=1)
                for (aa, bb) in ((u0, u0 + q - 0.02), (u1 - q + 0.02, u1)):
                    k.lames(o, d, aa, z0, bb, z1, 0.03, peint(e[5])); k.boite(o, d, aa, z0, bb, z1, 0.0, 0.03, peint(e[5]), ('g', 'dr', 'haut', 'bas'))
            elif t == 'verre': k.fenetre(o, d, u0, z0, u1, z1, m, prof=0.18)
            elif t == 'rideau': k.rideau(o, d, u0, z0, u1, z1, m, peint(e[5]))
            elif t == 'porte': k.porte(o, d, u0, z0, u1, z1, m, peint(e[5]))
            elif t == 'loggia': k.loggia(o, d, u0, z0, u1, z1, m)
            elif t == 'image':
                uv = UV[ik]; ik += 1; pr = 0.06
                c = lambda u, z, w: K.Kit.P(o, d, u, z, w)
                for qd in ([c(u0, z0, 0), c(u1, z0, 0), c(u1, z0, -pr), c(u0, z0, -pr)], [c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -pr), c(u1, z1, -pr)],
                           [c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -pr), c(u0, z1, -pr)], [c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -pr), c(u1, z0, -pr)]):
                    k.face(qd, m)
                k.quad(o, d, u0, z0, u1, z1, -pr, 'atlas', uvs=[(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])])
    k.mur_perce(o, d, Lw, 0.0, h, trous, m)
    for e in b['elements']:
        t = e[0]
        if t == 'bande': k.boite(o, d, max(U(e[1]), 0), e[2], min(U(e[3]), Lw), e[4], 0, e[6], peint(e[5]) if e[5] else mb, ('avant', 'haut', 'bas', 'g', 'dr'))
        elif t == 'panneau': k.panneau(o, d, U(e[1]), e[2], U(e[3]), e[4], peint(e[5]))
        elif t == 'auvent':
            u0, z0, u1, z1 = U(e[1]), e[2], U(e[3]), e[4]; cc = peint(e[5]); pa = K.Kit.P
            k.face([pa(o, d, u0, z1, 0), pa(o, d, u1, z1, 0), pa(o, d, u1, z0, 1.0), pa(o, d, u0, z0, 1.0)][::-1], cc)
            k.face([pa(o, d, u0, z1, 0.0), pa(o, d, u1, z1, 0.0), pa(o, d, u1, z0, 1.0), pa(o, d, u0, z0, 1.0)], cc)
        elif t == 'clim':
            u, z = U(e[1]), e[2]; k.boite(o, d, u - 0.4, z, u + 0.4, z + 0.6, 0, 0.3, 'clim'); k.boite(o, d, u - 0.25, z + 0.1, u + 0.25, z + 0.5, 0.3, 0.31, 'grille_clim', ('avant',))
        elif t == 'parabole':
            u, z = U(e[1]), e[2]; cx, cy = x0 + u, 3.0
            bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.45, location=(0, 0, 0)); sph = bpy.context.active_object
            sph.scale = (1, 0.35, 1); sph.location = (cx, cy, z + 1.0); sph.rotation_euler = (math.radians(-20), 0, 0); sph.data.materials.append(k.mats['parabole'][0])
            k.boite((cx, cy), (1, 0), -0.03, z, 0.03, z + 0.9, -0.03, 0.03, 'alu')
    # arrière lisse, flancs exposés, toit + acrotère
    k.quad((x1, P), (-1, 0), 0, 0, Lw, h, 0, m)
    hg = F.IMMEUBLES[bi - 1]['haut'] if bi > 0 else 0.0; hd = F.IMMEUBLES[bi + 1]['haut'] if bi + 1 < len(F.IMMEUBLES) else 0.0
    if bi == 0: k.quad((x0, P), (0, -1), 0, 0, P, h, 0, m)
    elif h > hg + 0.05: k.quad((x0, P), (0, -1), 0, hg, P, h, 0, m)
    if bi == len(F.IMMEUBLES) - 1: k.quad((x1, 0), (0, 1), 0, 0, P, h, 0, m)
    elif h > hd + 0.05: k.quad((x1, 0), (0, 1), 0, hd, P, h, 0, m)
    k.face([(x0, 0, h - 0.3), (x1, 0, h - 0.3), (x1, P, h - 0.3), (x0, P, h - 0.3)], 'toit')
    for (pa_, pb_) in (((x0, 0), (x1, 0)), ((x1, 0), (x1, P)), ((x1, P), (x0, P)), ((x0, P), (x0, 0))):
        dd = (pb_[0] - pa_[0], pb_[1] - pa_[1]); Ld = math.hypot(*dd); dd = (dd[0] / Ld, dd[1] / Ld)
        k.boite(pa_, dd, 0, h - 0.3, Ld, h + 0.15, -0.2, 0.0, m, ('haut', 'arriere'))
k.patiner(sol=0.0)
k.exporter(OUT)
