"""Captures de contrôle des villas avec le jeu construit (C:/dev/Casa-builds) : tour.csv -> png + jpg.
    python tools/villas_reference/capturer.py comparaisons/villas_reference_20261120 [sous-dossier]"""
from pathlib import Path
import subprocess, sys, time
from PIL import Image
base = Path(sys.argv[1]).resolve(); dest = base / (sys.argv[2] if len(sys.argv) > 2 else 'captures'); dest.mkdir(parents=True, exist_ok=True)
tour = base / 'tour.csv'; n = len([l for l in tour.read_text().splitlines() if l.strip()])
exe = next(Path(r'C:\dev\Casa-builds').rglob('Casa.exe'))
for f in dest.glob('*.png'): f.unlink()
args = [str(exe), 'Casa', '-unattended', '-NoSound', '-windowed', '-ResX=1920', '-ResY=1080', '-CasaSansVie', '-CasaQualite',
        '-CasaTour=' + str(tour), '-CasaTourSortie=' + str(dest), '-CasaTourAttente=20', '-abslog=' + str(dest / 'jeu.log'),
        '-ExecCmds=r.SetRes 1920x1080w,DisableAllScreenMessages,r.MotionBlurQuality 0,fov 80']
t0 = time.time(); p = subprocess.Popen(args)
try:
    while p.poll() is None:
        fs = list(dest.glob('*.png'))
        if len(fs) >= n and time.time() - max(f.stat().st_mtime for f in fs) > 10: break
        if time.time() - t0 > 900: print('TROP LONG', len(fs)); break
        time.sleep(3)
finally:
    if p.poll() is None: p.terminate(); p.wait(timeout=60)
for f in sorted(dest.glob('*.png')):
    im = Image.open(f).convert('RGB'); im.thumbnail((1280, 720)); im.save(f.with_suffix('.jpg'), quality=90)
print('CAPTURES', len(list(dest.glob('*.png'))), '/', n)
