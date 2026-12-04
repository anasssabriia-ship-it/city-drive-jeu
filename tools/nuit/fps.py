"""Temps d'image par point (ms) : avant (ancienne version) / après / même version -CasaNuitAvant."""
from pathlib import Path
import re
R = Path(r'C:\dev\game\comparaisons\nuit_20261201')
def lire(f):
    if not f.exists(): return {}
    return {m.group(1): float(m.group(2)) for m in re.finditer(r'\[tour\] \d+/\d+ (\S+) .*? images ([\d.]+) ms moy', f.read_text(encoding='utf8'))}
lignes = []
for tag in ('bugs_1230', 'bugs_1600', 'bugs_1900', 'bugs_2130', 'bugs_2300', 'bugs_2130p', 'rues_1600', 'rues_2130', 'rues_2300', 'rues_2130p'):
    a, b, m = (lire(R / d / tag / 'fps.txt') for d in ('avant', 'apres', 'meme_version_avant'))
    for p in a:
        lignes.append('%-11s %-16s avant %6.2f  apres %6.2f  %s' % (tag, p, a[p], b.get(p, 0), ('meme version sans %6.2f' % m[p]) if p in m else ''))
    if a and b:
        sa, sb = sum(a.values()) / len(a), sum(b.get(p, 0) for p in a) / len(a)
        lignes.append('%-11s MOYENNE          avant %6.2f  apres %6.2f  (%+.2f ms)%s' % (tag, sa, sb, sb - sa, ('  meme version sans %.2f' % (sum(m.values()) / len(m))) if m else ''))
t = '\n'.join(lignes); print(t); (R / 'fps.txt').write_text(t, encoding='utf8')
