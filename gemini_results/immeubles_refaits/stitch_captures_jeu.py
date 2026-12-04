"""Assemble les 6 captures en jeu (captures_jeu/*.jpg) en une planche de controle 3x2."""
from pathlib import Path
from PIL import Image, ImageDraw

BASE = Path(r'C:\dev\game\gemini_results\immeubles_refaits')
CAPS = sorted((BASE / 'captures_jeu').glob('*.jpg'))
assert CAPS, 'Aucune capture trouvee dans captures_jeu/'

TW, TH = 960, 540
PAD, HDR, BAR = 16, 48, 30
cols = 2
rows = (len(CAPS) + cols - 1) // cols
canvas = Image.new('RGB', (cols * TW + (cols + 1) * PAD, HDR + rows * (TH + BAR + PAD) + PAD), (22, 24, 28))
draw = ImageDraw.Draw(canvas)
draw.text((PAD, 14), f'CONTROLE EN JEU (Casa.exe) — 4 IMMEUBLES REMPLACES DANS BOURGOGNE 4 (49 INSTANCES v5)', fill=(245, 245, 245))

for idx, p in enumerate(CAPS):
    r, c = divmod(idx, cols)
    x = PAD + c * (TW + PAD)
    y = HDR + r * (TH + BAR + PAD)
    im = Image.open(p).convert('RGB').resize((TW, TH), Image.LANCZOS)
    canvas.paste(im, (x, y + BAR))
    draw.rectangle((x, y, x + TW, y + BAR), fill=(36, 40, 48))
    draw.text((x + 10, y + 8), p.stem, fill=(130, 235, 165))

out = BASE / 'planche_captures_jeu_bourgogne4.jpg'
canvas.save(out, quality=92)
print('SAVED', out, canvas.size)
