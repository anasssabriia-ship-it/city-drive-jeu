// Minimap (bottom left, turns with the camera) and full-screen map (M key),
// drawn from the image made by tools/build_map.py.
//
// World coordinates: x to the east, z to the south. On the map image, north
// is up: pixel = ((x - minX) / mpp, (z - minZ) / mpp).

const MINI_SIZE = 210;          // px
const MINI_RADIUS_FOOT = 180;   // m shown from the center to the edge
const MINI_RADIUS_CAR = 420;
const MAP_TILES = 8;            // (the map cut in 8 x 8 pieces at load, see load)
const COLORS = { player: '#ff3b30', car: '#ffffff', traffic: '#b8bec6', pin: '#ff9500', label: '#1d1d1f' };

export class MapUI {
  // config: { url: 'assets/map/', labels: [{ name, x, z }] }
  constructor(config) {
    this.config = config;
    this.labels = config.labels ?? [];
    this.open = false;
    this.pin = null;
    this.miniRadius = MINI_RADIUS_FOOT;

    this.mini = document.createElement('canvas');
    this.mini.id = 'minimap';
    this.mini.width = this.mini.height = MINI_SIZE * devicePixelRatio;
    document.getElementById('hud').appendChild(this.mini);

    this.full = document.createElement('div');
    this.full.id = 'fullmap';
    this.full.innerHTML = `<canvas></canvas>
      <div class="help">Molette : zoom · Glisser : déplacer · Double-clic : placer un repère · Espace : recentrer · M / Échap : fermer</div>`;
    document.body.appendChild(this.full);
    this.fullCanvas = this.full.querySelector('canvas');
    this.bindFullMap();
  }

