import * as THREE from 'three';

// Textures drawn in code (no image files): facades (plaster, render,
// weathered paint, board-marked concrete, curtain wall) and a tiling wave
// normal map for the sea.

function canvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return [c, c.getContext('2d', { willReadFrequently: true })];
}

function random(seed) {
  seed = (Math.abs(Math.floor(seed)) % 2147483646) + 1;
  return () => {
    seed = (seed * 16807) % 2147483647;
    return seed / 2147483647;
  };
}

// Tiling value noise: a cells x cells grid of random values, interpolated
// (wraps around, so the textures stay seamless). Returns f(x, y) in 0..1 for
// x, y in 0..1.
function tilingNoise(rnd, cells) {
  const v = Float32Array.from({ length: cells * cells }, () => rnd());
  return (x, y) => {
    const fx = x * cells;
    const fy = y * cells;
    const x0 = Math.floor(fx);
    const y0 = Math.floor(fy);
    const tx = fx - x0;
    const ty = fy - y0;
    const sx = tx * tx * (3 - 2 * tx);
    const sy = ty * ty * (3 - 2 * ty);
    const at = (i, j) => v[(((j % cells) + cells) % cells) * cells + (((i % cells) + cells) % cells)];
    const a = at(x0, y0) + (at(x0 + 1, y0) - at(x0, y0)) * sx;
    const b = at(x0, y0 + 1) + (at(x0 + 1, y0 + 1) - at(x0, y0 + 1)) * sx;
    return a + (b - a) * sy;
  };
}

// Facade families: wall roughness, grain (color, height), floor bands,
// window shape. Heights are 0..1 (0.5 = wall plane, 1 unit = 12 cm).
const FAMILIES = {
  paint:    { rough: 0.78, grain: 0.025, bump: 0.02, blotch: 0.05, bands: true, window: 'tall' },   // smooth painted plaster
  crepi:    { rough: 0.95, grain: 0.06, bump: 0.12, blotch: 0.04, bands: true, window: 'square' },  // rough render
  aged:     { rough: 0.9, grain: 0.04, bump: 0.05, blotch: 0.1, bands: true, window: 'tall', peel: true, stains: true },
  concrete: { rough: 0.92, grain: 0.05, bump: 0.05, blotch: 0.07, bands: false, window: 'wide', boards: true },
  glass:    { rough: 0.3, grain: 0.01, bump: 0.004, blotch: 0.02 },                                 // curtain wall
};

