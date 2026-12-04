"""(copie de tools/bugs_nuit/capturer.py pour la terrasse du café Aria) Captures avant/après avec le jeu construit (C:/dev/Casa-builds) : mêmes points (tour.csv),
mêmes heures.
    python tools/bugs_nuit/capturer.py <sous-dossier> <heures> [touches|option]
  heures : ex. 12.5,16,18.25,21.5
  touches : ancienne version (pas d'option -CasaHeure) : la touche T est envoyée au jeu (16h -> 9h30 -> 12h30 -> 18h15 -> 21h30)
  option  : nouvelle version : -CasaHeure=<h>
Sortie : comparaisons/bache_aria_20261202/<sous-dossier>/<hhmm>_<point>.png + .jpg"""
from pathlib import Path
import subprocess, sys, time, os, ctypes
from ctypes import wintypes
from PIL import Image

RACINE = Path(r'C:\dev\game\comparaisons\bache_aria_20261202')
TOUR = Path(r"C:/dev/game/tools/terrasse_aria/tour.csv")
PRESETS = [16.0, 9.5, 12.5, 18.25, 21.5]
sous, heures = sys.argv[1], [float(h) for h in sys.argv[2].split(',')]
mode = sys.argv[3] if len(sys.argv) > 3 else 'option'
extra = sys.argv[4:]   # options en plus (ex. -CasaPluie)
exe = Path(r'C:\dev\Casa-builds\Windows\Casa.exe')
n = len([l for l in TOUR.read_text().splitlines() if l.strip()])
user32 = ctypes.WinDLL('user32', use_last_error=True)

def fenetre_casa():
    trouve = []
    cb_t = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(h, l):
        if user32.IsWindowVisible(h):
            k = user32.GetWindowTextLengthW(h)
            if k:
                b = ctypes.create_unicode_buffer(k + 1); user32.GetWindowTextW(h, b, k + 1)
                if b.value.lower().startswith('casa') and ('64-bit' in b.value or 'pcd3d' in b.value.lower()): trouve.append(h)
        return True
    user32.EnumWindows(cb_t(cb), 0)
    return trouve[0] if trouve else None

class KI(ctypes.Structure):
    _fields_ = [('wVk', wintypes.WORD), ('wScan', wintypes.WORD), ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_void_p)]
class MI(ctypes.Structure):
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG), ('mouseData', wintypes.DWORD), ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_void_p)]
class U(ctypes.Union):
    _fields_ = [('ki', KI), ('mi', MI)]
class INP(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('u', U)]

def touche(scan):
    for fl in (0x0008, 0x0008 | 0x0002):
        i = INP(type=1); i.u.ki = KI(0, scan, fl, 0, None)
        user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INP)); time.sleep(0.12)

def focus(h):
    user32.ShowWindow(h, 9)
    user32.keybd_event(0x12, 0, 0, 0); user32.keybd_event(0x12, 0, 2, 0)
    user32.BringWindowToTop(h); user32.SetForegroundWindow(h)

for h in heures:
    tag = '%02d%02d' % (int(h), round((h - int(h)) * 60))
    dest = RACINE / sous / tag; dest.mkdir(parents=True, exist_ok=True)
    for f in dest.glob('*.png'): f.unlink()
    log = dest / 'jeu.log'
    if log.exists(): log.unlink()
    args = [str(exe), 'Casa', '-unattended', '-NoSound', '-windowed', '-ResX=1920', '-ResY=1080', '-CasaSansVie', '-CasaQualite',
            '-CasaTour=' + str(TOUR), '-CasaTourSortie=' + str(dest), '-CasaTourAttente=' + ('30' if mode == 'touches' else '20'),
            '-abslog=' + str(log), '-ExecCmds=r.SetRes 1920x1080w,DisableAllScreenMessages,r.MotionBlurQuality 0,fov 80'] + extra
    if mode == 'option': args.append('-CasaHeure=%g' % h)
    t0 = time.time(); p = subprocess.Popen(args)
    appuye = mode != 'touches'
    try:
        while p.poll() is None:
            if not appuye and log.exists() and '[casa] lumiere' in log.read_text(encoding='utf-8', errors='ignore'):
                time.sleep(4)
                hw = fenetre_casa()
                if hw:
                    focus(hw); time.sleep(0.5)
                    k = (PRESETS.index(h) if h in PRESETS else 0)   # depuis 16h (mode 1 sauvé, index 0)
                    for _ in range(k): touche(0x14); time.sleep(0.5)
                    print('T x', k, 'pour', h, flush=True)
                appuye = True
            fs = list(dest.glob('*.png'))
            if len(fs) >= n and time.time() - max(f.stat().st_mtime for f in fs) > 8: break
            if time.time() - t0 > 600: print('TROP LONG', len(fs)); break
            time.sleep(1)
    finally:
        if p.poll() is None: subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)   # le lanceur Casa.exe a un processus enfant
    for f in sorted(dest.glob('*.png')):
        im = Image.open(f).convert('RGB'); im.thumbnail((1280, 720)); im.save(f.with_suffix('.jpg'), quality=90)
    print(tag, 'CAPTURES', len(list(dest.glob('*.png'))), '/', n, flush=True)
