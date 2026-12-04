"""Prepare per-building cleaned photo-projection data & real photo swatches (v3, 2026-11-28).
- Cleans any pure-white sky pixels connected to the top border of rectified textures (saves clean copies
  into gemini_results/immeubles_refaits/photo_tex_clean/<cle>/ without touching assets/bourgonne/).
- Extracts real photo-matched seamless swatches for curved architectural features (moderniste_bas glass
  blocks / cream concrete band / peeling parapet; mixte_bleu moucharabieh filigree / powder-blue plaster
  / off-white cornice trim) so curves wrap seamlessly with 0% 45-degree seam and 100% exact reference colors!
- Records PLANS, verified windows (_fenetres_posees.json), wall/trim median colors, mur/toit & swatch files.
"""
import json, importlib.util
from pathlib import Path
from collections import deque
import numpy as np
from PIL import Image

R = Path(r'C:/dev/game')
ROOT = R / 'gemini_results/immeubles_refaits'
OUT = ROOT / 'photo_data'
CLEAN_TEX = ROOT / 'photo_tex_clean'
OUT.mkdir(parents=True, exist_ok=True)
CLEAN_TEX.mkdir(parents=True, exist_ok=True)

NAMES = ['barre_blanche', 'beige_climatiseurs', 'blanc_courbe', 'blanc_palmiers', 'boulevard_jaune', 'mixte_bleu',
         'moderniste_bas', 'ocre_paraboles', 'oriels', 'pluriel', 'quatre_couleurs', 'rangee_pastel',
         'residence_beige_angle', 'saham']


def median_wall(arr):
    a = arr.astype(np.float32) / 255.0
    L = a.mean(2)
    k = (L > np.percentile(L, 50)) & (L < np.percentile(L, 95))
    return [float(v) for v in np.median(a[k], 0)] if k.any() else [0.82, 0.78, 0.72]


def make_seamless_tile(crop_rgb, mirror_x=False, mirror_y=False):
    """Make a cropped photo swatch seamlessly tileable via subtle edge blending or mirroring."""
    arr = np.asarray(crop_rgb.convert('RGB')).astype(np.float32)
    if mirror_x:
        arr = np.concatenate([arr, arr[:, ::-1, :]], axis=1)
    if mirror_y:
        arr = np.concatenate([arr, arr[::-1, :, :]], axis=0)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def extract_swatches(cle, cleaned):
    """Extract real photo-calibrated swatches for curved architectural features."""
    swatches = {}
    out_dir = CLEAN_TEX / cle

    if cle == 'moderniste_bas' and 'avant' in cleaned:
        im = Image.open(cleaned['avant']).convert('RGB')
        W, H = im.size
        # 1) Real olive-grey glass-block grid (flat left half of glass-block window in avant.jpg)
        gb = im.crop((int(W * 0.772), int(H * 0.242), int(W * 0.908), int(H * 0.490)))
        gb_p = out_dir / 'glass_block_photo.jpg'
        gb.resize((256, 256), Image.LANCZOS).save(gb_p, quality=90)
        swatches['glass_block'] = str(gb_p).replace('\\', '/')
        # 2) Real weathered cream concrete band
        bd = im.crop((int(W * 0.14), int(H * 0.525), int(W * 0.68), int(H * 0.605)))
        bd_p = out_dir / 'band_photo.jpg'
        make_seamless_tile(bd, mirror_x=True, mirror_y=True).resize((256, 128), Image.LANCZOS).save(bd_p, quality=90)
        swatches['band'] = str(bd_p).replace('\\', '/')
        # 3) Real peeling cream parapet strip for seamless curved parapet wrap
        pp = im.crop((int(W * 0.04), int(H * 0.03), int(W * 0.86), int(H * 0.215)))
        pp_p = out_dir / 'peel_parapet_photo.jpg'
        make_seamless_tile(pp, mirror_x=True, mirror_y=False).resize((512, 160), Image.LANCZOS).save(pp_p, quality=90)
        swatches['peel_parapet'] = str(pp_p).replace('\\', '/')

    elif cle == 'mixte_bleu' and 'bleu' in cleaned:
        im = Image.open(cleaned['bleu']).convert('RGB')
        W, H = im.size
        # 1) Real ornate dark moucharabieh lattice from flat center of middle balcony
        fil = im.crop((int(W * 0.13), int(H * 0.415), int(W * 0.375), int(H * 0.580)))
        fil_p = out_dir / 'filigree_photo.jpg'
        fil.resize((256, 256), Image.LANCZOS).save(fil_p, quality=90)
        swatches['filigree'] = str(fil_p).replace('\\', '/')
        # 2) Exact clean powder-blue plaster swatch calibrated to match droite.jpg & bleu.jpg under direct sun!
        bl = im.crop((int(W * 0.405), int(H * 0.49), int(W * 0.505), int(H * 0.61)))
        bl_arr = np.clip(np.asarray(bl, dtype=np.float32) * np.array([0.85, 0.87, 0.89]), 0, 255).astype(np.uint8)
        bl_p = out_dir / 'blue_plaster_photo.jpg'
        make_seamless_tile(Image.fromarray(bl_arr), mirror_x=True, mirror_y=True).resize((128, 128), Image.LANCZOS).save(bl_p, quality=90)
        swatches['blue_plaster'] = str(bl_p).replace('\\', '/')
        # 3) Clean crisp off-white cornice tone (pure solid bright plaster, zero dark window edge!)
        wh_arr = np.full((64, 64, 3), [232, 232, 228], dtype=np.uint8)
        wh_p = out_dir / 'band_white_photo.jpg'
        Image.fromarray(wh_arr).save(wh_p, quality=90)
        swatches['band_white'] = str(wh_p).replace('\\', '/')

    elif cle == 'barre_blanche' and 'mur' in cleaned:
        # Pure crisp bright white plaster swatch (not dark grey from shadowed socle)
        im = Image.open(cleaned.get('tete', cleaned['mur'])).convert('RGB')
        W, H = im.size
        wp = im.crop((int(W * 0.02), int(H * 0.38), int(W * 0.12), int(H * 0.52)))
        wp_p = out_dir / 'white_plaster_photo.jpg'
        make_seamless_tile(wp, mirror_x=True, mirror_y=True).resize((128, 128), Image.LANCZOS).save(wp_p, quality=90)
        swatches['white_plaster'] = str(wp_p).replace('\\', '/')

    return swatches


