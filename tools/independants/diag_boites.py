# Diagnostic (2026-11-30) : boîtes des StaticMesh BAT dans Unreal comparées au manifeste (emprise, hauteur).
import unreal, json, os
man = json.load(open(r'C:\dev\game\assets\independants\batiments.json', encoding='utf8'))
out = []; mauvais = 0; n = 0
def nom(s): return ''.join(c if c.isalnum() or c == '_' else '_' for c in s)[:60]
for b in man['batiments']:
    sm = unreal.load_asset('/Game/Casa/Batiments/%s/%s' % (nom(b['tuile']), nom(b['id'])))
    if not sm: continue
    bb = sm.get_bounding_box(); n += 1
    xs = [p[0] for p in b['emprise']] or [0]; zs = [p[1] for p in b['emprise']] or [0]
    att = (100 * (max(xs) - min(xs)), 100 * (max(zs) - min(zs)), 100 * b['hauteur'])
    vu = (bb.max.x - bb.min.x, bb.max.y - bb.min.y, bb.max.z - bb.min.z)
    ok = all(abs(a - v) < max(150, 0.1 * a) for a, v in zip(att, vu))
    if not ok:
        mauvais += 1
        if mauvais <= 25: out.append('%s attendu %s vu %s min %s' % (b['id'], [round(a) for a in att], [round(v) for v in vu], [round(bb.min.x), round(bb.min.y), round(bb.min.z)]))
out.insert(0, '%d maillages, %d boîtes différentes du manifeste' % (n, mauvais))
open(r'C:\dev\game\tools\independants\journaux\diag_boites.txt', 'w', encoding='utf8').write('\n'.join(out))
