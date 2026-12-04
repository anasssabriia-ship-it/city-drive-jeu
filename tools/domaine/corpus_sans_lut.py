"""Reconstitue le domaine « nu », c'est-a-dire le rendu SANS la LUT du materiau.

C'est le corpus qu'il faut a cuire_lut_materiau.py : la LUT se substitue a l'entree, donc si on
l'ajuste sur des captures deja passees par la LUT, on ne fait que corriger le residu (derive a
chaque iteration). Procedure : Lut=False -> captures -> Lut=True.

Usage : python corpus_sans_lut.py [images] [heures,...]
"""
import os
import re
import subprocess
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import domaine

RACINE = r'C:\dev\game'
INI_UTILISATEUR = [r'C:\dev\Casa-builds\Windows\Casa\Saved\Config\Windows\GameUserSettings.ini',
                   r'C:\dev\Casa\Saved\Config\WindowsEditor\GameUserSettings.ini']
INI_LUMIERE = [r'C:\dev\Casa\Donnees\lumiere.ini',
               r'C:\dev\Casa-builds\Windows\Casa\Donnees\lumiere.ini']
SORTIE = os.environ.get('DOMAINE_SORTIE',
                        os.path.join(RACINE, 'resultats_opencode', 'domaine_nu'))
PS_LANCER = r'& "C:\dev\game\tools\unreal\lancer_jeu.ps1"'
PS_SERIE = r'C:\dev\game\tools\unreal\capture_serie.ps1'


def set_lut(valeur):
    for p in INI_UTILISATEUR:
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf8', errors='replace').read()
        if re.search(r'(?m)^Lut=', s):
            s = re.sub(r'(?m)^Lut=.*$', 'Lut=%s' % valeur, s)
        else:
            s = s.replace('[Casa]', '[Casa]\nLut=%s' % valeur)
        open(p, 'w', encoding='utf8').write(s)


def set_lumiere_jeu(valeur=True):
    """Force le chemin de rendu du jeu.

    CasaLumiere.cpp n'ajoute M_Casa_Rendu au volume que si bJeu est vrai :
        PPV->AddOrUpdateBlendable(Rendu, bJeu ? 1.f : 0.f)
    Or c'est ce blendable qui porte la LUT. Si LumiereJeu passe a False (le jeu ecrit lui-meme
    cette cle quand on appuie sur U), les captures « avec LUT » et « sans LUT » deviennent
    identiques, sans aucune erreur : on a passe 2 heures a chercher une difference de table
    alors que le materiau n'etait tout simplement pas applique.
    """
    for p in INI_UTILISATEUR:
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf8', errors='replace').read()
        if re.search(r'(?m)^LumiereJeu=', s):
            s = re.sub(r'(?m)^LumiereJeu=.*$', 'LumiereJeu=%s' % valeur, s)
        else:
            s = s.replace('[Casa]', '[Casa]\nLumiereJeu=%s' % valeur)
        open(p, 'w', encoding='utf8').write(s)


def set_heure(h):
    for p in INI_LUMIERE:
        if not os.path.exists(p):
            continue
        s = open(p, encoding='utf8').read()
        s = re.sub(r'(?m)^Heure=.*$', 'Heure=%s' % h, s)
        open(p, 'w', encoding='utf8').write(s)


def ps(cmd, delai=1800, silencieux=False):
    """Lance PowerShell.

    silencieux : la sortie est jetee. Indispensable pour le LANCEMENT du jeu : le processus
    demarre par Start-Process herite parfois du tube de sortie, et subprocess attend alors la
    fermeture du tube — c'est-a-dire la fin du jeu — avant de rendre la main. C'est ce qui a
    bloque la campagne de verification juste apres l'heure 11,5 (5400 s perdues, aucune erreur).
    Un delai borne evite qu'une capture figee bloque toute la chaine.
    encoding/errors : les sous-processus PowerShell renvoient de l'ANSI (accents), ce qui faisait
    planter les threads de lecture de stdout en UTF-8 strict.
    """
    options = {}
    if silencieux:
        options['stdout'] = subprocess.DEVNULL
        options['stderr'] = subprocess.DEVNULL
    try:
        return subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                               '-Command', cmd],
                              capture_output=not silencieux, text=True, encoding='utf-8',
                              errors='replace', timeout=delai, **options)
    except subprocess.TimeoutExpired:
        print('   [!] PowerShell sans reponse apres %d s : %s' % (delai, cmd[:150]), flush=True)
        return None


def compter_processus(nom='Casa'):
    r = ps("(Get-Process %s -ErrorAction SilentlyContinue | Measure-Object).Count" % nom)
    try:
        return int((r.stdout or '0').strip())
    except ValueError:
        return 0