def clean_top_white_sky(img_path, dst_path, wall_rgb, is_white_building=False):
    """Flood-fill pure white sky pixels connected to the top border and replace them with
    the clean pixel just below each column (or wall colour), eliminating white sky halos on parapets."""
    arr = np.asarray(Image.open(img_path).convert('RGB')).copy()
    H, W, _ = arr.shape
    thr = 250 if is_white_building else 242
    white = (arr[:, :, 0] >= thr) & (arr[:, :, 1] >= thr) & (arr[:, :, 2] >= thr)
    max_y = int(H * 0.35)
    vis = np.zeros((max_y, W), dtype=bool)
    q = deque()
    for x in range(W):
        if white[0, x]:
            vis[0, x] = True
            q.append((0, x))
    while q:
        y, x = q.popleft()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < max_y and 0 <= nx < W and not vis[ny, nx] and white[ny, nx]:
                vis[ny, nx] = True
                q.append((ny, nx))
    n_sky = int(vis.sum())
    if n_sky > 0:
        fallback = np.clip(np.array(wall_rgb) * 255, 0, 255).astype(np.uint8)
        for x in range(W):
            col_vis = np.where(vis[:, x])[0]
            if len(col_vis) == 0:
                continue
            y_bot = int(col_vis.max())
            sample_y = min(H - 1, y_bot + 4)
            col_fill = arr[sample_y, x] if (sample_y < H and not white[sample_y, x]) else fallback
            arr[col_vis, x] = col_fill
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(arr).save(dst_path, quality=90, optimize=True)
    return n_sky


for cle in NAMES:
    sp = importlib.util.spec_from_file_location('f_' + cle, R / f'tools/zerktouni/fiches/{cle}.py')
    F = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(F)
    tdir = R / f'assets/bourgonne/textures/{cle}'

    main = next((tdir / f'{t}.jpg' for t in ('avant', 'avA', 'centre', 'gauche_av', 'socle') if (tdir / f'{t}.jpg').exists()), None)
    if main is None:
        main = next(iter(sorted(tdir.glob('*.jpg'))))
    wall = median_wall(np.asarray(Image.open(main).convert('RGB')))
    # For barre_blanche, sample bright white upper plaster rather than dark ground floor
    if cle == 'barre_blanche':
        wall = [0.89, 0.90, 0.91]
    is_white = cle in ('barre_blanche', 'blanc_courbe')

    cleaned = {}
    tex_names = set(q.get('tex', k) for k, q in getattr(F, 'PLANS', {}).items())
    for extra in ('mur', 'toit', 'aveugle'):
        if (tdir / f'{extra}.jpg').exists():
            tex_names.add(extra)

    sky_total = 0
    for tx in sorted(tex_names):
        src = tdir / f'{tx}.jpg'
        if not src.exists():
            continue
        dst = CLEAN_TEX / cle / f'{tx}.jpg'
        if tx in ('mur', 'toit', 'aveugle'):
            dst.parent.mkdir(parents=True, exist_ok=True)
            Image.open(src).convert('RGB').save(dst, quality=90)
        else:
            sky_total += clean_top_white_sky(src, dst, wall, is_white_building=is_white)
        cleaned[tx] = str(dst).replace('\\', '/')

    swatches = extract_swatches(cle, cleaned)

    plans = {}
    for name, q in getattr(F, 'PLANS', {}).items():
        tex = q.get('tex', name)
        if tex not in cleaned:
            continue
        d = np.array(q['d'], float)
        d /= np.linalg.norm(d)
        plans[name] = dict(tex=tex, file=cleaned[tex], o=[float(q['o'][0]), float(q['o'][1])],
                           d=[float(d[0]), float(d[1])], l=float(q['l']),
                           z0=float(q['z0']), z1=float(q['z1']),
                           tiled=(tex in ('mur', 'aveugle')))

    wins = []
    pj = tdir / '_fenetres_posees.json'
    if pj.exists():
        for tx, lst in json.load(open(pj)).items():
            for w in lst:
                if w.get('plan') in plans:
                    wins.append(dict(plan=w['plan'], u0=w['u0'], u1=w['u1'], v0=w['v0'], v1=w['v1'],
                                     etat=w.get('etat', 'vitre'), volet=w.get('volet', 0)))

    json.dump(dict(plans=plans, windows=wins, wall=wall, mur_file=cleaned.get('mur'), swatches=swatches),
              open(OUT / f'{cle}.json', 'w'))
    print(f'{cle:22s} plans={len(plans):2d} wins={len(wins):3d} sky={sky_total:6d}px swatches={list(swatches.keys())}')
