"""High-Precision Casablanca PBR Texture Pack (v2 — Maximum Realism).
Adds photorealistic architectural glass (interior depth + curtains + sky reflection gradient),
height-mapped weathered stucco (parapet/cornice rain streaks), dark veined marble,
detailed wooden persiennes with center split, and realistic metallic shutters."""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(r'C:\dev\game\gemini_results\immeubles_refaits\textures_pbr')
OUT.mkdir(parents=True, exist_ok=True)


def tileable_fbm(size, octaves=(4, 8, 16, 32, 64), weights=(0.38, 0.27, 0.18, 0.11, 0.06), seed=0):
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), dtype=np.float32)
    y = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)
    x = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)
    for freq, w in zip(octaves, weights):
        grid = rng.random((freq, freq), dtype=np.float32)
        gx, gy = x * freq, y * freq
        ix = np.floor(gx).astype(np.int32) % freq
        iy = np.floor(gy).astype(np.int32) % freq
        fx, fy = gx - np.floor(gx), gy - np.floor(gy)
        sx = fx * fx * (3 - 2 * fx)
        sy = fy * fy * (3 - 2 * fy)
        ix1, iy1 = (ix + 1) % freq, (iy + 1) % freq
        c00 = grid[iy[:, None], ix[None, :]]
        c10 = grid[iy[:, None], ix1[None, :]]
        c01 = grid[iy1[:, None], ix[None, :]]
        c11 = grid[iy1[:, None], ix1[None, :]]
        nx0 = c00 * (1 - sx[None, :]) + c10 * sx[None, :]
        nx1 = c01 * (1 - sx[None, :]) + c11 * sx[None, :]
        acc += w * (nx0 * (1 - sy[:, None]) + nx1 * sy[:, None])
    return (acc - acc.min()) / (acc.max() - acc.min() + 1e-6)


def height_to_normal(h, strength=1.8):
    gx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    gy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    nx, ny, nz = -gx, -gy, np.ones_like(h)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([(nx * inv * 0.5 + 0.5), (ny * inv * 0.5 + 0.5), (nz * inv * 0.5 + 0.5)], axis=-1)
    return np.clip(rgb * 255, 0, 255).astype(np.uint8)


def save_jpg(arr_u8, name, quality=84):
    Image.fromarray(arr_u8).save(OUT / name, quality=quality, optimize=True)


def make_glass_textures(size=256):
    """Photorealistic architectural window glass: dark interior depth + subtle curtains + sky reflection."""
    y = np.linspace(0, 1, size, dtype=np.float32)[:, None]  # 0=top, 1=bottom
    x = np.linspace(0, 1, size, dtype=np.float32)[None, :]
    n = tileable_fbm(size, (4, 8, 16), (0.5, 0.3, 0.2), seed=42)
    # Subtle curtain drape folds visible deep inside dark glass
    curtain = (np.sin(x * math.pi * 10.0) * 0.5 + 0.5) * np.clip(1.0 - np.abs(x - 0.5) * 1.4, 0, 1)
    # Diagonal sky reflection sheen across upper half
    diag = np.clip(1.0 - (y * 1.15 + (x - 0.2) * 0.35), 0, 1) ** 1.6
    # Top lintel shadow darkening right under top frame
    top_sh = np.clip(y * 4.5, 0.25, 1.0)

    specs = [
        # (name, dark_interior, sky_reflect, curtain_tint, reflect_strength)
        ('glass_real_dark',  (0.035, 0.042, 0.052), (0.20, 0.27, 0.34), (0.14, 0.13, 0.12), 0.42),
        ('glass_real_blue',  (0.040, 0.075, 0.125), (0.22, 0.42, 0.62), (0.12, 0.16, 0.20), 0.58),
        ('glass_real_green', (0.025, 0.145, 0.105), (0.12, 0.44, 0.33), (0.08, 0.22, 0.17), 0.55),
        ('glass_real_shop',  (0.030, 0.034, 0.040), (0.18, 0.20, 0.23), (0.09, 0.08, 0.07), 0.32),
    ]
    for nm, dark, sky, curt, rstr in specs:
        col = np.zeros((size, size, 3), dtype=np.float32)
        for c in range(3):
            col[:, :, c] = (dark[c] * (0.85 + 0.3 * n) + curt[c] * curtain * 0.28 + sky[c] * diag * rstr) * top_sh
        # Crisp dark shadow border along frame edges (fake interior AO)
        bdr = 10
        col[:bdr, :] *= 0.55; col[-bdr:, :] *= 0.65; col[:, :bdr] *= 0.65; col[:, -bdr:] *= 0.65
        save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), f'{nm}.jpg', quality=86)


