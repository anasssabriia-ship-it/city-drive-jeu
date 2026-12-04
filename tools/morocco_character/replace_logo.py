"""Remplace le logo de marque (Puma) du maillot par une marque générique (2026-11-07, demande de l'utilisateur ; règle du
projet : pas de vraies marques). Agit sur un GLB du personnage marocain de Codex, sur place :
    python3 tools/morocco_character/replace_logo.py assets/characters/morocco/morocco.glb [autres.glb]
Logo repéré dans la texture couleur 1024 x 1024 (zone LOGO) ; ses pixels clairs sont effacés par reconstitution
(cv2.inpaint) dans la couleur, le relief (normal) et la rugosité, puis un chevron blanc générique est peint en couleur.
À relancer après prepare_provided.py (qui repart du modèle fourni)."""
import sys, json, struct, io, os
import numpy as np, cv2
from PIL import Image, ImageDraw

LOGO = (760, 498, 806, 538)          # x0, y0, x1, y1 dans la texture 1024 (relevé sur texture_diffuse)

def patch(img, kind, mask):
    a = np.asarray(img.convert('RGB'))
    s = img.size[0] / 1024
    m = cv2.resize(mask, img.size, interpolation=cv2.INTER_NEAREST)
    out = cv2.inpaint(a, m, max(3, int(5 * s)), cv2.INPAINT_TELEA)
    im = Image.fromarray(out)
    if kind == 'diffuse':           # chevron blanc générique (pas une marque existante), même taille que l'ancien logo
        d = ImageDraw.Draw(im); cx, cy = 783 * s, 518 * s; w, h, t = 13 * s, 10 * s, 4.5 * s
        d.polygon([(cx - w, cy + h), (cx, cy - h), (cx + w, cy + h), (cx + w - t, cy + h), (cx, cy - h + t * 1.8), (cx - w + t, cy + h)], fill=(244, 242, 236))
    return im

def run(path):
    data = open(path, 'rb').read()
    n = struct.unpack('<I', data[12:16])[0]; doc = json.loads(data[20:20 + n])
    b0 = 20 + n + 8; blob = data[b0:b0 + struct.unpack('<I', data[20 + n:24 + n])[0]]
    imgs = doc['images']
    def raw(i):
        bv = doc['bufferViews'][imgs[i]['bufferView']]; return blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
    kinds = {}
    for i, im in enumerate(imgs):
        nm = im.get('name', '')
        kinds[i] = 'diffuse' if 'diffuse' in nm else 'normal' if 'normal' in nm else 'rough' if 'rough' in nm else None
    di = next(i for i, k in kinds.items() if k == 'diffuse')
    col = np.asarray(Image.open(io.BytesIO(raw(di))).convert('RGB').resize((1024, 1024))).astype(np.int32)
    x0, y0, x1, y1 = LOGO
    mask = np.zeros((1024, 1024), np.uint8)
    zone = col[y0:y1, x0:x1]
    light = (zone.min(-1) > 120) & (zone[..., 1] > 100)          # blanc / rose clair sur le rouge
    if light.sum() < 15:
        print(path, ': logo déjà remplacé (rien de clair dans la zone)'); return
    mask[y0:y1, x0:x1] = light.astype(np.uint8) * 255
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
    new = {}
    for i, k in kinds.items():
        if not k: continue
        src = Image.open(io.BytesIO(raw(i)))
        im = patch(src, k, mask)
        buf = io.BytesIO()
        if imgs[i]['mimeType'] == 'image/jpeg': im.save(buf, 'JPEG', quality=93)
        else: im.save(buf, 'PNG', optimize=True)
        new[imgs[i]['bufferView']] = buf.getvalue()
    parts, off = [], 0
    for i, bv in enumerate(doc['bufferViews']):
        chunk = new.get(i, blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
        pad = (-off) % 4; parts.append(b'\0' * pad); off += pad
        bv['byteOffset'] = off; bv['byteLength'] = len(chunk); parts.append(chunk); off += len(chunk)
    nb = b''.join(parts); nb += b'\0' * ((-len(nb)) % 4); doc['buffers'][0]['byteLength'] = len(nb)
    js = json.dumps(doc, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(nb)))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js); f.write(struct.pack('<II', len(nb), 0x004E4942) + nb)
    os.replace(tmp, path)
    print(path, ': logo remplacé,', int(light.sum()), 'pixels effacés')

for p in sys.argv[1:]: run(p)
