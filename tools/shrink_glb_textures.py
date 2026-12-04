"""Shrinks the textures of .glb models in place to at most MAX px (JPEG
q90, PNG kept for images with transparency): a 8192 x 8192 texture takes
256 MB once decoded, and a few of them exhaust the game's memory. The
geometry is not touched. Skips models already at most MAX.

    python3 tools/shrink_glb_textures.py [--max 2048] <model.glb> ...
"""
import sys, json, struct, io
from PIL import Image

args = sys.argv[1:]
MAX = 2048
if args[:1] == ['--max']:
    MAX, args = int(args[1]), args[2:]

for path in args:
    data = open(path, 'rb').read()
    n = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + n])
    bin_start = 20 + n + 8
    blob = data[bin_start:bin_start + struct.unpack('<I', data[20 + n:24 + n])[0]]
    changed = False
    new_views = {}
    for im in doc.get('images', []):
        if im.get('mimeType') == 'image/ktx2': continue   # (copies KTX2, tools/glb_to_ktx2.py)
        bv = doc['bufferViews'][im['bufferView']]
        raw = blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        img = Image.open(io.BytesIO(raw))
        if max(img.size) <= MAX: continue
        scale = MAX / max(img.size)
        img = img.resize((max(1, round(img.size[0] * scale)), max(1, round(img.size[1] * scale))), Image.LANCZOS)
        out = io.BytesIO()
        if img.mode in ('RGBA', 'LA', 'P') and 'A' in img.getbands():
            img.save(out, 'PNG', optimize=True)
            im['mimeType'] = 'image/png'
        else:
            img.convert('RGB').save(out, 'JPEG', quality=90)
            im['mimeType'] = 'image/jpeg'
        new_views[im['bufferView']] = out.getvalue()
        changed = True
    if not changed:
        continue
    # rebuild the binary chunk: every buffer view copied, the images replaced
    parts, offset = [], 0
    for i, bv in enumerate(doc['bufferViews']):
        chunk = new_views.get(i, blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
        pad = (-offset) % 4
        parts.append(b'\0' * pad)
        offset += pad
        bv['byteOffset'] = offset
        bv['byteLength'] = len(chunk)
        parts.append(chunk)
        offset += len(chunk)
    new_blob = b''.join(parts)
    new_blob += b'\0' * ((-len(new_blob)) % 4)
    doc['buffers'][0]['byteLength'] = len(new_blob)
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * ((-len(js)) % 4)
    total = 12 + 8 + len(js) + 8 + len(new_blob)
    with open(path, 'wb') as f:
        f.write(struct.pack('<III', 0x46546C67, 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
        f.write(struct.pack('<II', len(new_blob), 0x004E4942) + new_blob)
    print('shrunk', path, len(data) // 1048576, '->', total // 1048576, 'MB')
