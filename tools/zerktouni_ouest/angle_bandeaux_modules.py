"""Modules angle_bandeaux pour les rangées #5 #6 #7 #8 #10 (2026-12-04 soir, l'utilisateur : « angle_bandeaux en changeant le
nom du café de ce dernier et la couleur le dégradé de (blanc à marron donc beige au milieu) ») :
  1. enduit recoloré (méthode de tools/bourgogne_retouches/variantes_couleur.py : masque de chrominance sur l'enduit, salissures
     gardées) en 5 teintes du blanc au marron -> assets/zerktouni_ouest/modules_src/angle_bandeaux_<teinte>.glb ;
  2. enseigne du café « CAFÉ AL ANDALOUS / مقهى الأندلس » (image enseigne.png, arabe mis en forme ici : pas de raqm) posée par
     Blender au-dessus du rez-de-chaussée (angle_bandeaux_enseigne.py) -> assets/zone24/modules/angle_bandeaux_<teinte>.glb
     (+ copies _angle_g / _angle_d : les deux flancs sont des façades).
    python tools/zerktouni_ouest/angle_bandeaux_modules.py"""
import io, json, shutil, subprocess, glob
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
R = Path('C:/dev/game'); ICI = R / 'tools/zerktouni_ouest'
TEINTES = {'blanc': (232, 228, 216), 'creme': (226, 212, 186), 'beige': (214, 194, 158), 'sable': (192, 162, 122), 'marron': (158, 118, 84)}

# ---- 1. recoloration (code de variantes_couleur.py, sans sa boucle)
src = open(R / 'tools/bourgogne_retouches/variantes_couleur.py', encoding='utf-8').read()
src = src[:src.index("for cle in ('torbellinos', 'angle_bandeaux'):")]
src = src.replace("OUT = SRC / 'variantes'; OUT.mkdir(exist_ok=True)", "OUT = R / 'assets/zerktouni_ouest/modules_src'; OUT.mkdir(parents=True, exist_ok=True)")
g = {'__name__': 'variantes'}; exec(src, g)
cle = 'angle_bandeaux'; j0, bin0 = g['lire'](g['SRC'] / (cle + '.glb'))
mur = np.asarray(Image.open(g['SRC'] / 'textures' / cle / 'mur.jpg').convert('YCbCr')).reshape(-1, 3); ref = np.median(mur, 0).astype(float)
for nom, rgb in TEINTES.items():
    j = json.loads(json.dumps(j0)); bv = j['bufferViews']
    vues = [bytes(bin0[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]) for v in bv]
    for im_ in j['images']:
        i = im_['bufferView']; s_ = Image.open(io.BytesIO(vues[i])).convert('RGB')
        img, m = g['recolore'](s_, ref, g['ycc'](rgb)); s = io.BytesIO(); img.save(s, 'JPEG', quality=90); vues[i] = s.getvalue(); im_['mimeType'] = 'image/jpeg'
    g['ecrire'](g['OUT'] / ('%s_%s.glb' % (cle, nom)), j, vues); print('teinte', nom)

# ---- 2. enseigne (arabe : formes de présentation, lettres liées à la main)
FORMES = {  # lettre : (isolée, finale, initiale, médiane) ; None = ne se lie pas à la suivante
    'م': ('\uFEE1', '\uFEE2', '\uFEE3', '\uFEE4'), 'ق': ('\uFED5', '\uFED6', '\uFED7', '\uFED8'), 'ه': ('\uFEE9', '\uFEEA', '\uFEEB', '\uFEEC'),
    'ى': ('\uFEEF', '\uFEF0', None, None), 'ا': ('\uFE8D', '\uFE8E', None, None), 'ل': ('\uFEDD', '\uFEDE', '\uFEDF', '\uFEE0'),
    'أ': ('\uFE83', '\uFE84', None, None), 'ن': ('\uFEE5', '\uFEE6', '\uFEE7', '\uFEE8'), 'د': ('\uFEA9', '\uFEAA', None, None),
    'س': ('\uFEB1', '\uFEB2', '\uFEB3', '\uFEB4')}
LAM_ALEF = {'ا': ('\uFEFB', '\uFEFC'), 'أ': ('\uFEF7', '\uFEF8')}
def arabe(mot):
    out = []; i = 0; lie_avant = False
    while i < len(mot):
        c = mot[i]
        if c == ' ': out.append(' '); lie_avant = False; i += 1; continue
        if c == 'ل' and i + 1 < len(mot) and mot[i + 1] in LAM_ALEF:
            out.append(LAM_ALEF[mot[i + 1]][1 if lie_avant else 0]); lie_avant = False; i += 2; continue
        f = FORMES[c]; suiv = i + 1 < len(mot) and mot[i + 1] != ' ' and f[2] is not None
        k = (3 if lie_avant else 2) if suiv else (1 if lie_avant else 0)
        out.append(f[k]); lie_avant = suiv; i += 1
    return ''.join(reversed(out))
W, H = 2048, 384
im = Image.new('RGB', (W, H), (24, 70, 52)); dr = ImageDraw.Draw(im)
dr.rectangle([10, 10, W - 11, H - 11], outline=(212, 180, 96), width=8)
f1 = ImageFont.truetype('C:/Windows/Fonts/georgiab.ttf', 112); f2 = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 125)
t1 = 'CAFÉ AL ANDALOUS'; dr.text((60, H / 2), t1, font=f1, fill=(246, 236, 210), anchor='lm')
t2 = arabe('مقهى الأندلس'); dr.text((W - 60, H / 2 + 6), t2, font=f2, fill=(232, 200, 110), anchor='rm')
im.save(ICI / 'enseigne.png'); print('enseigne.png')

# ---- 3. Blender : enseigne posée, modules + variantes d'angle
B = sorted(glob.glob('C:/Program Files/Blender Foundation/*/blender.exe'))[-1]
for nom in TEINTES:
    s = R / ('assets/zerktouni_ouest/modules_src/angle_bandeaux_%s.glb' % nom); d = R / ('assets/zone24/modules/angle_bandeaux_%s.glb' % nom)
    r = subprocess.run([B, '-b', '--python', str(ICI / 'angle_bandeaux_enseigne.py'), '--', str(s), str(d), str(ICI / 'enseigne.png')], capture_output=True, text=True)
    print(nom, [l for l in r.stdout.splitlines() if 'ECRIT' in l or 'Error' in l])
    for a in ('g', 'd'): shutil.copy2(d, d.with_name('angle_bandeaux_%s_angle_%s.glb' % (nom, a)))