  async load() {
    const base = this.config.url;
    this.info = await (await fetch(base + 'map.json')).json();
    this.mpp = this.info.size / this.info.pixels;
    this.image = new Image();
    this.image.src = base + 'map.jpg';
    await this.image.decode();
    // (2026-11-09) the map cut once into TILES x TILES pieces at load: the minimap draws only the 2-4 pieces it
    // shows, instead of reading the whole 5250 px picture every frame (a createImageBitmap crop at run time
    // blocked the main thread ~130 ms: it is done here, during the loading, instead)
    try {
      const W = this.image.naturalWidth, H = this.image.naturalHeight, n = MAP_TILES;
      const tw = Math.ceil(W / n), th = Math.ceil(H / n);
      const jobs = [];
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
        const x = i * tw, y = j * th, w = Math.min(tw, W - x), h = Math.min(th, H - y);
        if (w > 0 && h > 0) jobs.push(createImageBitmap(this.image, x, y, w, h).then((bitmap) => ({ bitmap, x, y, w, h })));
      }
      this.tiles = await Promise.all(jobs);
    } catch (e) { console.warn('minimap tiles', e); this.tiles = null; }
    return this;
  }

  toPixel(x, z) {
    return [(x - this.info.minX) / this.mpp, (z - this.info.minZ) / this.mpp];
  }

  // --- Minimap ----------------------------------------------------------------
  // state: { player: {x, z, yaw}, car: {x, z, yaw}, camYaw, driving }
  // (2026-11-09, etude_blocages_codex.md P3 : la mini-carte prenait parfois 100 à 200 ms) : dessinée une image sur
  // deux, et depuis les morceaux de la carte découpés au chargement (load) au lieu de l'image entière
  drawMini(state) {
    if (!this.image) return;
    this.miniFrame = (this.miniFrame ?? 0) + 1;
    if (this.miniFrame % 2) return;
    const g = this.mini.getContext('2d');
    const S = this.mini.width;
    const dpr = S / MINI_SIZE;
    const target = state.driving ? MINI_RADIUS_CAR : MINI_RADIUS_FOOT;
    this.miniRadius += (target - this.miniRadius) * 0.05;
    const R = this.miniRadius;
    const scale = S / 2 / R; // canvas px per meter
    const me = state.driving ? state.car : state.player;
    // Rotate so the camera's forward direction points up
    const rot = -Math.PI / 2 - Math.atan2(Math.cos(state.camYaw), Math.sin(state.camYaw));

    g.save();
    g.clearRect(0, 0, S, S);
    g.beginPath();
    g.arc(S / 2, S / 2, S / 2 - 2 * dpr, 0, Math.PI * 2);
    g.clip();
    g.fillStyle = '#25587a';
    g.fillRect(0, 0, S, S);

    g.translate(S / 2, S / 2);
    g.rotate(rot);
    // Only the part of the image around the player (with room for rotation)
    const span = R * 1.5;
    const [px, pz] = this.toPixel(me.x - span, me.z - span);
    const spanPx = (2 * span) / this.mpp;
    g.imageSmoothingEnabled = true;
    if (this.tiles) {
      const k = (2 * span * scale) / spanPx;     // (canvas px per map px)
      for (const t of this.tiles) {
        const x0 = Math.max(px, t.x), y0 = Math.max(pz, t.y), x1 = Math.min(px + spanPx, t.x + t.w), y1 = Math.min(pz + spanPx, t.y + t.h);
        if (x1 <= x0 || y1 <= y0) continue;
        g.drawImage(t.bitmap, x0 - t.x, y0 - t.y, x1 - x0, y1 - y0, -span * scale + (x0 - px) * k, -span * scale + (y0 - pz) * k, (x1 - x0) * k, (y1 - y0) * k);
      }
    } else g.drawImage(this.image, px, pz, spanPx, spanPx, -span * scale, -span * scale, 2 * span * scale, 2 * span * scale);

    const at = (x, z) => [(x - me.x) * scale, (z - me.z) * scale];
    for (const l of this.labels) this.drawLandmark(g, ...at(l.x, l.z), rot, dpr, l.name, false);
    if (this.pin) this.drawPin(g, ...clampToCircle(...at(this.pin.x, this.pin.z), S / 2 - 12 * dpr), dpr);
    for (const t of state.traffic ?? []) {
      const [x, y] = at(t.x, t.z);
      if (x * x + y * y < (S / 2) ** 2) this.drawCar(g, x, y, t.yaw, dpr * 0.6, COLORS.traffic);
    }
    if (!state.driving) this.drawCar(g, ...at(state.car.x, state.car.z), state.car.yaw, dpr);
    // Missions and police; marks out of range stick to the rim (ring: objective)
    for (const b of state.blips ?? []) {
      const [x, y] = clampToCircle(...at(b.x, b.z), S / 2 - 9 * dpr);
      drawBlip(g, x, y, b, dpr);
    }
    g.restore();

    // Player arrow at the center, in screen space
    g.save();
    g.translate(S / 2, S / 2);
    const facing = state.driving ? state.car.yaw : state.player.yaw;
    g.rotate(rot + Math.atan2(Math.cos(facing), Math.sin(facing)) + Math.PI / 2);
    arrow(g, dpr * 1.1, COLORS.player);
    g.restore();

    // North marker on the rim
    const n = rot - Math.PI / 2;
    const r = S / 2 - 11 * dpr;
    g.font = `bold ${11 * dpr}px system-ui, sans-serif`;
    g.textAlign = 'center';
    g.textBaseline = 'middle';
    g.fillStyle = 'rgba(0,0,0,0.65)';
    g.beginPath();
    g.arc(S / 2 + Math.cos(n) * r, S / 2 + Math.sin(n) * r, 8 * dpr, 0, Math.PI * 2);
    g.fill();
    g.fillStyle = '#fff';
    g.fillText('N', S / 2 + Math.cos(n) * r, S / 2 + Math.sin(n) * r + dpr);

    // Distance to the pin
    if (this.pin) {
      const d = Math.hypot(this.pin.x - me.x, this.pin.z - me.z);
      g.font = `bold ${12 * dpr}px system-ui, sans-serif`;
      g.fillStyle = 'rgba(0,0,0,0.6)';
      g.fillRect(S / 2 - 34 * dpr, S - 26 * dpr, 68 * dpr, 17 * dpr);
      g.fillStyle = '#fff';
      g.fillText(d > 1000 ? `${(d / 1000).toFixed(1)} km` : `${Math.round(d)} m`, S / 2, S - 17 * dpr);
    }
  }

  drawCar(g, x, y, yaw, dpr, color = COLORS.car) {
    g.save();
    g.translate(x, y);
    g.rotate(Math.atan2(Math.cos(yaw), Math.sin(yaw)) + Math.PI / 2);
    g.fillStyle = color;
    g.strokeStyle = '#000';
    g.lineWidth = 1.5 * dpr;
    g.beginPath();
    g.roundRect(-4 * dpr, -7 * dpr, 8 * dpr, 14 * dpr, 2 * dpr);
    g.fill();
    g.stroke();
    g.restore();
  }

  drawPin(g, x, y, dpr) {
    g.save();
    g.translate(x, y);
    g.fillStyle = COLORS.pin;
    g.strokeStyle = '#fff';
    g.lineWidth = 2 * dpr;
    g.beginPath();
    g.arc(0, -10 * dpr, 6 * dpr, Math.PI, 0);
    g.lineTo(0, 0);
    g.closePath();
    g.fill();
    g.stroke();
    g.restore();
  }

  // Landmark icon (and name on the full map), kept upright when the map turns
  drawLandmark(g, x, y, rot, dpr, name, withName) {
    g.save();
    g.translate(x, y);
    g.rotate(-rot);
    g.fillStyle = '#0a7d3b';
    g.strokeStyle = '#fff';
    g.lineWidth = 2 * dpr;
    g.beginPath();
    g.arc(0, 0, 7 * dpr, 0, Math.PI * 2);
    g.fill();
    g.stroke();
    g.fillStyle = '#fff';
    g.fillRect(-1.5 * dpr, -4.5 * dpr, 3 * dpr, 9 * dpr); // minaret
    if (withName) {
      g.font = `600 ${13 * dpr}px system-ui, sans-serif`;
      g.textAlign = 'left';
      g.textBaseline = 'middle';
      g.lineWidth = 4 * dpr;
      g.strokeStyle = 'rgba(255,255,255,0.9)';
      g.strokeText(name, 11 * dpr, 0);
      g.fillStyle = COLORS.label;
      g.fillText(name, 11 * dpr, 0);
    }
    g.restore();
  }

  // --- Full-screen map ------------------------------------------------------------
  toggle(state) {
    this.open = !this.open;
    this.full.classList.toggle('open', this.open);
    if (this.open) {
      document.exitPointerLock?.();
      const me = state.driving ? state.car : state.player;
      this.view = { x: me.x, z: me.z, scale: 0.6 }; // screen px per meter
    }
  }

  bindFullMap() {
    const c = this.fullCanvas;
    let drag = null;
    c.addEventListener('mousedown', (e) => { drag = { x: e.clientX, y: e.clientY }; });
    addEventListener('mouseup', () => { drag = null; });
    addEventListener('mousemove', (e) => {
      if (!drag || !this.open) return;
      this.view.x -= (e.clientX - drag.x) / this.view.scale;
      this.view.z -= (e.clientY - drag.y) / this.view.scale;
      drag = { x: e.clientX, y: e.clientY };
    });
    c.addEventListener('wheel', (e) => {
      e.preventDefault();
      const [wx, wz] = this.screenToWorld(e.clientX, e.clientY);
      const s = Math.min(2, Math.max(0.04, this.view.scale * Math.exp(-e.deltaY * 0.0015)));
      // Zoom around the cursor
      this.view.x = wx - (e.clientX - innerWidth / 2) / s;
      this.view.z = wz - (e.clientY - innerHeight / 2) / s;
      this.view.scale = s;
    }, { passive: false });
    c.addEventListener('dblclick', (e) => {
      const [x, z] = this.screenToWorld(e.clientX, e.clientY);
      const near = this.pin && Math.hypot(this.pin.x - x, this.pin.z - z) * this.view.scale < 15;
      this.pin = near ? null : { x, z }; // double-click on the pin removes it
    });
  }

  screenToWorld(sx, sy) {
    return [this.view.x + (sx - innerWidth / 2) / this.view.scale, this.view.z + (sy - innerHeight / 2) / this.view.scale];
  }

  centerOn(state) {
    const me = state.driving ? state.car : state.player;
    this.view.x = me.x;
    this.view.z = me.z;
  }

  drawFull(state) {
    if (!this.image || !this.open) return;
    const c = this.fullCanvas;
    const dpr = devicePixelRatio;
    if (c.width !== innerWidth * dpr || c.height !== innerHeight * dpr) {
      c.width = innerWidth * dpr;
      c.height = innerHeight * dpr;
    }
    const g = c.getContext('2d');
    const { x, z, scale } = this.view;
    const s = scale * dpr;
    g.fillStyle = '#25587a';
    g.fillRect(0, 0, c.width, c.height);
    g.save();
    g.translate(c.width / 2, c.height / 2);
    g.scale(s, s);
    // Image placed in world meters around the view center
    g.imageSmoothingEnabled = scale < 1.5;
    g.drawImage(this.image, this.info.minX - x, this.info.minZ - z, this.info.size, this.info.size);
    g.restore();

    const at = (wx, wz) => [c.width / 2 + (wx - x) * s, c.height / 2 + (wz - z) * s];
    for (const l of this.labels) this.drawLandmark(g, ...at(l.x, l.z), 0, dpr, l.name, true);
    if (this.pin) this.drawPin(g, ...at(this.pin.x, this.pin.z), dpr);
    if (!state.driving) this.drawCar(g, ...at(state.car.x, state.car.z), state.car.yaw, dpr);
    for (const b of state.blips ?? []) drawBlip(g, ...at(b.x, b.z), b, dpr * 1.2);
    const me = state.driving ? state.car : state.player;
    g.save();
    g.translate(...at(me.x, me.z));
    g.rotate(Math.atan2(Math.cos(me.yaw), Math.sin(me.yaw)) + Math.PI / 2);
    arrow(g, dpr * 1.3, COLORS.player);
    g.restore();

    // Scale bar
    const meters = niceLength(120 / scale);
    const w = meters * s;
    g.fillStyle = 'rgba(255,255,255,0.85)';
    g.fillRect(16 * dpr, c.height - 40 * dpr, w + 16 * dpr, 26 * dpr);
    g.fillStyle = '#1d1d1f';
    g.fillRect(24 * dpr, c.height - 22 * dpr, w, 3 * dpr);
    g.font = `600 ${11 * dpr}px system-ui, sans-serif`;
    g.textAlign = 'left';
    g.fillText(meters >= 1000 ? `${meters / 1000} km` : `${meters} m`, 24 * dpr, c.height - 28 * dpr);
  }
}

