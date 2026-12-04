"""Page illustrée du quartier populaire, version « affinée » (2026-12-02) : mêmes fiches + bascule Avant / Après
(images et visionneuse 3D) + liste des corrections par modèle.
    python tools/zone24_affine/page.py   -> comparaisons/quartier_populaire_affine_20261202/page/
Au republication sur le même lien, m3d_avant/ peut être copié côté serveur depuis m3d/ de l'ancienne version."""
import json, os, base64, shutil, struct
from PIL import Image
G = r'C:\dev\game'; ANC = os.path.join(G, 'comparaisons', 'quartier_populaire_20261130'); C = os.path.join(G, 'comparaisons', 'quartier_populaire_affine_20261202')
P = os.path.join(C, 'page'); MOD = os.path.join(G, 'assets', 'zone24', 'modules')
for d in ('img', 'img_avant', 'm3d', 'm3d_avant'): os.makedirs(os.path.join(P, d), exist_ok=True)
COMMUN_V7 = 'rideaux métalliques nets (caisson, lames régulières, serrure), portes photo vieillies, vitrines variées et sombres (téléphonie, café, vêtements, rideau à moitié fermé) ; socle en carrelage sali avec marche devant les portes ; vitres avec reflet, rideaux et volets roulants mi-baissés ; texture x2 plus nette ; toit en dalle avec paraboles, antenne, chauffe-eau, cuves, bacs, fil à linge ; linge sur étendoirs et grilles à une partie des fenêtres'
COMMUN_ROSE = 'façade découpée pour le module, agrandie x3, murs et bandeaux refaits en enduit net ; paraboles de la photo effacées de l’acrotère ; demi-sphères blanches supprimées ; toit en dalle avec acrotère, vraies paraboles, cuves, bacs, chauffe-eau ; rideaux nets, portes photo, vitrines variées ; linge sur étendoirs et grilles'
CORR = {
 'v7_6e85': 'bande bizarre sous les portes (image 29) supprimée ; bord gauche étiré refait ; ' + COMMUN_V7,
 'v7_14f6': 'taches floues des paraboles sur la rambarde du toit (image 30) nettoyées ; porte d\'entrée coupée en deux (image 31) remplacée par une vraie porte 3D, ferrure orpheline effacée ; parabole photo de la façade remplacée par une parabole 3D ; ' + COMMUN_V7,
 'v7_atlas': 'demi-magasin à droite (image 28) remplacé par une boutique entière (rideau 3D) ; bord gauche étiré refait ; bande en miroir à droite refaite ; ' + COMMUN_V7,
 'v7_974a': 'demi-rideau / demi-porte à droite (image 33) supprimés ; bande en miroir refaite ; taches de paraboles en haut nettoyées ; ' + COMMUN_V7,
 'v7_bbc': 'bande verticale dupliquée avec la parabole floue (image 32) refaite ; demi-porte à droite supprimée ; ' + COMMUN_V7,
 'v7_9fd5': 'couture floue et bande en miroir à droite refaites, demi-porte supprimée ; bord gauche refait ; ' + COMMUN_V7,
 'rose_00': COMMUN_ROSE, 'rose_01': COMMUN_ROSE, 'rose_03': 'tache floue du rez-de-chaussée entre la vitrine et la porte (image 35) refaite en enduit propre ; ' + COMMUN_ROSE,
 'rose_02': 'rez-de-chaussée taché refait en enduit propre ; ' + COMMUN_ROSE,
 'rose_04': 'rez-de-chaussée et taches à droite refaits en enduit propre ; ' + COMMUN_ROSE,
 'rose_05': 'rez-de-chaussée très flou (image 36) refait en enduit propre ; ' + COMMUN_ROSE,
 'rose_06': 'rez-de-chaussée taché (image 37) refait en enduit propre ; ' + COMMUN_ROSE,
 'rose_07': 'auvents flous du rez-de-chaussée (image 38) refaits en enduit propre ; ' + COMMUN_ROSE,
 'rose_08': 'rez-de-chaussée taché (image 39) et tache du toit refaits ; ' + COMMUN_ROSE,
 'rose_09': 'grande tache floue du rez-de-chaussée et des fenêtres refaite ; ' + COMMUN_ROSE,
 'appartement_urbain': 'paraboles et antenne ajoutées sur le toit', 'facade_mixte': 'paraboles ajoutées sur le toit',
 'base_beige': 'paraboles, antenne, chauffe-eau ajoutés sur le toit', 'base_blanc': 'paraboles, antenne, fil à linge ajoutés sur le toit',
}
def tri(p):
    b = open(p, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n])
    return sum(g['accessors'][pr['indices']]['count'] // 3 for m in g['meshes'] for pr in m['primitives'] if 'indices' in pr)
def jpg(src, dst, w=720):
    im = Image.open(src).convert('RGB'); im.thumbnail((w, w)); im.save(dst, quality=84)
def m3d(glb, dst):
    b64 = base64.b64encode(open(glb, 'rb').read()).decode(); taille = 15_000_000
    if len(b64) <= taille: json.dump({'glb': b64}, open(dst + '.json', 'w')); return 0
    n = (len(b64) + taille - 1) // taille
    for i in range(n): json.dump({'glb': b64[i * taille:(i + 1) * taille]}, open('%s.%d.json' % (dst, i), 'w'))
    return n
D = json.load(open(os.path.join(ANC, 'data.json')))
for e in D['modules']:
    k = e['cle']; aff = k in CORR
    for s in ('r', 'f'):
        shutil.copy(os.path.join(ANC, 'img', '%s_%s.jpg' % (k, s)), os.path.join(P, 'img_avant', '%s_%s.jpg' % (k, s)))
        src = os.path.join(C, 'apres', '%s_%s.png' % (k, s))
        if aff and os.path.exists(src): jpg(src, os.path.join(P, 'img', '%s_%s.jpg' % (k, s)))
        else: shutil.copy(os.path.join(ANC, 'img', '%s_%s.jpg' % (k, s)), os.path.join(P, 'img', '%s_%s.jpg' % (k, s)))
    e['affine'] = aff
    if aff:
        e['corrections'] = CORR[k]; e['tri_avant'] = e['tri']; e['tri'] = tri(os.path.join(MOD, k + '.glb'))
        e['planche'] = 'planche_%s_%s.jpg' % (e['num'], k)
        n = m3d(os.path.join(MOD, k + '.glb'), os.path.join(P, 'm3d', k)); e['parties'] = n if n else e.get('parties', 0)
        na = m3d(os.path.join(MOD, k + '.glb.avant_affinage'), os.path.join(P, 'm3d_avant', k)); e['parties_avant'] = na
        if not n: e.pop('parties', None)
    else:
        e['parties_avant'] = e.get('parties', 0)
    print(e['num'], k, 'affiné' if aff else '-', e['tri'])
D['affinage'] = '2026-12-03 (passe 2)'
json.dump(D, open(os.path.join(P, 'data.json'), 'w'), ensure_ascii=False)
