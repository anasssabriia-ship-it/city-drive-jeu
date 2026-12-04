# (2026-12-02) texture propre au t-shirt : retouche de la texture d'origine de morocco (texture_diffuse du glb) dans
# les zones du maillot écrites par refaire_tshirt.py (retouche_polys.json, UV en haut-gauche) : pixels verts au-dessus
# du liseré uni des manches (encoche), pixels sombres près du col (trait peint) -> inpainting OpenCV (rouge voisin).
#   python tools/tissu/retoucher_texture.py <glb source> -> tools/tissu/T_Tshirt_Couleur.png (+ masque, aperçu)
import sys, os, json, struct, io
import numpy as np, cv2
from PIL import Image, ImageDraw
ICI = os.path.dirname(os.path.abspath(__file__))
f = open(sys.argv[1], 'rb').read(); l = struct.unpack('<I', f[12:16])[0]; j = json.loads(f[20:20 + l]); b0 = 20 + l + 8
im = next(i for i in j['images'] if 'diffuse' in i.get('name', ''))
bv = j['bufferViews'][im['bufferView']]
img = np.array(Image.open(io.BytesIO(f[b0 + bv.get('byteOffset', 0):b0 + bv.get('byteOffset', 0) + bv['byteLength']])).convert('RGB'))
H, W = img.shape[:2]
P = json.load(open(os.path.join(ICI, 'retouche_polys.json')))
def zone(polys):
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for p in polys: d.polygon([(u * W, v * H) for u, v in p], fill=255)
    return np.array(m) > 0
zm, zc = zone(P['manches']), zone(P['col'])
x = img.astype(np.float32) / 255; r, g, b = x[..., 0], x[..., 1], x[..., 2]
vert = (g > 1.3 * r) & (g > 1.2 * b) & (g > .12)
sombre = (r + g + b < .45) & ~vert
masque = (((zm & vert) | (zc & sombre)).astype(np.uint8)) * 255
masque = cv2.dilate(masque, np.ones((3, 3), np.uint8), iterations=2)
out = cv2.inpaint(cv2.cvtColor(img, cv2.COLOR_RGB2BGR), masque, 6, cv2.INPAINT_TELEA)
cv2.imwrite(os.path.join(ICI, 'T_Tshirt_Couleur.png'), out)
cv2.imwrite(os.path.join(ICI, 'T_Tshirt_masque_retouche.png'), masque)
print('zones px', int(zm.sum()), int(zc.sum()), 'retouchés', int((masque > 0).sum()), W, H)