def make_plaster_hd(name, base_rgb, weather=0.18, streaks=0.16, seed=1, size=512):
    n1 = tileable_fbm(size, (2, 4, 8, 16, 32, 64), (0.30, 0.24, 0.18, 0.13, 0.09, 0.06), seed=seed)
    n2 = tileable_fbm(size, (16, 32, 64), (0.4, 0.35, 0.25), seed=seed + 101)
    # Realistic vertical Casablanca rain streaks
    col_noise = tileable_fbm(size, (8, 16, 32), (0.45, 0.35, 0.20), seed=seed + 202)
    streak = np.mean(col_noise, axis=0, keepdims=True) * 0.65 + col_noise * 0.35
    streak = (streak - streak.min()) / (streak.max() - streak.min() + 1e-6)

    base = np.array(base_rgb, dtype=np.float32)[None, None, :]
    stain = base * np.array([0.72, 0.68, 0.62], dtype=np.float32)[None, None, :]
    warm_hi = np.clip(base * 1.05 + 0.015, 0, 1)

    col = base * (1.0 - weather * 0.45) + warm_hi * (n1[:, :, None] * weather * 0.65)
    dark_mask = np.clip((1.0 - n1) * weather * 0.85 + (1.0 - streak) * streaks * 0.72, 0, 0.58)
    col = col * (1.0 - dark_mask[:, :, None]) + stain * dark_mask[:, :, None]
    col += (n2[:, :, None] - 0.5) * 0.028
    save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), f'{name}_col.jpg', quality=82)


def make_parapet_peeling_hd(name, base_rgb, under_rgb, seed=77, size=512):
    """Weathered cream/ochre plaster with organic horizontal rain streaks & patchy stucco wear (no dots!)."""
    n_big = tileable_fbm(size, (2, 4, 8, 16), (0.48, 0.26, 0.16, 0.10), seed=seed)
    n_fine = tileable_fbm(size, (16, 32, 64), (0.4, 0.35, 0.25), seed=seed + 41)
    col_n = tileable_fbm(size, (8, 16, 32), (0.5, 0.3, 0.2), seed=seed + 91)
    streak = np.mean(col_n, axis=0, keepdims=True) * 0.7 + col_n * 0.3
    streak = (streak - streak.min()) / (streak.max() - streak.min() + 1e-6)

    wear = np.clip((n_big - 0.54) * 2.5, 0, 0.72)
    base = np.array(base_rgb, dtype=np.float32)[None, None, :]
    under = np.array(under_rgb, dtype=np.float32)[None, None, :]
    col = base * (0.94 + 0.10 * n_fine[:, :, None])
    col = col * (1.0 - wear[:, :, None]) + under * (0.90 + 0.16 * n_fine[:, :, None]) * wear[:, :, None]
    col *= (0.86 + 0.18 * streak[:, :, None])
    save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), f'{name}_col.jpg', quality=82)
    h = (1.0 - wear * 0.55) * 0.72 + n_fine * 0.28
    save_jpg(height_to_normal(h, 2.0), f'{name}_nrm.jpg', quality=76)


def make_dark_marble(size=512):
    """Rich dark veined brown-beige Moroccan marble cladding (ground floor of B26 oriels)."""
    n = tileable_fbm(size, (4, 8, 16, 32), (0.45, 0.25, 0.18, 0.12), seed=612)
    veins = np.abs(np.sin(np.linspace(0, 8 * math.pi, size)[:, None] + n * 6.5))
    vein_hi = np.power(1.0 - veins, 4.0)
    base = np.array([0.46, 0.37, 0.29], dtype=np.float32)[None, None, :]
    light = np.array([0.74, 0.67, 0.58], dtype=np.float32)[None, None, :]
    col = base * (0.78 + 0.38 * n[:, :, None]) * (1 - 0.45 * vein_hi[:, :, None]) + light * (0.45 * vein_hi[:, :, None])
    h = n * 0.2 + 0.8
    for r in range(4):
        y0 = r * (size // 4)
        col[max(0, y0 - 1):min(size, y0 + 2), :] *= 0.55
        h[max(0, y0 - 1):min(size, y0 + 2), :] = 0.2
    for c in range(2):
        x0 = c * (size // 2)
        col[:, max(0, x0 - 1):min(size, x0 + 2)] *= 0.55
        h[:, max(0, x0 - 1):min(size, x0 + 2)] = 0.2
    save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), 'marble_dark_col.jpg', quality=84)
    save_jpg(height_to_normal(h, 2.2), 'marble_dark_nrm.jpg', quality=76)


