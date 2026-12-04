"""Optimize embedded JPEG textures of empire_hotel_lite_raw.glb so total GLB size
is strictly <= 995 KB (< 1.00 MB!) at maximum possible visual quality."""
import struct, json, io, os
from PIL import Image

BRAIN = r'C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd'
IN_GLB = os.path.join(BRAIN, 'scratch', 'empire_hotel_lite_raw.glb')
OUT_GLB = os.path.join(BRAIN, 'scratch', 'empire_hotel_textured_under1mb.glb')
TARGET_BYTES = 990 * 1024  # strictly < 1.00 MB (1,024 KB)

data = open(IN_GLB, 'rb').read()
n = struct.unpack('<I', data[12:16])[0]
doc = json.loads(data[20:20 + n])
bin_start = 20 + n + 8
blob = data[bin_start:bin_start + struct.unpack('<I', data[20 + n:24 + n])[0]]

# Measure non-image bytes (geometry + JSON)
img_bvs = {im['bufferView']: im for im in doc.get('images', [])}
geom_bytes = sum(bv['byteLength'] for i, bv in enumerate(doc['bufferViews']) if i not in img_bvs)
print(f"Input raw lite GLB: {len(data)/1024:.1f} KB | Geometry={geom_bytes/1024:.1f} KB | Budget for images={(TARGET_BYTES - geom_bytes - 4096)/1024:.1f} KB")

# Load PIL images
pil_imgs = {}
for bv_idx, im in img_bvs.items():
    bv = doc['bufferViews'][bv_idx]
    raw = blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
    pil_imgs[bv_idx] = (im.get('name', f'img_{bv_idx}'), Image.open(io.BytesIO(raw)).convert('RGB'))

def build_with_profile(prof):
    new_views = {}
    for bv_idx, (name, pil_im) in pil_imgs.items():
        # Match profile rule
        if 'BaseColor' in name:
            max_sz, q = prof['bc_walls'] if 'Walls' in name else (prof['bc_join'] if 'Joinery' in name else prof['bc_roof'])
        elif 'Normal' in name:
            max_sz, q = prof['nrm_walls'] if 'Walls' in name else prof['nrm_other']
        else:
            max_sz, q = prof['orm']
        im_r = pil_im
        if max(im_r.size) > max_sz:
            im_r = im_r.resize((max_sz, max_sz), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        im_r.save(buf, format='JPEG', quality=q, optimize=True, progressive=False, subsampling=2 if q <= 82 else 0)
        new_views[bv_idx] = buf.getvalue()

    doc_copy = json.loads(json.dumps(doc))
    parts, offset = [], 0
    for i, bv in enumerate(doc_copy['bufferViews']):
        chunk = new_views.get(i, blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
        pad = (-offset) % 4
        parts.append(b'\0' * pad); offset += pad
        bv['byteOffset'] = offset; bv['byteLength'] = len(chunk)
        parts.append(chunk); offset += len(chunk)
    new_blob = b''.join(parts)
    new_blob += b'\0' * ((-len(new_blob)) % 4)
    doc_copy['buffers'][0]['byteLength'] = len(new_blob)
    js = json.dumps(doc_copy, separators=(',', ':')).encode('utf-8')
    js += b' ' * ((-len(js)) % 4)
    total = 12 + 8 + len(js) + 8 + len(new_blob)
    glb = struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<I4s', len(js), b'JSON') + js + struct.pack('<I4s', len(new_blob), b'BIN\x00') + new_blob
    return glb, {pil_imgs[k][0]: len(v) for k, v in new_views.items()}

# Ordered from highest quality -> more compact; pick the FIRST one strictly <= TARGET_BYTES!
profiles = [
    {'bc_walls': (2048, 80), 'bc_join': (1024, 80), 'bc_roof': (1024, 78), 'nrm_walls': (1024, 78), 'nrm_other': (512, 76), 'orm': (512, 74)},
    {'bc_walls': (1536, 80), 'bc_join': (1024, 78), 'bc_roof': (768, 76),  'nrm_walls': (768, 76),  'nrm_other': (512, 74), 'orm': (512, 72)},
    {'bc_walls': (1536, 76), 'bc_join': (1024, 75), 'bc_roof': (768, 74),  'nrm_walls': (768, 74),  'nrm_other': (512, 72), 'orm': (384, 70)},
    {'bc_walls': (1280, 78), 'bc_join': (896, 76),  'bc_roof': (640, 74),  'nrm_walls': (640, 74),  'nrm_other': (384, 72), 'orm': (384, 70)},
    {'bc_walls': (1280, 74), 'bc_join': (768, 74),  'bc_roof': (512, 72),  'nrm_walls': (512, 72),  'nrm_other': (384, 70), 'orm': (256, 68)},
    {'bc_walls': (1024, 76), 'bc_join': (768, 72),  'bc_roof': (512, 70),  'nrm_walls': (512, 70),  'nrm_other': (256, 68), 'orm': (256, 66)},
    {'bc_walls': (1024, 72), 'bc_join': (640, 70),  'bc_roof': (512, 68),  'nrm_walls': (384, 68),  'nrm_other': (256, 66), 'orm': (256, 64)},
    {'bc_walls': (1024, 66), 'bc_join': (512, 68),  'bc_roof': (512, 66),  'nrm_walls': (384, 64),  'nrm_other': (256, 62), 'orm': (256, 60)},
    {'bc_walls': (896, 66),  'bc_join': (512, 64),  'bc_roof': (384, 64),  'nrm_walls': (256, 62),  'nrm_other': (256, 60), 'orm': (128, 60)},
    {'bc_walls': (768, 64),  'bc_join': (512, 62),  'bc_roof': (384, 62),  'nrm_walls': (256, 60),  'nrm_other': (128, 60), 'orm': (128, 58)},
]

best_glb = None
best_sizes = None
for pi, prof in enumerate(profiles):
    glb, sizes = build_with_profile(prof)
    print(f"  Profile {pi}: total={len(glb)/1024:.1f} KB (images={sum(sizes.values())/1024:.1f} KB)")
    best_glb, best_sizes = glb, sizes
    if len(glb) <= TARGET_BYTES:
        print(f"  -> SELECTED Profile {pi}: {len(glb)/1024:.1f} KB <= {TARGET_BYTES/1024:.1f} KB!")
        break

with open(OUT_GLB, 'wb') as f:
    f.write(best_glb)
print(f"\nSAVED: {OUT_GLB} ({len(best_glb)/1024:.1f} KB = {len(best_glb)/(1024*1024):.3f} MB)")
for k, v in sorted(best_sizes.items()):
    print(f"  {k:22s}: {v/1024:6.1f} KB")
