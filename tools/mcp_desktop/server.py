"""Windows Desktop Control MCP Server (Screen, Mouse, Keyboard, Windows).

Pure synchronous stdio JSON-RPC 2.0 MCP server (no asyncio/sockets, instant startup).
Supports both standard Windows UI automation and DirectX/RawInput games via
hardware scancodes (SendInput) and relative mouse movement.
"""

from __future__ import annotations

import base64
import ctypes
from ctypes import wintypes
import io
import json
import sys
import time
import traceback
from pathlib import Path
from typing import Any

from PIL import Image, ImageGrab

try:
    import mss
except ImportError:
    mss = None

# Enable per-monitor DPI awareness so pixel coordinates match screen captures 1:1.
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

try:
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
except Exception:
    try:
        user32.SetProcessDPIAware()
    except Exception:
        pass

# SendInput constants & structures
INPUT_MOUSE = 0
INPUT_KEYBOARD = 1

KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
KEYEVENTF_SCANCODE = 0x0008

MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_VIRTUALDESK = 0x4000
MOUSEEVENTF_ABSOLUTE = 0x8000

SM_XVIRTUALSCREEN = 76
SM_YVIRTUALSCREEN = 77
SM_CXVIRTUALSCREEN = 78
SM_CYVIRTUALSCREEN = 79
SM_CXSCREEN = 0
SM_CYSCREEN = 1

MAPVK_VK_TO_VSC = 0
UOI_NAME = 2
SW_RESTORE = 9

ULONG_PTR = ctypes.c_size_t


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class HARDWAREINPUT(ctypes.Structure):
    _fields_ = [
        ("uMsg", wintypes.DWORD),
        ("wParamL", wintypes.WORD),
        ("wParamH", wintypes.WORD),
    ]


class _INPUT_UNION(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT), ("ki", KEYBDINPUT), ("hi", HARDWAREINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("union", _INPUT_UNION)]


# Named keys -> (virtual_key, hardware_scancode, extended)
SPECIAL_KEYS: dict[str, tuple[int, int, bool]] = {
    "esc": (0x1B, 0x01, False),
    "escape": (0x1B, 0x01, False),
    "tab": (0x09, 0x0F, False),
    "enter": (0x0D, 0x1C, False),
    "return": (0x0D, 0x1C, False),
    "space": (0x20, 0x39, False),
    "backspace": (0x08, 0x0E, False),
    "shift": (0xA0, 0x2A, False),
    "lshift": (0xA0, 0x2A, False),
    "rshift": (0xA1, 0x36, False),
    "ctrl": (0xA2, 0x1D, False),
    "control": (0xA2, 0x1D, False),
    "lctrl": (0xA2, 0x1D, False),
    "rctrl": (0xA3, 0x1D, True),
    "alt": (0xA4, 0x38, False),
    "lalt": (0xA4, 0x38, False),
    "ralt": (0xA5, 0x38, True),
    "win": (0x5B, 0x5B, True),
    "lwin": (0x5B, 0x5B, True),
    "caps": (0x14, 0x3A, False),
    "capslock": (0x14, 0x3A, False),
    "up": (0x26, 0x48, True),
    "down": (0x28, 0x50, True),
    "left": (0x25, 0x4B, True),
    "right": (0x27, 0x4D, True),
    "insert": (0x2D, 0x52, True),
    "delete": (0x2E, 0x53, True),
    "del": (0x2E, 0x53, True),
    "home": (0x24, 0x47, True),
    "end": (0x23, 0x4F, True),
    "pageup": (0x21, 0x49, True),
    "pagedown": (0x22, 0x51, True),
    "f1": (0x70, 0x3B, False),
    "f2": (0x71, 0x3C, False),
    "f3": (0x72, 0x3D, False),
    "f4": (0x73, 0x3E, False),
    "f5": (0x74, 0x3F, False),
    "f6": (0x75, 0x40, False),
    "f7": (0x76, 0x41, False),
    "f8": (0x77, 0x42, False),
    "f9": (0x78, 0x43, False),
    "f10": (0x79, 0x44, False),
    "f11": (0x7A, 0x57, False),
    "f12": (0x7B, 0x58, False),
    # Physical WASD positions (layout-independent hardware scancodes for games)
    "pos_w": (0x57, 0x11, False),
    "pos_a": (0x41, 0x1E, False),
    "pos_s": (0x53, 0x1F, False),
    "pos_d": (0x44, 0x20, False),
    "pos_q": (0x51, 0x10, False),
    "pos_e": (0x45, 0x12, False),
}


