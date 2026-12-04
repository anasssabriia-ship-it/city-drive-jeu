"""Démo d'écoute des banques Unreal (même mixage que CasaMoteurAudio.cpp) : montée pleins gaz du ralenti à la zone rouge
puis décélération pied levé. Écrit comparaisons/sons_moteurs_20261120/<voiture>.wav
    python tools/sons_moteur/demo_banques.py [voiture ...]"""
from pathlib import Path
import json, sys
import numpy as np
from scipy.io import wavfile
SR = 44100; OUT = Path(r'C:\dev\game\comparaisons\sons_moteurs_20261120'); OUT.mkdir(parents=True, exist_ok=True)
B = json.loads(Path(r'C:\dev\Casa\Donnees\audio\banks.json').read_text(encoding='utf8'))['models']
SRC = {}
for d in ['markeasting', 'engine_sim']:
    for f in (Path(r'C:\dev\game\assets\audio') / d / 'boucles').glob('*.wav'): SRC[f.stem] = f

for voiture in sys.argv[1:] or ['ferrari_ff', 'lamborghini_gallardo', 'aventador', 's600', 'camaro_1970']:
    b = B[voiture]; lo, hi = b['idle_rpm'], b['max_rpm']; cents = b.get('pitch_cents_per_rpm', 0)
    t = np.arange(int(16 * SR)) / SR
    rpm = np.where(t < 2, lo, np.where(t < 10, lo + (hi - lo) * (t - 2) / 8, np.where(t < 11, hi, hi - (hi - lo) * np.clip((t - 11) / 5, 0, 1))))
    gaz = ((t >= 2) & (t < 10.5)).astype(float); gaz = np.convolve(gaz, np.ones(SR // 10) / (SR // 10), 'same')
    out = np.zeros_like(t)
    couches = [(l['rpm'], 0 if l['mode'] == 'charge' else 1, wavfile.read(SRC[l['asset'].split('.')[-1]])[1] / 32768.) for l in b['loops']]
    for mode in (0, 1):
        refs = sorted({r for r, m, _ in couches if m == mode}); mix = np.sin(gaz * np.pi / 2) if mode == 0 else np.cos(gaz * np.pi / 2)
        for r, m, x in couches:
            if m != mode: continue
            i = refs.index(r); bas = refs[i - 1] if i else None; haut = refs[i + 1] if i + 1 < len(refs) else None
            w = np.zeros_like(t)                                         # poids de crossfade égal-puissance entre réfs voisines
            if bas is not None: a = np.clip((rpm - bas) / (r - bas), 0, 1); w = np.where((rpm >= bas) & (rpm <= r), np.sin(a * np.pi / 2), w)
            else: w = np.where(rpm <= r, 1., w)
            if haut is not None: a = np.clip((rpm - r) / (haut - r), 0, 1); w = np.where((rpm > r) & (rpm <= haut), np.cos(a * np.pi / 2), w)
            else: w = np.where(rpm > r, 1., w)
            if not w.any(): continue
            p = np.clip(2 ** ((rpm - r) * cents / 1200) if cents else rpm / r, .4, 2.5)
            pos = np.cumsum(p) % len(x); out += np.interp(pos, np.arange(len(x)), x) * w * mix * (.35 + .3 * gaz)
    out *= .9 / max(np.abs(out).max(), 1e-6)
    wavfile.write(OUT / f'{voiture}.wav', SR, np.round(out * 32767).astype(np.int16)); print('DEMO', voiture, b.get('source', 'origine'))
