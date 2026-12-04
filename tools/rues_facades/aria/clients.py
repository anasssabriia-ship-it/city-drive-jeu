# Café Aria : repère les « clients » cuits dans le modèle (composantes posées sur une assise, 0,4-0,7 m du sol,
# hautes de 0,8 à 1,8 m) et les tables (composantes au sol, hautes de 0,65-0,85 m) ; écrit clients.json :
#   personnes (centre en coordonnées Unreal cm, cap vers la table la plus proche) + indices des composantes à retirer.
import json, math
J = r'C:\dev\game\tools\rues_facades\aria'
c = json.load(open(J + r'\composantes.json'))
S = 33.687671661377; SOL = -0.328
M = [2.65293097496033, 0, 33.5830497741699, 0, 0, 33.687671661377, 0, 0, -33.5830497741699, 0, 2.65293097496033, 0, -10.625129699707, 11.0001001358032, -103.412399291992, 1]
def unreal(bx, by, bz):
    gx, gy, gz = bx, bz, -by
    x = M[12] + gx * M[0] + gy * M[4] + gz * M[8]; y = M[13] + gx * M[1] + gy * M[5] + gz * M[9]; z = M[14] + gx * M[2] + gy * M[6] + gz * M[10]
    return (x * 100, z * 100, y * 100)
gens, tables = [], []
for i, x in enumerate(c):
    if x['obj'] != 'rebuilt': continue
    h = (x['max'][2] - x['min'][2]) * S; w = (x['max'][0] - x['min'][0]) * S; d = (x['max'][1] - x['min'][1]) * S; b = (x['min'][2] - SOL) * S
    cx, cy = (x['min'][0] + x['max'][0]) / 2, (x['min'][1] + x['max'][1]) / 2
    if 0.38 < b < 0.7 and 0.75 < h < 1.8 and 0.2 < w < 1.2 and 0.2 < d < 1.2 and x['n'] > 30: gens.append((i, cx, cy))
    if b < 0.1 and 0.6 < b + h < 0.9 and 0.35 < w < 1.1 and 0.35 < d < 1.1: tables.append((cx, cy))
# regrouper les composantes d'une même personne (< 0,45 m)
groupes = []
for i, cx, cy in gens:
    for g in groupes:
        if math.hypot(cx - g['x'], cy - g['y']) * S < 0.45: g['ids'].append(i); g['x'] = (g['x'] + cx) / 2; g['y'] = (g['y'] + cy) / 2; break
    else: groupes.append({'ids': [i], 'x': cx, 'y': cy})
pers = []
for g in groupes:
    t = min(tables, key=lambda t: math.hypot(t[0] - g['x'], t[1] - g['y'])) if tables else None
    p = unreal(g['x'], g['y'], SOL)
    cap = 0.0
    if t:
        q = unreal(t[0], t[1], SOL); cap = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
    pers.append({'x': round(p[0], 1), 'y': round(p[1], 1), 'z': round(p[2], 1), 'cap': round(cap, 1)})
ids = sorted(i for g in groupes for i in g['ids'])
json.dump({'personnes': pers, 'composantes': ids, 'tables': len(tables)}, open(J + r'\clients.json', 'w'), indent=1)
print(len(gens), 'composantes ->', len(groupes), 'personnes ;', len(tables), 'tables')
