"""Contrôle (2026-11-27) : triangles GARDÉS dont le centre est sous un bâtiment posé (emprises.json des zones) et morceaux
gardés « flottants » (bas > 1 m) au-dessus d'un morceau retiré, ancienne règle vs nouvelle."""
import sys, json
sys.path.insert(0, 'C:/dev/game/tools/zone24')
exec(open('C:/dev/game/tools/zone24/diag_entiers.py', encoding='utf8').read().split('for f, o, filtre in fichiers:')[0])
E = shapely.union_all([shape(json.loads((J / z['assets'] / 'emprises.json').read_text())).buffer(-0.5)
                       for z in json.load(open(J / 'tools/zone24/zones.json')) if (J / z['assets'] / 'emprises.json').exists()]); shapely.prepare(E)
for f, o, filtre in fichiers:
    src = f.with_name(f.name + '.avant_zone24'); src = src if src.exists() else f
    o3 = (o[0], 0, o[1]) if len(o) == 2 else o
    neuf = be.masques(src, Z, filtre, o3); res = {'ancien': [0, 0], 'nouveau': [0, 0]}
    for k, (node, prim, P, ids) in enumerate(be.GLB(src).geometry((0, 0, 0))):
        if not filtre(node): continue
        P = np.asarray(P, float) + np.asarray(o3, float); I = np.asarray(ids).reshape(-1, 3)
        if not len(I): continue
        c = P[I].mean(1); sous = shapely.contains_xy(E, c[:, 0], c[:, 2]); dansZ = shapely.contains_xy(Z, c[:, 0], c[:, 2])
        lab = be.composantes(P, I)
        for nom, m in (('ancien', ancien(P, I)), ('nouveau', neuf.get(k, np.zeros(len(I), bool)))):
            res[nom][0] += int((sous & ~m).sum())
            for L in np.unique(lab[dansZ & ~m]):           # morceau gardé posé AU-DESSUS d'un morceau retiré (même nœud)
                s = lab == L
                if m[s].any(): continue
                hk = MultiPoint(P[np.unique(I[s])][:, [0, 2]]).convex_hull; yk = P[I[s]][:, :, 1].min()
                for L2 in np.unique(lab[m]):
                    s2 = lab == L2; h2 = MultiPoint(P[np.unique(I[s2])][:, [0, 2]]).convex_hull
                    if h2.area > 0 and hk.area > 0 and hk.intersection(h2).area > 0.3 * min(hk.area, h2.area) and P[I[s2]][:, :, 1].min() < yk - 1:
                        res[nom][1] += int(s.sum()); break
    print('%-58s gardés sous bâtiment posé : ancien %5d nouveau %5d | gardés en l\'air dans la zone : ancien %5d nouveau %5d'
          % (str(f.relative_to(J)), res['ancien'][0], res['nouveau'][0], res['ancien'][1], res['nouveau'][1]))
