"""Generate a master 14-building catalogue contact sheet:
Old 3D render (catalogue) | New 3D Hero render | New 3D Front render for all 14 rebuilt buildings."""
import struct, json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r'C:\dev\game\gemini_results\immeubles_refaits')
CAT_IMG = Path(r'C:\dev\game\comparaisons\catalogue_immeubles_20261127\img')

ITEMS = [
    ('B07', 'barre_blanche'),
    ('B08', 'beige_climatiseurs'),
    ('B11', 'blanc_courbe'),
    ('B12', 'blanc_palmiers'),
    ('B14', 'boulevard_jaune'),
    ('B23', 'mixte_bleu'),
    ('B24', 'moderniste_bas'),
    ('B25', 'ocre_paraboles'),
    ('B26', 'oriels'),
    ('B27', 'pluriel'),
    ('B28', 'quatre_couleurs'),
    ('B29', 'rangee_pastel'),
    ('B30', 'residence_beige_angle'),
    ('B31', 'saham'),
]


def glb_stats(p):
    d = p.read_bytes()
    jlen = struct.unpack('<I', d[12:16])[0]
    g = json.loads(d[20:20 + jlen])
    tris = sum(g['accessors'][pr['indices']]['count'] // 3
               for m in g.get('meshes', []) for pr in m.get('primitives', []) if 'indices' in pr)
    return len(d) / 1024.0, tris


def main():
    try:
        font = ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf', 20)
        font_sm = ImageFont.truetype('C:/Windows/Fonts/arial.ttf', 16)
    except Exception:
        font = font_sm = ImageFont.load_default()

    # 2 columns x 7 rows; each cell shows: [Ref photo | Old 3D | New 3D Hero]
    tw, th = 310, 260
    cell_w = tw * 3 + 12
    cell_h = th + 42
    pad = 16
    W = cell_w * 2 + pad * 3
    H = cell_h * 7 + pad * 8 + 50
    canvas = Image.new('RGB', (W, H), (20, 22, 26))
    dr = ImageDraw.Draw(canvas)
    dr.text((pad, 12), 'CATALOGUE DES 14 IMMEUBLES REFAITS — TEXTURES PHOTO HD  (Reference  |  Ancien 3D  |  Nouveau 3D)',
            fill=(240, 244, 248), font=font)

    for idx, (code, cle) in enumerate(ITEMS):
        col = idx % 2
        row = idx // 2
        x0 = pad + col * (cell_w + pad)
        y0 = 54 + pad + row * (cell_h + pad)
        kb, tris = glb_stats(ROOT / 'glbs_photo' / f'{cle}.glb')
        dr.rectangle([x0, y0, x0 + cell_w, y0 + 34], fill=(34, 38, 46))
        dr.text((x0 + 10, y0 + 6), f'{code} {cle}   —   {tris:,} tri  |  {kb:.0f} Ko', fill=(125, 238, 170), font=font_sm)

        imgs = [
            CAT_IMG / f'{cle}_p.jpg',
            CAT_IMG / f'{cle}_r.jpg',
            ROOT / 'rendus_photo' / f'{cle}_hero.png',
        ]
        for k, ip in enumerate(imgs):
            im = Image.open(ip).convert('RGB')
            im.thumbnail((tw, th), Image.LANCZOS)
            bg = Image.new('RGB', (tw, th), (242, 242, 242))
            bg.paste(im, ((tw - im.width) // 2, (th - im.height) // 2))
            canvas.paste(bg, (x0 + k * (tw + 6), y0 + 36))

    out = ROOT / 'planche_catalogue_14_immeubles.jpg'
    canvas.save(out, quality=88)
    print(f'SAVED MASTER SHEET: {out} ({canvas.size})')


if __name__ == '__main__':
    main()
