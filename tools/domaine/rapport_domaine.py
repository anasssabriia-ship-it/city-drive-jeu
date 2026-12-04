"""Rapport visuel du domaine : graphiques (L*, chroma, teinte) + planche contact
references / sans LUT / avec la LUT, ecrits dans resultats_opencode/domaine_report/.

Les deux colonnes « nous » sont de VRAIES captures du jeu (DOMAINE_AVANT et DOMAINE_NOTRE), pas
une transposition simulee. L'ancienne version appliquait au corpus une transformation ajustee
hors jeu et l'appelait « avec la LUT » : le rapport decrivait donc un rendu qui n'existait pas,
et sa distance d'en-tete etait celle de Frechet presentee comme du Wasserstein.

Usage : python rapport_domaine.py [--force 0.75 0.7 0.55]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(__file__))
import domaine
import espace
import ajuster_domaine as adj

RACINE = r'C:\dev\game'
REF = [os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
       os.path.join(RACINE, 'comparaisons', 'gta6_ref')]
NOTRE = [os.environ.get('DOMAINE_NOTRE',
                        os.path.join(RACINE, 'resultats_opencode', 'domaine_nu_avec_lut'))]
# Corpus « avant » : les memes heures, LUT coupee dans le materiau. Sert de reference interne
# pour montrer ce que la LUT change reellement.
AVANT = [os.environ.get('DOMAINE_AVANT',
                        os.path.join(RACINE, 'resultats_opencode', 'domaine_nu'))]
DOSSIER = os.path.join(RACINE, 'resultats_opencode', 'domaine_report')
FOND = (14, 22, 34)
CLAIRS = [(255, 190, 90), (90, 200, 255), (120, 255, 150)]


def barres(series, labels, titre, chemin, nb=32, borne=(0, 1)):
    w, h, marg = 860, 420, 60
    img = Image.new('RGB', (w, h), FOND)
    d = ImageDraw.Draw(img)
    tous = np.array([s[:nb] for s in series])
    m = tous.max() * 1.15 + 1e-9
    bw = (w - 2 * marg) / nb
    for i, (s, c) in enumerate(zip(series, CLAIRS)):
        for j, v in enumerate(s[:nb]):
            x0 = marg + j * bw + i * (bw / len(series))
            hh = (v / m) * (h - 2 * marg)
            d.rectangle([x0, h - marg - hh, x0 + bw / len(series) - 1, h - marg], fill=c)
    d.line([(marg, h - marg), (w - marg, h - marg)], fill=(90, 112, 136))
    d.text((marg, 18), titre, fill=(238, 244, 251))
    x = marg
    for lbl, c in zip(labels, CLAIRS):
        d.rectangle([x, 42, x + 12, 54], fill=c)
        t = d.textbbox((0, 0), lbl)
        d.text((x + 18, 42), lbl, fill=(210, 226, 242))
        x += (t[2] - t[0]) + 46
    d.text((marg, h - 30), 'bin 1', fill=(150, 172, 194))
    d.text((w - marg - 60, h - 30), 'bin %d' % nb, fill=(150, 172, 194))
    img.save(chemin)
    return chemin


def courbes(series, labels, titre, ylab, chemin):
    w, h, marg = 860, 420, 60
    img = Image.new('RGB', (w, h), FOND)
    d = ImageDraw.Draw(img)
    tous = np.vstack(series)
    ymin, ymax = 0.0, max(1e-6, tous.max() * 1.1)
    n = len(series[0])
    d.line([(marg, h - marg), (w - marg, h - marg), (w - marg, marg)], fill=(90, 112, 136))
    for s, c in zip(series, CLAIRS):
        pts = [(marg + i * (w - 2 * marg) / (n - 1),
                h - marg - (v - ymin) / (ymax - ymin) * (h - 2 * marg)) for i, v in enumerate(s)]
        d.line(pts, fill=c, width=3)
    d.text((marg, 18), titre, fill=(238, 244, 251))
    x = marg
    for lbl, c in zip(labels, CLAIRS):
        d.rectangle([x, 42, x + 12, 54], fill=c)
        t = d.textbbox((0, 0), lbl)
        d.text((x + 18, 42), lbl, fill=(210, 226, 242))
        x += (t[2] - t[0]) + 46
    d.text((marg, h - 30), 'luminance L* 0', fill=(150, 172, 194))
    d.text((w - marg - 90, h - 30), 'L* 100', fill=(150, 172, 194))
    d.text((8, marg), ylab, fill=(150, 172, 194))
    img.save(chemin)
    return chemin


def planche(refs, nos, corr, chemin, cases=4, case_w=430):
    lignes = []
    for i in range(cases):
        rang = []
        for liste in (refs, nos, corr):
            f = liste[i % len(liste)]
            im = domaine.charger(f, taille_max=case_w) if isinstance(f, str) else f
            rang.append(Image.fromarray(im).resize((case_w, int(case_w * im.shape[0] / im.shape[1]))))
        hgt = max(x.size[1] for x in rang)
        ligne = Image.new('RGB', (case_w * 3 + 20, hgt), (0, 0, 0))
        x = 0
        for im in rang:
            ligne.paste(im, (x, 0))
            x += case_w + 10
        lignes.append(ligne)
    total = Image.new('RGB', (case_w * 3 + 20, sum(l.size[1] for l in lignes) + 46), FOND)
    d = ImageDraw.Draw(total)
    d.text((8, 8), 'references GTA 6                   sans LUT                         avec la LUT (jeu)',
           fill=(238, 244, 251))
    y = 34
    for l in lignes:
        total.paste(l, (0, y))
        y += l.size[1]
    total.save(chemin)
    return chemin


def enveloppe_graph(tr, chemin):
    """Graphique de l'enveloppe de chroma cible vs source, par teinte (moyennee sur L*)."""
    w, h, marg = 860, 420, 60
    img = Image.new('RGB', (w, h), FOND)
    d = ImageDraw.Draw(img)
    src = tr.cs_p90.mean(axis=1)
    cib = tr.ct_p90.mean(axis=1)
    ymax = max(src.max(), cib.max()) * 1.15 + 1e-6
    n = len(src)
    d.line([(marg, h - marg), (w - marg, h - marg), (w - marg, marg)], fill=(90, 112, 136))
    for v, c in ((src, CLAIRS[1]), (cib, CLAIRS[0])):
        pts = [(marg + i * (w - 2 * marg) / (n - 1), h - marg - v[i] / ymax * (h - 2 * marg))
               for i in range(n)]
        d.line(pts, fill=c, width=3)
    d.text((marg, 18), 'enveloppe de chroma moyenne par teinte (0 = rouge, 120 = vert, 240 = bleu)',
           fill=(238, 244, 251))
    d.rectangle([marg, 42, marg + 12, 54], fill=CLAIRS[0])
    d.text((marg + 18, 42), 'reference', fill=(210, 226, 242))
    d.rectangle([marg + 120, 42, marg + 132, 54], fill=CLAIRS[1])
    d.text((marg + 138, 42), 'notre rendu', fill=(210, 226, 242))
    img.save(chemin)
    return chemin


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--force', nargs=3, type=float, default=[0.75, 0.70, 0.55])
    ap.add_argument('--points', type=int, default=120)
    a = ap.parse_args()
    os.makedirs(DOSSIER, exist_ok=True)

    d_ref, n_ref, f_ref = domaine.corpus(REF, limite=a.points, graine=1, hud=True)
    d_nos, n_nos, f_nos = domaine.corpus(AVANT, limite=40, graine=2)
    d_ap, n_ap, f_ap = domaine.corpus(NOTRE, limite=40, graine=2)
    if len(f_ref) < 5 or len(f_nos) < 3 or len(f_ap) < 3:
        print('corpus insuffisant')
        return 1
    # Le transfert ajuste ne sert plus qu'a tracer l'enveloppe cible : le rendu du jeu passe
    # par la LUT installee, et les captures « apres » rendent compte de ce rendu-la.
    tr = adj.Transfert(*a.force).ajuster(n_nos, n_ref)

    m_ref, m_nos, m_corr = (domaine.moyenne(d_ref), domaine.moyenne(d_nos),
                            domaine.moyenne(d_ap))

    chemins = {
        'luminance': barres([np.array([d['hist_L'] for d in d_ref]).mean(axis=0),
                             np.array([d['hist_L'] for d in d_nos]).mean(axis=0),
                             np.array([d['hist_L'] for d in d_ap]).mean(axis=0)],
                            ['references', 'sans LUT', 'avec la LUT'],
                            'histogramme de luminance L* (0 = noir, 100 = blanc)',
                            os.path.join(DOSSIER, 'luminance.png')),
        'chroma': courbes([np.array([d['chroma_par_lum'] for d in d_ref]).mean(axis=0),
                           np.array([d['chroma_par_lum'] for d in d_nos]).mean(axis=0),
                           np.array([d['chroma_par_lum'] for d in d_ap]).mean(axis=0)],
                          ['references', 'sans LUT', 'avec la LUT'],
                          'chroma moyenne par decile de luminance', 'chroma C*',
                          os.path.join(DOSSIER, 'chroma.png')),
        'teinte': barres([np.array([d['hist_H'] for d in d_ref]).mean(axis=0),
                          np.array([d['hist_H'] for d in d_nos]).mean(axis=0),
                          np.array([d['hist_H'] for d in d_ap]).mean(axis=0)],
                         ['references', 'sans LUT', 'avec la LUT'],
                         'histogramme de teinte (pondere par la chroma)',
                         os.path.join(DOSSIER, 'teinte.png')),
        'planche': planche(f_ref, f_nos, f_ap, os.path.join(DOSSIER, 'planche.png')),
        'enveloppe': enveloppe_graph(tr, os.path.join(DOSSIER, 'enveloppe.png')),
    }

    vr = np.array([espace.vecteur(domaine.nettoyer_hud(domaine.charger(f, taille_max=480)))
                   for f in f_ref[:60]])
    vno = np.array([espace.vecteur(domaine.charger(f, taille_max=480)) for f in f_nos])
    vap = np.array([espace.vecteur(domaine.charger(f, taille_max=480)) for f in f_ap])
    mu, sd, base, var = espace.acp(np.vstack([vr, vno]), dims=12)
    d_avant = espace.frechet(espace.projeter(vr, mu, sd, base), espace.projeter(vno, mu, sd, base))
    d_apres = espace.frechet(espace.projeter(vr, mu, sd, base), espace.projeter(vap, mu, sd, base))
    d_w_avant = domaine.wasserstein_tranche(n_nos, n_ref)
    d_w_apres = domaine.wasserstein_tranche(n_ap, n_ref)

    lignes = [
        '<!doctype html><html lang="fr"><meta charset="utf-8"><title>Domaine visuel — Casa vs references</title>',
        '<style>body{font:16px/1.55 system-ui,sans-serif;background:#0e1620;color:#eef4fb;max-width:1000px;margin:auto;padding:26px 18px 60px}'
        'h1{font-size:28px;margin:0 0 4px}h2{font-size:20px;margin:26px 0 8px}img{width:100%;border-radius:10px;margin:8px 0 18px}'
        'table{width:100%;border-collapse:collapse}th,td{padding:7px 9px;border-bottom:1px solid #2a3c4f;text-align:right}'
        'th:first-child,td:first-child{text-align:left}th{color:#a9bdd2;font-weight:600}.ok{color:#7ff0b0}.mau{color:#ffb26b}</style>',
        '<h1>Domaine visuel : Casa vs images de reference</h1>',
        '<p>Comparaison statistique dans l’espace colorimetrique Lab (distance de Wasserstein) '
        'et dans un espace latent d’apparence (ACP de 157 descripteurs couleur/texture/structure, '
        'distance de Frechet). %.0f %% de la variance est garde sur les 12 axes.</p>' % (var * 100),
        '<h2>Chiffres cles</h2><table><tr><th>mesure</th><th>reference</th><th>sans LUT</th><th>avec la LUT</th></tr>',
    ]
    for c in ('L_moy', 'L_ecart', 'L_noir', 'L_blanc', 'C_moy', 'C_p95', 'satHSV_moy',
              'a_moy', 'b_moy', 'a_ecart', 'b_ecart', 'gradient_moy'):
        cls = 'ok' if abs(m_corr[c] - m_ref[c]) < abs(m_nos[c] - m_ref[c]) else 'mau'
        lignes.append('<tr><td>%s</td><td>%.2f</td><td>%.2f</td><td class="%s">%.2f</td></tr>'
                      % (c, m_ref[c], m_nos[c], cls, m_corr[c]))
    lignes.append('</table>')
    lignes.append('<h2>Distances de domaine</h2><table><tr><th>mesure</th><th>sans LUT</th>'
                  '<th>avec la LUT (jeu)</th></tr>')
    lignes.append('<tr><td>Wasserstein Lab</td><td>%.3f</td><td>%.3f</td></tr>'
                  % (d_w_avant, d_w_apres))
    lignes.append('<tr><td>Frechet espace latent</td><td>%.2f</td><td>%.2f</td></tr>'
                  % (d_avant, d_apres))
    lignes.append('</table>')
    for cle, nom in (('luminance', 'Luminance'), ('chroma', 'Chroma'), ('teinte', 'Teinte'),
                     ('enveloppe', 'Enveloppe de chroma par teinte'),
                     ('planche', 'Planche contact')):
        lignes.append('<h2>%s</h2><img src="%s" alt="%s">' % (nom, os.path.basename(chemins[cle]), nom))

    # tableau du balayage de forces, s'il a ete joue
    chemin_forces = os.path.join(RACINE, 'resultats_opencode', 'domaine_meilleures_forces.json')
    if os.path.exists(chemin_forces):
        donnees = json.load(open(chemin_forces, encoding='utf8'))
        lignes.append('<h2>Balayage des forces (critère : distance rejouée)</h2>'
                      '<table><tr><th>force teinte</th><th>force chroma</th>'
                      '<th>force a*b*</th><th>force luminance</th><th>distance</th></tr>')
        for e in sorted(donnees.get('toutes', []), key=lambda x: x['distance']):
            f = e['forces']
            lignes.append('<tr><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%.2f</td><td>%.3f</td></tr>'
                          % (f['fh'], f['fc'], f['fab'], f['fl'], e['distance']))
        lignes.append('</table><p><small>Distance source (LUT coupée) : %.3f. '
                      'Retenue : %s.</small></p>'
                      % (donnees.get('distance_source', float('nan')),
                         ', '.join('%s=%.2f' % (k, v) for k, v in donnees['forces'].items())))
    if os.path.exists(os.path.join(DOSSIER, '..', 'preuves', 'espace_latent.png')):
        lignes.append('<h2>Espace latent d’apparence</h2>'
                      '<img src="../preuves/espace_latent.png" '
                      'alt="nuage des deux corpus dans l’espace latent">')
    lignes.append('<p><small>Transfert ajusté (diagnostic hors jeu, non utilisé par le rendu) : '
                  'force luminance %.2f, moments a*/b* %.2f, enveloppe de chroma %.2f. '
                  'Détails : <a href="domaine_ajustement.json">domaine_ajustement.json</a>. '
                  'Espace latent : <a href="espace_latent.json">espace_latent.json</a> '
                  '(les deux corpus réels, LUT coupée puis LUT installée).</small></p>'
                  % tuple(a.force))
    lignes.append('</html>')
    p = os.path.join(DOSSIER, 'index.html')
    open(p, 'w', encoding='utf8').write('\n'.join(lignes))
    print('rapport :', p)
    injecter_comparatif(chemins, m_ref, m_nos, m_corr,
                        {'w_avant': d_w_avant, 'w_apres': d_w_apres,
                         'f_avant': d_avant, 'f_apres': d_apres,
                         'n_avant': len(f_nos), 'n_apres': len(f_ap)},
                        var)
    for k, v in chemins.items():
        print('  ', k, '->', v)
    return 0


