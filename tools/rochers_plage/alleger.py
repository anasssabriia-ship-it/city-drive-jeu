"""Rochers de plage allégés (2026-11-23, l'utilisateur : « reconstruits par une version allégée avec le même rendu
visuel pour qu'on puisse les réutiliser »).

Les deux modèles de Codex n'ont pas du tout le même problème, et l'outil traite les deux :

  concarneau_beach_rock_formation.glb  43,4 Mo : 1 535 triangles seulement, mais une base couleur 8192x8192 de
              42,97 Mo (~700 kilopixels par m² de rocher). La géométrie est déjà minimale : on ne la touche pas,
              on ramène les textures à la taille utile.
  beach-rocks13.glb                    7,7 Mo : 84 313 triangles pour un rocher de 2,16 x 1,73 x 0,38 m, et une
              texture 8192x2048. Là c'est le maillage qui est hors proportion : décimation, texture réduite.

La décimation protège les coutures (delimit MATERIAL/SEAM/UV), soude d'abord les sommets dupliqués quand --weld est
demandé, et garde les couleurs aux sommets, les UV, les matériaux et les positions : le rendu doit rester le même,
seule la densité de triangles change. Après chaque passe, tools/rochers_plage/rendu.py refait la même image de
contrôle, côté à côté avec la source.

    blender -b --python tools/rochers_plage/alleger.py -- entree.glb sortie.glb [triangles_cibles] [texture_max] [--weld] [--recode]
    ex. blender -b --python tools/rochers_plage/alleger.py -- assets/rochers_plage/source/beach-rocks13.glb \
              assets/rochers_plage/beach_rocks13_lite.glb 25000 4096
    ex. blender -b --python tools/rochers_plage/alleger.py -- .../ground_decimated_3d_scan.glb \
              .../sol_scan_lite.glb 60000 1024 --recode        # tailles d'images gardées, PNG -> JPEG seulement

--recode s'adresse aux scans qui viennent en PNG à bonne taille mais mal compressés : l'image n'est pas réduite, juste
ré-encodée en JPEG (jamais quand elle porte un canal alpha, que le JPEG jetterait).
"""
import sys, os, json, struct, bpy, bmesh

argv = sys.argv[sys.argv.index('--') + 1:]
src, dst = argv[0], argv[1]
posi = [a for a in argv[2:] if not a.startswith('--')]     # les arguments-chiffres, drapeaux (--recode, --weld) hors jeu
TRI_CIBLE = int(posi[0]) if posi else 0                    # 0 = géométrie laissée telle quelle
TEX_MAX = int(posi[1]) if len(posi) > 1 else 4096          # plus grand côté des images, en pixels
QUALITE_TEX = 88                                      # qualité JPEG des couleurs réduites
WELD = '--weld' in argv
RECODE = '--recode' in argv      # ré-encode aussi les images déjà à bonne taille (les PNG de scan pèsent lourd)
TOUT_JPEG = '--tout-jpeg' in argv   # à l'essai seulement : convertit aussi les cartes Non-Color (normales, ORM)
_data = [a for a in argv if a.startswith('--data-max=')]
DATA_MAX = int(_data[0].split('=')[1]) if _data else None   # plafond séparé pour les cartes de données
SEUIL_RECODE = 600_000           # octets : en dessous, un PNG n'a rien à gagner

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

maillages = {}
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        maillages.setdefault(o.data, []).append(o)
total_avant = sum(sum(len(p.vertices) - 2 for p in m.polygons) * len(v) for m, v in maillages.items())
# Le ratio est global, pas par maillage : un scan en quatre couches (sol 3D, 2026-11-23) sinon « 60 000 triangles »
# voudrait dire 60 000 par couche, donc 240 000 au total.
ratio_globale = (TRI_CIBLE / total_avant) if (TRI_CIBLE and total_avant > TRI_CIBLE) else None
before = total_avant

