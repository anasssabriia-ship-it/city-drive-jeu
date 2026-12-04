"""Reconstruction d'un immeuble « bloc » (fenêtres sur les 4 faces) d'après le relevé automatique (analyser.py avec les
vues avant / arriere / gauche / droite et l'emprise de la vue de dessus) — algorithme Gemini, phases 3 à 5 :
  - emprise au sol (polygone de la vue de dessus) extrudée jusqu'au toit principal (médiane de la silhouette) ;
  - chaque côté du polygone est rattaché à la vue qui le regarde le mieux ; il est découpé aux limites des « immeubles »
    (changements de couleur de mur : bandes jaunes, rouges...) ; chaque tronçon = enduit PBR de sa couleur ;
  - ouvertures de la vue projetées sur le côté : vitrages -> vraies fenêtres 3D en verre PBR ; volets roulants, balcons,
    enseignes -> creux avec l'image nette de la vue au fond ; zones mal reconnues (rez-de-chaussée commercial) -> image
    nette à fleur ; toit + acrotère, patine, export.
    blender -b --python tools/facade_kit/bloc.py -- <dossier kit> <sortie.glb>"""
import bpy, sys, json, math
sys.path.insert(0, 'C:/dev/game/tools/facade_kit')
import kit as K
a = sys.argv[sys.argv.index('--') + 1:]; DK, OUT = a[0], a[1]
LAY = json.load(open(DK + '/layout.json')); L, P = LAY['L'], LAY['P']; V = LAY['vues']; EMP = LAY['emprise']
lin = lambda c: tuple(max(0.0, min(1.0, v)) ** 2.2 for v in c)
# u de chaque vue en fonction de (x, y) ; normale extérieure de la façade vue
VUE = {'avant': (lambda x, y: x + L / 2, (0, -1)), 'arriere': (lambda x, y: L / 2 - x, (0, 1)),
       'gauche': (lambda x, y: P - y, (-1, 0)), 'droite': (lambda x, y: y, (1, 0))}
import statistics
H = statistics.median([s['haut'] for s in V['avant']['immeubles']])
k = K.Kit('bloc')
k.image('atlas', DK + '/atlas.jpg', rough=0.6)
k.verre('verre', (0.03, 0.05, 0.06)); k.couleur('cadre', (0.85, 0.85, 0.83), rough=0.4, metal=0.2); k.couleur('alu', (0.3, 0.31, 0.32), rough=0.35, metal=0.8)
k.mur('toit', (0.62, 0.6, 0.57), texture='toit', taille=4.0, patine=False)
mats = {}
def mat_mur(c):
    key = tuple(round(v * 16) for v in c)
    if key not in mats: mats[key] = 'mur_%d' % len(mats); k.mur(mats[key], lin(c), texture='enduit', taille=2.0)
    return mats[key]
