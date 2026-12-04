"""Voiture légère : lance la reconstruction d'une voiture (build.py dans Blender), la compresse (quantize.py) et
ajuste le budget de triangles jusqu'à tenir sous la taille voulue (1 Mo par défaut). Voir README.md.

    python3 tools/voiture_legere/voiture_legere.py tools/voiture_legere/voitures/<voiture>.json [--vues]

--vues : planche avant/après (Blender) dans comparaisons/voiture_legere/<nom>/.
"""
import json, os, subprocess, sys, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
cfg_path = os.path.abspath(sys.argv[1])
cfg = json.load(open(cfg_path))
name = cfg.get('name') or os.path.splitext(os.path.basename(cfg['out']))[0]
out = os.path.join(ROOT, cfg['out'])
limit = int(cfg.get('max_bytes', 1_000_000))
budget = int(cfg.get('budget', 22000 if cfg.get('lods') else 40000))  # with levels of detail, LOD0 aims at 15-25 000
tex = 1.0  # scale of a kept paint texture: halved instead of going under MIN_BUDGET triangles
MIN_BUDGET = int(cfg.get('min_budget', int(budget * 0.62)))  # 25 000 for 40 000
tmp = out + '.tmp.glb'
best = out + '.best.glb'


def build(budget, tex):
    env = dict(os.environ, VL_BUDGET=str(budget), VL_TEX=str(tex))
    r = subprocess.run(['blender', '-b', '--python', os.path.join(HERE, 'build.py'), '--', cfg_path, tmp], env=env,
                       capture_output=True, text=True)
    print('\n'.join(l for l in r.stdout.splitlines() if l.startswith('[vl]') or 'Error' in l or 'Traceback' in l))
    if r.returncode or not os.path.exists(tmp):
        print(r.stdout[-3000:], r.stderr[-3000:])
        sys.exit('build failed')
    subprocess.run([sys.executable, os.path.join(HERE, 'quantize.py'), tmp, tmp], check=True, capture_output=True)
    size = os.path.getsize(tmp)
    print(f'budget {budget} (texture {tex}) -> {size} octets')
    return size


# 1. the starting budget; 2. too big: the paint texture halved first if the triangles would run short; 3. bisection
#    on the budget between what fits and what does not, until they are 1 500 triangles apart (as close to 1 MB as
#    possible: one step of the old rule fell from 40 000 to 18 500 triangles for the grand taxi)
size = build(budget, tex)
fit, over = (budget, None) if size <= limit else (None, budget)
if fit:
    shutil.copy(tmp, best)
else:
    guess = int(budget * (limit / size) ** 3 * 0.95)
    if guess < MIN_BUDGET and tex > 0.5:
        tex /= 2
        print('texture de peinture ->', tex)
        size = build(budget, tex)
        if size <= limit:
            fit = budget
            shutil.copy(tmp, best)
    lo = 3000
    while not fit or (over and over - fit > 1500):
        b = (fit + over) // 2 if fit else max(lo, int(over * (limit / size) ** 2 * 0.95))
        size = build(b, tex)
        if size <= limit:
            fit = b
            shutil.copy(tmp, best)
        else:
            over = b
            if b <= lo:
                sys.exit('still too big')
budget = fit
os.replace(best, tmp)
size = os.path.getsize(tmp)
shutil.move(tmp, out)
print('OK', out, size, 'octets, budget', budget)
if '--vues' in sys.argv:
    d = os.path.join(ROOT, 'comparaisons', 'voiture_legere', name)
    for glb, p in ((os.path.join(ROOT, cfg['src']), 'avant'), (out, 'apres')):
        subprocess.run(['blender', '-b', '--python', os.path.join(HERE, 'render.py'), '--', glb, d, p], capture_output=True)
    from PIL import Image, ImageDraw
    views = ['avant34', 'arriere34', 'cote', 'roue']
    sheet = Image.new('RGB', (1600, 450 * 4))
    dr = ImageDraw.Draw(sheet)
    for i, v in enumerate(views):
        for k, p in enumerate(('avant', 'apres')):
            sheet.paste(Image.open(os.path.join(d, f'{p}_{v}.png')).convert('RGB'), (k * 800, i * 450))
            dr.text((k * 800 + 10, i * 450 + 10), ('ORIGINALE ' if k == 0 else 'LEGERE ') + v, fill='yellow')
    sheet.save(os.path.join(d, 'planche.jpg'), quality=88)
    print('planche', os.path.join(d, 'planche.jpg'))
    if cfg.get('lods'):  # the four levels side by side, same 3/4 front and 3/4 rear views
        for lv in range(4):
            subprocess.run(['blender', '-b', '--python', os.path.join(HERE, 'render.py'), '--', out, d, f'lod{lv}'],
                           capture_output=True, env=dict(os.environ, VL_LOD=str(lv)))
        sheet = Image.new('RGB', (1600, 450))
        dr = ImageDraw.Draw(sheet)
        for lv in range(4):
            for k, v in enumerate(('avant34', 'arriere34')):
                im = Image.open(os.path.join(d, f'lod{lv}_{v}.png')).convert('RGB').crop((160, 60, 640, 390)).resize((400, 225))
                sheet.paste(im, (lv * 400, k * 225))
            dr.text((lv * 400 + 8, 8), f'LOD{lv}', fill='yellow')
        sheet.save(os.path.join(d, 'lods.jpg'), quality=88)
        print('lods', os.path.join(d, 'lods.jpg'))