def _send_input(inp: INPUT) -> int:
    return int(user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT)))


def _resolve_key(name: str) -> tuple[int, int, bool]:
    key = name.strip().lower()
    if key in SPECIAL_KEYS:
        return SPECIAL_KEYS[key]
    if key.startswith("sc:"):
        sc = int(key[3:], 0)
        return (0, sc & 0x7F, sc > 0x7F)
    if len(key) == 1:
        vk_scan = user32.VkKeyScanW(ord(key))
        if vk_scan != -1:
            vk = vk_scan & 0xFF
            sc = user32.MapVirtualKeyW(vk, MAPVK_VK_TO_VSC) & 0xFF
            return (vk, sc, False)
    raise ValueError(f"Unknown key name: {name!r}")


def _key_event(name: str, is_up: bool, use_scancode: bool = True) -> None:
    vk, sc, ext = _resolve_key(name)
    flags = 0
    if ext:
        flags |= KEYEVENTF_EXTENDEDKEY
    if is_up:
        flags |= KEYEVENTF_KEYUP
    if use_scancode and sc != 0:
        flags |= KEYEVENTF_SCANCODE
        ki = KEYBDINPUT(0, sc, flags, 0, 0)
    else:
        ki = KEYBDINPUT(vk, sc, flags, 0, 0)
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.union.ki = ki
    _send_input(inp)


def _mouse_move_abs(x: int, y: int) -> None:
    vx = user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
    vy = user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
    vw = max(1, user32.GetSystemMetrics(SM_CXVIRTUALSCREEN))
    vh = max(1, user32.GetSystemMetrics(SM_CYVIRTUALSCREEN))
    nx = int(round((x - vx) * 65535 / max(1, vw - 1)))
    ny = int(round((y - vy) * 65535 / max(1, vh - 1)))
    inp = INPUT(type=INPUT_MOUSE)
    inp.union.mi = MOUSEINPUT(
        nx,
        ny,
        0,
        MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
        0,
        0,
    )
    _send_input(inp)
    user32.SetCursorPos(int(x), int(y))


def _mouse_move_rel(dx: int, dy: int, steps: int = 10, duration: float = 0.08) -> None:
    steps = max(1, int(steps))
    delay = max(0.0, float(duration)) / steps
    sent_x = 0
    sent_y = 0
    for i in range(1, steps + 1):
        ix = int(round(dx * i / steps)) - sent_x
        iy = int(round(dy * i / steps)) - sent_y
        sent_x += ix
        sent_y += iy
        if ix != 0 or iy != 0:
            inp = INPUT(type=INPUT_MOUSE)
            inp.union.mi = MOUSEINPUT(ix, iy, 0, MOUSEEVENTF_MOVE, 0, 0)
            _send_input(inp)
        if delay > 0:
            time.sleep(delay)


