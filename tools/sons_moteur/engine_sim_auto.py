"""Enregistre des moteurs d'engine-sim (Ange Yaghi, MIT, https://github.com/ange-yaghi/engine-sim) sans clavier ni carte son.
Exe recompilé D:/telechargements_sons/engine-sim-src/bin/engine-sim-casa.exe, modifications dans src/engine_sim_application.cpp
(bloc casa_auto ; original en .orig) et std::filesystem à la place de boost dans delta-studio/piranha :
  ES_AUTO_SORTIE=x.wav  ES_AUTO_REGIMES=750,1000,...  -> contact + démarreur, ralenti 7 s, puis pour chaque régime
  le banc tient le régime 6 s : 3 s pleins gaz puis 3 s pied levé ; le son du synthétiseur est écrit tel quel (44,1 kHz mono).
    python tools/sons_moteur/engine_sim_auto.py [nom ...]"""
import os, subprocess, sys, time
from pathlib import Path
ES = Path(r'D:\telechargements_sons\engine-sim-src'); OUT = Path(r'C:\dev\game\assets\audio\engine_sim\enregistrements'); OUT.mkdir(parents=True, exist_ok=True)
def plage(a, b, pas=500): return [a] + list(range((a // pas + 1) * pas, b + 1, pas))
MOTEURS = {   # nom -> (fichier .mr, régimes tenus)
    'gm_ls_v8': ('atg-video-2/07_gm_ls.mr', plage(750, 6500)),
    'lfa_v10': ('atg-video-2/10_lfa_v10.mr', plage(950, 8500)),
    'ferrari_412t2_v12': ('atg-video-2/12_ferrari_412_t2.mr', [700] + plage(1000, 8500)),
}
for nom in sys.argv[1:] or MOTEURS:
    mr, regimes = MOTEURS[nom]
    (ES / 'assets/main.mr').write_text(f'import "engine_sim.mr"\nimport "themes/default.mr"\nimport "engines/{mr}"\n\nuse_default_theme()\nmain()\n')
    env = dict(os.environ, ES_AUTO_SORTIE=str(OUT / f'{nom}.wav'), ES_AUTO_REGIMES=','.join(map(str, regimes)))
    t = time.time(); r = subprocess.run([str(ES / 'bin/engine-sim-casa.exe')], cwd=ES / 'bin', env=env, timeout=600)
    print('ENREGISTRE', nom, len(regimes), 'paliers', round(time.time() - t), 's code', r.returncode, flush=True)
