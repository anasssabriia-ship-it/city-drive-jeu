"""Bourgogne 4 (2026-11-27) : variantes de couleur des immeubles posés plusieurs fois (consigne de l'utilisateur : « essaye de
changer les couleurs pour ne pas avoir l'air de répéter »). Copie recolorée du glb -> assets/bourgogne4/<cle>_c<k>.glb
(k = 1..3, d'après assets/bourgogne4/reperes.json) ; les originaux (bourgonne / zerktouni) ne sont jamais modifiés.
Seul l'ENDUIT change :
  - textures de façade (photos) : masque des pixels d'enduit = clairs et peu saturés (vitres sombres, enseignes et stores
    saturés, menuiseries noires exclus), adouci ; gain par canal (en linéaire) qui amène la couleur moyenne de l'enduit
    vers la teinte cible, le grain et les ombres de la photo sont gardés ;
  - textures exclues : toit, pierre, socle (rez-de-chaussée en pierre / granit), panneau, porte, béton du chantier ;
  - couleurs unies des matériaux d'enduit (enduit, tableau = embrasures, beton = acrotères, joint de clôture) : même gain.
Teintes cibles (enduits de Casablanca) : crème, sable, rose pâle, blanc cassé, ocre clair, gris perle ; pour chaque modèle,
les 3 teintes les plus éloignées de la sienne (k = 1, 2, 3).
    python tools/bourgogne4/couleurs.py"""
import json, struct, io, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
J = Path('C:/dev/game'); OUT = J / 'assets/bourgogne4'
SRC = dict(creme_balcons='assets/bourgonne/creme_balcons.glb', quatre_couleurs='assets/bourgonne/quatre_couleurs.glb',
           beige_climatiseurs='assets/bourgonne/beige_climatiseurs.glb', zzaim_chawarma='assets/bourgonne/zzaim_chawarma.glb',
           pluriel='assets/bourgonne/pluriel.glb', saham='assets/bourgonne/saham.glb', creme_angle='assets/bourgonne/creme_angle.glb',
           blanc_antenne='assets/bourgonne/blanc_antenne.glb', rangee_sans_chantier='assets/zerktouni/rangee_sans_chantier.glb',
           villa_opera='assets/bourgogne4/villa_opera.glb', beige_court='assets/bourgogne4/beige_court.glb')
PALETTE = dict(creme=(232, 220, 192), sable=(214, 192, 152), rose=(226, 192, 178), blanc=(236, 234, 226), ocre=(212, 178, 124),
               perle=(206, 208, 204))
EXCLUS = ('toit', 'pierre', 'socle', 'panneau', 'porte', 'beton4', 'tole')
FACTEURS = ('enduit', 'tableau', 'beton', 'az_joint_cloture')
lin = lambda x: np.power(np.clip(x, 0, 1), 2.2)
srgb = lambda x: np.power(np.clip(x, 0, 1), 1 / 2.2)

def lire(f):
    d = Path(f).read_bytes(); n = struct.unpack('<I', d[12:16])[0]; Jd = json.loads(d[20:20 + n])
    o = 20 + n; bl = struct.unpack('<I', d[o:o + 4])[0]; B = d[o + 8:o + 8 + bl]
    return Jd, B
def ecrire(f, Jd, vues):
    """vues : liste des octets de chaque bufferView (dans l'ordre) -> un seul buffer, alignement 4"""
    B = bytearray()
    for i, v in enumerate(vues):
        while len(B) % 4: B.append(0)
        Jd['bufferViews'][i]['byteOffset'] = len(B); Jd['bufferViews'][i]['byteLength'] = len(v); Jd['bufferViews'][i]['buffer'] = 0
        B += v
    while len(B) % 4: B.append(0)
    Jd['buffers'] = [dict(byteLength=len(B))]
    js = json.dumps(Jd, separators=(',', ':')).encode()
    while len(js) % 4: js += b' '
    tot = 12 + 8 + len(js) + 8 + len(B)
    Path(f).write_bytes(struct.pack('<III', 0x46546C67, 2, tot) + struct.pack('<II', len(js), 0x4E4F534A) + js + struct.pack('<II', len(B), 0x004E4942) + bytes(B))