def section_bandes():
    """Table de la teinte par bande de luminance, si teinte_ombres.py --json a tourne.

    Elle est lue depuis le JSON plutot que recalculee ici : le rapport doit pouvoir etre
    regenere sans refaire la mesure, et la mesure doit rester la meme que celle qui a servi
    a corriger la LUT.
    """
    import json
    chemin = os.path.join(RACINE, 'resultats_opencode', 'teinte_bandes.json')
    if not os.path.exists(chemin):
        return []
    d = json.load(open(chemin, encoding='utf8'))
    ref = d['reference']['bandes']
    noms = ['ombres', 'bas', 'moyens', 'hauts', 'très hauts']
    bornes = [(2, 18), (18, 35), (35, 55), (55, 75), (75, 99)]
    lignes = ['<p><strong>Teinte par bande de luminance.</strong> Une moyenne globale peut être '
              'juste alors que les ombres et les hautes lumières dérivent en sens opposé : '
              'les deux erreurs s’annulent. Mesuré séparément :</p>',
              '<table><tr><th>Bande L*</th><th>Référence a* / b*</th>'
              '<th>Avec la LUT ajustée</th><th>Écart a* / b*</th></tr>']
    nom_corpus = 'domaine_nu_avec_lut' if 'domaine_nu_avec_lut' in d['corpus'] \
        else sorted(d['corpus'])[0]
    nous = d['corpus'][nom_corpus]['bandes']
    for i, (lo, hi) in enumerate(bornes):
        if ref[i]['a'] is None or nous[i]['a'] is None:
            continue
        lignes.append('<tr><td>%s %d-%d</td><td>%+.1f / %+.1f</td><td>%+.1f / %+.1f</td>'
                      '<td>%+.1f / %+.1f</td></tr>'
                      % (noms[i], lo, hi, ref[i]['a'], ref[i]['b'],
                         nous[i]['a'], nous[i]['b'],
                         nous[i]['a'] - ref[i]['a'], nous[i]['b'] - ref[i]['b']))
    lignes.append('</table>')
    return lignes


