"""Démo d'écoute des banques moteur (2026-11-11) : ralenti 2 s, montée jusqu'à la zone rouge en 4 s, retour en 3 s,
avec le même mélange que le jeu (src/recordedEngine.js recordingMix : poids gaussiens en log du régime, vitesse de
lecture = régime / régime de la couche, bornée 0,35-3).
    python3 tools/sons_moteur/demo.py  -> comparaisons/sons_moteur_20261111/demo_<banque>.wav
"""
import json, os, wave
import numpy as np
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'comparaisons/sons_moteur_20261111')
os.makedirs(OUT, exist_ok=True)
SR = 44100
man = json.load(open(os.path.join(ROOT, 'assets/audio/engines/recordings.json')))
REDLINE = {'diesel': 4500, 'essence': 6000, 'sport': 8000}
IDLE = {'diesel': 850, 'essence': 650, 'sport': 950}
for bank, e in man.items():
    layers = []
    for l in e['layers']:
        w = wave.open(os.path.join(ROOT, l['url']))
        layers.append((np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(float) / 32768, l['rpm']))
    t = np.arange(int(9 * SR)) / SR
    rpm = np.where(t < 2, IDLE[bank], np.where(t < 6, IDLE[bank] + (t - 2) / 4 * (REDLINE[bank] - IDLE[bank]),
                   np.maximum(IDLE[bank], REDLINE[bank] - (t - 6) / 3 * (REDLINE[bank] - IDLE[bank]))))
    load = np.where((t >= 2) & (t < 6), 1.0, 0.0)
    out = np.zeros_like(t)
    wts = np.array([np.exp(-(np.log(np.maximum(100, rpm) / r) ** 2) / 0.40) for _, r in layers])
    wts[0] *= 1 - load * .35
    wts /= np.sqrt((wts ** 2).sum(0))
    for (buf, r), wgt in zip(layers, wts):
        rate = np.clip(rpm / r, .35, 3)
        pos = np.cumsum(rate) % len(buf)
        i0 = pos.astype(int); fr = pos - i0
        out += wgt * (buf[i0] * (1 - fr) + buf[(i0 + 1) % len(buf)] * fr)
    out *= (.12 + load * .25) / .37
    out /= max(1e-9, np.abs(out).max()) / 0.8
    with wave.open(os.path.join(OUT, f'demo_{bank}.wav'), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
    print(os.path.join(OUT, f'demo_{bank}.wav'))
