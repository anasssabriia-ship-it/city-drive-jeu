"""Outil de pilotage joueur (SendInput scancodes + souris) et capture d'ecran pour analyser
Sleeping Dogs: Definitive Edition en jeu reel (observation visuelle & gameplay uniquement)."""
import sys
import time
import ctypes
from ctypes import wintypes
from pathlib import Path
from PIL import ImageGrab

OUT_DIR = Path(r'C:\dev\game\gemini_results\analyse_sleeping_dogs\captures')
OUT_DIR.mkdir(parents=True, exist_ok=True)

user32 = ctypes.WinDLL('user32', use_last_error=True)
kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002

def keep_awake():
    kernel32.SetThreadExecutionState(ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED)

def release_awake():
    kernel32.SetThreadExecutionState(ES_CONTINUOUS)

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_SCANCODE = 0x0008
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010

# Hardware scan codes (fonctionne sur AZERTY et QWERTY + DirectInput/RawInput)
# Note: sur clavier FR AZERTY, Z=0x11 (position W US), Q=0x1E (position A US), S=0x1F, D=0x20
SC = {
    'esc': 0x01, '1': 0x02, '2': 0x03, '3': 0x04, '4': 0x05,
    'tab': 0x0F, 'q': 0x10, 'w': 0x11, 'z': 0x11, 'e': 0x12, 'r': 0x13, 't': 0x14,
    'a': 0x1E, 's': 0x1F, 'd': 0x20, 'f': 0x21, 'g': 0x22, 'h': 0x23,
    'shift': 0x2A, 'ctrl': 0x1D, 'alt': 0x38, 'space': 0x39, 'enter': 0x1C,
    'c': 0x2E, 'v': 0x2F, 'b': 0x30, 'm': 0x32, 'x': 0x2D,
    'up': 0xC8, 'down': 0xD0, 'left': 0xCB, 'right': 0xCD,
}

class MOUSEINPUT(ctypes.Structure):
    _fields_ = [('dx', wintypes.LONG), ('dy', wintypes.LONG), ('mouseData', wintypes.DWORD),
                ('dwFlags', wintypes.DWORD), ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_void_p)]

class KEYBDINPUT(ctypes.Structure):
    _fields_ = [('wVk', wintypes.WORD), ('wScan', wintypes.WORD), ('dwFlags', wintypes.DWORD),
                ('time', wintypes.DWORD), ('dwExtraInfo', ctypes.c_void_p)]

class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [('uMsg', wintypes.DWORD), ('wParamL', wintypes.WORD), ('wParamH', wintypes.WORD)]

class _INPUT_UNION(ctypes.Union):
    _fields_ = [('mi', MOUSEINPUT), ('ki', KEYBDINPUT), ('hi', HARDWAREINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [('type', wintypes.DWORD), ('union', _INPUT_UNION)]

def _send(inp):
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))

def key_down(name):
    code = SC[name.lower()]
    flags = KEYEVENTF_SCANCODE | (KEYEVENTF_EXTENDEDKEY if code > 0x7F else 0)
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.union.ki = KEYBDINPUT(0, code & 0x7F, flags, 0, None)
    _send(inp)

def key_up(name):
    code = SC[name.lower()]
    flags = KEYEVENTF_SCANCODE | KEYEVENTF_KEYUP | (KEYEVENTF_EXTENDEDKEY if code > 0x7F else 0)
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.union.ki = KEYBDINPUT(0, code & 0x7F, flags, 0, None)
    _send(inp)

def tap(name, dur=0.12):
    key_down(name)
    time.sleep(dur)
    key_up(name)

def mouse_move(dx, dy, steps=12, delay=0.015):
    sx = dx / max(1, steps)
    sy = dy / max(1, steps)
    for _ in range(steps):
        inp = INPUT(type=INPUT_MOUSE)
        inp.union.mi = MOUSEINPUT(int(round(sx)), int(round(sy)), 0, MOUSEEVENTF_MOVE, 0, None)
        _send(inp)
        time.sleep(delay)

def mouse_click(button='left', dur=0.10):
    dn = MOUSEEVENTF_LEFTDOWN if button == 'left' else MOUSEEVENTF_RIGHTDOWN
    up = MOUSEEVENTF_LEFTUP if button == 'left' else MOUSEEVENTF_RIGHTUP
    inp = INPUT(type=INPUT_MOUSE)
    inp.union.mi = MOUSEINPUT(0, 0, 0, dn, 0, None)
    _send(inp)
    time.sleep(dur)
    inp2 = INPUT(type=INPUT_MOUSE)
    inp2.union.mi = MOUSEINPUT(0, 0, 0, up, 0, None)
    _send(inp2)

def focus_game():
    """Met la fenetre Sleeping Dogs au premier plan si ouverte."""
    found = []
    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def cb(hwnd, lparam):
        if user32.IsWindowVisible(hwnd):
            n = user32.GetWindowTextLengthW(hwnd)
            if n > 0:
                buf = ctypes.create_unicode_buffer(n + 1)
                user32.GetWindowTextW(hwnd, buf, n + 1)
                t = buf.value
                if 'sleeping dogs' in t.lower():
                    found.append((hwnd, t))
        return True
    user32.EnumWindows(EnumWindowsProc(cb), 0)
    if found:
        hwnd, title = found[0]
        user32.ShowWindow(hwnd, 9)  # SW_RESTORE
        user32.SetForegroundWindow(hwnd)
        rect = wintypes.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
        print(f'FOCUSED "{title}" rect=({rect.left},{rect.top},{rect.right},{rect.bottom})')
        return hwnd, (rect.left, rect.top, rect.right, rect.bottom)
    print('NO_GAME_WINDOW')
    return None, None

def capture(name):
    img = ImageGrab.grab()
    if img.width > 1600:
        ratio = 1600 / img.width
        img = img.resize((1600, int(img.height * ratio)))
    out = OUT_DIR / f'{name}.jpg'
    img.convert('RGB').save(out, quality=85)
    print(f'CAPTURED {out} ({img.width}x{img.height})')
    return out

if __name__ == '__main__':
    keep_awake()
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    if cmd == 'status':
        focus_game()
    elif cmd == 'shot':
        focus_game()
        time.sleep(0.2)
        capture(sys.argv[2] if len(sys.argv) > 2 else f'shot_{int(time.time())}')
    elif cmd == 'tap':
        focus_game()
        time.sleep(0.15)
        for k in sys.argv[2:]:
            if k == 'lclick':
                mouse_click('left')
            elif k == 'rclick':
                mouse_click('right')
            elif k.startswith('wait:'):
                time.sleep(float(k.split(':')[1]))
            elif k.startswith('hold:'):
                _, kn, dur = k.split(':')
                key_down(kn); time.sleep(float(dur)); key_up(kn)
            elif k.startswith('cam:'):
                _, dx, dy = k.split(':')
                mouse_move(int(dx), int(dy))
            elif k.startswith('shot:'):
                capture(k.split(':')[1])
            else:
                tap(k)
            time.sleep(0.15)
