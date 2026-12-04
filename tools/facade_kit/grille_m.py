"""Vue orthographique avec grille en MÈTRES (u depuis le bord gauche de la vue, z depuis le sol) pour relever une façade.
    python tools/facade_kit/grille_m.py <dossier kit> <vue> u0 u1 [pas=0.5] [px_par_m_sortie=60]  -> <dossier kit>/grille_<vue>_<u0>.png"""
import sys, json
from PIL import Image, ImageDraw, ImageFont
DK, V = sys.argv[1], sys.argv[2]; u0, u1 = float(sys.argv[3]), float(sys.argv[4]); pas = float(sys.argv[5]) if len(sys.argv) > 5 else 0.5
po = float(sys.argv[6]) if len(sys.argv) > 6 else 60
I = json.load(open(DK + '/orthos/orthos.json')); pxm = I['px_m']
im = Image.open(DK + '/orthos/%s.png' % V).convert('RGBA'); bg = Image.new('RGBA', im.size, (40, 40, 40, 255)); bg.alpha_composite(im); im = bg.convert('RGB')
H = im.height / pxm
im = im.crop((int(u0 * pxm), 0, int(u1 * pxm), im.height)).resize((int((u1 - u0) * po), int(H * po)), Image.LANCZOS)
d = ImageDraw.Draw(im); f = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 12)
k = 0
while u0 + k * pas <= u1:
    u = u0 + k * pas; x = (u - u0) * po; fort = abs(u - round(u)) < 1e-6
    d.line([(x, 0), (x, im.height)], fill=(255, 0, 0) if fort else (0, 200, 255), width=1)
    if fort: d.text((x + 2, 2), '%g' % u, fill=(255, 0, 0), font=f)
    k += 1
k = 0
while k * pas <= H:
    z = k * pas; y = im.height - z * po; fort = abs(z - round(z)) < 1e-6
    d.line([(0, y), (im.width, y)], fill=(255, 0, 0) if fort else (0, 200, 255), width=1)
    if fort: d.text((2, y - 14), '%g' % z, fill=(255, 0, 0), font=f)
    k += 1
out = DK + '/grille_%s_%g.png' % (V, u0); im.save(out); print(out, im.size)
