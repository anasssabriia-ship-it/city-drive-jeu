"""Zerktouni : planche de comparaison (référence de l'utilisateur à gauche, 4 rendus du modèle à droite).
    python tools/zerktouni/comparer.py <cle> [...]  -> assets/zerktouni/rendus/<cle>_comparaison.jpg"""
import sys
from PIL import Image, ImageDraw, ImageFont
import glob as _g; DOS = lambda c: 'assets/%s/' % _g.glob('C:/dev/game/assets/*/planches/%s.png' % c)[0].replace(chr(92), '/').split('/')[-3]   # (dossier de la planche : zerktouni, bourgonne...)
f = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 26)
for cle in sys.argv[1:]:
    R = 'C:/dev/game/' + DOS(cle)
    ref = Image.open(R + 'planches/%s.png' % cle).convert('RGB'); H = 1100; ref = ref.resize((int(ref.width * H / ref.height), H), Image.LANCZOS)
    import importlib.util as _iu, os as _os
    _sp = _iu.spec_from_file_location('f_' + cle, 'C:/dev/game/tools/zerktouni/fiches/%s.py' % cle); _F = _iu.module_from_spec(_sp); _sp.loader.exec_module(_F)
    hg = getattr(_F, 'HEROS', 'd') == 'g'                                  # (vue principale de la planche prise depuis la gauche)
    noms = ('trois_quarts_g' if hg else 'trois_quarts', 'face', 'arriere_g' if not hg else 'arriere', 'dessus')
    noms = [n if _os.path.exists(R + 'rendus/%s_%s.png' % (cle, n)) else n.replace('_g', '') for n in noms]
    vs = [Image.open(R + 'rendus/%s_%s.png' % (cle, v)).convert('RGB').resize((605, 550), Image.LANCZOS) for v in noms]
    im = Image.new('RGB', (ref.width + 1210 + 20, H), 'white'); im.paste(ref, (0, 0))
    for k, v in enumerate(vs): im.paste(v, (ref.width + 20 + (k % 2) * 605, (k // 2) * 550))
    d = ImageDraw.Draw(im); d.text((10, 10), 'REFERENCE', fill=(200, 0, 0), font=f); d.text((ref.width + 30, 10), 'MODELE 3D', fill=(200, 0, 0), font=f)
    im.save(R + 'rendus/%s_comparaison.jpg' % cle, quality=88); print('COMPARAISON', cle)
