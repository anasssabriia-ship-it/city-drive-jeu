// Uses KeyboardEvent.code (physical key position), so WASD on QWERTY
// and ZQSD on AZERTY both work without any remapping.
export class Input {
  constructor(dom) {
    this.keys = new Set();
    this.pressed = new Set();
    this.pressedKeys = new Set(); // by character (keyboard layout aware)
    this.mouseDX = 0;
    this.mouseDY = 0;
    this.lastMouseTime = -Infinity;
    // Left button: only counts while the mouse is captured (the click that
    // captures it doesn't fire)
    this.fireHeld = false;
    this.firePressed = false;
    this.aimHeld = false;
    this.wheel = 0;

    addEventListener('keydown', (e) => {
      if (!e.repeat) {
        this.pressed.add(e.code);
        this.pressedKeys.add(e.key.toLowerCase());
      }
      this.keys.add(e.code);
      if (['Space', 'Backspace', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight'].includes(e.code)) {
        e.preventDefault();
      }
    });
    addEventListener('keyup', (e) => this.keys.delete(e.code));
    addEventListener('blur', () => {
      this.keys.clear();
      this.fireHeld = false;
      this.aimHeld = false;
      this.endFrame();
    });

    dom.addEventListener('click', () => dom.requestPointerLock());
    addEventListener('mousedown', (e) => {
      if (document.pointerLockElement !== dom) return;
      if (e.button === 2) { this.aimHeld = true; return; }
      if (e.button !== 0) return;
      this.fireHeld = true;
      this.firePressed = true;
    });
    addEventListener('mouseup', (e) => {
      if (e.button === 0) this.fireHeld = false;
      if (e.button === 2) this.aimHeld = false;
    });
    dom.addEventListener('contextmenu', (e) => { if (document.pointerLockElement === dom) e.preventDefault(); });
    addEventListener('wheel', (e) => {
      if (document.pointerLockElement === dom) this.wheel += Math.sign(e.deltaY);
    }, { passive: true });
    document.addEventListener('pointerlockchange', () => {
      if (document.pointerLockElement !== dom) { this.fireHeld = false; this.aimHeld = false; this.firePressed = false; }
    });
    addEventListener('mousemove', (e) => {
      if (document.pointerLockElement !== dom) return;
      this.mouseDX += e.movementX;
      this.mouseDY += e.movementY;
      this.lastMouseTime = performance.now();
    });
  }

  down(...codes) {
    return codes.some((c) => this.keys.has(c));
  }

  justPressed(code) {
    return this.pressed.has(code);
  }

  // By character: the M key is the letter M on any layout (AZERTY puts it
  // where QWERTY has ";", so its code isn't KeyM)
  justPressedKey(key) {
    return this.pressedKeys.has(key);
  }

  axis(negative, positive) {
    return (this.down(...positive) ? 1 : 0) - (this.down(...negative) ? 1 : 0);
  }

  endFrame() {
    this.pressed.clear();
    this.pressedKeys.clear();
    this.mouseDX = 0;
    this.mouseDY = 0;
    this.firePressed = false;
    this.wheel = 0;
  }
}

export const KEYS = {
  forward: ['KeyW', 'ArrowUp'],
  back: ['KeyS', 'ArrowDown'],
  left: ['KeyA', 'ArrowLeft'],
  right: ['KeyD', 'ArrowRight'],
  run: ['ShiftLeft', 'ShiftRight'],
};
