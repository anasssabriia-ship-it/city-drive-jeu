# (2026-12-01) planches avant / après de l'étape personnage -> comparaisons/personnage_20261201/planche_*.jpg
#   python tools/personnage/planche.py [prefixe]
import sys, glob, os
from PIL import Image, ImageDraw, ImageFont
R = r'C:\dev\game\comparaisons\personnage_20261201'
PRE = sys.argv[1] if len(sys.argv) > 1 else ''
try: F = ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf', 22); F2 = ImageFont.truetype(r'C:\Windows\Fonts\arialbd.ttf', 30)
except Exception: F = F2 = ImageFont.load_default()
def img(cas, nom, crop=None, taille=(640, 360)):
    f = glob.glob(os.path.join(R, PRE + cas, '*_' + nom + '.png'))
    if not f: im = Image.new('RGB', taille, (40, 0, 0)); ImageDraw.Draw(im).text((10, 10), 'absent : ' + cas + ' ' + nom, font=F, fill=(255, 255, 255)); return im
    im = Image.open(f[0]).convert('RGB')
    if crop: W, H = im.size; im = im.crop((int(crop[0] * W), int(crop[1] * H), int(crop[2] * W), int(crop[3] * H)))
    return im.resize(taille, Image.LANCZOS)
def planche(nom, titre, lignes, taille, colonnes):
    w, h = taille; marge = 70
    P = Image.new('RGB', (w * len(colonnes), marge + (h + 34) * len(lignes)), (18, 18, 20))
    d = ImageDraw.Draw(P); d.text((12, 14), titre, font=F2, fill=(255, 214, 120))
    for i, (etiq, cellules) in enumerate(lignes):
        y = marge + i * (h + 34)
        for j, (cas, shot, crop) in enumerate(cellules):
            P.paste(img(cas, shot, crop, taille), (j * w, y + 30))
            avant = cas.startswith('avant')
            d.text((j * w + 8, y + 4), ('AVANT  ' if avant else 'APRÈS  ') + etiq + '  ' + shot, font=F, fill=(120, 170, 255) if avant else (140, 230, 140))
    P.save(os.path.join(R, PRE + nom), quality=88); print(nom, P.size)
VIS = (0.28, 0.0, 0.72, 0.85); VIS34 = (0.40, 0.0, 0.84, 0.85)
planche('planche_1_visage.jpg', 'Personnage : visage (gauche avant, droite après) - soleil 16h, ombre 16h, nuit 21h30',
        [(c, [('avant_' + c, 'visage_face', VIS), ('apres_' + c, 'visage_face', VIS), ('avant_' + c, 'visage_34', VIS34), ('apres_' + c, 'visage_34', VIS34)])
         for c in ('16h_soleil', '16h_ombre', 'nuit')], (470, 470), [0, 1, 2, 3])
CORPS = (0.25, 0.0, 0.75, 1.0)
planche('planche_2_repos.jpg', 'Personnage : repos (idle) - 3 instants et profil, avant / après',
        [(c, [('avant_' + c, s, CORPS), ('apres_' + c, s, CORPS)]) for c in ('16h_soleil',) for s in ()] +
        [('16h ' + s, [('avant_16h_soleil', s, CORPS), ('apres_16h_soleil', s, CORPS)]) for s in ('repos_1', 'repos_3', 'repos_profil')] +
        [('ombre repos_2', [('avant_16h_ombre', 'repos_2', CORPS), ('apres_16h_ombre', 'repos_2', CORPS)])], (480, 540), [0, 1])
planche('planche_3_marche_course.jpg', 'Personnage : Z = marche (avant : trot GASP), Maj = course - avant / après',
        [('16h ' + s, [('avant_16h_soleil', s, None), ('apres_16h_soleil', s, None)]) for s in ('marche_1', 'marche_3', 'course_2')], (800, 450), [0, 1])
planche('planche_4_mur.jpg', 'Personnage : course contre un mur, puis arrêt près du mur - avant / après',
        [('16h ' + s, [('avant_16h_soleil', s, None), ('apres_16h_soleil', s, None)]) for s in ('mur_course_1', 'mur_course_2', 'mur_arret')] +
        [('ombre ' + s, [('avant_16h_ombre', s, None), ('apres_16h_ombre', s, None)]) for s in ('mur_course_2',)], (800, 450), [0, 1])
