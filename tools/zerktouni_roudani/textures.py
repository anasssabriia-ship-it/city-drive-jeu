"""Textures procédurales répétables de la jardinière du Bd Zerktouni (2026-12-04, d'après la planche de l'utilisateur
Pictures/1be5353a-....png : paillis brun-rouge, arbustes à petites feuilles vert vif, arbres taillés en boule) :
paillis (1 m), feuillage (1 m) + normales, écorce. Sortie assets/zerktouni_roudani/textures/.
    python tools/zerktouni_roudani/textures.py"""
import numpy as np, math, random
from PIL import Image, ImageDraw, ImageFilter
D = 'C:/dev/game/assets/zerktouni_roudani/textures/'; N = 1024; rng = random.Random(4)
def tuile(fn):
    """dessine sur 3x3 puis garde le centre : raccord parfait"""
    big = Image.new('RGB', (3 * N, 3 * N)); fn(big); return big.crop((N, N, 2 * N, 2 * N))
def normales(img, force=3.0):
    h = np.asarray(img.convert('L'), float) / 255.0
    gx = np.roll(h, -1, 1) - np.roll(h, 1, 1); gy = np.roll(h, -1, 0) - np.roll(h, 1, 0)
    n = np.dstack([-gx * force, gy * force, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return Image.fromarray(((n * 0.5 + 0.5) * 255).astype(np.uint8))
# paillis : copeaux d'écorce brun-rouge
def paillis(big):
    d = ImageDraw.Draw(big); d.rectangle((0, 0, 3 * N, 3 * N), fill=(78, 38, 22))
    for _ in range(26000):
        x, y = rng.uniform(N - 40, 2 * N + 40), rng.uniform(N - 40, 2 * N + 40); L = rng.uniform(8, 30); w = rng.uniform(3, 9); a = rng.uniform(0, math.pi)
        c = rng.choice([(122, 58, 30), (140, 70, 38), (98, 46, 26), (160, 86, 48), (70, 34, 20), (118, 66, 40)])
        k = rng.uniform(0.8, 1.15); c = tuple(int(min(255, v * k)) for v in c)
        p = [(x + math.cos(a) * L / 2 - math.sin(a) * w / 2, y + math.sin(a) * L / 2 + math.cos(a) * w / 2),
             (x - math.cos(a) * L / 2 - math.sin(a) * w / 2, y - math.sin(a) * L / 2 + math.cos(a) * w / 2),
             (x - math.cos(a) * L / 2 + math.sin(a) * w / 2, y - math.sin(a) * L / 2 - math.cos(a) * w / 2),
             (x + math.cos(a) * L / 2 + math.sin(a) * w / 2, y + math.sin(a) * L / 2 - math.cos(a) * w / 2)]
        for dx in (-N, 0, N):
            for dy in (-N, 0, N): d.polygon([(px + dx, py + dy) for px, py in p], fill=c)
p = tuile(paillis).filter(ImageFilter.GaussianBlur(0.6)); p.save(D + 'paillis.jpg', quality=90); normales(p, 2.0).save(D + 'paillis_n.jpg', quality=92)
# feuillage : petites feuilles ovales vert vif sur fond sombre (buis / pittosporum), éclairage du dessus
def feuillage(big):
    d = ImageDraw.Draw(big); d.rectangle((0, 0, 3 * N, 3 * N), fill=(18, 42, 12))
    for passe, (nb, tl, lum) in enumerate(((9000, (14, 26), 0.55), (11000, (12, 22), 0.8), (9000, (10, 20), 1.05))):
        for _ in range(nb):
            x, y = rng.uniform(N - 30, 2 * N + 30), rng.uniform(N - 30, 2 * N + 30); L = rng.uniform(*tl); w = L * rng.uniform(0.45, 0.6); a = rng.uniform(0, 2 * math.pi)
            base = rng.choice([(64, 128, 34), (82, 150, 40), (52, 112, 30), (96, 160, 52), (70, 140, 26)])
            k = lum * rng.uniform(0.8, 1.2); c = tuple(int(min(255, v * k)) for v in base)
            pts = [(x + math.cos(a) * L / 2 * math.cos(t) - math.sin(a) * w / 2 * math.sin(t), y + math.sin(a) * L / 2 * math.cos(t) + math.cos(a) * w / 2 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 9)]
            for dx in (-N, 0, N):
                for dy in (-N, 0, N): d.polygon([(px + dx, py + dy) for px, py in pts], fill=c)
            if passe == 2 and rng.random() < 0.5:                                    # nervure / reflet
                for dx in (-N, 0, N):
                    for dy in (-N, 0, N): d.line([(x - math.cos(a) * L / 3 + dx, y - math.sin(a) * L / 3 + dy), (x + math.cos(a) * L / 3 + dx, y + math.sin(a) * L / 3 + dy)], fill=tuple(min(255, int(v * 1.25)) for v in c), width=1)
f = tuile(feuillage); f.save(D + 'feuillage.jpg', quality=90); normales(f, 4.0).save(D + 'feuillage_n.jpg', quality=92)
# écorce claire (tronc des arbres taillés) : stries verticales
def ecorce(big):
    d = ImageDraw.Draw(big); d.rectangle((0, 0, 3 * N, 3 * N), fill=(150, 138, 116))
    for _ in range(5000):
        x = rng.uniform(N - 20, 2 * N + 20); y = rng.uniform(N - 60, 2 * N + 60); L = rng.uniform(30, 140); c = rng.choice([(120, 108, 88), (176, 164, 140), (136, 122, 100), (100, 90, 74)])
        for dx in (-N, 0, N):
            for dy in (-N, 0, N): d.line([(x + dx, y + dy), (x + rng.uniform(-4, 4) + dx, y + L + dy)], fill=c, width=rng.choice([1, 2, 3]))
e = tuile(ecorce).filter(ImageFilter.GaussianBlur(0.8)); e.save(D + 'ecorce.jpg', quality=90); normales(e, 2.0).save(D + 'ecorce_n.jpg', quality=92)
# béton de la bordure : texture du trottoir gris (pack UE5 de l'utilisateur) réduite
Image.open('C:/dev/game/assets/trottoir_gris_ue5/Textures/T_Trottoir_Beton_BaseColor.png').convert('RGB').resize((1024, 1024), Image.LANCZOS).save(D + 'beton.jpg', quality=90)
Image.open('C:/dev/game/assets/trottoir_gris_ue5/Textures/T_Trottoir_Beton_Normal.png').convert('RGB').resize((1024, 1024), Image.LANCZOS).save(D + 'beton_n.jpg', quality=92)
P = Image.new('RGB', (2048, 512)); [P.paste(Image.open(D + n + '.jpg').resize((512, 512)), (i * 512, 0)) for i, n in enumerate(('paillis', 'feuillage', 'ecorce', 'beton'))]
P.save('C:/dev/game/comparaisons/zerktouni_roudani_20261204/textures_jardiniere.jpg', quality=88); print('ok')
