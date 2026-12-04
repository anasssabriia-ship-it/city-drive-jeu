"""Generate a shared, crisp, seamless Casablanca architectural PBR texture pack
(compact JPEGs so every rebuilt building GLB stays well under 1 MB while looking sharp up close in UE5)."""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = Path(r'C:\dev\game\gemini_results\immeubles_refaits\textures_pbr')
OUT.mkdir(parents=True, exist_ok=True)


def tileable_fbm(size, octaves=(4, 8, 16, 32, 64), weights=(0.38, 0.27, 0.18, 0.11, 0.06), seed=0):
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    y = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)
    for freq, w in zip(octaves, weights):
        grid = rng.random((freq, freq), dtype=np.float32)
        gx = (x * freq)
        gy = (y * freq)
        ix = np.floor(gx).astype(np.int32) % freq
        iy = np.floor(gy).astype(np.int32) % freq
        fx = gx - np.floor(gx)
        fy = gy - np.floor(gy)
        sx = fx * fx * (3 - 2 * fx)
        sy = fy * fy * (3 - 2 * fy)
        ix1 = (ix + 1) % freq
        iy1 = (iy + 1) % freq
        c00 = grid[iy[:, None], ix[None, :]]
        c10 = grid[iy[:, None], ix1[None, :]]
        c01 = grid[iy1[:, None], ix[None, :]]
        c11 = grid[iy1[:, None], ix1[None, :]]
        nx0 = c00 * (1 - sx[None, :]) + c10 * sx[None, :]
        nx1 = c01 * (1 - sx[None, :]) + c11 * sx[None, :]
        acc += w * (nx0 * (1 - sy[:, None]) + nx1 * sy[:, None])
    acc = (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)
    return acc


def height_to_normal(h, strength=1.8):
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    nx = -gx
    ny = -gy
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv * 0.5 + 0.5), (ny * inv * 0.5 + 0.5), (nz * inv * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255, 0, 255).astype(np.uint8)


def save_jpg(arr_u8, name, quality=82):
    Image.fromarray(arr_u8).save(OUT / name, quality=quality, optimize=True)


def make_plaster(name, base_rgb, weather=0.18, streaks=0.14, seed=1, size=512):
    n1 = tileable_fbm(size, (4, 8, 16, 32, 64), (0.35, 0.25, 0.20, 0.12, 0.08), seed=seed)
    n2 = tileable_fbm(size, (16, 32, 64), (0.4, 0.35, 0.25), seed=seed + 101)
    # Subtle vertical rain weathering streaks
    col_noise = tileable_fbm(size, (8, 16, 32), (0.5, 0.3, 0.2), seed=seed + 202)
    streak = np.mean(col_noise, axis=0, keepdims=True) * 0.6 + col_noise * 0.4
    streak = (streak - streak.min()) / (streak.max() - streak.min() + 1e-6)

    base = np.array(base_rgb, dtype=np.float32)[None, None, :]
    stain_col = base * np.array([0.74, 0.71, 0.65], dtype=np.float32)[None, None, :]
    light_col = np.clip(base * 1.06 + 0.02, 0, 1)

    col = base * (1.0 - weather * 0.5) + light_col * (n1[:, :, None] * weather * 0.7)
    dark_mask = np.clip((1.0 - n1) * weather + (1.0 - streak) * streaks * 0.65, 0, 0.6)
    col = col * (1.0 - dark_mask[:, :, None]) + stain_col * dark_mask[:, :, None]
    col += (n2[:, :, None] - 0.5) * 0.035
    col_u8 = np.clip(col * 255, 0, 255).astype(np.uint8)
    save_jpg(col_u8, f'{name}_col.jpg', quality=80)

    rough = np.clip(0.84 + (0.5 - n1) * 0.14 + dark_mask * 0.12, 0.62, 0.98)
    save_jpg(np.clip(rough * 255, 0, 255).astype(np.uint8), f'{name}_rough.jpg', quality=72)