def _mouse_button(button: str, is_up: bool) -> None:
    b = button.strip().lower()
    table = {
        "left": (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
        "right": (MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        "middle": (MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
    }
    if b not in table:
        raise ValueError(f"Unsupported mouse button: {button!r}")
    flag = table[b][1] if is_up else table[b][0]
    inp = INPUT(type=INPUT_MOUSE)
    inp.union.mi = MOUSEINPUT(0, 0, 0, flag, 0, 0)
    _send_input(inp)


def _get_desktop_name() -> str:
    hdesk = user32.GetThreadDesktop(kernel32.GetCurrentThreadId())
    if not hdesk:
        return "unknown"
    needed = wintypes.DWORD(0)
    buf = ctypes.create_unicode_buffer(256)
    ok = user32.GetUserObjectInformationW(
        hdesk, UOI_NAME, buf, ctypes.sizeof(buf), ctypes.byref(needed)
    )
    return buf.value if ok else "unknown"


def _list_windows() -> list[dict[str, Any]]:
    windows: list[dict[str, Any]] = []
    EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def cb(hwnd: int, _lparam: int) -> bool:
        if user32.IsWindowVisible(hwnd):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                title = buf.value.strip()
                if title:
                    rect = wintypes.RECT()
                    user32.GetWindowRect(hwnd, ctypes.byref(rect))
                    pid = wintypes.DWORD(0)
                    user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    windows.append(
                        {
                            "hwnd": int(hwnd),
                            "pid": int(pid.value),
                            "title": title,
                            "rect": {
                                "left": int(rect.left),
                                "top": int(rect.top),
                                "right": int(rect.right),
                                "bottom": int(rect.bottom),
                                "width": int(rect.right - rect.left),
                                "height": int(rect.bottom - rect.top),
                            },
                        }
                    )
        return True

    user32.EnumWindows(EnumWindowsProc(cb), 0)
    return windows


def _open_mss():
    factory = getattr(mss, "MSS", None) or mss.mss
    return factory()


def _grab_image(
    monitor: int = 1,
    left: int | None = None,
    top: int | None = None,
    width: int | None = None,
    height: int | None = None,
) -> tuple[Image.Image, dict[str, int]]:
    if mss is not None:
        with _open_mss() as sct:
            if left is not None and top is not None and width is not None and height is not None:
                bbox = {"left": int(left), "top": int(top), "width": int(width), "height": int(height)}
            else:
                idx = int(monitor)
                if idx < 0 or idx >= len(sct.monitors):
                    idx = 1 if len(sct.monitors) > 1 else 0
                bbox = dict(sct.monitors[idx])
            raw = sct.grab(bbox)
            img = Image.frombytes("RGB", raw.size, raw.rgb)
            return img, {
                "left": int(bbox["left"]),
                "top": int(bbox["top"]),
                "width": int(raw.width),
                "height": int(raw.height),
            }

    if left is not None and top is not None and width is not None and height is not None:
        img = ImageGrab.grab(bbox=(left, top, left + width, top + height), all_screens=True)
        meta = {"left": left, "top": top, "width": img.width, "height": img.height}
    else:
        img = ImageGrab.grab(all_screens=(monitor == 0))
        meta = {"left": 0, "top": 0, "width": img.width, "height": img.height}
    return img.convert("RGB"), meta


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

def _text_result(obj: Any) -> list[dict[str, Any]]:
    return [{"type": "text", "text": json.dumps(obj, ensure_ascii=False, indent=2)}]


def tool_desktop_info(_args: dict[str, Any]) -> list[dict[str, Any]]:
    pt = wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(pt))

    fg = user32.GetForegroundWindow()
    fg_title = ""
    if fg:
        n = user32.GetWindowTextLengthW(fg)
        if n > 0:
            buf = ctypes.create_unicode_buffer(n + 1)
            user32.GetWindowTextW(fg, buf, n + 1)
            fg_title = buf.value

    monitors: list[dict[str, Any]] = []
    if mss is not None:
        try:
            with _open_mss() as sct:
                monitors = [dict(m) for m in sct.monitors]
        except Exception:
            monitors = []

    return _text_result(
        {
            "desktop": _get_desktop_name(),
            "primary_screen": {
                "width": int(user32.GetSystemMetrics(SM_CXSCREEN)),
                "height": int(user32.GetSystemMetrics(SM_CYSCREEN)),
            },
            "virtual_screen": {
                "left": int(user32.GetSystemMetrics(SM_XVIRTUALSCREEN)),
                "top": int(user32.GetSystemMetrics(SM_YVIRTUALSCREEN)),
                "width": int(user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)),
                "height": int(user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)),
            },
            "cursor": {"x": int(pt.x), "y": int(pt.y)},
            "foreground_window": {"hwnd": int(fg), "title": fg_title},
            "monitors": monitors,
            "window_count": len(_list_windows()),
        }
    )


