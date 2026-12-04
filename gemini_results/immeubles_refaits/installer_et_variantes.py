"""Installe nos 14 immeubles v5 dans assets/bourgonne/ (avec sauvegardes) et regenere proprement
toutes les variantes deja presentes en jeu dans assets/bourgogne4/ (beige_court + variantes _c1.._c3
sans jamais toucher aux cartes normales, toits, enseignes, volets, vitres ou stores)."""
import io
import json
import shutil
import struct
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter

JEU = Path(r'C:\dev\game')
SRC_V5 = JEU / r'gemini_results\immeubles_refaits\glbs_photo'
DIR_BOURGONNE = JEU / r'assets\bourgonne'
DIR_B4 = JEU / r'assets\bourgogne4'
BLENDER = r'C:\Program Files\Blender Foundation\Blender 5.0\blender.exe'
CUT_SCRIPT = JEU / r'gemini_results\immeubles_refaits\cut_beige_court_v5.py'
BAK_SUFFIX = '.avant_gemini_v5_20261128'

ALL_14 = [
    'barre_blanche', 'beige_climatiseurs', 'blanc_courbe', 'blanc_palmiers',
    'boulevard_jaune', 'mixte_bleu', 'moderniste_bas', 'ocre_paraboles',
    'oriels', 'pluriel', 'quatre_couleurs', 'rangee_pastel',
    'residence_beige_angle', 'saham',
]

# Exact palette from tools/bourgogne4/couleurs.py & assets/bourgogne4/couleurs.json
PALETTE = dict(
    creme=(232, 220, 192),
    sable=(214, 192, 152),
    rose=(226, 192, 178),
    blanc=(236, 234, 226),
    ocre=(212, 178, 124),
    perle=(206, 208, 204),
)

# Color variants deployed in assets/bourgogne4/ (from couleurs.json & manifeste.json)
VARIANTS = {
    'beige_climatiseurs': [1, 2],
    'beige_court': [1, 2],
    'pluriel': [1, 2, 3],
    'quatre_couleurs': [1, 2, 3],
    'saham': [1, 2, 3],
}

IMG_EXCLUDE = ('nrm', 'normal', 'shutter', 'roof', 'wood', 'sign', 'awning', 'glass', 'iron', 'marble', 'stone', 'toit', 'pierre', 'tole')
MAT_RECOLOR_PREFIXES = (
    'm_arch', 'm_cornerbeige', 'm_cornercurve', 'm_cornerseam', 'm_cornerchamfer',
    'm_balconyslab', 'm_reveal', 'm_wallphoto', 'enduit', 'tableau', 'beton',
)
MAT_NEVER_RECOLOR = (
    'glass', 'frame', 'iron', 'garage', 'shutter', 'roof', 'ac', 'shadow',
    'charcoal', 'awning', 'sign', 'dish', 'wood', 'marble', 'stone', 'conc',
)


def lin(x):
    return np.power(np.clip(x, 0.0, 1.0), 2.2)


def srgb(x):
    return np.power(np.clip(x, 0.0, 1.0), 1.0 / 2.2)


def backup_once(path: Path):
    if path.exists():
        bak = path.with_name(path.name + BAK_SUFFIX)
        if not bak.exists():
            shutil.copy2(path, bak)


def lire_glb(f: Path):
    d = f.read_bytes()
    n = struct.unpack('<I', d[12:16])[0]
    Jd = json.loads(d[20:20 + n])
    o = 20 + n
    bl = struct.unpack('<I', d[o:o + 4])[0]
    B = d[o + 8:o + 8 + bl]
    return Jd, B