def make_rusticated_stone(size=512):
    """Deep horizontally rusticated warm travertine stone blocks (ground floor of B14 boulevard_jaune)."""
    n = tileable_fbm(size, (4, 8, 16, 32), (0.45, 0.25, 0.18, 0.12), seed=625)
    base = np.array([0.72, 0.65, 0.54], dtype=np.float32)[None, None, :]
    col = base * (0.86 + 0.24 * n[:, :, None])
    h = n * 0.2 + 0.8
    # 6 crisp horizontal rustication courses
    rows = 6
    rh = size // rows
    for r in range(rows):
        y0 = r * rh
        col[max(0, y0 - 3):min(size, y0 + 3), :] *= 0.52
        h[max(0, y0 - 3):min(size, y0 + 3), :] = 0.12
        off = (size // 4) if (r % 2) else 0
        for c in range(2):
            x0 = (c * (size // 2) + off) % size
            col[y0:y0 + rh, max(0, x0 - 2):min(size, x0 + 2)] *= 0.60
            h[y0:y0 + rh, max(0, x0 - 2):min(size, x0 + 2)] = 0.22
    save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), 'rusticated_stone_col.jpg', quality=84)
    save_jpg(height_to_normal(h, 3.6), 'rusticated_stone_nrm.jpg', quality=78)


def make_wood_persienne_hd(size=256):
    """Authentic double-leaf brown Moroccan wooden louvered shutter (persienne) with center split."""
    y = np.linspace(0, 1, size, endpoint=False)
    louver = np.power(np.sin(y * 2 * math.pi * 20.0) * 0.5 + 0.5, 0.8)
    wg = tileable_fbm(size, (4, 16, 32), (0.5, 0.3, 0.2), seed=812)
    base = np.array([0.33, 0.17, 0.11], dtype=np.float32)[None, None, :]
    col = base * (0.42 + 0.72 * louver[:, None, None]) * (0.88 + 0.22 * wg[:, :, None])
    h = louver[:, None] * np.ones((1, size), dtype=np.float32)
    # Outer stiles + center double-leaf split + mid-rail
    stile = np.array([0.28, 0.14, 0.09], dtype=np.float32)
    for sl in (slice(0, 16), slice(-16, None)):
        col[:, sl] = stile; h[:, sl] = 0.85
        col[sl, :] = stile; h[sl, :] = 0.85
    mid = size // 2
    col[mid - 8:mid + 8, :] = stile; h[mid - 8:mid + 8, :] = 0.85
    col[:, mid - 10:mid + 10] = stile; h[:, mid - 10:mid + 10] = 0.85
    col[:, mid - 2:mid + 2] *= 0.35; h[:, mid - 2:mid + 2] = 0.08  # dark shadow gap between leaves!
    save_jpg(np.clip(col * 255, 0, 255).astype(np.uint8), 'wood_louver_col.jpg', quality=84)
    save_jpg(height_to_normal(h, 4.5), 'wood_louver_nrm.jpg', quality=78)


def make_perforated_screen(size=256):
    """Dark perforated metal/mesh privacy screen (for rangee_pastel & mixte_bleu loggias)."""
    im = Image.new('RGB', (size, size), (24, 26, 30))
    dr = ImageDraw.Draw(im)
    step = 16
    for r in range(0, size, step):
        for c in range(0, size, step):
            dr.rectangle([c + 2, r + 2, c + step - 2, r + step - 2], outline=(92, 96, 102), width=2)
            dr.ellipse([c + 5, r + 5, c + step - 5, r + step - 5], fill=(12, 14, 16))
    im.save(OUT / 'perf_screen_col.jpg', quality=84)
    arr = np.array(im.convert('L'), dtype=np.float32) / 255.0
    save_jpg(height_to_normal(arr, 3.2), 'perf_screen_nrm.jpg', quality=76)


if __name__ == '__main__':
    make_glass_textures()
    make_dark_marble()
    make_rusticated_stone()
    make_wood_persienne_hd()
    make_perforated_screen()
    make_parapet_peeling_hd('plaster_peeling_cream', (0.85, 0.79, 0.68), (0.63, 0.55, 0.44), seed=23)
    make_parapet_peeling_hd('plaster_peeling_ochre', (0.76, 0.56, 0.36), (0.56, 0.40, 0.26), seed=24)
    make_plaster_hd('plaster_ochre', (0.74, 0.55, 0.36), weather=0.26, streaks=0.24, seed=16)
    make_plaster_hd('plaster_beige', (0.84, 0.76, 0.65), weather=0.14, streaks=0.12, seed=14)
    make_plaster_hd('plaster_cream', (0.88, 0.83, 0.73), weather=0.13, streaks=0.11, seed=13)
    make_plaster_hd('plaster_offwhite', (0.90, 0.88, 0.84), weather=0.11, streaks=0.09, seed=12)
    make_plaster_hd('plaster_white', (0.94, 0.93, 0.91), weather=0.07, streaks=0.06, seed=11)
    print('HD PBR textures updated in', OUT)