def tool_desktop_screenshot(args: dict[str, Any]) -> list[dict[str, Any]]:
    monitor = int(args.get("monitor", 1))
    max_width = int(args.get("max_width", 1280))
    quality = int(args.get("quality", 80))
    left = args.get("left")
    top = args.get("top")
    width = args.get("width")
    height = args.get("height")
    save_path = args.get("save_path")

    img, meta = _grab_image(monitor=monitor, left=left, top=top, width=width, height=height)
    orig_w, orig_h = img.size
    if max_width > 0 and img.width > max_width:
        scale = max_width / img.width
        img = img.resize(
            (max_width, max(1, int(round(img.height * scale)))),
            Image.Resampling.LANCZOS,
        )

    buf = io.BytesIO()
    q = max(40, min(95, quality))
    img.save(buf, format="JPEG", quality=q)
    jpeg_bytes = buf.getvalue()

    saved = None
    if save_path:
        p = Path(str(save_path))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(jpeg_bytes)
        saved = str(p)

    summary = {
        "desktop": _get_desktop_name(),
        "capture_rect": meta,
        "original_size": [orig_w, orig_h],
        "returned_size": [img.width, img.height],
        "bytes": len(jpeg_bytes),
        "saved_path": saved,
    }
    return [
        {"type": "text", "text": json.dumps(summary, ensure_ascii=False)},
        {
            "type": "image",
            "data": base64.b64encode(jpeg_bytes).decode("ascii"),
            "mimeType": "image/jpeg",
        },
    ]


def tool_desktop_list_windows(args: dict[str, Any]) -> list[dict[str, Any]]:
    filter_text = str(args.get("filter_text", ""))
    wins = _list_windows()
    if filter_text:
        needle = filter_text.lower()
        wins = [w for w in wins if needle in w["title"].lower()]
    return _text_result(wins)


def tool_desktop_focus_window(args: dict[str, Any]) -> list[dict[str, Any]]:
    title_contains = str(args["title_contains"])
    needle = title_contains.lower()
    for w in _list_windows():
        if needle in w["title"].lower():
            hwnd = w["hwnd"]
            user32.ShowWindow(hwnd, SW_RESTORE)
            ok = bool(user32.SetForegroundWindow(hwnd))
            return _text_result({"focused": ok, "window": w})
    return _text_result({"focused": False, "error": f"No visible window matching {title_contains!r}"})


def tool_desktop_mouse_move(args: dict[str, Any]) -> list[dict[str, Any]]:
    x = int(args["x"])
    y = int(args["y"])
    relative = bool(args.get("relative", False))
    steps = int(args.get("steps", 10))
    duration = float(args.get("duration", 0.08))
    if relative:
        _mouse_move_rel(x, y, steps=steps, duration=duration)
        return _text_result({"ok": True, "mode": "relative", "dx": x, "dy": y})
    _mouse_move_abs(x, y)
    return _text_result({"ok": True, "mode": "absolute", "x": x, "y": y})


def tool_desktop_mouse_click(args: dict[str, Any]) -> list[dict[str, Any]]:
    button = str(args.get("button", "left"))
    x = args.get("x")
    y = args.get("y")
    double = bool(args.get("double", False))
    hold_seconds = max(0.01, min(5.0, float(args.get("hold_seconds", 0.08))))
    if x is not None and y is not None:
        _mouse_move_abs(int(x), int(y))
        time.sleep(0.03)
    count = 2 if double else 1
    for i in range(count):
        _mouse_button(button, is_up=False)
        time.sleep(hold_seconds)
        _mouse_button(button, is_up=True)
        if i + 1 < count:
            time.sleep(0.07)
    return _text_result({"ok": True, "button": button, "x": x, "y": y, "double": double})


def tool_desktop_mouse_scroll(args: dict[str, Any]) -> list[dict[str, Any]]:
    delta = int(args["delta"])
    x = args.get("x")
    y = args.get("y")
    if x is not None and y is not None:
        _mouse_move_abs(int(x), int(y))
        time.sleep(0.02)
    inp = INPUT(type=INPUT_MOUSE)
    inp.union.mi = MOUSEINPUT(0, 0, delta & 0xFFFFFFFF, MOUSEEVENTF_WHEEL, 0, 0)
    _send_input(inp)
    return _text_result({"ok": True, "delta": delta})