function arrow(g, k, color) {
  g.fillStyle = color;
  g.strokeStyle = '#fff';
  g.lineWidth = 2 * k;
  g.beginPath();
  g.moveTo(0, -10 * k);
  g.lineTo(7 * k, 8 * k);
  g.lineTo(0, 4 * k);
  g.lineTo(-7 * k, 8 * k);
  g.closePath();
  g.fill();
  g.stroke();
}

// Mission / police mark: a dot, or a ring for the current objective
function drawBlip(g, x, y, b, dpr) {
  g.beginPath();
  g.arc(x, y, (b.ring ? 6 : 4.5) * dpr, 0, Math.PI * 2);
  g.fillStyle = b.color;
  g.strokeStyle = b.ring ? b.color : 'rgba(0,0,0,0.7)';
  g.lineWidth = (b.ring ? 3 : 1.5) * dpr;
  if (b.ring) {
    g.stroke();
    g.beginPath();
    g.arc(x, y, 2 * dpr, 0, Math.PI * 2);
  } else {
    g.stroke();
  }
  g.fill();
}

function clampToCircle(x, y, r) {
  const d = Math.hypot(x, y);
  return d > r ? [(x / d) * r, (y / d) * r] : [x, y];
}

function niceLength(m) {
  const p = 10 ** Math.floor(Math.log10(m));
  return [1, 2, 5, 10].map((k) => k * p).reduce((a, b) => (Math.abs(b - m) < Math.abs(a - m) ? b : a));
}
