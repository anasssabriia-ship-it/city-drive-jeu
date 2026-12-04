"""Vue de dessus d'une zone depuis les tuiles de la carte interactive + annotations de l'utilisateur.
    python tools/grand_chantier/vue.py x0 y0 x1 y1 sortie.jpg [échelle px/m]   (mètres, Y vers le bas)"""
import json, sys, glob, re
from pathlib import Path
from PIL import Image, ImageDraw
C = Path(r'C:\dev\game\resultats_codex\carte_interactive_casa')
m = json.loads(re.search(r'=(\{.*\})', (C / 'manifest.js').read_text()).group(1))
V = C / m['version']; X0, Y0, W, H = m['x'], m['y'], m['w'], m['h']
A = json.loads(Path(r'C:\dev\game\comparaisons\grand_chantier_20261124\annotations.json').read_text(encoding='utf8'))['annotations']
def vue(x0, y0, x1, y1, out, s=2.56, extra=()):
    im = Image.new('RGB', (int((x1 - x0) * s), int((y1 - y0) * s)))
    for i in range(int((x0 - X0) // W), int((x1 - X0) // W) + 1):
        for j in range(int((y0 - Y0) // H), int((y1 - Y0) // H) + 1):
            f = V / ('%d_%d.jpg' % (i, j))
            if not f.exists(): continue
            t = Image.open(f); t = t.resize((int(W * s), int(H * s)))
            im.paste(t, (int((X0 + i * W - x0) * s), int((Y0 + j * H - y0) * s)))
    d = ImageDraw.Draw(im); P = lambda p: ((p[0] - x0) * s, (p[1] - y0) * s)
    for k, a in A.items():
        pts = [P(p) for p in a['pts']]
        if a['type'] == 'rect': d.rectangle([pts[0], pts[1]], outline='red', width=2)
        elif len(pts) > 1: d.line(pts + ([pts[0]] if a['type'] in ('poly', 'line_fermee') else []), fill='red', width=2)
        d.text((pts[0][0] + 4, pts[0][1] + 4), '#' + k, fill='yellow')
    for pts, c in extra: d.line([P(p) for p in pts], fill=c, width=2)
    im.save(out, quality=90); return im
if __name__ == '__main__':
    a = sys.argv; vue(*map(float, a[1:5]), a[5], float(a[6]) if len(a) > 6 else 2.56)