def tool_desktop_mouse_drag(args: dict[str, Any]) -> list[dict[str, Any]]:
    start_x = int(args["start_x"])
    start_y = int(args["start_y"])
    end_x = int(args["end_x"])
    end_y = int(args["end_y"])
    button = str(args.get("button", "left"))
    steps = max(2, int(args.get("steps", 16)))
    duration = max(0.0, float(args.get("duration", 0.25)))
    _mouse_move_abs(start_x, start_y)
    time.sleep(0.04)
    _mouse_button(button, is_up=False)
    delay = duration / steps
    for i in range(1, steps + 1):
        cx = int(round(start_x + (end_x - start_x) * i / steps))
        cy = int(round(start_y + (end_y - start_y) * i / steps))
        _mouse_move_abs(cx, cy)
        if delay > 0:
            time.sleep(delay)
    _mouse_button(button, is_up=True)
    return _text_result({"ok": True, "from": [start_x, start_y], "to": [end_x, end_y], "button": button})


def tool_desktop_key_action(args: dict[str, Any]) -> list[dict[str, Any]]:
    key = str(args["key"])
    action = str(args.get("action", "tap")).strip().lower()
    dur = max(0.02, min(10.0, float(args.get("duration", 0.12))))
    use_scancode = bool(args.get("use_scancode", True))
    parts = [p.strip() for p in key.split("+") if p.strip()]
    if not parts:
        raise ValueError("Empty key specification")

    if action == "down":
        for p in parts:
            _key_event(p, is_up=False, use_scancode=use_scancode)
    elif action == "up":
        for p in reversed(parts):
            _key_event(p, is_up=True, use_scancode=use_scancode)
    elif action in ("tap", "hold"):
        for p in parts:
            _key_event(p, is_up=False, use_scancode=use_scancode)
        time.sleep(dur)
        for p in reversed(parts):
            _key_event(p, is_up=True, use_scancode=use_scancode)
    else:
        raise ValueError(f"Unsupported action: {action!r} (expected tap|hold|down|up)")
    return _text_result({"ok": True, "key": key, "action": action, "duration": dur})


def tool_desktop_type_text(args: dict[str, Any]) -> list[dict[str, Any]]:
    text = str(args["text"])
    delay = max(0.0, min(0.5, float(args.get("interval", 0.015))))
    for ch in text:
        if ch == "\n":
            _key_event("enter", is_up=False)
            _key_event("enter", is_up=True)
        elif ch == "\t":
            _key_event("tab", is_up=False)
            _key_event("tab", is_up=True)
        else:
            code = ord(ch)
            dn = INPUT(type=INPUT_KEYBOARD)
            dn.union.ki = KEYBDINPUT(0, code, KEYEVENTF_UNICODE, 0, 0)
            up = INPUT(type=INPUT_KEYBOARD)
            up.union.ki = KEYBDINPUT(0, code, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP, 0, 0)
            _send_input(dn)
            _send_input(up)
        if delay > 0:
            time.sleep(delay)
    return _text_result({"ok": True, "length": len(text)})


def tool_desktop_sequence(args: dict[str, Any]) -> list[dict[str, Any]]:
    steps = list(args["steps"])
    held_keys: list[str] = []
    held_buttons: list[str] = []
    executed = 0
    try:
        for step in steps:
            op = str(step.get("op", "")).lower()
            if op == "key_down":
                k = str(step["key"])
                _key_event(k, is_up=False, use_scancode=bool(step.get("use_scancode", True)))
                if k not in held_keys:
                    held_keys.append(k)
            elif op == "key_up":
                k = str(step["key"])
                _key_event(k, is_up=True, use_scancode=bool(step.get("use_scancode", True)))
                if k in held_keys:
                    held_keys.remove(k)
            elif op == "key_tap":
                k = str(step["key"])
                dur = max(0.02, min(10.0, float(step.get("duration", 0.12))))
                _key_event(k, is_up=False, use_scancode=bool(step.get("use_scancode", True)))
                time.sleep(dur)
                _key_event(k, is_up=True, use_scancode=bool(step.get("use_scancode", True)))
            elif op == "mouse_move":
                x = int(step.get("x", step.get("dx", 0)))
                y = int(step.get("y", step.get("dy", 0)))
                if bool(step.get("relative", True)):
                    _mouse_move_rel(
                        x,
                        y,
                        steps=int(step.get("steps", 10)),
                        duration=float(step.get("duration", 0.08)),
                    )
                else:
                    _mouse_move_abs(x, y)
            elif op == "mouse_click":
                btn = str(step.get("button", "left"))
                dur = max(0.01, min(5.0, float(step.get("hold_seconds", 0.08))))
                _mouse_button(btn, is_up=False)
                time.sleep(dur)
                _mouse_button(btn, is_up=True)
            elif op == "mouse_down":
                btn = str(step.get("button", "left"))
                _mouse_button(btn, is_up=False)
                if btn not in held_buttons:
                    held_buttons.append(btn)
            elif op == "mouse_up":
                btn = str(step.get("button", "left"))
                _mouse_button(btn, is_up=True)
                if btn in held_buttons:
                    held_buttons.remove(btn)
            elif op == "wait":
                time.sleep(max(0.0, min(15.0, float(step.get("seconds", 0.1)))))
            else:
                raise ValueError(f"Unknown sequence op: {op!r}")
            executed += 1
    finally:
        for k in reversed(held_keys):
            try:
                _key_event(k, is_up=True)
            except Exception:
                pass
        for b in reversed(held_buttons):
            try:
                _mouse_button(b, is_up=True)
            except Exception:
                pass
    return _text_result({"ok": True, "executed_steps": executed})


