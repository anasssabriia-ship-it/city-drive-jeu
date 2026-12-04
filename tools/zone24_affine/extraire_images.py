"""Extrait les images d'un glb dans un dossier (nom = <glb>__<nom image>.<ext>)."""
import json, struct, sys, os
p, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); bin0 = 20 + n + 8
for i, im in enumerate(g.get('images', [])):
    bv = g['bufferViews'][im['bufferView']]; o = bin0 + bv.get('byteOffset', 0)
    ext = 'jpg' if 'jpeg' in im['mimeType'] else 'png'
    f = os.path.join(out, '%s__%d_%s.%s' % (os.path.basename(p)[:-4], i, im.get('name', 'img'), ext)); open(f, 'wb').write(b[o:o + bv['byteLength']]); print(f)
