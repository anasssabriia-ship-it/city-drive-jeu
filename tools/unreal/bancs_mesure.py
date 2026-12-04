# Bancs de la ville (2026-11-13, point 4 City Sample) : hauteur de l'assise et côté du dossier des deux modèles de banc
# (SM_I_1wb9wup, SM_I_6ogevq), pour caler Bench_Enter / Loop / Exit. -> export_unreal/bancs_mesure.txt
import unreal
out = []
for n in ('SM_I_1wb9wup', 'SM_I_6ogevq'):
    sm = unreal.load_asset('/Game/Casa/Modeles/' + n)
    b = sm.get_bounding_box()
    out.append('%s bornes %s -> %s' % (n, b.min, b.max))
    pts = []
    for s in range(sm.get_num_sections(0)):
        try:
            v = unreal.ProceduralMeshLibrary.get_section_from_static_mesh(sm, 0, s)[0]
            pts += [(p.x, p.y, p.z) for p in v]
        except Exception as e: out.append('section %d %s' % (s, e))
    out.append('  %d sommets' % len(pts))
    if not pts: continue
    zs = sorted(p[2] for p in pts); zmax = zs[-1]
    # histogramme des hauteurs (cm) : l'assise est la plus grande masse au-dessus de 30 cm
    import collections
    h = collections.Counter(int(z // 5) * 5 for z in zs)
    out.append('  hauteurs ' + ' '.join('%d:%d' % (k, h[k]) for k in sorted(h)))
    haut = [p for p in pts if p[2] > zmax - 15]
    cx = sum(p[0] for p in haut) / len(haut); cy = sum(p[1] for p in haut) / len(haut)
    out.append('  haut du dossier (z > %.0f) centré en x %.1f y %.1f ; centre des bornes x %.1f y %.1f' % (zmax - 15, cx, cy, (b.min.x + b.max.x) / 2, (b.min.y + b.max.y) / 2))
open(r'C:\dev\game\export_unreal\bancs_mesure.txt', 'w', encoding='utf8').write('\n'.join(out))
