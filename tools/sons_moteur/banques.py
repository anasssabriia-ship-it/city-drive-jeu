"""Boucles moteur à partir des enregistrements CC0 de La Sonothèque (2026-11-11 ; l'utilisateur trouvait les boucles
de 0,4-0,8 s tirées de vidéos « éclatées »). Passages à régime stable repérés par analyse (pic basse fréquence par
demi-seconde), boucles de 2 à 6 s en 44,1 kHz, jointure en fondu enchaîné, niveau ramené à -18 dB RMS.

    python3 tools/sons_moteur/banques.py   -> assets/audio/engines/<banque>_<n>.wav + entrées dans recordings.json
"""
import json, os, subprocess, tempfile, wave
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SRC = os.path.join(ROOT, 'assets/audio/sonotheque')
OUT = os.path.join(ROOT, 'assets/audio/engines')
SR = 44100
XF = 0.25  # s de fondu à la jointure

# banque -> couches (fichier, début s, durée s, régime affecté)
BANKS = {
    # taxis (Dacia diesel) : ralenti du Kia Carnival 2.9 (4 cyl., 33 Hz -> ~990 tr/min, stable 45 s), régime tenu de
    # l'Iveco Daily 3.0 (~100 Hz -> ~3 000 tr/min)
    'diesel': [('0967', 6.0, 5.0, 990), ('1147', 5.0, 2.0, 3000)],
    # berlines essence : ralenti de la Saxo 1.1 au point mort (21-28 s), croisière de la 107 à 50 km/h (18-31 s)
    'essence': [('0187', 21.0, 6.0, 850), ('1286', 18.0, 6.0, 2300)],
    # sportives : ralenti de l'AC Cobra 427 V8 (14-20 s), montée en régime de l'Aston Martin (1,5-2,4 s)
    'sport': [('0534', 14.0, 5.5, 1000), ('0600', 1.45, 0.9, 3800)],
}


def load(id_):
    mp3 = next(f for f in os.listdir(SRC) if f.startswith(id_ + '_') and f.endswith('.mp3'))
    with tempfile.NamedTemporaryFile(suffix='.wav') as t:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', os.path.join(SRC, mp3), '-ac', '1', '-ar', str(SR), t.name], check=True)
        w = wave.open(t.name)
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float64) / 32768, mp3


def loop(a, start, dur):
    s, n, x = int(start * SR), int(dur * SR), int(min(XF, dur / 4) * SR)
    seg = a[s:s + n + x].copy()
    seg -= seg.mean()
    out = seg[:n].copy()
    fade = np.linspace(0, 1, x)
    out[:x] = seg[:x] * np.sqrt(fade) + seg[n:n + x] * np.sqrt(1 - fade)   # the end flows into the start
    rms = np.sqrt((out ** 2).mean())
    out *= 10 ** (-18 / 20) / max(rms, 1e-9)
    return np.clip(out, -0.98, 0.98)


manifest_path = os.path.join(OUT, 'recordings.json')
manifest = json.load(open(manifest_path))
for bank, layers in BANKS.items():
    entry = {'layers': [], 'title': 'LaSonotheque.org (CC0, Joseph SARDIN)', 'sources': []}
    for i, (id_, start, dur, rpm) in enumerate(layers):
        a, mp3 = load(id_)
        out = loop(a, start, dur)
        name = f'{bank}_{i}.wav'
        with wave.open(os.path.join(OUT, name), 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((out * 32767).astype(np.int16).tobytes())
        entry['layers'].append({'url': f'assets/audio/engines/{name}', 'rpm': rpm, 'sourceStart': start, 'sourceDuration': dur})
        entry['sources'].append(f'assets/audio/sonotheque/{mp3}')
        print(bank, i, name, f'{dur}s', rpm, 'tr/min')
    manifest[bank] = entry
json.dump(manifest, open(manifest_path, 'w'), indent=2, ensure_ascii=False)
