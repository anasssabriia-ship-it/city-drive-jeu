"""Shrinks the textures inside GLB files: images larger than <max> pixels on
their longer side are resized (same format: JPEG stays JPEG, PNG keeps its
alpha). The original file is kept in <backup_dir> (same relative path).

Usage: python3 tools/shrink_textures.py <max> <backup_dir> <file.glb>...
  e.g. python3 tools/shrink_textures.py 1024 assets/old/full_textures assets/buildings/*.glb
"""
import sys, os, io, json, struct, shutil
from PIL import Image

limit, backup = int(sys.argv[1]), sys.argv[2]
for path in sys.argv[3:]:
    data = open(path, 'rb').read()
    n, = struct.unpack('<I', data[12:16])
    j = json.loads(data[20:20 + n])
    bin_start = 20 + n + 8
    blob = data[bin_start:bin_start + struct.unpack('<I', data[20 + n:24 + n])[0]]
    views = j['bufferViews']
    replaced = {}
    for im in j.get('images', []):
        if 'bufferView' not in im: continue
        bv = views[im['bufferView']]
        raw = blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        img = Image.open(io.BytesIO(raw))
        w, h = img.size
        if max(w, h) <= limit: continue
        s = limit / max(w, h)
        img = img.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
        out = io.BytesIO()
        if im.get('mimeType') == 'image/png' or img.format == 'PNG':
            img.save(out, 'PNG', optimize=True)
        else:
            img.convert('RGB').save(out, 'JPEG', quality=88)
        replaced[im['bufferView']] = out.getvalue()
    if not replaced:
        print(f'{path}: nothing to shrink')
        continue
    # Rebuild the binary chunk with every view, 4-byte aligned
    new_blob = bytearray()
    for i, bv in enumerate(views):
        chunk = replaced.get(i) or blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        new_blob += b'\0' * ((4 - len(new_blob) % 4) % 4)
        bv['byteOffset'] = len(new_blob)
        bv['byteLength'] = len(chunk)
        new_blob += chunk
    new_blob += b'\0' * ((4 - len(new_blob) % 4) % 4)
    j['buffers'][0]['byteLength'] = len(new_blob)
    text = json.dumps(j, separators=(',', ':')).encode()
    text += b' ' * ((4 - len(text) % 4) % 4)
    glb = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(text) + 8 + len(new_blob))
    glb += struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(new_blob), 0x004E4942) + bytes(new_blob)
    dest = os.path.join(backup, path)
    if not os.path.exists(dest):
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy2(path, dest)
    open(path, 'wb').write(glb)
    print(f'{path}: {len(replaced)} images, {len(data) // 1048576} -> {len(glb) // 1048576} MB')
