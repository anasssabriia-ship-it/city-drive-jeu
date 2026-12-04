"""Twin Center affiné (2026-12-03, l'utilisateur : « refine le twin center » + photo des deux tours, « à la place de inwi
tu mets ibwi »). Découpe la face avant de chaque tour dans la photo (assets/twin_center_affine/reference.png), agrandit x3
(Lanczos + accentuation), remplace le logo du bandeau violet par « ibwi » (même violet, lettres blanches arrondies).
    python tools/twin_center_affine/textures.py  -> assets/twin_center_affine/tour_g.jpg, tour_d.jpg"""
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
D = 'C:/dev/game/assets/twin_center_affine/'
ref = Image.open(D + 'reference.png').convert('RGB')
def face(box):
    im = ref.crop(box); w, h = im.size
    im = im.resize((w * 3, h * 3), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=2, percent=80, threshold=2))
    return im
g = face((80, 117, 444, 1434)); g.resize((1024, 4096), Image.LANCZOS).save(D + 'tour_g.jpg', quality=90)
d = face((628, 117, 1008, 1434))
# bandeau : y 117..175 de la photo -> 0..174 à x3 ; on repeint le violet et on écrit « ibwi »
a = np.asarray(d).copy(); H_b = 168
bande = a[6:H_b - 6, 10:-10].reshape(-1, 3); violet = np.median(bande[(bande[:, 2] > bande[:, 1] + 40)], 0).astype(np.uint8)
a[0:H_b, :] = violet
# léger dégradé vertical comme sur la photo (haut un peu plus clair)
for y in range(H_b): a[y, :] = np.clip(violet.astype(int) + int(10 * (1 - y / H_b)) - 5, 0, 255)
d = Image.fromarray(a); dr = ImageDraw.Draw(d)
# lettres en traits arrondis, comme le logo d'origine (ı sans point, arches pleines) : tampons de disques le long des tracés
import math
R = 15; Y0, Y1 = 50, 122                 # haut / bas de la hauteur d'x ; la hampe du b monte plus haut
def trait(pts):
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n + 1):
            x = x0 + (x1 - x0) * k / n; y = y0 + (y1 - y0) * k / n
            dr.ellipse((x - R, y - R, x + R, y + R), fill=(238, 236, 242))
def arc(cx, cy, r, a0, a1, n=40):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * t / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * t / n))) for t in range(n + 1)]
L_U = 34                                  # rayon d'une boucle
def u(x0):                                # creux en U entre x0 et x0 + 2 L_U
    return [(x0 + L_U + L_U * math.cos(math.radians(a)), Y1 - L_U + L_U * math.sin(math.radians(a))) for a in range(180, -1, -4)]
lettres = [('i', 0), ('b', 2 * L_U), ('w', 4 * L_U), ('i', 0)]
esp = 62; total = sum(l for _, l in lettres) + esp * (len(lettres) - 1)
x = (d.size[0] - total) / 2
for c, l in lettres:
    if c == 'i': trait([(x, Y0), (x, Y1)])
    elif c == 'b':
        trait([(x, Y0 - 30), (x, Y1)])                                          # hampe
        trait(arc(x + L_U, Y1 - L_U - 2, L_U + 2, 0, 360, 80))                  # panse ronde
    elif c == 'w':
        trait([(x, Y0), (x, Y1 - L_U)]); trait(u(x)); trait([(x + 2 * L_U, Y1 - L_U), (x + 2 * L_U, Y0 + 12)])
        trait(u(x + 2 * L_U)); trait([(x + 4 * L_U, Y1 - L_U), (x + 4 * L_U, Y0)])
    x += l + esp
d.resize((1024, 4096), Image.LANCZOS).save(D + 'tour_d.jpg', quality=90)
d.crop((0, 0, d.size[0], 400)).save(D + 'apercu_bandeau.png')
print('violet', violet)
