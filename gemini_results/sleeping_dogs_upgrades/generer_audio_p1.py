"""Genere 4 stations radio originales sans couture (WAV stereo 44.1 kHz, 100% libres de droits)
et 2 bruitages de pas (flaque d'eau + metal/rail) pour Casa V8 (Lot P1)."""
import math
import wave
from pathlib import Path
import numpy as np

OUT_DIR = Path(r"C:\Users\anass\.gemini\antigravity-cli\brain\5a871494-13b6-43e6-8d8c-e101fbe994bd\scratch\audio_p1")
OUT_DIR.mkdir(parents=True, exist_ok=True)
SR = 44100


def save_wav(path: Path, left: np.ndarray, right: np.ndarray | None = None):
    if right is None:
        right = left
    # Peak normalize cleanly to -1.5 dBFS
    peak = max(float(np.max(np.abs(left))), float(np.max(np.abs(right))), 1e-6)
    scale = 0.84 / peak
    l = np.clip(left * scale, -1.0, 1.0)
    r = np.clip(right * scale, -1.0, 1.0)
    interleaved = np.empty(l.size * 2, dtype=np.int16)
    interleaved[0::2] = (l * 32767.0).astype(np.int16)
    interleaved[1::2] = (r * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(interleaved.tobytes())
    print(f"WAV {path.name} ({path.stat().st_size // 1024} KB)")


def midi_to_hz(m: float) -> float:
    return 440.0 * (2.0 ** ((m - 69.0) / 12.0))


def lowpass_simple(x: np.ndarray, alpha: float) -> np.ndarray:
    """Fast 1-pole smooth low-pass filter using exponential kernel."""
    n = min(int(4.0 / max(alpha, 1e-3)), 512)
    if n <= 1:
        return x
    k = np.exp(-alpha * np.arange(n, dtype=np.float64))
    k /= k.sum()
    return np.convolve(x, k, mode="same")


def add_kick(buf: np.ndarray, start: int, dur_s: float = 0.22, f0: float = 135.0, f1: float = 42.0, amp: float = 0.55):
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float64) / SR
    freq = f1 + (f0 - f1) * np.exp(-t * 28.0)
    phase = 2.0 * np.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 14.0) * np.minimum(1.0, t * 400.0)
    sig = np.sin(phase) * env * amp
    end = min(buf.size, start + n)
    buf[start:end] += sig[: end - start]


def add_hat(buf: np.ndarray, start: int, rng: np.random.Generator, dur_s: float = 0.055, amp: float = 0.16):
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float64) / SR
    noise = rng.standard_normal(n)
    # High-pass feel by differentiating white noise
    hp = np.diff(noise, prepend=0.0)
    env = np.exp(-t * 55.0)
    sig = hp * env * amp
    end = min(buf.size, start + n)
    buf[start:end] += sig[: end - start]


