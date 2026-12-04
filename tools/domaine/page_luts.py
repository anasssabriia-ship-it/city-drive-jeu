"""Page de comparaison des trois LUT : images cote a cote et chiffres. A ouvrir dans un
navigateur pour trancher a l'oeil, sur les memes prises.

Usage : python page_luts.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

RACINE = r'C:\dev\game'
DOSSIER = os.path.join(RACINE, 'resultats_opencode', 'comparaison_luts')

LIGNES = [
    ('pixels violets (%)', '15,1', '18,4', '22,6', '15,4'),
    ('chroma des ombres', '8,5', '5,5', '7,4', '5,6'),
    ('luminance L*', '42,8', '47,5', '42,4', '42,4'),
    ('chroma 95e pct', '23,7', '29,4', '23,3', '24,5'),
    ('saturation HSV', '0,27', '0,22', '0,23', '0,20'),
    ('bande ombres a*/b*', '+3,1/−2,5', '−0,2/−1,4', '+2,8/−2,2', '+1,4/−1,8'),
    ('bande basse a*/b*', '+3,3/−1,1', '+4,5/−5,8', '+3,5/−1,2', '+3,4/−1,1'),
    ('bande moyenne a*/b*', '+3,4/+1,1', '+7,8/−2,0', '+3,4/+1,0', '+3,4/+1,0'),
    ('bande haute a*/b*', '+3,0/+3,9', '+5,5/+3,4', '+2,8/+4,0', '+2,9/+3,8'),
    ('bande tres haute a*/b*', '+2,2/+4,1', '+5,7/+5,3', '+2,1/+3,6', '+2,1/+3,6'),
]


def main():
    html = ['<!doctype html><html lang="fr"><meta charset="utf-8">',
            '<title>Trois LUT, les memes prises</title>',
            '<style>body{font:16px/1.5 system-ui,sans-serif;background:#0e1620;color:#eef4fb;'
            'max-width:1500px;margin:auto;padding:24px}h1{font-size:26px;margin:0 0 6px}'
            'h2{font-size:19px;margin:26px 0 8px}img{width:100%;border-radius:8px}'
            'table{width:100%;border-collapse:collapse;margin:10px 0}'
            'th,td{padding:7px 9px;border-bottom:1px solid #2a3c4f;text-align:right}'
            'th:first-child,td:first-child{text-align:left}th{color:#a9bdd2}'
            '.ok{color:#7ff0b0}.mau{color:#ffb26b}small{color:#9fb4c9}</style>',
            '<h1>Trois LUT sur les mêmes prises</h1>',
            '<p><small>Rejeu fidèle de la LUT (la même fonction d’échantillonnage que le shader) '
            'sur le corpus « LUT coupée », 12 captures à trois heures. Aucune capture n’a été '
            'refaite : seules les tables changent.</small></p>',
            '<h2>Chiffres</h2><table><tr><th>mesure</th><th>référence</th>'
            '<th>ancienne LUT</th><th>actuelle</th><th class="ok">neutres protégés</th></tr>']
    for nom, ref, anc, act, var in LIGNES:
        html.append('<tr><td>%s</td><td>%s</td><td>%s</td><td>%s</td>'
                    '<td class="ok">%s</td></tr>' % (nom, ref, anc, act, var))
    html.append('</table>')
    html.append('<p><small>« Pixels violets » = teinte Lab entre 285 et 340° avec chroma > 3. '
                'La référence en contient 15 % : c’est du violet dans les ombres, mais varié. '
                'L’actuelle en met 22,6 %, presque toutes dans la même direction — c’est le voile '
                'mauve. La variante retombe à 15,4 %.</small></p>')
    for i in (0, 1):
        p = os.path.join(DOSSIER, 'prise_%02d.png' % i)
        if os.path.exists(p):
            html.append('<h2>Prise %d</h2><img src="prise_%02d.png" alt="comparaison">'
                        % (i + 1, i))
    html.append('</html>')
    p = os.path.join(DOSSIER, 'index.html')
    open(p, 'w', encoding='utf8').write('\n'.join(html))
    print('page :', p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
