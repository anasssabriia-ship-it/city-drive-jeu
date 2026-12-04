"""Recale la barbe et la peau sur le volume du portrait déjà équipé de lunettes."""
import io
import json
import struct
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
PORTRAIT = ROOT / "resultats_codex/personnage_reference_match_20261203/visage_reference"
SOURCE = PORTRAIT / "forme_v2/morocco_visage_lunettes_3d.glb"
OUTPUT = PORTRAIT / "forme_v3/morocco_visage.glb"


def transition(value, start, end):
    weight = np.clip((value - start) / (end - start), 0, 1)
    return weight * weight * (3 - 2 * weight)


def blend(first, second, weight):
    return first + (second - first) * weight[..., None]


def sample(image, x, y):
    x, y = np.broadcast_arrays(x, y)
    return cv2.remap(image, x.astype("f"), y.astype("f"), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE).astype("f")


def paint(original, grid):
    height, width = original.shape[:2]
    angle, row = np.meshgrid(np.linspace(-np.pi, np.pi, width), np.linspace(9, 338, height))
    side = np.abs(angle)
    points = sample(grid, (angle + np.pi) * (grid.shape[1] - 1) / (2 * np.pi),
                    (row - 9) * (grid.shape[0] - 1) / 329)
    # Undo the rest-pose yaw before projecting the two cheeks onto the oblique portrait.
    yaw = -.43
    dx = (points[..., 0] + .018) / .00078
    dz = (points[..., 2] - .038) / .00078
    x = np.abs(dx * np.cos(yaw) - dz * np.sin(yaw))
    z = dx * np.sin(yaw) + dz * np.cos(yaw)
    y = 9 + (1.807 - points[..., 1]) / .00076
    reference = np.array(Image.open(PORTRAIT / "ref_trois_quarts.png").convert("RGBA"))
    cheek_x = 153 + .72 * x - .60 * z
    cheek_y = np.interp(y, [9, 140, 193, 230, 300, 346], [29, 132, 183, 219, 286, 327])
    cheek = sample(reference, cheek_x, cheek_y)

    # Use interior samples of the rear portrait. Its silhouette contains a dark ink line.
    rear = np.array(Image.open(PORTRAIT.parent / "rear_detail.png").convert("RGB"))
    rear_y = np.interp(y, [9, 54, 100, 145, 190, 245, 300, 346],
                       [19, 51, 86, 126, 163, 209, 246, 275])
    radius = np.interp(rear_y, [19, 40, 80, 120, 166, 230, 275], [4, 39, 67, 79, 76, 62, 59])
    rear_skin = sample(rear, 124 - .75 * radius * np.sin(angle), rear_y)

    # The reference neck widens toward the collar. Sample inside its outline at every height.
    neck_y = np.interp(y, [140, 225, 260, 305, 346], [240, 249, 265, 290, 309])
    inner = np.interp(neck_y, [240, 250, 265, 290, 309], [211, 199, 183, 156, 142])
    outer = np.interp(neck_y, [240, 250, 265, 290, 309], [225, 226, 230, 235, 219])
    neck = sample(reference[..., :3], inner + (outer - inner) * transition(side, .05, 2.45), neck_y)
    skin = blend(rear_skin, neck, transition(y, 183, 245) * (1 - transition(side, 1.65, 2.65)))
    # Meet the body texture gradually near the existing skinned neck ring.
    skin = blend(skin, original[-1:], transition(y, 310, 346))
    # The ear has its own mesh. Stop the portrait projection in front of its attachment.
    cheek_weight = (transition(y, 178, 212) * (1 - transition(cheek_x, 201, 213))
                    * (1 - transition(side, 1.33, 1.61)) * transition(cheek[..., 3], 235, 254))
    jaw_y = np.interp(cheek_x, [65, 81, 102, 127, 151, 174, 193, 206],
                      [278, 289, 291, 282, 272, 255, 243, 227])
    cheek_weight *= 1 - transition(cheek_y - jaw_y, 2, 14)
    skin = blend(skin, cheek[..., :3], cheek_weight)

    # Keep the frontal eyes, eyebrows and lips already registered to the 3D glasses.
    front_limit = np.interp(row, [9, 52, 126, 158, 198, 225, 296, 318, 338],
                            [.60, .98, 1.14, 1.15, 1.04, .63, .49, .30, .30])
    front = ((1 - transition(side, front_limit - .24, front_limit + .13))
             * transition(row, 12, 45) * (1 - transition(row, 301, 320)))
    result = blend(skin, original, front)
    return Image.fromarray(np.uint8(np.clip(result, 0, 255)))


def main():
    data = SOURCE.read_bytes()
    json_size = struct.unpack_from("<I", data, 12)[0]
    doc = json.loads(data[20:20 + json_size])
    binary = data[28 + json_size:]
    head = doc["meshes"][0]["primitives"][1]
    position = doc["accessors"][head["attributes"]["POSITION"]]
    view = doc["bufferViews"][position["bufferView"]]
    offset = view.get("byteOffset", 0) + position.get("byteOffset", 0)
    grid = np.frombuffer(binary, "<f4", 103 * 145 * 3, offset).reshape(103, 145, 3)
    pbr = doc["materials"][head["material"]]["pbrMetallicRoughness"]
    texture = doc["textures"][pbr["baseColorTexture"]["index"]]
    image = doc["images"][texture["source"]]
    view = doc["bufferViews"][image["bufferView"]]
    start = view["byteOffset"]
    end = start + view["byteLength"]
    original = np.array(Image.open(io.BytesIO(binary[start:end])).convert("RGB"), dtype="f")
    encoded = io.BytesIO()
    paint(original, grid).save(encoded, "JPEG", quality=96, subsampling=0)
    jpeg = encoded.getvalue()
    padded_end = (end + 3) & ~3
    payload = jpeg + bytes(-len(jpeg) % 4)
    shift = len(payload) - (padded_end - start)
    for other in doc["bufferViews"]:
        if other.get("byteOffset", 0) >= padded_end:
            other["byteOffset"] += shift
    view["byteLength"] = len(jpeg)
    binary = binary[:start] + payload + binary[padded_end:]
    doc["buffers"][0]["byteLength"] = len(binary)
    description = json.dumps(doc, separators=(",", ":")).encode()
    description += b" " * (-len(description) % 4)
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_bytes(struct.pack("<4sIIII", b"glTF", 2, 28 + len(description) + len(binary),
                                   len(description), 0x4E4F534A) + description
                       + struct.pack("<I4s", len(binary), b"BIN\0") + binary)


if __name__ == "__main__":
    main()