def ecrire_glb(f: Path, Jd, vues):
    B = bytearray()
    for i, v in enumerate(vues):
        while len(B) % 4:
            B.append(0)
        Jd['bufferViews'][i]['byteOffset'] = len(B)
        Jd['bufferViews'][i]['byteLength'] = len(v)
        Jd['bufferViews'][i]['buffer'] = 0
        B += v
    while len(B) % 4:
        B.append(0)
    Jd['buffers'] = [dict(byteLength=len(B))]
    js = json.dumps(Jd, separators=(',', ':')).encode()
    while len(js) % 4:
        js += b' '
    tot = 12 + 8 + len(js) + 8 + len(B)
    f.write_bytes(
        struct.pack('<III', 0x46546C67, 2, tot)
        + struct.pack('<II', len(js), 0x4E4F534A) + js
        + struct.pack('<II', len(B), 0x004E4942) + bytes(B)
    )


def masque_enduit(a):
    """Masque doux (0..1) des pixels d'enduit clair peu sature (preserve vitres, enseignes, stores, menuiseries)."""
    mx, mn = a.max(2), a.min(2)
    L = a.mean(2)
    sat = (mx - mn) / np.maximum(mx, 1e-3)
    bleu = a[..., 2] - a[..., 0]
    w = (
        np.clip((L - 0.42) / 0.12, 0.0, 1.0)
        * np.clip((0.40 - sat) / 0.12, 0.0, 1.0)
        * np.clip((0.06 - bleu) / 0.06, 0.0, 1.0)
    )
    m = Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    return np.asarray(m, float) / 255.0


def non_color_image_indices(Jd):
    """Indices d'images utilises en normalTexture / occlusionTexture / metallicRoughnessTexture -> JAMAIS recolorer."""
    protected = set()
    texs = Jd.get('textures', [])
    for mat in Jd.get('materials', []):
        for key in ('normalTexture', 'occlusionTexture'):
            info = mat.get(key)
            if isinstance(info, dict) and 'index' in info:
                ti = info['index']
                if ti < len(texs) and 'source' in texs[ti]:
                    protected.add(texs[ti]['source'])
        pbr = mat.get('pbrMetallicRoughness', {})
        mrt = pbr.get('metallicRoughnessTexture')
        if isinstance(mrt, dict) and 'index' in mrt:
            ti = mrt['index']
            if ti < len(texs) and 'source' in texs[ti]:
                protected.add(texs[ti]['source'])
    return protected


def should_recolor_image(idx, im, protected):
    if idx in protected or 'bufferView' not in im:
        return False
    nom = (im.get('name') or '').lower()
    if any(ex in nom for ex in IMG_EXCLUDE):
        return False
    return True


def should_recolor_mat(mat_name: str):
    nm = mat_name.lower().split('.')[0]
    if any(bad in nm for bad in MAT_NEVER_RECOLOR):
        return False
    return any(nm.startswith(pref) for pref in MAT_RECOLOR_PREFIXES)


def couleur_moyenne_enduit(Jd, B):
    protected = non_color_image_indices(Jd)
    S, W = np.zeros(3), 0.0
    for idx, im in enumerate(Jd.get('images', [])):
        if not should_recolor_image(idx, im, protected):
            continue
        v = Jd['bufferViews'][im['bufferView']]
        o = v.get('byteOffset', 0)
        a = np.asarray(Image.open(io.BytesIO(B[o:o + v['byteLength']])).convert('RGB').resize((256, 256)), float) / 255.0
        w = masque_enduit(a)
        S += (lin(a) * w[..., None]).sum((0, 1))
        W += w.sum()
    return S / max(W, 1.0)