def make_peeling_plaster(name, base_rgb, under_rgb, seed=77, size=512):
    """Subtle, soft, natural Casablanca weathered plaster (no small repeating spots)."""
    n1 = tileable_fbm(size, (2, 4, 8, 16, 32), (0.45, 0.26, 0.15, 0.09, 0.05), seed=seed)
    n2 = tileable_fbm(size, (8, 16, 32, 64), (0.35, 0.30, 0.20, 0.15), seed=seed + 33)
    # Soft natural stucco weathering & mild plaster wear (no harsh leopard polka-dots!)
    peel = np.clip((n1 - 0.56) * 2.2, 0, 0.55)
    col_noise = tileable_fbm(size, (4, 8, 16), (0.5, 0.3, 0.2), seed=seed + 71)
    streak = np.mean(col_noise, axis=0, keepdims=True) * 0.55 + col_noise * 0.45
    streak = (streak - streak.min()) / (streak.max() - streak.min() + 1e-6)

    base = np.array(base_rgb, dtype=np.float32)[None, None, :]
    under = np.array(under_rgb, dtype=np.float32)[None, None, :]
    col = base * (0.94 + 0.10 * n2[:, :, None])
    col = col * (1.0 - peel[:, :, None]) + under * (0.92 + 0.14 * n2[:, :, None]) * peel[:, :, None]
    col *= (0.92 + 0.10 * streak[:, :, None])
    save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), f'{name}_col.jpg', quality=80)
    h = (1.0 - peel * 0.5) * 0.7 + n2 * 0.3
    save_jpg(height_to_normal(h, 1.8), f'{name}_nrm.jpg', quality=74)


