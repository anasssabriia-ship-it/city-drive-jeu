"""Sons moteur de markeasting/engine-audio (MIT, https://github.com/markeasting/engine-audio, démo https://markeasting.github.io/engine/).
Enregistrements « gaz » / « pied levé » en boucle : Ferrari 458 (V8) et « procar » (6 cylindres de course).
- copie les sources dans assets/audio/markeasting/sources (+ LICENSE, CREDITS.txt)
- fabrique des boucles mono 44,1 kHz sans couture dans assets/audio/markeasting/boucles (S_me_*.wav)
- écrit les banques dans C:/dev/Casa/Donnees/audio/banks.json (pitch_cents_per_rpm = 0,2 comme la démo)
Ensuite : UnrealEditor-Cmd Casa.uproject -run=pythonscript -script=tools/sons_moteur/importer_unreal.py
    python tools/sons_moteur/markeasting.py [dossier du clone engine-audio]"""
from pathlib import Path
import json, shutil, sys, warnings
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SRC = Path(sys.argv[1] if len(sys.argv) > 1 else r'D:\telechargements_sons\engine-audio')
G = Path(r'C:\dev\game\assets\audio\markeasting'); BOU = G / 'boucles'; BOU.mkdir(parents=True, exist_ok=True)
BANKS = Path(r'C:\dev\Casa\Donnees\audio\banks.json')
FICHES = json.loads(Path(r'C:\dev\game\tools\unreal\voitures_fiches.json').read_text(encoding='utf8'))
SR = 44100; FONDU = int(.12 * SR)

# jeu de sons -> [(rôle, fichier, régime d'origine, mode, volume de la démo)]   (src/configurations.ts)
JEUX = {
    '458': [('gaz_bas', '458/mid_res_2 {a777a51b-a829-4637-ac37-ccdaca0a3e9b}.wav', 5300, 'charge', 1.5),
            ('gaz_haut', '458/power_2 {1d0b3340-525d-418d-b809-a61f94a1d76a}.wav', 7700, 'charge', 2.5),
            ('leve_bas', '458/off_midhigh {94a99615-de6b-4b18-a977-a3b5e9b10641}.wav', 6900, 'roue_libre', 1.4),
            ('leve_haut', '458/off_higher {b1e2e686-3bd7-43df-9cf9-3b8c1afcffc1}.wav', 7900, 'roue_libre', 1.6)],
    'procar': [('gaz_bas', 'procar/on_low {0477930f-2954-45ee-8ac4-db4867fe1749}.wav', 3200, 'charge', 1.0),
               ('gaz_haut', 'procar/on_midhigh {eed64b99-c102-43cf-834e-4e4cafa68fdc}.wav', 8000, 'charge', 1.0),
               ('leve_bas', 'procar/off_lower {05f28dcf-8251-4e6a-bc40-8099139ef81e}.wav', 3400, 'roue_libre', 1.3),
               ('leve_haut', 'procar/off_midhigh {092a60f7-c729-4d2c-979e-2e766ba42c6c}.wav', 8430, 'roue_libre', 1.3)],
}
VOITURES = {'ferrari_ff': '458', 'lamborghini_gallardo': '458', 'aventador': '458', 'camaro_1970': 'procar'}

def lire(p):
    with warnings.catch_warnings(): warnings.simplefilter('ignore'); sr, x = wavfile.read(p)
    x = x.astype(np.float64) / (32768 if x.dtype == np.int16 else 1)
    if x.ndim > 1: x = x.mean(1)
    assert sr == SR, (p, sr)
    return sosfilt(butter(2, 22, fs=SR, btype='highpass', output='sos'), x)

def boucle(x):
    x = x[int(.03 * len(x)):int(.97 * len(x))]                          # bords coupés
    w = .5 - .5 * np.cos(np.linspace(0, np.pi, FONDU))
    y = np.r_[x[FONDU:-FONDU], x[-FONDU:] * (1 - w) + x[:FONDU] * w]   # la fin se fond dans le début
    y -= np.linspace(0, y[-1] - y[0], len(y)); return y - y.mean()

(G / 'sources').mkdir(exist_ok=True); shutil.copy2(SRC / 'LICENSE', G / 'LICENSE_engine-audio.txt')
rms_ref = {}; sortie = {}
for jeu, sons in JEUX.items():
    xs = {}
    for role, f, rpm, mode, vol in sons:
        shutil.copy2(SRC / 'public/audio' / f, G / 'sources' / f'{jeu}_{role}.wav')
        xs[role] = boucle(lire(SRC / 'public/audio' / f))
    for role, f, rpm, mode, vol in sons:
        x = xs[role]; x *= (.16 if mode == 'charge' else .11) / np.sqrt(np.mean(x * x))   # pied levé plus discret
        if np.abs(x).max() > .9: x *= .9 / np.abs(x).max()
        a = np.round(x * 32767).astype(np.int16); a[-1] = a[0]
        nom = f'S_me_{jeu}_{role}'; wavfile.write(BOU / (nom + '.wav'), SR, a)
        sortie[(jeu, role)] = dict(rpm=rpm, mode=mode, asset=f'/Game/Casa/Audio/Moteurs/{nom}.{nom}', duree=round(len(a) / SR, 2))
        print(nom, sortie[(jeu, role)]['duree'], 's', flush=True)

doc = json.loads(BANKS.read_text(encoding='utf8'))
sv = BANKS.with_name('banks.json.bak-20261120-markeasting')
if not sv.exists(): sv.write_bytes(BANKS.read_bytes())
for voiture, jeu in VOITURES.items():
    ancien = doc['models'][voiture]; f = FICHES[voiture]
    doc['models'][voiture] = dict(electric=False, idle_rpm=f['ralenti'], max_rpm=f['regime_max'], startup_delay=ancien.get('startup_delay', .9),
                                  pitch_cents_per_rpm=.2, source=f'markeasting/engine-audio {jeu}',
                                  loops=[dict(rpm=v['rpm'], mode=v['mode'], asset=v['asset']) for (j, r), v in sortie.items() if j == jeu],
                                  contact_on=ancien['contact_on'], contact_off=ancien['contact_off'])
BANKS.write_text(json.dumps(doc, indent=2), encoding='utf8')
(G / 'CREDITS.txt').write_text('Boucles moteur tirées de markeasting/engine-audio (licence MIT, voir LICENSE_engine-audio.txt)\n'
    'https://github.com/markeasting/engine-audio - démo https://markeasting.github.io/engine/\n'
    'Origine première des enregistrements non indiquée par l\'auteur (noms de fichiers type banque FMOD de jeu de course).\n'
    'Ferrari 458 -> ferrari_ff, lamborghini_gallardo, aventador ; procar -> camaro_1970. Script : tools/sons_moteur/markeasting.py\n', encoding='utf8')
print('BANQUES', list(VOITURES))
