"""Extract material/texture facts from the in-game character and texture trials."""
import hashlib
import io
import json
import struct
from pathlib import Path

from PIL import Image, ImageStat
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "resultats_codex" / "etude_texture_personnage_20261203"
OUT.mkdir(parents=True, exist_ok=True)
MODELS = {
    "joueur_actuel": ROOT / "assets/characters/morocco/morocco.glb",
    "essai_peau": ROOT / "assets/characters/morocco/morocco_peau.glb",
    "essai_tissu": ROOT / "assets/characters/morocco/morocco_tissu.glb",
    "source_preparee": ROOT / "tools/morocco_character/provided/morocco_pbr.glb",
}


def load_glb(path):
    raw = path.read_bytes()
    if raw[:4] != b"glTF":
        raise ValueError(f"Not a GLB: {path}")
    total = struct.unpack_from("<I", raw, 8)[0]
    cursor = 12
    doc = binary = None
    while cursor < total:
        size, kind = struct.unpack_from("<II", raw, cursor)
        chunk = raw[cursor + 8:cursor + 8 + size]
        if kind == 0x4E4F534A:
            doc = json.loads(chunk.decode("utf-8").rstrip(" \t\r\n\0"))
        elif kind == 0x004E4942:
            binary = chunk
        cursor += 8 + size
    return doc, binary


def view_bytes(doc, binary, index):
    view = doc["bufferViews"][index]
    start = view.get("byteOffset", 0)
    return binary[start:start + view["byteLength"]]


def image_bytes(doc, binary, image):
    if "bufferView" in image:
        return view_bytes(doc, binary, image["bufferView"])
    raise ValueError(f"Image is not embedded: {image}")


def image_info(data):
    image = Image.open(io.BytesIO(data)).convert("RGB")
    pixels = np.asarray(image)
    stats = ImageStat.Stat(image)
    return {
        "dimensions": list(image.size),
        "format": Image.open(io.BytesIO(data)).format,
        "bytes": len(data),
        "sha256": hashlib.sha256(data).hexdigest(),
        "mean_rgb_srgb": [round(x, 2) for x in stats.mean],
        "stddev_rgb_srgb": [round(x, 2) for x in stats.stddev],
        "p10_p50_p90_rgb": [
            [round(float(x), 2) for x in np.percentile(pixels[:, :, channel], [10, 50, 90])]
            for channel in range(3)
        ],
        "p50_p90_p99_rgb": [
            [round(float(x), 2) for x in np.percentile(pixels[:, :, channel], [50, 90, 99])]
            for channel in range(3)
        ],
        "fraction_rgb_ge_32": [
            round(float(np.mean(pixels[:, :, channel] >= 32)), 5)
            for channel in range(3)
        ],
    }


def texture_index(doc, info):
    return info["index"]


report = {"models": {}}
for key, path in MODELS.items():
    if not path.is_file():
        continue
    doc, binary = load_glb(path)
    model = {
        "path": str(path.relative_to(ROOT)).replace("\\", "/"),
        "file_bytes": path.stat().st_size,
        "meshes": [],
        "materials": [],
        "images": [],
        "animations": [a.get("name") for a in doc.get("animations", [])],
    }
    for image_number, image in enumerate(doc.get("images", [])):
        data = image_bytes(doc, binary, image)
        name = image.get("name", f"image_{image_number}")
        suffix = ".png" if data.startswith(b"\x89PNG") else ".jpg"
        target = OUT / f"{key}_{image_number}_{name}{suffix}"
        target.write_bytes(data)
        details = image_info(data)
        model["images"].append({"name": name, "extracted": target.name, **details})
    for index, material in enumerate(doc.get("materials", [])):
        pbr = material.get("pbrMetallicRoughness", {})
        maps = {}
        for field in ("baseColorTexture", "metallicRoughnessTexture"):
            binding = pbr.get(field)
            if binding:
                tex = doc["textures"][binding["index"]]
                maps[field] = {
                    "texture_index": binding["index"],
                    "image_index": tex.get("source"),
                    "texCoord": binding.get("texCoord", 0),
                }
        normal = material.get("normalTexture")
        if normal:
            tex = doc["textures"][normal["index"]]
            maps["normalTexture"] = {
                "texture_index": normal["index"],
                "image_index": tex.get("source"),
                "texCoord": normal.get("texCoord", 0),
                "scale": normal.get("scale", 1),
            }
        model["materials"].append({
            "name": material.get("name", f"material_{index}"),
            "baseColorFactor": pbr.get("baseColorFactor", [1, 1, 1, 1]),
            "metallicFactor": pbr.get("metallicFactor", 1),
            "roughnessFactor": pbr.get("roughnessFactor", 1),
            "alphaMode": material.get("alphaMode", "OPAQUE"),
            "maps": maps,
        })
    for mesh in doc.get("meshes", []):
        for primitive in mesh.get("primitives", []):
            attrs = primitive.get("attributes", {})
            pos = doc["accessors"][attrs["POSITION"]]
            idx = doc["accessors"][primitive["indices"]] if "indices" in primitive else None
            model["meshes"].append({
                "name": mesh.get("name", ""),
                "material": primitive.get("material"),
                "vertex_count": pos["count"],
                "triangle_count": (idx["count"] // 3) if idx else None,
                "attributes": sorted(attrs),
                "uv_sets": sorted(k for k in attrs if k.startswith("TEXCOORD_")),
            })
    report["models"][key] = model

(OUT / "audit.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

# One sheet shows the actual atlas and the glTF packed-map channels as data,
# rather than as the misleading orange/pink false-color combined image.
current = report["models"].get("joueur_actuel", {})
entries = current.get("images", [])
if len(entries) >= 3:
    source_paths = [OUT / entries[i]["extracted"] for i in range(3)]
    color = Image.open(source_paths[1]).convert("RGB")
    normal = Image.open(source_paths[0]).convert("RGB")
    orm = np.asarray(Image.open(source_paths[2]).convert("RGB"))
    panels = [
        ("Base color (sRGB)", color),
        ("Normal (tangent RGB)", normal),
        ("R / occlusion", Image.fromarray(orm[:, :, 0])),
        ("G / roughness", Image.fromarray(orm[:, :, 1])),
        ("B / metalness", Image.fromarray(orm[:, :, 2])),
    ]
    tile = 360
    sheet = Image.new("RGB", (tile * len(panels), tile + 42), (245, 245, 245))
    from PIL import ImageDraw
    draw = ImageDraw.Draw(sheet)
    for i, (label, panel) in enumerate(panels):
        panel = panel.resize((tile, tile), Image.Resampling.NEAREST)
        if panel.mode != "RGB":
            panel = Image.merge("RGB", (panel, panel, panel))
        sheet.paste(panel, (i * tile, 42))
        draw.text((i * tile + 8, 12), label, fill=(20, 20, 20))
    sheet.save(OUT / "atlas_et_canaux.png", optimize=True)

print(json.dumps(report, ensure_ascii=False, indent=2))