for data, objs in maillages.items():
    o = objs[0]
    n0 = sum(len(p.vertices) - 2 for p in data.polygons)
    if ratio_globale is not None and ratio_globale < 1:
        if WELD:
            bm = bmesh.new(); bm.from_mesh(data)
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
            bm.to_mesh(data); bm.free()
        mod = o.modifiers.new('decimer', 'DECIMATE')
        mod.decimate_type = 'COLLAPSE'; mod.ratio = ratio_globale; mod.use_collapse_triangulate = True
        try:
            mod.delimit = {'NORMAL', 'MATERIAL', 'SEAM', 'UV'}      # les coutures tiennent : pas de fentes
        except Exception:
            pass
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        new = bpy.data.meshes.new_from_object(o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
        o.modifiers.remove(mod)
        new.name = data.name
        for u in objs:
            u.data = new
        print('  maillage %-28s %6d x%d -> %6d x%d triangles' % (
            data.name[:28], n0, len(objs), sum(len(p.vertices) - 2 for p in new.polygons), len(objs)))

# les touches de `maillages` sont d'anciens blocs de données depuis que u.data a été remplacé : on recompte sur les
# objets, sinon le bilan afficherait « 302297 -> 302297 » alors que la décimation a bien eu lieu.
after = sum(sum(len(p.vertices) - 2 for p in o.data.polygons)
            for o in bpy.context.scene.objects if o.type == 'MESH')

# --- textures : réduction à la taille utile -------------------------------------------------------------------------
# Sur les GLB importés, img.has_data vaut False tant que le tampon n'est pas réveillé : c'est img.size qu'il faut
# regarder, sinon aucune image ne semble « trop grande » et le fichier ressort alourdi comme avant.
# img.scale() réduit le tampon en mémoire ; on l'écrit sur disque (JPEG pour la couleur, PNG pour l'ORM, qui supporte
# mal la compression avec perte), puis on remet l'espace couleur d'origine : le metallicRoughness doit rester
# Non-Color, sinon la rugosité change et le rendu n'est plus le même.
import os as _os
Dossier_tex = _os.path.splitext(_os.path.abspath(dst))[0] + '_textures'
_os.makedirs(Dossier_tex, exist_ok=True)
reduites = []
def alpha_reellement_opaque(img):
    """Vrai test d'opacité : les PNG de Sketchfab arrivent en RGBA avec un alpha calé à 255, et s'en fier seulement à
    « il y a un canal alpha » écarterait du JPEG 8,8 Mo qui n'en ont pas besoin (2026-11-23, scan de sol).
    Blender n'embarque pas Pillow : on sonde le tampon de l'image elle-même (il faut le réveiller d'abord,
    img.has_data vaut False sur un GLB importé)."""
    try:
        img.scale(img.size[0], img.size[1])   # même taille : réveille le tampon sans rien changer
        nch = max(img.channels, 1)
        if nch < 4:
            return True
        px = img.pixels[:]
        return min(px[3::nch]) >= 0.999
    except Exception as exc:
        print('  (test alpha impossible pour %s : %s)' % (img.name[:24], exc))
        return False

for img in bpy.data.images:
    if img.name.startswith(('Render Result', 'Viewer')):
        continue
    w, h = img.size[0], img.size[1]
    try:
        octets = len(img.packed_file.data) if img.packed_file else os.path.getsize(bpy.path.abspath(img.filepath_raw))
    except Exception:
        octets = 0
    sans_alpha = img.channels in (0, 1) or (img.channels >= 4 and alpha_reellement_opaque(img))
    # Une image Non-Color (normales, metallicRoughness) porte des données, pas de la couleur : le JPEG y creuse des
    # trous que l'oeil voit sur les angles ras (une chaussure plate de 1 km, exactement le cas ici). On ne la convertit
    # que si --tout-jpeg est demandé à le tester explicitement.
    couleur = img.colorspace_settings.name == 'sRGB' or TOUT_JPEG
    limite = TEX_MAX if couleur else (DATA_MAX or TEX_MAX)   # les cartes de données ont leur propre plafond
    trop_grande = max(w, h) > limite
    if not trop_grande and not (RECODE and sans_alpha and couleur and octets > SEUIL_RECODE):
        continue
    espace = img.colorspace_settings.name
    format_ = 'JPEG' if (sans_alpha and couleur) else 'PNG'
    k = limite / max(w, h)
    nw, nh = (max(int(w * k), 8), max(int(h * k), 8)) if trop_grande else (w, h)
    chemin = _os.path.join(Dossier_tex, '%s.%s' % (img.name.replace('.', '_'), 'jpg' if format_ == 'JPEG' else 'png'))
    # chemin/format/source d'abord, la réduction ensuite : toucher file_format recharge le tampon à sa taille source
    # et annule un scale() fait avant (2026-11-23 : 43 Mo ressortait 43 Mo).
    img.filepath_raw = chemin
    img.file_format = format_
    img.source = 'FILE'
    for nom in ('save_quality', 'jpeg_quality'):
        try:
            setattr(img, nom, QUALITE_TEX)
            break
        except Exception:
            continue
    if trop_grande:
        img.scale(nw, nh)
    img.save()
    img.pack()                      # le GLB est embarqué : sans ça l'exporteur réutiliserait l'ancienne image packée
    img.colorspace_settings.name = espace
    reduites.append('%s %dx%d %.0f Ko -> %dx%d %s %.0f Ko' % (
        img.name[:22], w, h, octets / 1e3, img.size[0], img.size[1], format_, _os.path.getsize(chemin) / 1e3))
for ligne in reduites:
    print('  texture', ligne)

# --- la source avait-elle des tangentes ? (lecture de l'en-tête JSON du GLB, sans dépendre de Blender) ---------
def source_a_tangentes(chemin):
    """Le GLB de départ déclarait-il des tangentes ? On le lit dans l'en-tête JSON, sans passer par Blender."""
    b = open(chemin, 'rb').read()
    pos = 12
    while pos + 8 <= len(b):
        clen, ctype = struct.unpack('<I4s', b[pos:pos + 8])
        if ctype == b'JSON':
            js = json.loads(b[pos + 8:pos + 8 + clen])
            return any('TANGENT' in pr.get('attributes', {})
                       for me in js.get('meshes', []) for pr in me.get('primitives', []))
        pos += 8 + clen
        while pos % 4:
            pos += 1
    return False


TANGENTES = source_a_tangentes(os.path.abspath(src))

try:
    # export_tangents : la source en porte (une chaussée avec carte de normales) ; sans elles, le moteur les
    # recalcule, mais autant rendre exactement ce qui est entré (2026-11-23, road__avenue__street.glb). Décidé à
    # partir de la source : l'option activée pour tous ajouterait ~12 octets par sommet à des modèles qui n'en
    # avaient pas (le scan de sol : +2,6 Mo pour rien).
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format='GLB', export_image_format='AUTO',
                              export_jpeg_quality=QUALITE_TEX, export_vertex_color='ACTIVE', export_tangents=TANGENTES)
except TypeError:
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(dst), export_format='GLB', export_image_format='AUTO',
                              export_colors=True)
# le GLB embarque ses images : le dossier intermédiaire des textures réduites n'a pas lieu de traîner dans assets/
import shutil
shutil.rmtree(Dossier_tex, ignore_errors=True)
octets_avant, octets_apres = os.path.getsize(os.path.abspath(src)), os.path.getsize(os.path.abspath(dst))
print('ALLEGEMENT %s' % os.path.basename(src))
print('  triangles %d -> %d' % (before, after))
print('  textures  %d traitee(s) : couleur a %d px, donnees a %s px' % (
    len(reduites), TEX_MAX, DATA_MAX if DATA_MAX else 'sans plafond'))
print('  poids %.2f Mo -> %.2f Mo (%.0f%% de moins) : %s' % (
    octets_avant / 1e6, octets_apres / 1e6, 100 * (1 - octets_apres / octets_avant), dst))
