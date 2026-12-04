"""Convertit les textures d'un modèle .glb en KTX2 (Basis UASTC + zstd, mipmaps précalculés), extension glTF
KHR_texture_basisu. Pourquoi (2026-11-06) : une texture JPEG/PNG doit être décodée puis envoyée et réduite
(mipmaps) par la carte graphique au moment où le quartier apparaît (à-coups de 100-400 ms) et occupe 4 octets
par pixel ; en KTX2 elle est transcodée dans un fil à part (KTX2Loader) en BC7, envoyée telle quelle avec ses
mipmaps, et occupe 1 octet par pixel.
    python3 tools/glb_to_ktx2.py [--max 2048] [--quality 2] in.glb [out.glb]      (sans out : sur place)
Couleur (baseColor, emissive) en sRGB, le reste (normales, rugosité/métal, occlusion) en linéaire. Côtés
ramenés à un multiple de 4 (blocs 4 x 4). Outil : toktx (KTX-Software 4.3.2, trouvé par tools/chemins.py)."""
import sys, os, json, struct, io, subprocess, tempfile
from pathlib import Path
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from chemins import TOKTX

if not TOKTX: sys.exit('toktx introuvable (KTX-Software 4.3.2) : installer, ou définir la variable TOKTX')
KTX = Path(TOKTX).resolve().parents[1]   # (dossier d'installation : bin/toktx, lib/)
args = sys.argv[1:]
MAX, QUALITY = 2048, 2
while args and args[0].startswith('--'):
    if args[0] == '--max': MAX, args = int(args[1]), args[2:]
    elif args[0] == '--quality': QUALITY, args = int(args[1]), args[2:]
    else: sys.exit('option inconnue ' + args[0])
src = args[0]; dst = args[1] if len(args) > 1 else src

data = open(src, 'rb').read()
n = struct.unpack('<I', data[12:16])[0]
doc = json.loads(data[20:20 + n])
bin_start = 20 + n + 8
blob = data[bin_start:bin_start + struct.unpack('<I', data[20 + n:24 + n])[0]]

# usage de chaque image : couleur (sRGB) ou données (linéaire)
srgb = set(); linear = set()
def tex_image(ti):
    t = doc['textures'][ti]
    return t.get('source', t.get('extensions', {}).get('KHR_texture_basisu', {}).get('source'))
for m in doc.get('materials', []):
    pbr = m.get('pbrMetallicRoughness', {})
    for key, dest in (('baseColorTexture', srgb), ('metallicRoughnessTexture', linear)):
        if key in pbr: dest.add(tex_image(pbr[key]['index']))
    for key, dest in (('emissiveTexture', srgb), ('normalTexture', linear), ('occlusionTexture', linear)):
        if key in m: dest.add(tex_image(m[key]['index']))
    for ext in m.get('extensions', {}).values():   # (extensions : couleur si le nom le dit, sinon linéaire)
        if isinstance(ext, dict):
            for k, v in ext.items():
                if isinstance(v, dict) and 'index' in v: (srgb if 'olor' in k else linear).add(tex_image(v['index']))

env = dict(os.environ, LD_LIBRARY_PATH=str(KTX / 'lib'))
new_views, converted, before, after = {}, 0, 0, 0
with tempfile.TemporaryDirectory() as tmp:
    for i, im in enumerate(doc.get('images', [])):
        if im.get('mimeType') == 'image/ktx2' or 'bufferView' not in im: continue
        bv = doc['bufferViews'][im['bufferView']]
        raw = blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        img = Image.open(io.BytesIO(raw))
        alpha = 'A' in img.getbands() or (img.mode == 'P' and 'transparency' in img.info)
        img = img.convert('RGBA' if alpha else 'RGB')
        w, h = img.size
        k = min(1, MAX / max(w, h))
        nw, nh = max(4, round(w * k / 4) * 4), max(4, round(h * k / 4) * 4)
        if (nw, nh) != (w, h): img = img.resize((nw, nh), Image.LANCZOS)
        png = os.path.join(tmp, f'{i}.png'); out = os.path.join(tmp, f'{i}.ktx2')
        img.save(png)
        lin = i in linear and i not in srgb
        cmd = [TOKTX,'--t2', '--encode', 'uastc', '--uastc_quality', str(QUALITY), '--uastc_rdo_l', '1.0',
               '--zcmp', '18', '--genmipmap', '--assign_oetf', 'linear' if lin else 'srgb']
        if lin: cmd += ['--assign_primaries', 'none']
        r = subprocess.run(cmd + [out, png], env=env, capture_output=True, text=True)
        if r.returncode: sys.exit(f'toktx a échoué sur l\'image {i} : {r.stderr[:400]}')
        ktx = open(out, 'rb').read()
        before += len(raw); after += len(ktx)
        new_views[im['bufferView']] = ktx
        im['mimeType'] = 'image/ktx2'; im.pop('uri', None)
        converted += 1

if not converted:
    print('rien à convertir', src); sys.exit(0)
for t in doc.get('textures', []):
    if 'source' in t and doc['images'][t['source']].get('mimeType') == 'image/ktx2':
        t.setdefault('extensions', {})['KHR_texture_basisu'] = {'source': t.pop('source')}
for key in ('extensionsUsed', 'extensionsRequired'):
    doc[key] = sorted(set(doc.get(key, [])) | {'KHR_texture_basisu'})

parts, offset = [], 0
for i, bv in enumerate(doc['bufferViews']):
    chunk = new_views.get(i, blob[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
    pad = (-offset) % 4
    parts.append(b'\0' * pad); offset += pad
    bv['byteOffset'] = offset; bv['byteLength'] = len(chunk)
    parts.append(chunk); offset += len(chunk)
new_blob = b''.join(parts); new_blob += b'\0' * ((-len(new_blob)) % 4)
doc['buffers'][0]['byteLength'] = len(new_blob)
js = json.dumps(doc, separators=(',', ':')).encode(); js += b' ' * ((-len(js)) % 4)
total = 12 + 8 + len(js) + 8 + len(new_blob)
tmp_dst = dst + '.tmp'   # (écrit à côté puis renommé : jamais de copie à moitié écrite)
with open(tmp_dst, 'wb') as f:
    f.write(struct.pack('<III', 0x46546C67, 2, total))
    f.write(struct.pack('<II', len(js), 0x4E4F534A) + js)
    f.write(struct.pack('<II', len(new_blob), 0x004E4942) + new_blob)
os.replace(tmp_dst, dst)
print(f'{src} -> {dst} : {converted} textures, {before / 1e6:.1f} -> {after / 1e6:.1f} Mo d\'images, fichier {len(data) / 1e6:.1f} -> {total / 1e6:.1f} Mo')
