"""Zone #24 : appartement urbain (assets/zone24/modules/appartement_urbain.glb) : les panneaux mauves / violets de l'atlas
recolorés en enduit beige-ocre (2026-11-26 ; préférence de l'utilisateur : pas de rose / violet). Seule l'image de couleur
de base du matériau principal est touchée (teinte ramenée vers 32°, saturation baissée, luminosité gardée ; masque doux
selon l'écart bleu-vert / rouge-vert, pour ne pas toucher la terre cuite ni les gris). Le GLB est réécrit (tampon binaire
recomposé). Sauvegarde .avant_mauve.
    python tools/zone24/recolorer_mauve.py [fichier.glb]"""
import json, struct, sys, io, shutil
from pathlib import Path
import numpy as np
from PIL import Image
f = Path(sys.argv[1] if len(sys.argv) > 1 else 'C:/dev/game/assets/zone24/modules/appartement_urbain.glb')
sv = f.with_name(f.name + '.avant_mauve')
if not sv.exists(): shutil.copy2(f, sv)
d = sv.read_bytes(); n = struct.unpack('<I', d[12:16])[0]; J = json.loads(d[20:20 + n]); B0 = 20 + n + 8
nb = struct.unpack('<I', d[20 + n:24 + n])[0]; BIN = d[B0:B0 + nb]
# images de couleur de base
cible = {J['textures'][m['pbrMetallicRoughness']['baseColorTexture']['index']]['source'] for m in J['materials']
         if 'baseColorTexture' in m.get('pbrMetallicRoughness', {}) and not m.get('name', '').startswith('cote_')}
vues = {}
for i in cible:
    im = J['images'][i]; v = J['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0)
    I = np.asarray(Image.open(io.BytesIO(BIN[o:o + v['byteLength']])).convert('RGB'), np.float32) / 255
    r, g, b = I[..., 0], I[..., 1], I[..., 2]
    w = np.clip((b - g + 0.01) / 0.03, 0, 1) * np.clip((r - g - 0.03) / 0.05, 0, 1)      # mauve / violet / rose : B >= G et R > G (terre cuite : B << G)
    L = 0.3 * r + 0.59 * g + 0.11 * b
    beige = np.array([1.0, 0.86, 0.66], np.float32)                                     # enduit beige-ocre (teinte ~32°)
    N = np.clip(L[..., None] * 1.12 * beige / (0.3 * beige[0] + 0.59 * beige[1] + 0.11 * beige[2]), 0, 1)
    O = I * (1 - w[..., None]) + N * w[..., None]
    print('image %d (%s) : %.1f %% des pixels recolorés' % (i, im.get('name'), 100 * (w > 0.5).mean()))
    buf = io.BytesIO(); Image.fromarray((O * 255 + 0.5).astype(np.uint8)).save(buf, 'JPEG' if im.get('mimeType') == 'image/jpeg' else 'PNG', quality=92)
    vues[im['bufferView']] = buf.getvalue()
# tampon recomposé (vues dans l'ordre, alignées sur 4 octets)
nouv = bytearray()
for k, v in enumerate(J['bufferViews']):
    o = v.get('byteOffset', 0); b = vues.get(k, BIN[o:o + v['byteLength']])
    while len(nouv) % 4: nouv += b'\0'
    v['byteOffset'] = len(nouv); v['byteLength'] = len(b); nouv += b
while len(nouv) % 4: nouv += b'\0'
J['buffers'][0]['byteLength'] = len(nouv)
js = json.dumps(J, separators=(',', ':')).encode()
while len(js) % 4: js += b' '
out = b'glTF' + struct.pack('<II', 2, 12 + 8 + len(js) + 8 + len(nouv)) + struct.pack('<I', len(js)) + b'JSON' + js + struct.pack('<I', len(nouv)) + b'BIN\0' + bytes(nouv)
f.write_bytes(out); print('ÉCRIT', f, len(out))
