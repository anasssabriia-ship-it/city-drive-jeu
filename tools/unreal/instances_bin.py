# instances.json (matrices du jeu) -> instances.bin pour ACasaInstances (C++, pose à l'exécution autour du joueur).
# 2026-11-12. Format (petit-boutiste) :
#   'CASI' u32 version=1 u32 nModeles
#   par modèle : u16 len + nom (SM_I_xxx, utf8), u16 len + sorte (utf8), u32 n, puis n x 12 float32 =
#   matrice Unreal ligne par ligne (3 lignes d'axes, puis la translation en cm).
# Conversion (étalonnage) : Unreal = 100 * (x, z, y) du jeu ; B = Perm A Perm^T (les facteurs 100 s'annulent),
# t = 100 * (x, z, y) ; lignes de la matrice Unreal = colonnes de B (comme import_ville.transform_unreal).
import json, os, struct, sys
import numpy as np

# usage : python instances_bin.py [dossier_export ...] (défaut : export_unreal et export_unreal_systemes) ;
# écrit <premier dossier>/instances.bin
DOSSIERS = sys.argv[1:] or [r'C:\dev\game\export_unreal', r'C:\dev\game\export_unreal_systemes']
modeles, sortes = [], {}
for d in DOSSIERS:
    if not os.path.exists(os.path.join(d, 'instances.json')): continue
    man = json.load(open(os.path.join(d, 'manifeste.json'), encoding='utf8'))
    sortes.update(man.get('sortesProps', {}))
    modeles += [(k, v) for k, v in json.load(open(os.path.join(d, 'instances.json'), encoding='utf8')).items() if v]
EXPORT = DOSSIERS[0]
# terre-pleins des boulevards : palmiers de la corniche, touffes d'herbe (boulevards.py, 2026-11-12)
import boulevards
modeles, ajouts = boulevards.modifier(modeles, sortes); sortes.update(ajouts)
# forêt derrière le mur blanc à gradins (tools/mur_foret, 2026-11-14)
import foret_mur_blanc
modeles, ajouts = foret_mur_blanc.modifier(modeles, sortes); sortes.update(ajouts)
import promenade_corridor
modeles = promenade_corridor.modifier(modeles)
perm = [0, 2, 1]
sortie = open(os.path.join(EXPORT, 'instances.bin'), 'wb')
sortie.write(b'CASI' + struct.pack('<II', 1, len(modeles)))
total = 0
for nom, mats in modeles:
    m = np.asarray(mats, dtype=np.float64)                      # (n, 16) colonne par colonne
    A = np.stack([m[:, [0, 4, 8]], m[:, [1, 5, 9]], m[:, [2, 6, 10]]], axis=1)   # A[n, ligne, colonne]
    B = A[:, perm][:, :, perm]
    t = m[:, [12, 14, 13]] * 100.0
    lignes = np.transpose(B, (0, 2, 1)).reshape(-1, 9)          # ligne j de la matrice Unreal = colonne j de B
    donnees = np.concatenate([lignes, t], axis=1).astype('<f4')
    for chaine in ('SM_' + nom, sortes.get(nom, '') or ''):
        b = chaine.encode('utf8'); sortie.write(struct.pack('<H', len(b)) + b)
    sortie.write(struct.pack('<I', len(donnees))); sortie.write(donnees.tobytes())
    total += len(donnees)
sortie.close()
print(len(modeles), 'modèles,', total, 'instances ->', os.path.join(EXPORT, 'instances.bin'),
      '%.0f Mo' % (os.path.getsize(os.path.join(EXPORT, 'instances.bin')) / 1e6))
