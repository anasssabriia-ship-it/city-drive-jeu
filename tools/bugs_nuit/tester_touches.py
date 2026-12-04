"""Bugs nuit (2026-12-01) : vérifie en jeu que T change l'heure sans toucher la livraison, que Y prend / annule la
livraison et que l'aide H la montre. Captures d'écran (avec l'interface) + lignes du journal.
    python tools/bugs_nuit/tester_touches.py <dossier>"""
import subprocess, sys, time, ctypes, re
from pathlib import Path
from PIL import ImageGrab
sys.path.insert(0, str(Path(__file__).parent))
dest = Path(sys.argv[1]).resolve(); dest.mkdir(parents=True, exist_ok=True)
log = dest / 'jeu.log'
if log.exists(): log.unlink()
import capturer_outils as co
exe = r'C:\dev\Casa-builds\Windows\Casa.exe'
p = subprocess.Popen([exe, 'Casa', '-windowed', '-ResX=1600', '-ResY=900', '-NoSound', '-CasaSansVie', '-abslog=' + str(log)])
def journal(): return log.read_text(encoding='utf-8', errors='ignore') if log.exists() else ''
def shot(nom):
    co.focus(co.fenetre_casa()); time.sleep(0.6)
    ImageGrab.grab().convert('RGB').save(dest / (nom + '.jpg'), quality=90); print('capture', nom, flush=True)
try:
    t0 = time.time()
    while '[casa] lumiere' not in journal() and time.time() - t0 < 300: time.sleep(1)
    time.sleep(25)                      # chargement des cellules autour du départ
    h = co.fenetre_casa(); co.focus(h); time.sleep(1)
    shot('00_depart')
    co.touche(0x23); time.sleep(1.0); shot('01_aide_H'); co.touche(0x23); time.sleep(0.5)
    n0 = journal().count('[livraison]')
    for i in range(3):
        co.touche(0x14); time.sleep(1.5)  # T
    shot('02_apres_3T')
    n1 = journal().count('[livraison]')
    co.touche(0x15); time.sleep(1.5); shot('03_Y_livraison')   # Y
    n2 = journal().count('[livraison]')
    co.touche(0x15); time.sleep(1.5); shot('04_Y_annule')
    n3 = journal().count('[livraison]')
    lignes = [l for l in journal().splitlines() if '[livraison]' in l]
    res = f'T x3 -> lignes livraison {n1 - n0} (attendu 0) ; Y -> {n2 - n1} (attendu 1) ; Y -> {n3 - n2} (attendu 1)\n' + '\n'.join(lignes)
    (dest / 'resultat.txt').write_text(res, encoding='utf-8'); print(res)
finally:
    subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)   # le lanceur Casa.exe a un processus enfant