# ---------------------------------------------------------------------------
# MCP Tool Registry & JSON Schema definitions
# ---------------------------------------------------------------------------

TOOLS: list[dict[str, Any]] = [
    {
        "name": "desktop_info",
        "description": "Return current Windows desktop name, screen/monitor geometry, cursor position, and foreground window.",
        "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
    },
    {
        "name": "desktop_screenshot",
        "description": "Capture the Windows screen (or a region) and return it as a JPEG image plus metadata.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "monitor": {"type": "integer", "default": 1, "description": "Monitor index (1=primary, 0=all monitors)."},
                "max_width": {"type": "integer", "default": 1280, "description": "Max width in pixels (0=original)."},
                "quality": {"type": "integer", "default": 80, "description": "JPEG quality (40-95)."},
                "left": {"type": "integer", "description": "Optional crop left x."},
                "top": {"type": "integer", "description": "Optional crop top y."},
                "width": {"type": "integer", "description": "Optional crop width."},
                "height": {"type": "integer", "description": "Optional crop height."},
                "save_path": {"type": "string", "description": "Optional file path to also save the JPEG on disk."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_list_windows",
        "description": "List visible top-level desktop windows with HWND, PID, title, and pixel rect.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "filter_text": {"type": "string", "default": "", "description": "Optional case-insensitive title substring filter."},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_focus_window",
        "description": "Restore and bring the first visible window whose title contains `title_contains` to foreground.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "title_contains": {"type": "string", "description": "Case-insensitive window title substring."},
            },
            "required": ["title_contains"],
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_mouse_move",
        "description": "Move mouse cursor to absolute screen pixel (x, y) or by relative delta (dx, dy) for 3D game cameras.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "x": {"type": "integer", "description": "Absolute screen x, or relative dx when relative=true."},
                "y": {"type": "integer", "description": "Absolute screen y, or relative dy when relative=true."},
                "relative": {"type": "boolean", "default": False, "description": "Set true for relative 3D camera rotation."},
                "steps": {"type": "integer", "default": 10, "description": "Interpolation steps for relative movement."},
                "duration": {"type": "number", "default": 0.08, "description": "Duration in seconds for relative movement."},
            },
            "required": ["x", "y"],
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_mouse_click",
        "description": "Click a mouse button ('left', 'right', or 'middle'), optionally moving to (x, y) first.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
                "x": {"type": "integer", "description": "Optional absolute screen x before clicking."},
                "y": {"type": "integer", "description": "Optional absolute screen y before clicking."},
                "double": {"type": "boolean", "default": False},
                "hold_seconds": {"type": "number", "default": 0.08},
            },
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_mouse_scroll",
        "description": "Scroll the mouse wheel (positive=up, negative=down; 120=one notch).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "delta": {"type": "integer"},
                "x": {"type": "integer"},
                "y": {"type": "integer"},
            },
            "required": ["delta"],
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_mouse_drag",
        "description": "Drag mouse from (start_x, start_y) to (end_x, end_y) while holding a mouse button.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "start_x": {"type": "integer"},
                "start_y": {"type": "integer"},
                "end_x": {"type": "integer"},
                "end_y": {"type": "integer"},
                "button": {"type": "string", "enum": ["left", "right", "middle"], "default": "left"},
                "steps": {"type": "integer", "default": 16},
                "duration": {"type": "number", "default": 0.25},
            },
            "required": ["start_x", "start_y", "end_x", "end_y"],
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_key_action",
        "description": "Tap, hold, press ('down'), or release ('up') a key or combo using hardware scancodes (supports DirectX/UE5 games and 'pos_w'/'pos_a'/'pos_s'/'pos_d' layout-independent WASD).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Key name or combo (e.g. 'pos_w', 'space', 'esc', 'ctrl+c', 'sc:0x11')."},
                "action": {"type": "string", "enum": ["tap", "hold", "down", "up"], "default": "tap"},
                "duration": {"type": "number", "default": 0.12, "description": "Seconds to hold for tap/hold."},
                "use_scancode": {"type": "boolean", "default": True},
            },
            "required": ["key"],
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_type_text",
        "description": "Type arbitrary Unicode text (layout-independent: supports French accents, symbols, URLs).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "text": {"type": "string"},
                "interval": {"type": "number", "default": 0.015},
            },
            "required": ["text"],
            "additionalProperties": False,
        },
    },
    {
        "name": "desktop_sequence",
        "description": "Execute a timed list of keyboard/mouse actions in a single call for smooth gameplay maneuvers (auto-releases held keys on error).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "steps": {
                    "type": "array",
                    "items": {"type": "object"},
                    "description": "List of ops: key_down, key_up, key_tap, mouse_move, mouse_click, mouse_down, mouse_up, wait.",
                }
            },
            "required": ["steps"],
            "additionalProperties": False,
        },
    },
]

