"""Raise Y height of marquages_quartiers_modifies.glb cleanly from 0.060 m to 0.075 m
(matching assets/ain_diab_lignes/marquages.glb so lines sit 2.1 cm above all ilots_ville asphalte patches)."""
import struct, json, shutil
import numpy as np
from pathlib import Path

NEW_Y = 0.075
SRC = Path(r'C:\dev\game\gemini_results\lignes_routes\marquages_quartiers_modifies.glb')
DST = Path(r'C:\dev\game\assets\marquages_gemini\marquages_quartiers_modifies.glb')

raw = bytearray(SRC.read_bytes())
jlen = struct.unpack('<I', raw[12:16])[0]
g = json.loads(raw[20:20 + jlen].decode('utf-8'))
bin_header_off = 20 + jlen
blen = struct.unpack('<I', raw[bin_header_off:bin_header_off + 4])[0]
bin_off = bin_header_off + 8
bin_data = bytearray(raw[bin_off:bin_off + blen])

updated = 0
for mesh in g.get('meshes', []):
    for prim in mesh.get('primitives', []):
        if 'POSITION' in prim.get('attributes', {}):
            acc = g['accessors'][prim['attributes']['POSITION']]
            bv = g['bufferViews'][acc['bufferView']]
            off = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
            cnt = acc['count']
            arr = np.frombuffer(bin_data, dtype='<f4', count=cnt * 3, offset=off).reshape(-1, 3).copy()
            old_min, old_max = float(arr[:, 1].min()), float(arr[:, 1].max())
            arr[:, 1] = NEW_Y
            bin_data[off:off + cnt * 12] = arr.tobytes()
            if 'min' in acc and len(acc['min']) == 3:
                acc['min'][1] = NEW_Y
            if 'max' in acc and len(acc['max']) == 3:
                acc['max'][1] = NEW_Y
            updated += cnt
            print(f'Updated {cnt} verts: Y {old_min:.4f}..{old_max:.4f} -> {NEW_Y:.4f} m')

json_bytes = json.dumps(g, separators=(',', ':')).encode('utf-8')
while len(json_bytes) % 4 != 0:
    json_bytes += b' '
while len(bin_data) % 4 != 0:
    bin_data += b'\x00'

total_len = 12 + 8 + len(json_bytes) + 8 + len(bin_data)
out = bytearray()
out += struct.pack('<III', 0x46546C67, 2, total_len)
out += struct.pack('<II', len(json_bytes), 0x4E4F534A) + json_bytes
out += struct.pack('<II', len(bin_data), 0x004E4942) + bin_data

SRC.write_bytes(out)
DST.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(SRC, DST)
print(f'Wrote {SRC} and {DST} ({len(out)/1024:.1f} KB, {updated} verts at Y={NEW_Y:.3f} m)')
