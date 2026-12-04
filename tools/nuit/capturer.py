"""Captures avant/après de l'étape « nuit » (2026-12-01) avec le jeu construit (C:/dev/Casa-builds) : mêmes points, mêmes heures.
    python -X utf8 tools/nuit/capturer.py <sous-dossier> <tour> <heures> [options...]
  tour   : bugs (tools/bugs_nuit/tour.csv, sans piétons) | rues (tools/rues_facades/tour.csv, avec piétons)
  heures : ex. 12.5,16,19,21.5,23 ; suffixe « p » = pluie (ex. 21.5p) : -CasaPluie, ou touche R si l'option
           « toucheR » est donnée (ancienne version sans -CasaPluie)
  options : passées au jeu (ex. -CasaNuitAvant), sauf « toucheR »
Sortie : comparaisons/nuit_20261201/<sous-dossier>/<tour>_<hhmm>[p]/<nnn>_<point>.png + .jpg + jeu.log ;
         temps d'image par point dans fps.txt (lignes « [tour] »)."""
from pathlib import Path
import subprocess, sys, time, ctypes, re
from ctypes import wintypes
from PIL import Image

RACINE = Path(r'C:\dev\game\comparaisons\nuit_20261201')
TOURS = {'bugs': Path(r'C:\dev\game\tools\bugs_nuit\tour.csv'), 'rues': Path(r'C:\dev\game\tools\rues_facades\tour.csv')}
sous, tour, heures = sys.argv[1], sys.argv[2], sys.argv[3].split(',')
extra = [a for a in sys.argv[4:] if a != 'toucheR']
toucheR = 'toucheR' in sys.argv[4:]
TOUR = TOURS[tour]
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

for hs in heures:
    pluie = hs.endswith('p'); h = float(hs.rstrip('p'))
    tag = '%s_%02d%02d%s' % (tour, int(h), round((h - int(h)) * 60), 'p' if pluie else '')
    dest = RACINE / sous / tag; dest.mkdir(parents=True, exist_ok=True)
    for f in dest.glob('*.png'): f.unlink()
    log = dest / 'jeu.log'
    if log.exists(): log.unlink()
    args = [str(exe), 'Casa', '-unattended', '-NoSound', '-windowed', '-ResX=1920', '-ResY=1080', '-CasaQualite',
            '-CasaTour=' + str(TOUR), '-CasaTourSortie=' + str(dest), '-CasaTourAttente=20', '-CasaHeure=%g' % h,
            '-abslog=' + str(log), '-ExecCmds=r.SetRes 1920x1080w,DisableAllScreenMessages,r.MotionBlurQuality 0,fov 80'] + extra
    if tour == 'bugs': args.append('-CasaSansVie')
    if pluie and not toucheR: args.append('-CasaPluie')
    t0 = time.time(); p = subprocess.Popen(args)
    appuye = not (pluie and toucheR)
    try:
        while p.poll() is None:
            if not appuye and log.exists() and '[casa] lumiere' in log.read_text(encoding='utf-8', errors='ignore'):
                time.sleep(3)
                hw = fenetre_casa()
                if hw:
                    focus(hw); time.sleep(0.5); touche(0x13); print('R envoyé', flush=True)
                appuye = True
            fs = list(dest.glob('*.png'))
            if len(fs) >= n and time.time() - max(f.stat().st_mtime for f in fs) > 8: break
            if time.time() - t0 > 600: print('TROP LONG', len(fs)); break
            time.sleep(1)
    finally:
        if p.poll() is None: subprocess.run(['taskkill', '/F', '/T', '/PID', str(p.pid)], capture_output=True)
    for f in sorted(dest.glob('*.png')):
        im = Image.open(f).convert('RGB'); im.thumbnail((1280, 720)); im.save(f.with_suffix('.jpg'), quality=90)
    lignes = [l for l in log.read_text(encoding='utf-8', errors='ignore').splitlines() if '[tour]' in l and 'ms moy' in l] if log.exists() else []
    (dest / 'fps.txt').write_text('\n'.join(re.sub(r'^.*?\[tour\]', '[tour]', l) for l in lignes), encoding='utf8')
    print(tag, 'CAPTURES', len(list(dest.glob('*.png'))), '/', n, flush=True)