// A facade 12 m wide and 12 m high: 4 bays of 3 m, 4 floors of 3 m (one
// texel = 2.3 cm). Returns { map, orm, normal }: color (sRGB), occlusion /
// roughness / metalness in R / G / B (linear, for aoMap, roughnessMap and
// metalnessMap) and a tangent-space normal map from the relief (linear).
// style: { family, wall, trim, glass, shutter, balcony }
// family: 'paint' | 'crepi' | 'aged' | 'concrete' | 'glass' (curtain wall)
export function facade(style, seed = 1) {
  const W = 512;
  const H = 512;
  const BAY = 128;
  const FLOOR = 128;
  const rnd = random(seed * 7919 + 13);
  const [colorCanvas, g] = canvas(W, H);
  const [ormCanvas, o] = canvas(W, H);
  const [, h] = canvas(W, H);
  const fam = FAMILIES[style.family] ?? FAMILIES.paint;
  const glassFacade = style.family === 'glass';

  // Paints a rectangle in the three layers
  const box = (x, y, w, hh, color, { rough = fam.rough, metal = 0, ao = 1, height = 0.5 } = {}) => {
    if (color) {
      g.fillStyle = color;
      g.fillRect(x, y, w, hh);
    }
    o.fillStyle = `rgb(${Math.round(ao * 255)},${Math.round(rough * 255)},${Math.round(metal * 255)})`;
    o.fillRect(x, y, w, hh);
    const v = Math.round(Math.max(0, Math.min(1, height)) * 255);
    h.fillStyle = `rgb(${v},${v},${v})`;
    h.fillRect(x, y, w, hh);
  };

  if (glassFacade) {
    // Curtain wall: aluminium mullions every 1.5 m, a spandrel band at each
    // floor, vision glass whose tint changes a little from pane to pane
    box(0, 0, W, H, style.trim, { rough: 0.35, metal: 0.85, height: 0.65 });
    const base = new THREE.Color(style.glass);
    for (let y = 0; y < H; y += FLOOR) {
      box(0, y + 2, W, 26, style.spandrel ?? '#2b3036', { rough: 0.3, metal: 0.4, height: 0.45 });
      for (let x = 0; x < W; x += 64) {
        const pane = base.clone().offsetHSL((rnd() - 0.5) * 0.02, 0, (rnd() - 0.5) * 0.06);
        const blinds = rnd() < 0.25;
        box(x + 3, y + 31, 58, 94, '#' + pane.getHexString(), { rough: 0.05, metal: 0.55, ao: 0.9, height: 0.4 });
        if (blinds) {
          // Blinds lowered behind the glass: lighter, less mirror-like
          const drop = 20 + Math.floor(rnd() * 60);
          box(x + 3, y + 31, 58, drop, '#8d9399', { rough: 0.2, metal: 0.3, ao: 0.9, height: 0.4 });
        }
      }
    }
  } else {
    box(0, 0, W, H, style.wall, { rough: fam.rough, height: 0.5 });
    if (fam.boards) {
      // Board-marked concrete: 19 cm boards, each a little lighter or darker,
      // and the form tie holes
      for (let y = 0; y < H; y += 8) {
        g.fillStyle = `rgba(${rnd() < 0.5 ? '0,0,0' : '255,255,255'},${0.02 + rnd() * 0.04})`;
        g.fillRect(0, y, W, 8);
        h.fillStyle = 'rgba(0,0,0,0.15)';
        h.fillRect(0, y, W, 1);
      }
      for (let y = 20; y < H; y += 32) {
        for (let x = 16; x < W; x += 32) {
          box(x, y, 3, 3, 'rgba(60,60,60,0.5)', { rough: 0.95, ao: 0.7, height: 0.35 });
        }
      }
    }
    // Floor bands (cornice line at each floor)
    if (fam.bands) {
      for (let y = 0; y < H; y += FLOOR) {
        box(0, y + FLOOR - 6, W, 6, style.trim, { rough: fam.rough * 0.9, height: 0.68 });
        box(0, y + FLOOR - 1, W, 1, null, { rough: fam.rough, ao: 0.75, height: 0.5 });
      }
    }
    // Windows: one per bay and floor, each with its own state
    for (let floor = 0; floor < H / FLOOR; floor++) {
      for (let bay = 0; bay < W / BAY; bay++) {
        const y0 = floor * FLOOR;
        const x0 = bay * BAY;
        let w = 60;
        let hh = 80;
        if (fam.window === 'tall') { w = 54; hh = 98; }     // French windows
        if (fam.window === 'wide') { w = 100; hh = 62; }    // ribbon-like
        const x = x0 + (BAY - w) / 2;
        const y = y0 + (fam.window === 'tall' ? 14 : 24);
        // Frame (raised), glass (recessed, smooth), mullion
        box(x - 5, y - 5, w + 10, hh + 10, style.trim, { rough: 0.6, height: 0.62 });
        const lit = rnd();
        const glass = new THREE.Color(style.glass).offsetHSL(0, 0, (lit - 0.5) * 0.08);
        box(x, y, w, hh, '#' + glass.getHexString(), { rough: 0.06, ao: 0.55, height: 0.18 });
        g.fillStyle = 'rgba(255,255,255,0.10)';
        g.fillRect(x + 3, y + 3, w * 0.4, hh - 6);
        box(x + w / 2 - 2, y, 4, hh, style.trim, { rough: 0.6, ao: 0.8, height: 0.3 });
        // Interior curtains / blinds on some windows
        if (rnd() < 0.3) {
          const drop = Math.floor(hh * (0.2 + rnd() * 0.5));
          box(x, y, w, drop, rnd() < 0.5 ? '#d8d2c4' : '#a7a196', { rough: 0.85, ao: 0.6, height: 0.18 });
        }
        // Sill (raised) and, when weathered, the dirt it washes down
        box(x - 8, y + hh + 5, w + 16, 4, style.trim, { rough: fam.rough * 0.9, height: 0.75 });
        if (fam.stains) {
          const grad = g.createLinearGradient(0, y + hh + 9, 0, y + hh + 9 + 50 + rnd() * 40);
          grad.addColorStop(0, 'rgba(70,60,45,0.22)');
          grad.addColorStop(1, 'rgba(70,60,45,0)');
          g.fillStyle = grad;
          g.fillRect(x - 4 + rnd() * 6, y + hh + 9, w + 4, 90);
        }
        // Shutters (open, folded against the wall)
        const shutters = style.shutter && rnd() < 0.45;
        if (shutters) {
          box(x - 25, y, 18, hh, style.shutter, { rough: 0.7, height: 0.6 });
          box(x + w + 7, y, 18, hh, style.shutter, { rough: 0.7, height: 0.6 });
          g.fillStyle = 'rgba(0,0,0,0.15)';
          for (let k = y + 4; k < y + hh; k += 6) { g.fillRect(x - 25, k, 18, 1); g.fillRect(x + w + 7, k, 18, 1); }
        }
        // Balcony rail
        if (style.balcony && rnd() < (fam.window === 'tall' ? 0.5 : 0.25)) {
          const by = y + hh - 22;
          box(x - 10, by, w + 20, 4, style.balcony, { rough: 0.5, metal: 0.6, height: 0.95 });
          for (let k = 0; k <= (w + 20) / 8; k++) box(x - 10 + k * 8, by, 2, 26, style.balcony, { rough: 0.5, metal: 0.6, height: 0.92 });
          box(x - 10, by + 24, w + 20, 3, style.balcony, { rough: 0.5, metal: 0.6, height: 0.95 });
        }
        // Air conditioner under some windows (beside the French windows,
        // which reach the floor below)
        if (!shutters && rnd() < 0.18) {
          const ax = fam.window === 'tall' ? x + w + 8 : x + (rnd() < 0.5 ? -4 : w - 26);
          const ay = fam.window === 'tall' ? y + 40 : y + hh + 14;
          box(ax, ay, 30, 20, '#cfcfc9', { rough: 0.55, ao: 0.85, height: 0.9 });
          box(ax + 3, ay + 3, 24, 2, '#8f8f8a', { rough: 0.6, height: 0.85 });
          box(ax + 3, ay + 8, 24, 2, '#8f8f8a', { rough: 0.6, height: 0.85 });
        }
      }
    }
    // Weathered paint: patches peeled down to the grey plaster
    if (fam.peel) {
      // (each patch a cluster of small flakes, ragged rather than round)
      for (let i = 0; i < 8; i++) {
        const cx = rnd() * W;
        const cy = rnd() * H;
        const spread = 8 + rnd() * 20;
        for (let k = 0; k < 14; k++) {
          const fx = cx + (rnd() - 0.5) * spread * 2;
          const fy = cy + (rnd() - 0.5) * spread;
          const rx = 2 + rnd() * 6;
          const ry = 1.5 + rnd() * 4;
          const angle = rnd() * Math.PI;
          for (const [ctx, fill] of [[g, 'rgba(165,155,138,0.5)'], [h, 'rgba(100,100,100,0.5)'], [o, 'rgba(255,245,0,0.5)']]) {
            ctx.fillStyle = fill;
            ctx.beginPath();
            ctx.ellipse(fx, fy, rx, ry, angle, 0, Math.PI * 2);
            ctx.fill();
          }
        }
      }
    }
  }

  // Grain and large blotches on the wall (multiplied into color and height),
  // seamless; then the normal map from the height
  const blotch = tilingNoise(rnd, 6);
  const fine = tilingNoise(rnd, 64);
  const color = g.getImageData(0, 0, W, H);
  const height = h.getImageData(0, 0, W, H);
  const grain = fam.grain;
  const bump = fam.bump;
  const blot = fam.blotch;
  const hf = new Float32Array(W * H);
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const i = y * W + x;
      const n = rnd() - 0.5;
      const f = fine(x / W, y / H) - 0.5;
      const k = 1 + n * grain + f * grain + (blotch(x / W, y / H) - 0.5) * 2 * blot;
      const p = i * 4;
      color.data[p] = Math.min(255, color.data[p] * k);
      color.data[p + 1] = Math.min(255, color.data[p + 1] * k);
      color.data[p + 2] = Math.min(255, color.data[p + 2] * k);
      hf[i] = height.data[p] / 255 + (n * 0.5 + f) * bump;
    }
  }
  g.putImageData(color, 0, 0);
  const [normalCanvas, nctx] = canvas(W, H);
  const normal = nctx.createImageData(W, H);
  const STRENGTH = 2.6; // 12 cm of relief per height unit over 2.3 cm texels
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const dx = hf[y * W + ((x + 1) % W)] - hf[y * W + ((x - 1 + W) % W)];
      // Canvas rows go down, texture v goes up
      const dy = hf[((y - 1 + H) % H) * W + x] - hf[((y + 1) % H) * W + x];
      let nx = -dx * STRENGTH;
      let ny = -dy * STRENGTH;
      const len = Math.hypot(nx, ny, 1);
      const p = (y * W + x) * 4;
      normal.data[p] = (nx / len * 0.5 + 0.5) * 255;
      normal.data[p + 1] = (ny / len * 0.5 + 0.5) * 255;
      normal.data[p + 2] = (1 / len * 0.5 + 0.5) * 255;
      normal.data[p + 3] = 255;
    }
  }
  nctx.putImageData(normal, 0, 0);

  const map = new THREE.CanvasTexture(colorCanvas);
  map.colorSpace = THREE.SRGBColorSpace;
  const orm = new THREE.CanvasTexture(ormCanvas);
  orm.colorSpace = THREE.NoColorSpace;
  const normalMap = new THREE.CanvasTexture(normalCanvas);
  normalMap.colorSpace = THREE.NoColorSpace;
  return { map, orm, normal: normalMap };
}