def injecter_comparatif(chemins, m_ref, m_nos, m_corr, dist, var):
    """Met a jour (ou insere) la section « domaine visuel » du comparatif general."""
    cible = os.path.join(RACINE, 'resultats_opencode', 'comparatif.html')
    if not os.path.exists(cible):
        return
    debut, fin = '<!--DOMAINE:DEBUT-->', '<!--DOMAINE:FIN-->'
    lignes = [debut, '<article>',
              '<div class="head"><h2>Domaine visuel — mesure et alignement sur les références</h2>'
              '<span class="tag ok">fait · chiffré</span></div>',
              '<p>150+ frames de la vidéo de référence et %d + %d captures du jeu (mêmes scènes, '
              'LUT coupée puis LUT installée) balayées sur trois heures de journée '
              '(11 h 30, 14 h, 16 h 30), comparées dans l’espace Lab (Wasserstein) et dans un '
              'espace latent de 157 descripteurs (ACP, %.0f&nbsp;%% de la variance, distance de '
              'Fréchet). Les deux colonnes « nous » sont des captures réelles du jeu.'
              % (dist['n_avant'], dist['n_apres'], var * 100),
              '<table><tr><th>Mesure</th><th>Référence</th><th>Sans LUT</th>'
              '<th>Avec la LUT</th></tr>']
    for c, nom in (('L_moy', 'luminance moyenne L*'), ('L_noir', 'niveau de noir (L*)'),
                   ('C_moy', 'chroma moyenne'), ('C_p95', 'chroma 95e pct'),
                   ('satHSV_moy', 'saturation HSV'), ('b_moy', 'b* (jaune↔bleu)'),
                   ('a_moy', 'a* (rouge↔vert)')):
        lignes.append('<tr><td>%s</td><td>%.2f</td><td>%.2f</td><td>%.2f</td></tr>'
                      % (nom, m_ref[c], m_nos[c], m_corr[c]))
    lignes.append('</table>')
    lignes.append('<div class="note">Distance de domaine (Wasserstein Lab) %.2f → %.2f, '
                  'et distance de Fréchet dans l’espace latent %.2f → %.2f. '
                  'Rapport complet : <a href="domaine_report/index.html">'
                  'domaine_report/index.html</a>.</div>'
                  % (dist['w_avant'], dist['w_apres'], dist['f_avant'], dist['f_apres']))
    lignes += section_bandes()
    for cle, nom in (('luminance', 'Luminance'), ('chroma', 'Chroma par luminance'),
                     ('teinte', 'Teintes'), ('enveloppe', 'Enveloppe de chroma par teinte'),
                     ('planche', 'Planche contact')):
        lignes.append('<p><strong>%s</strong><br><img src="domaine_report/%s" alt="%s" style="width:100%%"></p>'
                      % (nom, os.path.basename(chemins[cle]), nom))
    lignes.append('</article>')
    lignes.append(fin)
    section = '\n'.join(lignes)
    s = open(cible, encoding='utf8').read()
    if debut in s and fin in s:
        i, j = s.index(debut), s.index(fin) + len(fin)
        s = s[:i] + section + s[j:]
    else:
        marque = '<article>\n  <h2>Comment vérifier</h2>'
        s = s.replace(marque, section + '\n\n' + marque, 1)
    open(cible, 'w', encoding='utf8').write(s)
    print('comparatif mis a jour :', cible)


if __name__ == '__main__':
    sys.exit(main())
