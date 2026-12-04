"""Agrandit les petites textures d'un glb, sans rien toucher d'autre (géométrie, matières, noeuds : octets identiques) :
couleur de base / émission <= LIMITE px -> Real-ESRGAN x4 (tools/upscale_x4.py), plafonné à MAXPX ; normales et autres
cartes -> bicubique au même facteur (Real-ESRGAN invente des bords sur une carte de normales). Format d'origine gardé
(PNG avec alpha reste PNG). Pour les modèles de Codex faits d'extraits de photos de 100 à 768 px étirés sur des façades.
    python3 tools/affiner_flous/agrandir_glb.py <in.glb> <out.glb> [--limite 1024] [--max 3072]"""
import sys, json, struct, io, os, subprocess, tempfile
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
args = sys.argv[1:]; IN, OUT = args[:2]
LIM = int(args[args.index('--limite') + 1]) if '--limite' in args else 1024
MAXPX = int(args[args.index('--max') + 1]) if '--max' in args else 3072
COULEUR_SEULE = '--couleur-seule' in args               # (normales et autres cartes laissées telles quelles)
UP = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'upscale_x4.py')
raw = open(IN, 'rb').read(); n = struct.unpack('<I', raw[12:16])[0]; J = json.loads(raw[20:20 + n])
bin_ = raw[28 + n:28 + n + struct.unpack('<I', raw[20 + n:24 + n])[0]]
role = {}
for m in J.get('materials', []):
    p = m.get('pbrMetallicRoughness', {})
    for key, r in ((p.get('baseColorTexture'), 'couleur'), (m.get('emissiveTexture'), 'couleur'), (m.get('normalTexture'), 'autre'),
                   (p.get('metallicRoughnessTexture'), 'autre'), (m.get('occlusionTexture'), 'autre')):
        if key:
            t = J['textures'][key['index']]; s = t.get('source')
            if s is None: continue
            role[s] = 'autre' if role.get(s) == 'autre' or r == 'autre' else 'couleur'
neuf = {}; tmp = tempfile.mkdtemp()
for i, im in enumerate(J.get('images', [])):
    if 'bufferView' not in im: continue
    bv = J['bufferViews'][im['bufferView']]; o = bv.get('byteOffset', 0); data = bin_[o:o + bv['byteLength']]
    img = Image.open(io.BytesIO(data)); w, h = img.size
    if max(w, h) > LIM: continue
    if COULEUR_SEULE and role.get(i, 'couleur') != 'couleur': continue
    f = min(4, MAXPX / max(w, h))
    if f <= 1.05: continue
    alpha = img.mode in ('RGBA', 'LA') or 'transparency' in img.info
    nw, nh = max(1, round(w * f)), max(1, round(h * f))
    if role.get(i, 'couleur') == 'couleur' and min(w, h) >= 16:
        p_in, p_out = f'{tmp}/{i}.png', f'{tmp}/{i}_x4.png'
        img.convert('RGB').save(p_in)
        env = {k: v for k, v in os.environ.items() if not k.startswith('PYTHON')}
        subprocess.run([os.environ.get('PY_TORCH', os.path.expanduser('~/anaconda3/bin/python3')), UP, p_in, p_out], check=True, env=env, stdout=subprocess.DEVNULL)
        big = Image.open(p_out).convert('RGB').resize((nw, nh), Image.LANCZOS)
        if alpha: big.putalpha(img.convert('RGBA').getchannel('A').resize((nw, nh), Image.BICUBIC))
    else:
        big = img.resize((nw, nh), Image.BICUBIC)
    b = io.BytesIO()
    if im.get('mimeType') == 'image/png' or alpha: big.save(b, 'PNG', optimize=True); im['mimeType'] = 'image/png'
    else: big.convert('RGB').save(b, 'JPEG', quality=92); im['mimeType'] = 'image/jpeg'
    neuf[im['bufferView']] = b.getvalue()
    print(f'  image {i} {role.get(i, "couleur")}: {w}x{h} -> {nw}x{nh}')
# --- nouveau BIN : bufferViews recopiés dans l'ordre, alignés sur 4 octets
out = bytearray()
for k, bv in enumerate(J['bufferViews']):
    o = bv.get('byteOffset', 0); data = neuf.get(k, bin_[o:o + bv['byteLength']])
    while len(out) % 4: out.append(0)
    bv['byteOffset'] = len(out); bv['byteLength'] = len(data); out += data
while len(out) % 4: out.append(0)
J['buffers'][0]['byteLength'] = len(out)
js = json.dumps(J, separators=(',', ':')).encode()
js += b' ' * ((4 - len(js) % 4) % 4)
total = 12 + 8 + len(js) + 8 + len(out)
with open(OUT, 'wb') as f:
    f.write(struct.pack('<4sII', b'glTF', 2, total)); f.write(struct.pack('<I4s', len(js), b'JSON')); f.write(js)
    f.write(struct.pack('<I4s', len(out), b'BIN\x00')); f.write(out)
print('écrit', OUT, len(neuf), 'images agrandies', os.path.getsize(IN) // 1000, '->', os.path.getsize(OUT) // 1000, 'ko')
