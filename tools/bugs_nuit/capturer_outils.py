"""Fenêtre du jeu Casa et touches clavier (SendInput, codes de position : marche en AZERTY comme en QWERTY)."""
import ctypes, time
from ctypes import wintypes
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
    if not h: return
    user32.ShowWindow(h, 9)
    user32.keybd_event(0x12, 0, 0, 0); user32.keybd_event(0x12, 0, 2, 0)
    user32.BringWindowToTop(h); user32.SetForegroundWindow(h)
