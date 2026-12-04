"""Texture procédurale de feuillage dense (massifs) — tuilable, 512 px."""
import sys, math, random
from PIL import Image, ImageDraw, ImageFilter
random.seed(3)
N = 512
im = Image.new('RGB', (N, N), (28, 42, 18))
d = ImageDraw.Draw(im)
pal = [(46, 70, 26), (62, 88, 34), (78, 104, 40), (38, 58, 22), (92, 118, 52), (54, 80, 38), (104, 126, 58)]
for k in range(5200):
    x, y = random.uniform(0, N), random.uniform(0, N)
    L = random.uniform(9, 22); W = L * random.uniform(.3, .45); a = random.uniform(0, math.pi)
    c = pal[random.randrange(len(pal))]
    sh = random.uniform(.75, 1.15); c = tuple(int(min(255, v * sh)) for v in c)
    pts = []
    for t in range(12):
        th = 2 * math.pi * t / 12
        px, py = L * math.cos(th), W * math.sin(th) * (1 - .4 * math.cos(th))
        pts.append((px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)))
    for ox in (-N, 0, N):
        for oy in (-N, 0, N):
            if -30 < x + ox < N + 30 and -30 < y + oy < N + 30:
                d.polygon([(x + ox + p[0], y + oy + p[1]) for p in pts], fill=c)
im = im.filter(ImageFilter.GaussianBlur(.6))
im.save(sys.argv[1], quality=90)