// Seamless normal map of small waves, built from a few tiling sine waves.
export function waveNormals(size = 256) {
  const [c, g] = canvas(size, size);
  const img = g.createImageData(size, size);
  const rnd = random(7);
  const waves = Array.from({ length: 10 }, () => ({
    kx: Math.round(rnd() * 8 - 4) || 1,
    ky: Math.round(rnd() * 8 - 4) || 1,
    phase: rnd() * Math.PI * 2,
    amp: 0.3 + rnd(),
  }));
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      let dx = 0;
      let dy = 0;
      for (const w of waves) {
        const a = ((w.kx * x + w.ky * y) / size) * Math.PI * 2 + w.phase;
        const d = Math.cos(a) * w.amp;
        dx += d * w.kx;
        dy += d * w.ky;
      }
      const n = new THREE.Vector3(-dx * 0.02, -dy * 0.02, 1).normalize();
      const i = (y * size + x) * 4;
      img.data[i] = (n.x * 0.5 + 0.5) * 255;
      img.data[i + 1] = (n.y * 0.5 + 0.5) * 255;
      img.data[i + 2] = (n.z * 0.5 + 0.5) * 255;
      img.data[i + 3] = 255;
    }
  }
  g.putImageData(img, 0, 0);
  return new THREE.CanvasTexture(c);
}