n = len(EMP); nb_f = 0
for i in range(n):
    A, B = EMP[i], EMP[(i + 1) % n]; dx, dy = B[0] - A[0], B[1] - A[1]; Le = math.hypot(dx, dy)
    if Le < 0.3: continue
    d = (dx / Le, dy / Le); nrm = (d[1], -d[0])                                         # normale extérieure (sens trigo)
    vue = max(VUE, key=lambda v: nrm[0] * VUE[v][1][0] + nrm[1] * VUE[v][1][1]); fu, _ = VUE[vue]; vv = V[vue]
    ua, ub = fu(*A), fu(*B); sens = 1 if ub >= ua else -1
    def t_de(u): return (u - ua) / (ub - ua) * Le if abs(ub - ua) > 1e-3 else 0.0    # u de la vue -> abscisse sur le côté
    # tronçons de couleur (limites des « immeubles » de la vue)
    coupes = sorted({0.0, Le} | {min(max(t_de(s['u0']), 0), Le) for s in vv['immeubles']} | {min(max(t_de(s['u1']), 0), Le) for s in vv['immeubles']})
    for t0, t1 in zip(coupes, coupes[1:]):
        if t1 - t0 < 0.05: continue
        um = ua + (ub - ua) * ((t0 + t1) / 2) / Le
        seg = min(vv['immeubles'], key=lambda s: 0 if s['u0'] <= um <= s['u1'] else min(abs(um - s['u0']), abs(um - s['u1'])))
        m = mat_mur(seg['couleur']); o = (A[0] + d[0] * t0, A[1] + d[1] * t0); Lt = t1 - t0
        trous = []
        for op in vv['ouvertures']:
            ta, tb = sorted((t_de(op['u0']), t_de(op['u1'])))
            if op['type'] == 'rdc':
                if tb < t0 + 0.05 or ta > t1 - 0.05: continue
            elif not (t0 - 0.05 <= (ta + tb) / 2 <= t1 + 0.05): continue
            u0, u1 = max(ta - t0, 0.02), min(tb - t0, Lt - 0.02); z0, z1 = max(op['z0'], 0.0), min(op['z1'], H - 0.3)
            if op['type'] == 'rdc': ta, tb = sorted((t_de(op['u0']), t_de(op['u1'])))
            if u1 - u0 < 0.15 or z1 - z0 < 0.15: continue
            uv = op.get('atlas')
            if sens < 0 and uv: uv = [uv[2], uv[1], uv[0], uv[3]]                         # (côté parcouru à rebours de la vue)
            uvs = [(uv[0], uv[1]), (uv[2], uv[1]), (uv[2], uv[3]), (uv[0], uv[3])] if uv else None
            if op['type'] == 'rdc':
                u0, u1 = max(ta - t0, 0.0), min(tb - t0, Lt)
                if uvs and u1 - u0 > 0.1:
                    # bande commerciale : image nette légèrement en retrait sous un bandeau en saillie
                    fa = (u0 - (ta - t0)) / max(tb - ta, 1e-3); fb = (u1 - (ta - t0)) / max(tb - ta, 1e-3)
                    uu = lambda f: uv[0] + (uv[2] - uv[0]) * f
                    k.quad(o, d, u0, 0.0, u1, z1, -0.25, 'atlas', uvs=[(uu(fa), uv[1]), (uu(fb), uv[1]), (uu(fb), uv[3]), (uu(fa), uv[3])])
                    trous.append((u0, 0.0, u1, z1))
                    for q in ((u0, 0.0, u0, z1), (u1, 0.0, u1, z1)):
                        pass
                    k.boite(o, d, u0, z1, u1, z1 + 0.35, -0.25, 0.25, m, ('avant', 'bas', 'haut'))
                continue
            if op['type'] == 'loggia':
                trous.append((u0, z0, u1, z1)); k.loggia(o, d, u0, z0, u1, z1, m, prof=1.1); continue
            if op['type'] == 'plat' and uvs:
                k.quad(o, d, u0, z0, u1, z1, 0.004, 'atlas', uvs=uvs); continue
            trous.append((u0, z0, u1, z1)); nb_f += 1
            if op['type'] == 'verre' or not uvs: k.fenetre(o, d, u0, z0, u1, z1, m, prof=0.2)
            else:
                pr = 0.15; c = lambda u, z, w: K.Kit.P(o, d, u, z, w)
                for q in ([c(u0, z0, 0), c(u1, z0, 0), c(u1, z0, -pr), c(u0, z0, -pr)], [c(u1, z1, 0), c(u0, z1, 0), c(u0, z1, -pr), c(u1, z1, -pr)],
                          [c(u0, z1, 0), c(u0, z0, 0), c(u0, z0, -pr), c(u0, z1, -pr)], [c(u1, z0, 0), c(u1, z1, 0), c(u1, z1, -pr), c(u1, z0, -pr)]):
                    k.face(q, m)
                k.quad(o, d, u0, z0, u1, z1, -pr, 'atlas', uvs=uvs)
        k.mur_perce(o, d, Lt, 0.0, H, trous, m)
    k.boite(A, d, 0, H, Le, H + 0.9, -0.25, 0.05, mat_mur((0.9, 0.9, 0.88)), ('haut', 'arriere', 'avant'))       # acrotère
k.face([(x, y, H - 0.05) for (x, y) in EMP], 'toit')
k.patiner(sol=0.0)
k.exporter(OUT); print('OUVERTURES', nb_f)
