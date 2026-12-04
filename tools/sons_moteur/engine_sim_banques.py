"""Boucles + banques Unreal à partir des enregistrements d'engine_sim_auto.py.
Pour chaque régime tenu : charge = [1,0 ; 3,0 s] du palier (pleins gaz), roue_libre = [4,0 ; 6,0 s] (pied levé).
Boucles mono 44,1 kHz sans couture -> assets/audio/engine_sim/boucles/S_es_<moteur>_<mode>_<régime>.wav
Banques -> C:/dev/Casa/Donnees/audio/banks.json (hauteur proportionnelle régime/réf comme les banques d'origine).
    python tools/sons_moteur/engine_sim_banques.py"""
from pathlib import Path
import json
import numpy as np
from scipy.io import wavfile

G = Path(r'C:\dev\game\assets\audio\engine_sim'); BOU = G / 'boucles'; BOU.mkdir(exist_ok=True)
BANKS = Path(r'C:\dev\Casa\Donnees\audio\banks.json')
FICHES = json.loads(Path(r'C:\dev\game\tools\unreal\voitures_fiches.json').read_text(encoding='utf8'))
SR = 44100; FONDU = int(.1 * SR)
VOITURES = {'camaro_1970': 'gm_ls_v8', 'lamborghini_gallardo': 'lfa_v10', 'aventador': 'ferrari_412t2_v12', 's600': 'ferrari_412t2_v12'}

def boucle(x):
    w = .5 - .5 * np.cos(np.linspace(0, np.pi, FONDU))
    y = np.r_[x[FONDU:-FONDU], x[-FONDU:] * (1 - w) + x[:FONDU] * w]
    y -= np.linspace(0, y[-1] - y[0], len(y)); return y - y.mean()

def regime_mesure(x, rpm):                              # peigne d'harmoniques du cycle moteur (rpm/120 Hz) : ratio mesuré/attendu
    S = np.abs(np.fft.rfft(x * np.hanning(len(x)))); f = np.fft.rfftfreq(len(x), 1 / SR)
    def score(f0): fr = np.arange(1, 60) * f0; fr = fr[fr < 4000]; return np.log(np.interp(fr, f, S) + 1e-9).mean()
    c = rpm / 120 * np.linspace(.8, 1.25, 451); return c[np.argmax([score(v) for v in c])] / (rpm / 120)

sortie = {}; ecarts = []
for wav in sorted((G / 'enregistrements').glob('*.wav')):
    if wav.stem.startswith('test'): continue
    meta = json.loads(Path(str(wav) + '.json').read_text()); sr, a = wavfile.read(wav); a = a / 32768.
    assert sr == SR; P = meta['palier_s']; T0 = meta['ralenti'][1]; nom = wav.stem; sortie[nom] = []
    niveaux = []
    for k, rpm in enumerate(meta['regimes']):
        b = T0 + k * P
        for mode, (u, v) in [('charge', (1., P / 2)), ('roue_libre', (P / 2 + 1., P))]:
            x = a[int((b + u) * SR):int((b + v) * SR)]; assert len(x) > SR, (nom, rpm, mode)
            ecarts.append(abs(regime_mesure(x, rpm) - 1))
            sortie[nom].append([rpm, mode, boucle(x)]); niveaux.append(np.sqrt(np.mean(x * x)))
    g = .16 / np.median(niveaux)                       # un seul gain par moteur : garde l'écart gaz / pied levé
    for e in sortie[nom]:
        y = e[2] * g
        if np.abs(y).max() > .95: y *= .95 / np.abs(y).max()
        e[2] = y; n = f'S_es_{nom}_{e[1]}_{e[0]}'
        s = np.round(y * 32767).astype(np.int16); s[-1] = s[0]; wavfile.write(BOU / (n + '.wav'), SR, s); e.append(f'/Game/Casa/Audio/Moteurs/{n}.{n}')
    print(nom, len(sortie[nom]), 'boucles, gain', round(g, 2), flush=True)
print('écart de régime tenu (peigne) médian', round(float(np.median(ecarts)) * 100, 1), '%  max', round(float(max(ecarts)) * 100, 1), '%')

doc = json.loads(BANKS.read_text(encoding='utf8'))
sv = BANKS.with_name('banks.json.bak-20261120-enginesim')
if not sv.exists(): sv.write_bytes(BANKS.read_bytes())
for voiture, nom in VOITURES.items():
    ancien = doc['models'][voiture]; f = FICHES[voiture]; lo, hi = f['ralenti'], f['regime_max']
    regs = sorted({r for r, m, *_ in sortie[nom]})
    garde = [r for r in regs if lo - 300 <= r <= hi + 300]
    doc['models'][voiture] = dict(electric=False, idle_rpm=lo, max_rpm=hi, startup_delay=ancien.get('startup_delay', .9),
                                  source=f'engine-sim {nom}', loops=[dict(rpm=r, mode=m, asset=e[-1]) for r, m, *e in sortie[nom] if r in garde],
                                  contact_on=ancien['contact_on'], contact_off=ancien['contact_off'])
    doc['models'][voiture].pop('pitch_cents_per_rpm', None)
BANKS.write_text(json.dumps(doc, indent=2), encoding='utf8')
(G / 'CREDITS.txt').write_text('Sons synthétisés avec engine-sim (Ange Yaghi, licence MIT) https://github.com/ange-yaghi/engine-sim\n'
    'Moteurs : atg-video-2/07_gm_ls (V8 LS), 10_lfa_v10 (Lexus LFA V10), 12_ferrari_412_t2 (V12 F1 1995).\n'
    'Enregistrés au banc (régime tenu, pleins gaz / pied levé) : tools/sons_moteur/engine_sim_auto.py puis engine_sim_banques.py\n'
    + ''.join(f'{v} -> {k}\n' for k, v in VOITURES.items()), encoding='utf8')
print('BANQUES', VOITURES)