def make_shared_normals(size=512):
    # Subtle plaster normal map (shared across all smooth stucco walls!)
    h = tileable_fbm(size, (8, 16, 32, 64), (0.25, 0.30, 0.25, 0.20), seed=505)
    save_jpg(height_to_normal(h, 1.4), 'plaster_nrm.jpg', quality=76)

    # Travertine / veined stone cladding (512x512, 4x2 ashlar slabs)
    n = tileable_fbm(size, (4, 8, 16, 32), (0.45, 0.25, 0.18, 0.12), seed=601)
    veins = np.sin((np.linspace(0, 6 * math.pi, size)[:, None] + n * 5.0)) * 0.5 + 0.5
    base = np.array([0.68, 0.61, 0.52], dtype=np.float32)[None, None, :]
    dark = np.array([0.48, 0.41, 0.34], dtype=np.float32)[None, None, :]
    col = base * (0.85 + 0.2 * veins[:, :, None]) * 0.78 + dark * (0.22 + 0.18 * (1 - n[:, :, None]))
    h_stone = n * 0.25 + 0.75
    # Mortar slab joints (4 rows x 2 cols staggered)
    for r in range(4):
        y0 = r * (size // 4)
        col[max(0, y0 - 1):min(size, y0 + 2), :] *= 0.62
        h_stone[max(0, y0 - 1):min(size, y0 + 2), :] = 0.2
        off = (size // 4) if (r % 2) else 0
        for c in range(2):
            x0 = (c * (size // 2) + off) % size
            col[y0:y0 + size // 4, max(0, x0 - 1):min(size, x0 + 2)] *= 0.62
            h_stone[y0:y0 + size // 4, max(0, x0 - 1):min(size, x0 + 2)] = 0.2
    save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), 'travertine_col.jpg', quality=82)
    save_jpg(height_to_normal(h_stone, 2.5), 'travertine_nrm.jpg', quality=76)

    # Corrugated metal shop roller shutter (dark grey & warm brown)
    y = np.linspace(0, 1, size, endpoint=False)
    slats = np.sin(y * 2 * math.pi * 28.0) * 0.5 + 0.5
    groove = np.power(slats, 0.65)
    grime = tileable_fbm(size, (4, 8, 16), (0.5, 0.3, 0.2), seed=701)
    for nm, rgb in [('shutter_grey', (0.26, 0.27, 0.29)), ('shutter_brown', (0.28, 0.20, 0.17)), ('shutter_light', (0.68, 0.68, 0.66))]:
        c = np.array(rgb, dtype=np.float32)[None, None, :] * (0.72 + 0.42 * groove[:, None, None]) * (0.88 + 0.20 * grime[:, :, None])
        save_jpg(np.clip(c * 255, 0, 255).astype(np.uint8), f'{nm}_col.jpg', quality=80)
    save_jpg(height_to_normal(groove[:, None] * np.ones((1, size), dtype=np.float32), 4.5), 'shutter_nrm.jpg', quality=76)

    # Wooden louvered shutter (mahogany brown)
    louver = (np.sin(y * 2 * math.pi * 22.0) * 0.5 + 0.5)
    wood_g = tileable_fbm(size, (4, 16, 32), (0.5, 0.3, 0.2), seed=801)
    wcol = np.array([0.34, 0.18, 0.12], dtype=np.float32)[None, None, :] * (0.55 + 0.60 * louver[:, None, None]) * (0.88 + 0.22 * wood_g[:, :, None])
    # Side stiles + center rail
    wcol[:, :36] = np.array([0.30, 0.16, 0.11]) * 0.95
    wcol[:, -36:] = np.array([0.30, 0.16, 0.11]) * 0.95
    wcol[:32, :] = np.array([0.30, 0.16, 0.11]) * 0.95
    wcol[-32:, :] = np.array([0.30, 0.16, 0.11]) * 0.95
    wcol[size // 2 - 14:size // 2 + 14, :] = np.array([0.30, 0.16, 0.11]) * 0.95
    save_jpg(np.clip(wcol * 255, 0, 255).astype(np.uint8), 'wood_louver_col.jpg', quality=82)
    hl = louver[:, None] * np.ones((1, size), dtype=np.float32)
    hl[:, :36] = 0.85; hl[:, -36:] = 0.85; hl[:32, :] = 0.85; hl[-32:, :] = 0.85
    save_jpg(height_to_normal(hl, 4.0), 'wood_louver_nrm.jpg', quality=76)

    # Roof concrete terrace (weathered slabs — medium warm grey so bright sun doesn't wash out white)
    nr = tileable_fbm(size, (4, 8, 16, 32), (0.4, 0.3, 0.2, 0.1), seed=901)
    rc = np.array([0.54, 0.52, 0.49], dtype=np.float32)[None, None, :] * (0.84 + 0.26 * nr[:, :, None])
    hr = nr * 0.4 + 0.6
    for i in range(0, size, size // 4):
        rc[i:i + 2, :] *= 0.76; rc[:, i:i + 2] *= 0.76
        hr[i:i + 2, :] = 0.25; hr[:, i:i + 2] = 0.25
    save_jpg(np.clip(rc * 255, 0, 255).astype(np.uint8), 'roof_concrete_col.jpg', quality=80)
    save_jpg(height_to_normal(hr, 2.0), 'roof_concrete_nrm.jpg', quality=74)

    # Terracotta Moroccan roof tiles (for saham & quatre_couleurs)
    x = np.linspace(0, 1, size, endpoint=False)
    ridge = np.sin(x * 2 * math.pi * 16.0) * 0.5 + 0.5
    row_step = (y * 12.0) % 1.0
    nt = tileable_fbm(size, (4, 16, 32), (0.5, 0.3, 0.2), seed=955)
    tcol = np.array([0.56, 0.26, 0.19], dtype=np.float32)[None, None, :] * (0.72 + 0.36 * ridge[None, :, None]) * (0.85 + 0.22 * (1 - row_step[:, None, None])) * (0.86 + 0.25 * nt[:, :, None])
    save_jpg(np.clip(tcol * 255, 0, 255).astype(np.uint8), 'roof_terracotta_col.jpg', quality=82)
    ht = ridge[None, :] * 0.6 + (1 - row_step[:, None]) * 0.4
    save_jpg(height_to_normal(ht, 4.0), 'roof_terracotta_nrm.jpg', quality=76)

    # Glass block grid (moderniste_bas curved corner)
    gb = np.zeros((size, size, 3), dtype=np.float32)
    hgb = np.ones((size, size), dtype=np.float32) * 0.5
    cells = 8
    cs = size // cells
    yy, xx = np.mgrid[0:cs, 0:cs]
    cy = (yy - cs / 2) / (cs / 2)
    cx = (xx - cs / 2) / (cs / 2)
    dist = np.sqrt(cx * cx + cy * cy)
    dome = np.clip(1.0 - dist * 0.55, 0.25, 1.0)
    cell_col = np.zeros((cs, cs, 3), dtype=np.float32)
    cell_col[:, :, 0] = 0.28 + 0.22 * dome
    cell_col[:, :, 1] = 0.38 + 0.24 * dome
    cell_col[:, :, 2] = 0.40 + 0.22 * dome
    # Mortar frame
    cell_col[:4, :] = (0.72, 0.71, 0.67); cell_col[-4:, :] = (0.72, 0.71, 0.67)
    cell_col[:, :4] = (0.72, 0.71, 0.67); cell_col[:, -4:] = (0.72, 0.71, 0.67)
    cell_h = dome * 0.8 + 0.2
    cell_h[:4, :] = 0.1; cell_h[-4:, :] = 0.1; cell_h[:, :4] = 0.1; cell_h[:, -4:] = 0.1
    for r in range(cells):
        for c in range(cells):
            tint = 0.92 + 0.14 * ((r * 7 + c * 13) % 5) / 4.0
            gb[r * cs:(r + 1) * cs, c * cs:(c + 1) * cs] = np.clip(cell_col * tint, 0, 1)
            hgb[r * cs:(r + 1) * cs, c * cs:(c + 1) * cs] = cell_h
    save_jpg(np.clip(gb * 255, 0, 255).astype(np.uint8), 'glass_block_col.jpg', quality=84)
    save_jpg(height_to_normal(hgb, 3.0), 'glass_block_nrm.jpg', quality=76)

    # Ornate dark wrought-iron filigree / moucharabieh (for mixte_bleu curved balconies)
    im = Image.new('RGB', (size, size), (22, 24, 28))
    dr = ImageDraw.Draw(im)
    step = 64
    for r in range(0, size, step):
        for c in range(0, size, step):
            # Interlocking circles & Moroccan octagram star filigree
            dr.ellipse([c + 4, r + 4, c + step - 4, r + step - 4], outline=(105, 110, 118), width=4)
            dr.ellipse([c + 16, r + 16, c + step - 16, r + step - 16], outline=(85, 90, 98), width=3)
            dr.polygon([(c + step // 2, r + 2), (c + step - 2, r + step // 2), (c + step // 2, r + step - 2), (c + 2, r + step // 2)], outline=(120, 125, 134), width=3)
            dr.line([(c, r), (c + step, r + step)], fill=(65, 70, 76), width=2)
            dr.line([(c + step, r), (c, r + step)], fill=(65, 70, 76), width=2)
    im.save(OUT / 'filigree_col.jpg', quality=84)
    f_arr = np.array(im.convert('L'), dtype=np.float32) / 255.0
    save_jpg(height_to_normal(f_arr, 3.8), 'filigree_nrm.jpg', quality=78)


def make_signage():
    # Crisp SAHAM sign + blue "Assurances" sign for B31 saham
    def load_font(sz):
        for fp in ['C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/calibrib.ttf']:
            if Path(fp).exists():
                return ImageFont.truetype(fp, sz)
        return ImageFont.load_default()

    # 1. SAHAM white sign with blue/green badge
    im = Image.new('RGB', (512, 128), (242, 244, 246))
    dr = ImageDraw.Draw(im)
    dr.rectangle([4, 4, 507, 123], outline=(190, 195, 202), width=4)
    dr.rounded_rectangle([120, 26, 186, 98], radius=10, fill=(24, 92, 168))
    dr.arc([132, 38, 174, 86], 20, 310, fill=(240, 245, 250), width=7)
    dr.text((202, 34), 'SAHAM', fill=(24, 52, 92), font=load_font(52))
    im.save(OUT / 'sign_saham.jpg', quality=88)

    # 2. Blue office fascia sign above SAHAM
    im2 = Image.new('RGB', (512, 128), (22, 74, 146))
    dr2 = ImageDraw.Draw(im2)
    dr2.rectangle([6, 6, 505, 121], outline=(180, 205, 235), width=4)
    dr2.text((48, 36), 'ASSURANCES', fill=(240, 245, 252), font=load_font(54))
    im2.save(OUT / 'sign_saham_blue.jpg', quality=88)

    # 3. Pluriel white/blue & dark charcoal signs for B27 pluriel
    im3 = Image.new('RGB', (512, 128), (245, 247, 250))
    dr3 = ImageDraw.Draw(im3)
    dr3.rectangle([0, 0, 511, 127], outline=(42, 96, 178), width=6)
    dr3.text((135, 28), 'Pluriel', fill=(26, 82, 168), font=load_font(68))
    im3.save(OUT / 'sign_pluriel_white.jpg', quality=88)

    im4 = Image.new('RGB', (512, 128), (24, 30, 38))
    dr4 = ImageDraw.Draw(im4)
    dr4.text((140, 14), 'Pluriel', fill=(66, 154, 232), font=load_font(62))
    dr4.text((78, 86), 'CENTRE DE LANGUES & FORMATION', fill=(215, 222, 230), font=load_font(20))
    im4.save(OUT / 'sign_pluriel_dark.jpg', quality=88)


if __name__ == '__main__':
    make_shared_normals()
    # Casablanca plaster palette
    make_plaster('plaster_white', (0.93, 0.92, 0.90), weather=0.09, streaks=0.07, seed=11)
    make_plaster('plaster_offwhite', (0.89, 0.87, 0.83), weather=0.14, streaks=0.10, seed=12)
    make_plaster('plaster_cream', (0.87, 0.82, 0.72), weather=0.16, streaks=0.12, seed=13)
    make_plaster('plaster_beige', (0.83, 0.75, 0.64), weather=0.18, streaks=0.13, seed=14)
    make_plaster('plaster_yellow', (0.88, 0.80, 0.58), weather=0.14, streaks=0.10, seed=15)
    make_plaster('plaster_ochre', (0.76, 0.58, 0.38), weather=0.28, streaks=0.22, seed=16)
    make_plaster('plaster_terracotta', (0.72, 0.49, 0.41), weather=0.22, streaks=0.16, seed=17)
    make_plaster('plaster_salmon', (0.82, 0.62, 0.56), weather=0.14, streaks=0.10, seed=18)
    make_plaster('plaster_blue', (0.71, 0.80, 0.87), weather=0.13, streaks=0.10, seed=19)
    make_plaster('plaster_grey_pale', (0.78, 0.78, 0.77), weather=0.16, streaks=0.12, seed=20)
    make_plaster('plaster_charcoal', (0.20, 0.21, 0.23), weather=0.10, streaks=0.08, seed=21)
    make_plaster('plaster_party_weathered', (0.76, 0.71, 0.63), weather=0.30, streaks=0.24, seed=22)
    make_peeling_plaster('plaster_peeling_cream', (0.84, 0.78, 0.67), (0.64, 0.56, 0.46), seed=23)
    make_peeling_plaster('plaster_peeling_ochre', (0.78, 0.59, 0.39), (0.58, 0.43, 0.29), seed=24)
    make_signage()
    files = sorted(OUT.glob('*.jpg'))
    total_kb = sum(f.stat().st_size for f in files) / 1024
    print(f'Generated {len(files)} PBR textures in {OUT} ({total_kb:.1f} KB total)')
