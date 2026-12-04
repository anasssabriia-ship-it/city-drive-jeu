"""Inventaire des materiaux de vehicules qui echouent au cook, et de leur repartition.

Le cook repete « Failed to compile Material Instance ... Default Material will be used in game ».
Avant de reparer, il faut savoir lesquels, et sous quel materiau de base ils sont group : le
message« Missing Material Function » designe toujours la meme fonction appelee, donc le nombre
de bases differentes indique le nombre de reecritures a prevoir.

Usage : python inventorier_materiaux_vehicules.py [journal_de_cuisson]
Sortie : inventaire_materiaux_vehicules.txt (asset, genre, base)
"""
import glob
import os
import re
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
JOURNAUX = [r'C:\dev\Casa\Saved\Logs\*.log',
            r'C:\Users\anass\AppData\Roaming\Unreal Engine\AutomationTool\Logs\**\*.txt']
if len(sys.argv) > 1:
    JOURNAUX = [sys.argv[1]]

PAT = re.compile(r'\[AssetLog\] (C:\\dev\\Casa\\Content\\[^\s]+\.uasset): '
                 r'Failed to compile (Material Instance|Material) with Base (\S+)')
PAT_FUNC = re.compile(r'\(Function ([^)]+)\)')


def collecter():
    echecs, fonctions = {}, {}
    for motif in JOURNAUX:
        for j in glob.glob(motif, recursive=True):
            try:
                texte = open(j, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            if 'Failed to compile' not in texte:
                continue
            for m in PAT.finditer(texte):
                asset, genre, base = m.group(1), m.group(2), m.group(3)
                echecs.setdefault(asset, {'genre': genre, 'base': base,
                                          'log': os.path.basename(j)})
            for m in PAT_FUNC.finditer(texte):
                fonctions[m.group(1)] = fonctions.get(m.group(1), 0) + 1
    return echecs, fonctions


def main():
    echecs, fonctions = collecter()
    print('%d assets de vehicules non compiles au cook' % len(echecs))
    par_base = {}
    for a, info in sorted(echecs.items()):
        par_base.setdefault(info['base'], []).append(a)
    print('\nregroupes par materiau de base :')
    for base, liste in sorted(par_base.items(), key=lambda kv: -len(kv[1])):
        print('  %-34s : %2d instances' % (base.split('/')[-1], len(liste)))
    print('\nfonctions citees dans les erreurs (avec nombre d\'occurrences) :')
    for f, n in sorted(fonctions.items(), key=lambda kv: -kv[1]):
        print('  %-46s x%d' % (f, n))
    chemin = os.path.join(ICI, 'inventaire_materiaux_vehicules.txt')
    with open(chemin, 'w', encoding='utf8') as f:
        for a, info in sorted(echecs.items()):
            f.write('%s\t%s\t%s\n' % (a, info['genre'], info['base']))
    print('\nliste complete :', chemin)
    return 0


if __name__ == '__main__':
    sys.exit(main())
