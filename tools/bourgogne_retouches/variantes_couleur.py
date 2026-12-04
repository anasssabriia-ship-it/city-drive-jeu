"""Variantes de couleur (2026-11-26, l'utilisateur : « tu peux changer les couleurs pour avoir des immeubles différents entre
blanc, beige, gris, dégradation de ces couleurs ») de assets/bourgonne/torbellinos.glb et angle_bandeaux.glb.
Recolore UNIQUEMENT l'enduit des façades : dans chaque texture embarquée, masque doux sur la chrominance (YCbCr) proche de
celle de l'enduit (mesurée sur la petite texture « mur ») et sur la luminance (les vitrines, fenêtres, enseignes, volets
sombres et bandeaux bruns restent tels quels) ; la luminance d'origine (salissures, écaillures) est gardée, mise à
l'échelle de la teinte visée. Les couleurs unies des matières « enduit / beton / tableau » des Torbellinos (enduit beige
uni) suivent. Même géométrie : le GLB est recopié, seules les images et ces facteurs changent.
    python tools/bourgogne_retouches/variantes_couleur.py  ->  assets/bourgonne/variantes/<cle>_<blanc|beige|gris>.glb"""
import json, struct, io
from pathlib import Path
import numpy as np
from PIL import Image
R = Path('C:/dev/game'); SRC = R / 'assets/bourgonne'; OUT = SRC / 'variantes'; OUT.mkdir(exist_ok=True)
TEINTES = {'blanc': (230, 226, 214), 'beige': (214, 194, 158), 'gris': (176, 174, 168)}
UNIS = {'torbellinos': ('enduit', 'beton', 'tableau'), 'angle_bandeaux': ()}   # matières unies couleur d'enduit


def ycc(rgb):
    return np.asarray(Image.new('RGB', (1, 1), tuple(rgb)).convert('YCbCr').getpixel((0, 0)), float)


def lire(f):
    b = f.read_bytes(); l = struct.unpack_from('<I', b, 12)[0]; j = json.loads(b[20:20 + l])
    o = 20 + l; lb = struct.unpack_from('<I', b, o)[0]; return j, bytearray(b[o + 8:o + 8 + lb])


def ecrire(f, j, vues):
    """vues : liste des octets de chaque bufferView (dans l'ordre) -> nouveau BIN, décalages recalculés."""
    binb = bytearray()
    for i, v in enumerate(vues):
        j['bufferViews'][i]['byteOffset'] = len(binb); j['bufferViews'][i]['byteLength'] = len(v); binb += v
        binb += b'\0' * (-len(binb) % 4)
    j['buffers'][0]['byteLength'] = len(binb)
    js = json.dumps(j, separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4)
    tot = 12 + 8 + len(js) + 8 + len(binb)
    f.write_bytes(struct.pack('<III', 0x46546C67, 2, tot) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(binb), 0x004E4942) + bytes(binb))


def recolore(im, ref, cible):
    """ref = (Y, Cb, Cr) de l'enduit d'origine ; cible = (Y, Cb, Cr) visé."""
    a = np.asarray(im.convert('YCbCr')).astype(np.float32); Y, cb, cr = a[..., 0], a[..., 1], a[..., 2]
    d = np.hypot(cb - ref[1], cr - ref[2])
    m = np.clip(1 - (d - 7) / 9, 0, 1) * np.clip((Y - 85) / 45, 0, 1)
    k = cible[0] / ref[0]
    Yn = np.clip(Y * k, 0, 255)
    cbn = cible[1] + (cb - ref[1]) * .4; crn = cible[2] + (cr - ref[2]) * .4
    out = np.stack([Y * (1 - m) + Yn * m, cb * (1 - m) + cbn * m, cr * (1 - m) + crn * m], -1)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'YCbCr').convert('RGB'), m


for cle in ('torbellinos', 'angle_bandeaux'):
    j0, bin0 = lire(SRC / (cle + '.glb'))
    mur = np.asarray(Image.open(SRC / 'textures' / cle / 'mur.jpg').convert('YCbCr')).reshape(-1, 3)
    ref = np.median(mur, 0).astype(float)
    for nom, rgb in TEINTES.items():
        j = json.loads(json.dumps(j0)); bv = j['bufferViews']
        vues = [bytes(bin0[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]) for v in bv]
        for im_ in j['images']:
            i = im_['bufferView']; src = Image.open(io.BytesIO(vues[i])).convert('RGB')
            img, m = recolore(src, ref, ycc(rgb)); s = io.BytesIO(); img.save(s, 'JPEG', quality=90); vues[i] = s.getvalue()
            im_['mimeType'] = 'image/jpeg'
            if nom == 'beige': Image.fromarray((m * 255).astype(np.uint8)).save(R / 'assets/bourgogne_retouches/rendus' / ('masque_%s_%s.png' % (cle, im_.get('name', i))))
        lin = [(c / 255) ** 2.2 for c in rgb]
        for mt in j['materials']:
            if mt['name'] in UNIS[cle]:
                p = mt.setdefault('pbrMetallicRoughness', {}); f0 = p.get('baseColorFactor', [1, 1, 1, 1])
                lum = (sum(f0[:3]) / 3) / (sum((c / 255) ** 2.2 for c in (231, 211, 155)) / 3)   # (garde l'écart de clarté)
                p['baseColorFactor'] = [min(1, c * lum) for c in lin] + [1]
        ecrire(OUT / ('%s_%s.glb' % (cle, nom)), j, vues)
        print(cle, nom, (OUT / ('%s_%s.glb' % (cle, nom))).stat().st_size // 1024, 'ko')
