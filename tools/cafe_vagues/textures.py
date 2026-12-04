"""Textures du café Les Vagues et du bâtiment Tío Paco (2026-11-09), découpées dans les planches de l'utilisateur
agrandies x4 (tools/upscale_x4.py -> ref_cafe_x4.png, ref_tio_x4.png ; coordonnées lues sur les planches 1448 x 1086).
Le logo GTA et le nom de marque « TIO PEPE » de la planche ne sont pas repris (lettres refaites : TÍO PACO).
    python3 tools/cafe_vagues/textures.py"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np
HERE = Path(__file__).resolve().parent; OUT = HERE.parents[1] / 'assets/cafe_vagues'; OUT.mkdir(exist_ok=True)
C = Image.open(HERE / 'ref_cafe_x4.png').convert('RGB'); T = Image.open(HERE / 'ref_tio_x4.png').convert('RGB')
def crop(im, box, size=None, name=None):
    x0, y0, x1, y1 = box; c = im.crop((x0 * 4, y0 * 4, x1 * 4, y1 * 4))
    if size: c = c.resize(size, Image.LANCZOS)
    if name: c.save(OUT / name, quality=92)
    return c
def tuile(im, box, name, size=512):
    """Un échantillon de matière, rendu raccordable (miroir 2 x 2)."""
    c = crop(im, box).resize((size // 2, size // 2), Image.LANCZOS)
    t = Image.new('RGB', (size, size)); t.paste(c, (0, 0)); t.paste(c.transpose(Image.FLIP_LEFT_RIGHT), (size // 2, 0))
    t.paste(c.transpose(Image.FLIP_TOP_BOTTOM), (0, size // 2)); t.paste(c.transpose(Image.ROTATE_180), (size // 2, size // 2))
    t.save(OUT / name, quality=92); return t
# --- café : enseignes (élévation de face, plane) et matières (palette) -----------------------------------------------
crop(C, (99, 554, 386, 593), (1536, 208), 'cafe_enseigne.jpg')            # CAFE LES VAGUES + arabe + vagues
crop(C, (184, 526, 310, 547), (768, 128), 'cafe_union_town.jpg')            # le panneau brun UNION TOWN
crop(C, (937, 119, 971, 154), (256, 256), 'cafe_logo.jpg')                  # le carré bleu aux vagues
tuile(C, (866, 993, 909, 1030), 'cafe_pierre.jpg')
tuile(C, (1095, 993, 1138, 1030), 'cafe_terre_cuite.jpg')
crop(C, (290, 245, 580, 345), (1024, 352), 'cafe_salle.jpg')               # l'intérieur derrière les vitres
# --- Tío Paco : matières, fenêtre, rideau de bois ----------------------------------------------------------------------
tuile(T, (333, 993, 413, 1047), 'tio_dalles.jpg')
crop(T, (650, 184, 838, 287), (1024, 560), 'tio_fenetre.jpg')               # une travée de 3 vitres (reflets de palmiers)
crop(T, (388, 246, 443, 398), (256, 704), 'tio_rideau.jpg')                 # la porte roulante en bois
# les enduits : le crépi du jeu (assets/textures/v2/plaster.jpg) teinté aux couleurs des planches (le glTF n'a pas de
# facteur de couleur sous une texture : il faut l'image teintée)
PL = np.asarray(Image.open(HERE.parents[1] / 'assets/textures/v2/plaster.jpg').convert('RGB'), float)
for name, rgb in (('cafe_stuc', (236, 232, 222)), ('tio_bleu_pale', (204, 214, 228)), ('tio_beige', (212, 182, 124)),
                  ('tio_gris', (66, 68, 72))):
    t = PL / PL.mean((0, 1)) * np.array(rgb)
    if name == 'tio_gris': t = (PL / PL.mean((0, 1)) - 1) * 1.8 * np.array(rgb) + np.array(rgb)
    Image.fromarray(np.clip(t, 0, 255).astype(np.uint8)).save(OUT / (name + '.jpg'), quality=92)
# les lettres « TÍO PACO » (rouge, contour sombre), sur fond transparent
F = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 210)
im = Image.new('RGBA', (1600, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
d.text((800, 150), 'TÍO PACO', font=F, anchor='mm', fill=(150, 28, 24, 255), stroke_width=9, stroke_fill=(40, 12, 10, 255))
im.save(OUT / 'tio_lettres.png')
print('écrit', sorted(p.name for p in OUT.iterdir()))
