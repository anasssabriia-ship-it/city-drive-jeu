"""Réécrit un .glb en remplaçant certaines images (2026-12-03) : carte métal/rugosité PNG -> JPEG plus petite.
Le glTF accepte le JPEG pour toutes les cartes ; seuls les bufferViews des images changent, le reste est recopié.
    python tools/immeuble_residentiel_urbain/repack_textures.py entree.glb sortie.glb NomImage=taille:qualite [...]"""
import sys, json, struct, io
from PIL import Image
src, dst, regles = sys.argv[1], sys.argv[2], dict(a.split('=') for a in sys.argv[3:])
f = open(src, 'rb').read()
l = struct.unpack('<I', f[12:16])[0]; j = json.loads(f[20:20 + l]); b0 = 20 + l; bl = struct.unpack('<I', f[b0:b0 + 4])[0]; B = f[b0 + 8:b0 + 8 + bl]
bv = j['bufferViews']; nouv = {}
for im in j['images']:
    if im.get('name') in regles:
        t, q = map(int, regles[im['name']].split(':')); v = bv[im['bufferView']]
        I = Image.open(io.BytesIO(B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])).convert('RGB')
        if max(I.size) > t: I = I.resize((t, t * I.size[1] // I.size[0]), Image.LANCZOS)
        o = io.BytesIO(); I.save(o, 'JPEG', quality=q, optimize=True); nouv[im['bufferView']] = o.getvalue(); im['mimeType'] = 'image/jpeg'
        print('IMAGE', im['name'], v['byteLength'] / 1e6, '->', len(nouv[im['bufferView']]) / 1e6, 'Mo')
out = bytearray()
for i, v in enumerate(bv):
    d = nouv.get(i, B[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']])
    while len(out) % 4: out += b'\0'
    v['byteOffset'] = len(out); v['byteLength'] = len(d); out += d
while len(out) % 4: out += b'\0'
j['buffers'][0]['byteLength'] = len(out)
js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * ((4 - len(js) % 4) % 4)
total = 12 + 8 + len(js) + 8 + len(out)
open(dst, 'wb').write(struct.pack('<III', 0x46546C67, 2, total) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(out), 0x004E4942) + out)
print('ECRIT', dst, total / 1e6, 'Mo')