HANDLERS = {
    "desktop_info": tool_desktop_info,
    "desktop_screenshot": tool_desktop_screenshot,
    "desktop_list_windows": tool_desktop_list_windows,
    "desktop_focus_window": tool_desktop_focus_window,
    "desktop_mouse_move": tool_desktop_mouse_move,
    "desktop_mouse_click": tool_desktop_mouse_click,
    "desktop_mouse_scroll": tool_desktop_mouse_scroll,
    "desktop_mouse_drag": tool_desktop_mouse_drag,
    "desktop_key_action": tool_desktop_key_action,
    "desktop_type_text": tool_desktop_type_text,
    "desktop_sequence": tool_desktop_sequence,
}


# ---------------------------------------------------------------------------
# Pure synchronous MCP stdio JSON-RPC 2.0 loop
# ---------------------------------------------------------------------------

def _write_msg(msg: dict[str, Any]) -> None:
    data = (json.dumps(msg, ensure_ascii=False) + "\n").encode("utf-8")
    sys.stdout.buffer.write(data)
    sys.stdout.buffer.flush()


def _handle_request(req: dict[str, Any]) -> dict[str, Any] | None:
    method = req.get("method")
    req_id = req.get("id")
    params = req.get("params") or {}

    # Notifications have no id and expect no response.
    if req_id is None:
        return None

    if method == "initialize":
        proto = params.get("protocolVersion", "2024-11-05")
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": proto,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "desktop-control", "version": "1.0.0"},
            },
        }

    if method == "ping":
        return {"jsonrpc": "2.0", "id": req_id, "result": {}}

    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}

    if method == "tools/call":
        name = params.get("name")
        arguments = params.get("arguments") or {}
        handler = HANDLERS.get(name)
        if handler is None:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32601, "message": f"Unknown tool: {name!r}"},
            }
        try:
            content = handler(arguments)
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {"content": content, "isError": False},
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": f"Error: {exc}\n{traceback.format_exc()}"}],
                    "isError": True,
                },
            }

    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method!r}"},
    }


def main() -> None:
    while True:
        raw = sys.stdin.buffer.readline()
        if not raw:
            break
        line = raw.decode("utf-8", errors="replace").strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError as exc:
            _write_msg(
                {
                    "jsonrpc": "2.0",
                    "id": None,
                    "error": {"code": -32700, "message": f"Parse error: {exc}"},
                }
            )
            continue
        resp = _handle_request(req)
        if resp is not None:
            _write_msg(resp)


if __name__ == "__main__":
    main()