def generer_variante(src_glb: Path, dst_glb: Path, cible_nom: str, quality: int = 86):
    Jd, B = lire_glb(src_glb)
    m = couleur_moyenne_enduit(Jd, B)
    t = lin(np.array(PALETTE[cible_nom], float) / 255.0)
    g = np.clip(t / np.maximum(m, 1e-3), 0.62, 1.55)
    protected = non_color_image_indices(Jd)

    vues = []
    for v in Jd['bufferViews']:
        o = v.get('byteOffset', 0)
        vues.append(bytes(B[o:o + v['byteLength']]))

    n_im = 0
    for idx, im in enumerate(Jd.get('images', [])):
        if not should_recolor_image(idx, im, protected):
            continue
        bi = im['bufferView']
        I0 = Image.open(io.BytesIO(vues[bi]))
        a = np.asarray(I0.convert('RGB'), float) / 255.0
        w = masque_enduit(a)[..., None]
        L = lin(a)
        a2 = srgb(L * (1.0 - w) + L * g * w)
        buf = io.BytesIO()
        Image.fromarray((a2 * 255 + 0.5).astype(np.uint8)).save(buf, 'JPEG', quality=quality, optimize=True)
        im['mimeType'] = 'image/jpeg'
        vues[bi] = buf.getvalue()
        n_im += 1

    n_mat = 0
    for mat in Jd.get('materials', []):
        nm = mat.get('name') or ''
        pbr = mat.get('pbrMetallicRoughness', {})
        if should_recolor_mat(nm) and 'baseColorTexture' not in pbr and 'baseColorFactor' in pbr:
            c = np.array(pbr['baseColorFactor'][:3], float)
            pbr['baseColorFactor'][:3] = [float(x) for x in np.clip(c * g, 0.0, 1.0)]
            n_mat += 1

    backup_once(dst_glb)
    ecrire_glb(dst_glb, Jd, vues)
    kb = dst_glb.stat().st_size / 1024.0
    if kb > 2450.0 and quality > 76:
        return generer_variante(src_glb, dst_glb, cible_nom, quality=76)
    print(f'  VARIANTE {dst_glb.name:30s} ({cible_nom:6s}) | gain={np.round(g, 2)} | {n_im} imgs, {n_mat} mats | {kb:6.1f} KB')
    return kb


def main():
    print('=== 1. SAUVEGARDE & INSTALLATION DES 14 IMMEUBLES DANS assets/bourgonne/ ===')
    for cle in ALL_14:
        src = SRC_V5 / f'{cle}.glb'
        dst = DIR_BOURGONNE / f'{cle}.glb'
        assert src.exists(), f'Manquant: {src}'
        backup_once(dst)
        shutil.copy2(src, dst)
        kb = dst.stat().st_size / 1024.0
        assert kb < 2500.0, f'Depasse 2.5 Mo: {dst} ({kb:.1f} KB)'
        print(f'  INSTALLE assets/bourgonne/{cle}.glb ({kb:.1f} KB)')

    print('\n=== 2. GENERATION DE assets/bourgogne4/beige_court.glb (coupe x=25.0 m) ===')
    dst_court = DIR_B4 / 'beige_court.glb'
    backup_once(dst_court)
    cmd = [BLENDER, '-b', '--python', str(CUT_SCRIPT), '--', str(DIR_BOURGONNE / 'beige_climatiseurs.glb'), '25.0', str(dst_court)]
    r = subprocess.run(cmd, capture_output=True, text=True, check=True)
    for line in r.stdout.splitlines():
        if any(k in line for k in ('COUPE', 'FLANC', 'EXPORTED')):
            print(' ', line)
    assert dst_court.exists() and dst_court.stat().st_size / 1024.0 < 2500.0

    print('\n=== 3. REGENERATION DES VARIANTES COULEUR DANS assets/bourgogne4/ ===')
    choix = json.loads((DIR_B4 / 'couleurs.json').read_text(encoding='utf8'))
    for cle, ks in VARIANTS.items():
        src_glb = (DIR_B4 / 'beige_court.glb') if cle == 'beige_court' else (DIR_BOURGONNE / f'{cle}.glb')
        for k in ks:
            cible = choix[cle][k - 1]
            dst_glb = DIR_B4 / f'{cle}_c{k}.glb'
            kb = generer_variante(src_glb, dst_glb, cible)
            assert kb < 2500.0, f'Depasse 2.5 Mo: {dst_glb} ({kb:.1f} KB)'

    print('\n=== SUCCES COMPLET : 14 bourgonne + 14 bourgogne4 pret pour Unreal (< 2.5 Mo chacun) ===')


if __name__ == '__main__':
    main()