def lancer_jeu(limite_s=180):
    """Lance le jeu et attend qu'une fenetre existe vraiment, au lieu d'un delai fixe."""
    ps(PS_LANCER, delai=300, silencieux=True)
    for _ in range(limite_s // 2):
        r = ps("(Get-Process Casa -ErrorAction SilentlyContinue | Where-Object "
               "{ $_.MainWindowHandle -ne 0 } | Measure-Object).Count")
        if r and (r.stdout or '').strip() not in ('', '0'):
            return True
        time.sleep(2)
    return False


def fermer_jeu(limite_s=20):
    """Ferme le jeu et attend sa disparition reelle (un Stop-Process ne suffit pas : un
    processus peut rester quelques secondes et voler le handle de fenetre de la capture)."""
    ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
    for _ in range(limite_s):
        if compter_processus() == 0:
            return True
        time.sleep(1)
    ps('Get-Process Casa -ErrorAction SilentlyContinue | Stop-Process -Force')
    time.sleep(3)
    return compter_processus() == 0


def capturer(dossier, n, attente=12):
    r = ps("powershell -NoProfile -ExecutionPolicy Bypass -File '%s' -Images %d -PasMs 3000 "
           "-AttenteDepart %d -Dossier '%s'" % (PS_SERIE, n, attente, dossier), delai=900)
    if r is None:
        return
    sortie = (r.stdout or '') + (r.stderr or '')
    # Journal conserve : les erreurs de capture etaient jusqu'ici jetees, ce qui a laisse passer
    # deux pannes silencieuses (touches jamais transmises, mouse_event negatif en exception).
    with open(os.path.join(dossier, '_capture.log'), 'w', encoding='utf8') as j:
        j.write(sortie)
    for ligne in sortie.splitlines():
        if 'Exception' in ligne or 'introuvable' in ligne or 'not recognized' in ligne \
                or 'pas de fenetre' in ligne:
            print('   [!] capture :', ligne.strip(), flush=True)


def main():
    args = [a for a in sys.argv[1:] if a != '--avec-lut']
    avec_lut = '--avec-lut' in sys.argv[1:]
    n = int(args[0]) if args else 4
    heures = (args[1].split(',') if len(args) > 1 else ['11.5', '14.0', '16.5'])
    base = SORTIE if not avec_lut else SORTIE + '_avec_lut'
    if os.environ.get('RAZ', '1') == '1':
        import shutil
        shutil.rmtree(base, ignore_errors=True)     # evite de melanger deux cuissons differentes
    os.makedirs(base, exist_ok=True)
    set_lumiere_jeu(True)    # sinon M_Casa_Rendu n'est pas blendé et la LUT n'a aucun effet
    set_lut(avec_lut)        # avec_lut=False -> captures SANS LUT (source de calibration)
    try:
        for h in heures:
            set_heure(h)
            dossier = os.path.join(base, 'heure_%s' % h.replace('.', ''))
            os.makedirs(dossier, exist_ok=True)
            fermer_jeu()                     # un jeu residuel volerait le handle de fenetre
            if not lancer_jeu():
                print('%s : le jeu ne s\'est pas ouvert, heure ignoree' % dossier, flush=True)
                continue
            capturer(dossier, n)
            fermer_jeu()
            decs, nuages = [], []
            for f in sorted(os.listdir(dossier)):
                im = domaine.charger(os.path.join(dossier, f))
                if im is None or not domaine.est_valide(im):
                    continue
                decs.append(domaine.decrire(im))
                nuages.append(domaine.pixels_lab(im))
            if decs:
                m = domaine.moyenne(decs)
                print('%s : %d images | L_moy %.1f L_noir %.1f L_ecart %.1f C_p95 %.1f sat %.2f '
                      'a %.1f b %.1f' % (dossier, len(decs), m['L_moy'], m['L_noir'], m['L_ecart'],
                                         m['C_p95'], m['satHSV_moy'], m['a_moy'], m['b_moy']), flush=True)
    finally:
        set_lut(True)
        set_heure(16.5)
    # petit bilan compare si les deux corpus existent
    _, n_ref, f_ref = domaine.corpus([os.path.join(RACINE, 'comparaisons', 'domaine_gta6'),
                                      os.path.join(RACINE, 'comparaisons', 'gta6_ref')],
                                     limite=120, graine=1, hud=True)
    for nom in (SORTIE, SORTIE + '_avec_lut'):
        if not os.path.isdir(nom):
            continue
        nuages = []
        for rac, _, fs in os.walk(nom):
            for f in sorted(fs):
                if not f.endswith('.png'):
                    continue
                im = domaine.charger(os.path.join(rac, f))
                if im is None or not domaine.est_valide(im):
                    continue
                nuages.append(domaine.pixels_lab(im))
        if nuages:
            print('%-30s distance de domaine %.3f' % (os.path.basename(nom),
                                                      domaine.wasserstein_tranche(np.vstack(nuages), n_ref)))
    print('corpus :', SORTIE, '(Lut remise a True)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
