# planche de captures : python planche.py <dossier> <sortie.jpg> [premier] [nombre] [colonnes] [crop x0,y0,x1,y1 en fractions]
import sys, glob
from PIL import Image
d, out = sys.argv[1], sys.argv[2]
a = int(sys.argv[3]) if len(sys.argv) > 3 else 0; n = int(sys.argv[4]) if len(sys.argv) > 4 else 30
c = int(sys.argv[5]) if len(sys.argv) > 5 else 5
cr = [float(x) for x in sys.argv[6].split(',')] if len(sys.argv) > 6 else [0, 0, 1, 1]
fs = sorted(glob.glob(d + '/ScreenShot*.png'))[a:a + n]
ims = []
for f in fs:
    im = Image.open(f).convert('RGB'); w, h = im.size
    im = im.crop((int(cr[0] * w), int(cr[1] * h), int(cr[2] * w), int(cr[3] * h)))
    ims.append(im.resize((480, int(480 * im.size[1] / im.size[0]))))
W, H = ims[0].size; r = (len(ims) + c - 1) // c
o = Image.new('RGB', (W * c, H * r), 'white')
for i, im in enumerate(ims): o.paste(im, ((i % c) * W, (i // c) * H))
o.save(out, quality=88); print(len(ims), 'images ->', out)
