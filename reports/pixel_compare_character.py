"""Pixelwise normalized crops of the supplied turnaround vs a Blender render."""
import json, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "resultats_codex" / "personnage_reference_match_20261203"
OUT.mkdir(parents=True, exist_ok=True)
REF = Path(os.environ.get("CHARACTER_REFERENCE", r"C:\Users\anass\Pictures\a43f8e1b-53cf-4cbf-973a-552d476351be.png"))
CURRENT = Path(os.environ.get("CHARACTER_RENDER_DIR", str(OUT)))
TARGET = Image.open(REF).convert("RGBA")
views = {
    # Crops isolate the comparable painted region; the T-pose itself is not used as a texture target.
    "visage_face": ((92, 660, 352, 1025), "personnage_final_face.png", (345, 72, 451, 207)),
    "maillot_face": ((202, 105, 355, 310), "personnage_final_face.png", (311, 205, 488, 478)),
    "maillot_dos": ((799, 103, 976, 310), "personnage_final_dos.png", (311, 204, 487, 478)),
    "maillot_profil": ((538, 100, 633, 310), "personnage_final_profil.png", (321, 202, 474, 477)),
}
panel = 256
pad, label_h = 14, 42
rows, metrics = [], {"reference": str(REF), "regions": {}}
font = ImageFont.load_default()

def crop_fit(image, box):
    return image.crop(box).resize((panel, panel), Image.Resampling.LANCZOS)

def fg_mask(arr, reference=False):
    if reference:
        # The supplied sheet has a near-black transparent-looking background and a red cutout fringe.
        return np.any(arr[:, :, :3] > 28, axis=2)
    # Render background is nearly uniform grey; reject antialias pixels close to the corner sample.
    bg = arr[0, 0, :3].astype(np.int16)
    return np.max(np.abs(arr[:, :, :3].astype(np.int16) - bg), axis=2) > 15

for name, (target_box, render_name, render_box) in views.items():
    a = crop_fit(TARGET, target_box)
    b = crop_fit(Image.open(CURRENT / render_name).convert("RGBA"), render_box)
    aa, bb = np.asarray(a), np.asarray(b)
    ma, mb = fg_mask(aa, True), fg_mask(bb, False)
    valid = ma & mb
    # The supplied side turnaround includes an outstretched hand; do not score pose-mismatched hands.
    if name == "maillot_profil":
        valid[55:135, 70:256] = False
    diff = np.abs(aa[:, :, :3].astype(np.int16) - bb[:, :, :3].astype(np.int16)).astype(np.uint8)
    magn = diff.mean(axis=2)
    if valid.any():
        region_mae = float(magn[valid].mean())
        p95 = float(np.percentile(magn[valid], 95))
        over_48 = float(np.mean(magn[valid] > 48))
    else:
        region_mae = p95 = over_48 = None
    metrics["regions"][name] = {
        "target_crop_px": target_box,
        "render_crop_px": render_box,
        "normalized_size_px": [panel, panel],
        "overlap_pixels": int(valid.sum()),
        "mae_rgb_on_overlap_0_255": region_mae,
        "p95_mean_channel_error": p95,
        "fraction_pixels_error_over_48": over_48,
    }
    # Keep both crops and a literal per-pixel absolute-difference heatmap for inspection.
    heat = np.clip(diff.astype(np.float32).mean(axis=2) * 2.2, 0, 255).astype(np.uint8)
    heat_rgb = np.stack((heat, np.maximum(0, 120 - heat // 2), 255 - heat), axis=2)
    heat_rgb[~valid] = (242, 242, 242)
    title = f"{name} | MAE overlap={region_mae:.1f}" if region_mae is not None else f"{name} | no overlap"
    row = Image.new("RGB", (panel * 3 + pad * 4, panel + label_h), "white")
    draw = ImageDraw.Draw(row)
    draw.text((pad, 5), title, font=font, fill=(0, 0, 0))
    draw.text((pad, 25), "REFERENCE", font=font, fill=(0, 0, 0))
    draw.text((pad * 2 + panel, 25), "GLB CANDIDAT", font=font, fill=(0, 0, 0))
    draw.text((pad * 3 + panel * 2, 25), "ABSOLUTE ERROR x2", font=font, fill=(0, 0, 0))
    row.paste(a.convert("RGB"), (pad, label_h))
    row.paste(b.convert("RGB"), (pad * 2 + panel, label_h))
    row.paste(Image.fromarray(heat_rgb), (pad * 3 + panel * 2, label_h))
    rows.append(row)

board = Image.new("RGB", (panel * 3 + pad * 4, (panel + label_h) * len(rows)), "white")
for i, row in enumerate(rows): board.paste(row, (0, i * row.height))
board.save(OUT / "comparaison_pixel_par_pixel.png", optimize=True)
(OUT / "comparaison_pixel_par_pixel.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps(metrics, ensure_ascii=False, indent=2))