def masque(a):
    """a : sRGB 0..1 (h, w, 3) -> poids de l'enduit 0..1"""
    mx, mn = a.max(2), a.min(2); L = a.mean(2); sat = (mx - mn) / np.maximum(mx, 1e-3)
    bleu = a[..., 2] - a[..., 0]
    w = np.clip((L - 0.42) / 0.12, 0, 1) * np.clip((0.40 - sat) / 0.12, 0, 1) * np.clip((0.06 - bleu) / 0.06, 0, 1)
    m = Image.fromarray((w * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    return np.asarray(m, float) / 255.0

def couleur_moyenne(Jd, B):
    """couleur moyenne (linéaire) de l'enduit sur les textures de façade du modèle"""
    S, W = np.zeros(3), 0.0
    for im in Jd.get('images', []):
        if any(x in (im.get('name') or '').lower() for x in EXCLUS) or 'bufferView' not in im: continue
        v = Jd['bufferViews'][im['bufferView']]; o = v.get('byteOffset', 0)
        a = np.asarray(Image.open(io.BytesIO(B[o:o + v['byteLength']])).convert('RGB').resize((256, 256)), float) / 255.0
        w = masque(a); S += (lin(a) * w[..., None]).sum((0, 1)); W += w.sum()
    return S / max(W, 1.0)

def variante(cle, k, cible):
    Jd, B = lire(J / SRC[cle]); m = couleur_moyenne(Jd, B)
    t = lin(np.array(PALETTE[cible], float) / 255.0)
    g = np.clip(t / np.maximum(m, 1e-3), 0.6, 1.6)
    vues = []
    for i, v in enumerate(Jd['bufferViews']):
        o = v.get('byteOffset', 0); vues.append(bytes(B[o:o + v['byteLength']]))
    n_im = 0
    for im in Jd.get('images', []):
        nom = (im.get('name') or '').lower()
        if any(x in nom for x in EXCLUS) or 'bufferView' not in im: continue
        bi = im['bufferView']; I0 = Image.open(io.BytesIO(vues[bi])); a = np.asarray(I0.convert('RGB'), float) / 255.0
        w = masque(a)[..., None]; L = lin(a)
        a2 = srgb(L * (1 - w) + L * g * w)
        buf = io.BytesIO()
        if im.get('mimeType') == 'image/png': Image.fromarray((a2 * 255 + 0.5).astype(np.uint8)).save(buf, 'PNG')
        else: Image.fromarray((a2 * 255 + 0.5).astype(np.uint8)).save(buf, 'JPEG', quality=90); im['mimeType'] = 'image/jpeg'
        vues[bi] = buf.getvalue(); n_im += 1
    n_f = 0
    for mat in Jd['materials']:
        nm = (mat.get('name') or '').lower().split('.')[0]; pbr = mat.get('pbrMetallicRoughness', {})
        if nm in FACTEURS and 'baseColorTexture' not in pbr and 'baseColorFactor' in pbr:
            c = np.array(pbr['baseColorFactor'][:3]); pbr['baseColorFactor'][:3] = [float(x) for x in np.clip(c * g, 0, 1)]; n_f += 1
    dst = OUT / ('%s_c%d.glb' % (cle, k)); ecrire(dst, Jd, vues)
    print('%-22s c%d %-6s enduit %s -> gain %s : %d textures, %d couleurs unies -> %s' % (cle, k, cible, (srgb(m) * 255).round(0), g.round(2), n_im, n_f, dst.name))
    return dst

if __name__ == '__main__':
    R = json.load(open(OUT / 'reperes.json'))['reperes']
    voulues = sorted({(r['url'].split('/')[-1][:-7], int(r['url'][-5])) for r in R if r['url'].startswith('assets/bourgogne4/') and r['url'][-7:-5] == '_c'})
    choix = {}
    for cle in sorted({c for c, _ in voulues}):
        Jd, B = lire(J / SRC[cle]); m = srgb(couleur_moyenne(Jd, B)) * 255
        d = sorted(PALETTE, key=lambda p: -np.linalg.norm(np.array(PALETTE[p]) - m)); choix[cle] = d[:3]
    for cle, k in voulues: variante(cle, k, choix[cle][k - 1])
    json.dump({c: v for c, v in choix.items()}, open(OUT / 'couleurs.json', 'w'), indent=1)
