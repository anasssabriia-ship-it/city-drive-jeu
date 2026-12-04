# planche des gros plans du maillot : python planche_gp.py <prefixe> <sortie.jpg>
import sys, glob
from PIL import Image, ImageDraw
fs = sorted(glob.glob(sys.argv[1] + '_*.png'))
ims = [Image.open(f).convert('RGB') for f in fs]; W, H = ims[0].size
o = Image.new('RGB', (W * 3, H * ((len(ims) + 2) // 3)), 'white'); d = ImageDraw.Draw(o)
for i, (f, im) in enumerate(zip(fs, ims)):
    o.paste(im, ((i % 3) * W, (i // 3) * H)); d.text(((i % 3) * W + 8, (i // 3) * H + 8), f.split('_')[-1][:-4], fill='black')
o.save(sys.argv[2], quality=90); print(len(ims), '->', sys.argv[2])