def add_snare(buf: np.ndarray, start: int, rng: np.random.Generator, amp: float = 0.28):
    n = int(0.16 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    body = np.sin(2.0 * np.pi * 185.0 * t) * np.exp(-t * 24.0) * 0.45
    snap = rng.standard_normal(n) * np.exp(-t * 18.0) * 0.55
    sig = (body + snap) * amp
    end = min(buf.size, start + n)
    buf[start:end] += sig[: end - start]


def add_note(buf: np.ndarray, start: int, dur_s: float, freq: float, amp: float, timbre: str = "epiano"):
    n = int(dur_s * SR)
    t = np.arange(n, dtype=np.float64) / SR
    w = 2.0 * np.pi * freq * t
    if timbre == "epiano":
        sig = (np.sin(w) + 0.35 * np.sin(2 * w) * np.exp(-t * 5.0) + 0.12 * np.sin(3 * w) * np.exp(-t * 9.0))
        env = np.minimum(1.0, t * 120.0) * np.exp(-t * 1.9) * np.minimum(1.0, (dur_s - t) * 40.0)
    elif timbre == "guembri":
        sig = np.sin(w) * 0.75 + 0.40 * np.sin(2 * w) * np.exp(-t * 7.0) + 0.22 * np.sin(3 * w) * np.exp(-t * 11.0)
        sig = np.tanh(sig * 1.35)
        env = np.minimum(1.0, t * 220.0) * np.exp(-t * 4.2) * np.minimum(1.0, (dur_s - t) * 50.0)
    elif timbre == "synth":
        # Detuned saw-like rich pad/bass
        sig = sum((1.0 / k) * np.sin(k * w) for k in range(1, 7)) * 0.55
        env = np.minimum(1.0, t * 180.0) * np.exp(-t * 4.5) * np.minimum(1.0, (dur_s - t) * 60.0)
    elif timbre == "pad":
        sig = (np.sin(w) + 0.45 * np.sin(w * 1.004) + 0.30 * np.sin(2 * w)) * 0.5
        env = np.minimum(1.0, t * 3.5) * np.minimum(1.0, (dur_s - t) * 3.5)
    else:  # upright bass
        sig = np.sin(w) * 0.85 + 0.28 * np.sin(2 * w) * np.exp(-t * 5.0)
        env = np.minimum(1.0, t * 140.0) * np.exp(-t * 3.0) * np.minimum(1.0, (dur_s - t) * 45.0)
    out = sig * np.clip(env, 0.0, 1.0) * amp
    end = min(buf.size, start + n)
    buf[start:end] += out[: end - start]


def build_station_1_gnaoua():
    """CASA FM 98.4 - Gnaoua Groove (110 BPM, 8 bars = seamless loop)."""
    bpm = 110.0
    beat = 60.0 / bpm
    bars = 8
    total = int(round(bars * 4 * beat * SR))
    l = np.zeros(total, dtype=np.float64)
    r = np.zeros(total, dtype=np.float64)
    rng = np.random.default_rng(101)
    # D minor pentatonic guembri riff (MIDI)
    riff = [38, 38, 41, 43, 45, 43, 41, 38, 38, 45, 43, 41, 38, 36, 38, 41]
    step = beat * 0.5
    for bar in range(bars):
        # Warm desert pad chord per 2 bars
        if bar % 2 == 0:
            chord = [62, 65, 69] if (bar // 2) % 2 == 0 else [60, 64, 67]
            for idx, m in enumerate(chord):
                add_note(l, int(bar * 4 * beat * SR), 8 * beat, midi_to_hz(m), 0.10, "pad")
                add_note(r, int(bar * 4 * beat * SR), 8 * beat, midi_to_hz(m) * 1.003, 0.10, "pad")
        for s in range(8):
            pos = int((bar * 4 * beat + s * step) * SR)
            note = riff[(bar * 8 + s) % len(riff)]
            add_note(l, pos, step * 0.92, midi_to_hz(note), 0.34, "guembri")
            add_note(r, pos, step * 0.92, midi_to_hz(note), 0.30, "guembri")
            # Qraqeb-like bright rhythmic metallic clack pattern (gallop)
            if s in (0, 2, 3, 4, 6, 7):
                add_hat(l if s % 2 == 0 else r, pos, rng, dur_s=0.045, amp=0.14 if s in (0, 4) else 0.09)
        for b in range(4):
            pos = int((bar * 4 * beat + b * beat) * SR)
            if b in (0, 2):
                add_kick(l, pos, amp=0.45)
                add_kick(r, pos, amp=0.45)
            if b in (1, 3):
                add_snare(l, pos, rng, amp=0.18)
                add_snare(r, pos, rng, amp=0.18)
    save_wav(OUT_DIR / "S_Radio_CasaFM.wav", l, r)


def build_station_2_corniche():
    """CORNICHE LOUNGE - Atlantic Sunset (88 BPM chill Rhodes & sub, 8 bars)."""
    bpm = 88.0
    beat = 60.0 / bpm
    bars = 8
    total = int(round(bars * 4 * beat * SR))
    l = np.zeros(total, dtype=np.float64)
    r = np.zeros(total, dtype=np.float64)
    rng = np.random.default_rng(202)
    chords = [
        ([53, 57, 60, 64], 41),  # Fmaj7
        ([52, 55, 59, 62], 40),  # Em7
        ([50, 53, 57, 60], 38),  # Dm7
        ([48, 52, 55, 59], 36),  # Cmaj7
    ]
    for bar in range(bars):
        ch, bass = chords[bar % 4]
        t0 = int(bar * 4 * beat * SR)
        for i, m in enumerate(ch):
            off = int(i * 0.025 * SR)
            add_note(l, t0 + off, 3.8 * beat, midi_to_hz(m), 0.16, "epiano")
            add_note(r, t0 + off, 3.8 * beat, midi_to_hz(m) * 1.0025, 0.16, "epiano")
        # Gentle syncopated answer on beat 2.5
        t_ans = int((bar * 4 + 2.5) * beat * SR)
        add_note(l, t_ans, 1.3 * beat, midi_to_hz(ch[-1] + 12), 0.11, "epiano")
        add_note(r, t_ans, 1.3 * beat, midi_to_hz(ch[-2] + 12), 0.10, "epiano")
        # Deep warm bass
        add_note(l, t0, 2.5 * beat, midi_to_hz(bass), 0.30, "bass")
        add_note(r, t0, 2.5 * beat, midi_to_hz(bass), 0.30, "bass")
        add_note(l, int((bar * 4 + 3.0) * beat * SR), 0.9 * beat, midi_to_hz(bass + 2), 0.24, "bass")
        add_note(r, int((bar * 4 + 3.0) * beat * SR), 0.9 * beat, midi_to_hz(bass + 2), 0.24, "bass")
        # Laid-back lofi groove
        for b in range(4):
            pos = int((bar * 4 + b) * beat * SR)
            if b == 0:
                add_kick(l, pos, amp=0.40); add_kick(r, pos, amp=0.40)
            if b == 2:
                add_kick(l, int((bar * 4 + 2.5) * beat * SR), amp=0.32)
                add_kick(r, int((bar * 4 + 2.5) * beat * SR), amp=0.32)
            if b in (1, 3):
                add_snare(l, pos, rng, amp=0.19); add_snare(r, pos, rng, amp=0.19)
            add_hat(l, pos, rng, amp=0.08)
            add_hat(r, int((bar * 4 + b + 0.5) * beat * SR), rng, amp=0.06)
    save_wav(OUT_DIR / "S_Radio_Corniche.wav", l, r)


def build_station_3_anfa_club():
    """ANFA CLUB - Casablanca Nights (122 BPM Sleeping Dogs H-KLUB style synthwave/house)."""
    bpm = 122.0
    beat = 60.0 / bpm
    bars = 8
    total = int(round(bars * 4 * beat * SR))
    l = np.zeros(total, dtype=np.float64)
    r = np.zeros(total, dtype=np.float64)
    rng = np.random.default_rng(303)
    prog = [45, 41, 48, 43]  # Am - F - C - G
    arp_offsets = [12, 15, 19, 24, 19, 15, 19, 22]
    step = beat * 0.5
    for bar in range(bars):
        root = prog[(bar // 2) % 4]
        for s in range(8):
            pos = int((bar * 4 * beat + s * step) * SR)
            # Pumping bass on eighth notes
            add_note(l, pos, step * 0.85, midi_to_hz(root), 0.26, "synth")
            add_note(r, pos, step * 0.85, midi_to_hz(root) * 1.002, 0.26, "synth")
            # Crisp stereo neon arpeggio
            arp = root + arp_offsets[s]
            pan_l = 0.16 if s % 2 == 0 else 0.08
            pan_r = 0.08 if s % 2 == 0 else 0.16
            add_note(l, pos, step * 0.70, midi_to_hz(arp), pan_l, "synth")
            add_note(r, pos, step * 0.70, midi_to_hz(arp), pan_r, "synth")
            if s % 2 == 1:
                add_hat(l, pos, rng, dur_s=0.065, amp=0.14)
                add_hat(r, pos, rng, dur_s=0.065, amp=0.14)
        for b in range(4):
            pos = int((bar * 4 + b) * beat * SR)
            add_kick(l, pos, amp=0.52); add_kick(r, pos, amp=0.52)
            if b in (1, 3):
                add_snare(l, pos, rng, amp=0.22); add_snare(r, pos, rng, amp=0.22)
    save_wav(OUT_DIR / "S_Radio_AnfaClub.wav", l, r)


def build_station_4_maarif_jazz():
    """MAARIF JAZZ - Midnight Medina (96 BPM upright walking bass + mellow jazz chords)."""
    bpm = 96.0
    beat = 60.0 / bpm
    bars = 8
    total = int(round(bars * 4 * beat * SR))
    l = np.zeros(total, dtype=np.float64)
    r = np.zeros(total, dtype=np.float64)
    rng = np.random.default_rng(404)
    walk = [
        [38, 41, 45, 44],  # Dm7
        [43, 47, 50, 48],  # G7
        [48, 52, 55, 50],  # Cmaj7
        [45, 48, 52, 43],  # A7
    ]
    chords = [
        [57, 60, 64, 67],
        [59, 62, 65, 69],
        [55, 59, 62, 64],
        [55, 58, 61, 64],
    ]
    for bar in range(bars):
        idx = bar % 4
        for b in range(4):
            pos = int((bar * 4 + b) * beat * SR)
            add_note(l, pos, beat * 0.92, midi_to_hz(walk[idx][b]), 0.34, "bass")
            add_note(r, pos, beat * 0.92, midi_to_hz(walk[idx][b]), 0.32, "bass")
            # Swing ride pattern
            add_hat(r, pos, rng, dur_s=0.07, amp=0.09)
            if b in (1, 3):
                add_hat(r, int((bar * 4 + b + 0.66) * beat * SR), rng, dur_s=0.05, amp=0.06)
        # Comping chords on beat 0 and beat 2.66
        for c_beat in (0.0, 2.66):
            pos = int((bar * 4 + c_beat) * beat * SR)
            for m in chords[idx]:
                add_note(l, pos, 1.1 * beat, midi_to_hz(m), 0.13, "epiano")
                add_note(r, pos, 1.1 * beat, midi_to_hz(m) * 1.002, 0.11, "epiano")
    save_wav(OUT_DIR / "S_Radio_MaarifJazz.wav", l, r)


def build_sfx_footsteps():
    """Generate crisp wet puddle splash & metallic rail/grate footstep accent WAVs."""
    rng = np.random.default_rng(707)
    # 1. Puddle splash (0.28s): band-shaped water noise burst + subtle droplet plop
    n = int(0.28 * SR)
    t = np.arange(n, dtype=np.float64) / SR
    raw = rng.standard_normal(n)
    wet = lowpass_simple(raw, 0.08) - lowpass_simple(raw, 0.012)
    env = np.minimum(1.0, t * 90.0) * np.exp(-t * 11.5)
    droplet = np.sin(2.0 * np.pi * (420.0 + 780.0 * t) * t) * np.exp(-((t - 0.045) ** 2) / 0.00025) * 0.22
    sig = wet * env * 2.2 + droplet
    save_wav(OUT_DIR / "S_Casa_PasFlaque.wav", sig, sig * 0.96)

    # 2. Metal rail/grate clack (0.16s): short metallic resonant partials + transient click
    n2 = int(0.16 * SR)
    t2 = np.arange(n2, dtype=np.float64) / SR
    metal = (
        np.sin(2.0 * np.pi * 680.0 * t2) * np.exp(-t2 * 28.0) * 0.45
        + np.sin(2.0 * np.pi * 1340.0 * t2) * np.exp(-t2 * 36.0) * 0.35
        + np.sin(2.0 * np.pi * 2410.0 * t2) * np.exp(-t2 * 45.0) * 0.22
        + rng.standard_normal(n2) * np.exp(-t2 * 95.0) * 0.35
    )
    save_wav(OUT_DIR / "S_Casa_PasMetal.wav", metal, metal)


if __name__ == "__main__":
    build_station_1_gnaoua()
    build_station_2_corniche()
    build_station_3_anfa_club()
    build_station_4_maarif_jazz()
    build_sfx_footsteps()
    print("AUDIO_P1_GEN_OK")
