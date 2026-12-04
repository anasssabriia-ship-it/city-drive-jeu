# Planches contact du tour des bâtiments : 12 captures par image (4 x 3), nom sous chaque vignette.
import glob, os, sys
from PIL import Image, ImageDraw
D = sys.argv[1]
fichiers = sorted(f for f in glob.glob(os.path.join(D, '*.png')) if not os.path.basename(f).startswith('planche'))
L, H, C, R = 480, 270, 4, 3
for k in range(0, len(fichiers), C * R):
    pl = Image.new('RGB', (C * L, R * (H + 18)), 'white'); d = ImageDraw.Draw(pl)
    for i, f in enumerate(fichiers[k:k + C * R]):
        x, y = (i % C) * L, (i // C) * (H + 18)
        pl.paste(Image.open(f).convert('RGB').resize((L, H)), (x, y))
        d.text((x + 4, y + H + 3), os.path.basename(f)[:-4], fill='black')
    pl.save(os.path.join(D, 'planche_%02d.jpg' % (k // (C * R))), quality=85)
print((len(fichiers) + C * R - 1) // (C * R), 'planches pour', len(fichiers), 'captures')
