// Desktop launcher: opens the game in its own window.
// Files are served through a custom app:// protocol because ES modules and
// fetch() (used to load the .glb models) don't work from file:// URLs.
const { app, BrowserWindow, protocol, net, Menu } = require('electron');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const fs = require('node:fs');

const ROOT = path.join(__dirname, '..');
// Test modes:
//   CITY_DRIVE_SCREENSHOT=out.png  renders hidden, saves a capture once the
//                                  city is loaded, then quits;
//   CITY_DRIVE_GPUINFO=1           prints the GPU used, frame rates and a CPU
//                                  profile, then quits (CITY_DRIVE_SHOW=1 to
//                                  show the window meanwhile).
const SCREENSHOT = process.env.CITY_DRIVE_SCREENSHOT;

// Laptops with an NVIDIA card next to an integrated GPU (Optimus): apps run
// on the integrated one by default. PRIME offload with the NVIDIA EGL driver
// makes Chromium (ANGLE on EGL) render on the NVIDIA GPU. (Its default GLX
// path fails on the NVIDIA card; Vulkan works but presents very slowly.)
// The variables must be there when Chromium starts its GPU process, so the
// app relaunches itself once with them. CITY_DRIVE_GPU=integrated keeps the
// default GPU.
const NVIDIA_EGL = '/usr/share/glvnd/egl_vendor.d/10_nvidia.json';
const NVIDIA_ENV = {
  __NV_PRIME_RENDER_OFFLOAD: '1',
  __GLX_VENDOR_LIBRARY_NAME: 'nvidia',
  __EGL_VENDOR_LIBRARY_FILENAMES: NVIDIA_EGL,
};
// (Offload costs a copy of every frame back to the CPU: with EGL on X11,
// Chromium composites in software. In "prime-select nvidia" mode the whole
// display runs on the NVIDIA card: Chromium's default path is then used,
// with GPU compositing.)
const primeNvidia = (() => { try { return fs.readFileSync('/etc/prime-discrete', 'utf8').trim() === 'on'; } catch { return false; } })();
const useNvidia = process.platform === 'linux' && fs.existsSync('/proc/driver/nvidia')
  && fs.existsSync(NVIDIA_EGL) && process.env.CITY_DRIVE_GPU !== 'integrated' && !primeNvidia;
let relaunching = false;
if (useNvidia && process.env.__EGL_VENDOR_LIBRARY_FILENAMES !== NVIDIA_EGL) {
  relaunching = true;
  // Inside an AppImage, relaunch the AppImage itself (its mount goes away with us)
  const command = process.env.APPIMAGE ?? process.execPath;
  const child = require('node:child_process').spawn(command, process.argv.slice(1), {
    env: { ...process.env, ...NVIDIA_ENV },
    stdio: 'inherit',
  });
  child.on('exit', (code) => app.exit(code ?? 0));
  child.on('error', () => app.exit(1));
} else if (useNvidia) {
  app.commandLine.appendSwitch('use-angle', 'gl-egl');
  app.commandLine.appendSwitch('ignore-gpu-blocklist');
}
// Windows (2026-11-02, the user: use the graphics card the PC has, Intel, NVIDIA or AMD): Chromium draws
// through ANGLE on Direct3D 11 and takes the adapter Windows hands it, often the integrated one on laptops
// with two. force_high_performance_gpu asks Windows for the high-performance adapter (the NVIDIA / AMD card
// when there is one; on a PC with a single GPU, that one); ignore-gpu-blocklist keeps older Intel / AMD
// drivers on the GPU instead of Chromium's software renderer (SwiftShader: a few frames a second here).
if (process.platform === 'win32') {
  app.commandLine.appendSwitch('force_high_performance_gpu');
  app.commandLine.appendSwitch('ignore-gpu-blocklist');
  app.commandLine.appendSwitch('use-angle', 'd3d11');
}
// CITY_DRIVE_SWITCHES="use-angle=vulkan;enable-features=Vulkan": extra
// Chromium switches, to compare display paths (they replace the ones above).
for (const sw of (process.env.CITY_DRIVE_SWITCHES ?? '').split(';').filter(Boolean)) {
  const [name, value] = sw.split('=');
  app.commandLine.appendSwitch(name, value ?? '');
}

protocol.registerSchemesAsPrivileged([
  { scheme: 'app', privileges: { standard: true, secure: true, supportFetchAPI: true } },
]);

function createWindow() {
  const win = new BrowserWindow({
    width: 1600,
    height: 900,
    title: 'City Drive',
    backgroundColor: '#87b5e0',
    autoHideMenuBar: true,
    show: !SCREENSHOT && (!process.env.CITY_DRIVE_GPUINFO || process.env.CITY_DRIVE_SHOW === '1'),
    webPreferences: { contextIsolation: true, sandbox: true, backgroundThrottling: false },
  });
  // CITY_DRIVE_SPAWN="x,z": start there (to look at a place; see main.js)
  const spawn = process.env.CITY_DRIVE_SPAWN;
  // CITY_DRIVE_QUERY="ktx2=0&groupes=0" : paramètres en plus (comparaisons, outils de test)
  const query = [spawn ? 'spawn=' + encodeURIComponent(spawn) : '', process.env.CITY_DRIVE_QUERY ?? ''].filter(Boolean).join('&');
  win.loadURL('app://game/index.html' + (query ? '?' + query : ''));
  // Hitches logged by the game ([ACCROC] lines, src/main.js logHitch) appended
  // to render-backups/accrocs/accrocs_<date>.jsonl with the PC's free memory/swap
  win.webContents.on('console-message', (...args) => {
    const message = typeof args[0] === 'object' && args[0]?.message !== undefined ? args[0].message : args[2];
    // journal de performance ([PERF] toutes les 2 s, ?perf=1 ou F3) : render-backups/perf/perf_<date>.jsonl
    if (typeof message === 'string' && message.startsWith('[PERF] ')) {
      try {
        const dir = path.join(__dirname, '..', 'render-backups', 'perf');
        fs.mkdirSync(dir, { recursive: true });
        fs.appendFileSync(path.join(dir, `perf_${new Date().toISOString().slice(0, 10)}.jsonl`), message.slice(7) + '\n');
      } catch { /* never let logging break the game */ }
      return;
    }
    if (typeof message !== 'string' || !message.startsWith('[ACCROC] ')) return;
    try {
      const entry = JSON.parse(message.slice(9));
      let mem = '';
      try { mem = fs.readFileSync('/proc/meminfo', 'utf8'); } catch { /* not Linux */ }
      const kb = (k) => Number(mem.match(new RegExp('^' + k + ':\\s+(\\d+)', 'm'))?.[1] ?? NaN);
      entry.pcFreeMB = Math.round(kb('MemAvailable') / 1024);
      entry.swapUsedMB = Math.round((kb('SwapTotal') - kb('SwapFree')) / 1024);
      entry.appMB = Math.round(app.getAppMetrics().reduce((s, m) => s + (m.memory?.workingSetSize ?? 0), 0) / 1024);
      const dir = path.join(__dirname, '..', 'render-backups', 'accrocs');
      fs.mkdirSync(dir, { recursive: true });
      fs.appendFileSync(path.join(dir, `accrocs_${new Date().toISOString().slice(0, 10)}.jsonl`), JSON.stringify(entry) + '\n');
    } catch { /* never let logging break the game */ }
  });
  if (SCREENSHOT) captureWhenLoaded(win);
  if (process.env.CITY_DRIVE_GPUINFO) printGpuInfo(win);
  // F11: full screen, F12: developer tools
  win.webContents.on('before-input-event', (event, input) => {
    if (input.type !== 'keyDown') return;
    if (input.key === 'F11') win.setFullScreen(!win.isFullScreen());
    if (input.key === 'F12') win.webContents.toggleDevTools();
  });
}

// CITY_DRIVE_GPUINFO=1: prints which GPU WebGL uses, then quits
async function printGpuInfo(win) {
  await new Promise((resolve) => win.webContents.once('did-finish-load', resolve));
  const gl = await win.webContents.executeJavaScript(`(() => {
    const gl = document.createElement('canvas').getContext('webgl2');
    const ext = gl.getExtension('WEBGL_debug_renderer_info');
    return gl.getParameter(ext.UNMASKED_VENDOR_WEBGL) + ' | ' + gl.getParameter(ext.UNMASKED_RENDERER_WEBGL);
  })()`);
  const status = app.getGPUFeatureStatus();
  console.log('WebGL renderer:', gl);
  console.log('GPU features:', JSON.stringify({ webgl2: status.webgl2, gpu_compositing: status.gpu_compositing, rasterization: status.rasterization }));
  // Frame rate once the city is loaded
  const loaded = "window.game && document.getElementById('hint')?.textContent === ''";
  for (let i = 0; i < 120 && !(await win.webContents.executeJavaScript(loaded)); i++) await new Promise((r) => setTimeout(r, 1000));
  await new Promise((r) => setTimeout(r, 3000));
  const fps = await win.webContents.executeJavaScript(`new Promise((done) => { let n = 0; const t = performance.now();
    (function f() { n++; if (performance.now() - t < 5000) requestAnimationFrame(f); else done(n / 5); })(); })`);
  console.log('FPS:', fps.toFixed(1));
  const prof = await win.webContents.executeJavaScript(`new Promise((done) => { game.profile = {};
    setTimeout(() => { const p = game.profile; const n = p.frames; delete p.frames;
      done(Object.entries(p).map(([k, v]) => k + ' ' + (v / n).toFixed(2) + ' ms').join(', ') + ' | calls ' + game.renderer.info.render.calls + ', triangles ' + game.renderer.info.render.triangles); }, 4000); })`);
  console.log('Per frame:', prof);
  if (process.env.CITY_DRIVE_START) {
    const [x, z, yaw] = process.env.CITY_DRIVE_START.split(',').map(Number);
    console.log('Zone:', await win.webContents.executeJavaScript(`(async () => { const p = game.player.position; p.set(${x}, p.y, ${z});
      game.car.position.set(${x} + 3, game.car.position.y, ${z}); game.car.yaw = ${yaw}; game.followCam.yaw = ${yaw};
      await game.city.loadAround(p); p.y = game.city.collider.groundHeight(${x}, 50, ${z}, 0); game.car.position.y = p.y;
      await new Promise((r) => setTimeout(r, 3000));
      return new Promise((done) => { const t0 = performance.now(); let n = 0; (function f() { n++; if (performance.now() - t0 < 5000) requestAnimationFrame(f);
        else done((n / 5).toFixed(1) + ' FPS, calls ' + game.renderer.info.render.calls + ', triangles ' + game.renderer.info.render.triangles + ', GPU textures ' + game.renderer.info.memory.textures); })(); }); })()`));
    const measure = (setup) => win.webContents.executeJavaScript(`(async () => { ${setup}; await new Promise((r) => setTimeout(r, 1500));
      return new Promise((done) => { const t0 = performance.now(); let n = 0; (function f() { n++; if (performance.now() - t0 < 4000) requestAnimationFrame(f);
        else done((n / 4).toFixed(1) + ' FPS, triangles ' + game.renderer.info.render.triangles); })(); }); })()`);
    const groups = 'game.detailed.flatMap((d) => d.groups)';
    console.log('  per frame (CPU ms):', await win.webContents.executeJavaScript(`new Promise((done) => { game.profile = {};
      setTimeout(() => { const p = game.profile; const n = p.frames; delete p.frames; game.profile = null;
        done(Object.entries(p).map(([k, v]) => k + ' ' + (v / n).toFixed(2)).join(', ')); }, 3000); })`));
    console.log('  buildings hidden:', await measure(`${groups}.forEach((g) => g.lods.forEach((l) => (l.visible = false)))`));
    console.log('  lod2 only:', await measure(`${groups}.forEach((g) => g.lods.forEach((l, i) => (l.visible = i === 2)))`));
    console.log('  lod0 only:', await measure(`${groups}.forEach((g) => g.lods.forEach((l, i) => (l.visible = i === 0)))`));
    console.log('  lod0 only, no shadow:', await measure(`${groups}.forEach((g) => g.lods.forEach((l, i) => { l.visible = i === 0; l.castShadow = false; }))`));
    console.log('  lod0 only, no maps:', await measure(`${groups}.forEach((g) => g.lods.forEach((l, i) => { l.visible = i === 0; l.material.normalMap = null; l.material.roughnessMap = null; l.material.metalnessMap = null; l.material.needsUpdate = true; }))`));
    console.log('  lod0 only, no textures:', await measure(`${groups}.forEach((g) => g.lods.forEach((l, i) => { l.visible = i === 0; l.material.map = null; l.material.needsUpdate = true; }))`));
    console.log('  no shadows:', await measure(`${groups}.forEach((g) => g.lods.forEach((l) => (l.visible = true))); game.off = { shadows: 1 }`));
    console.log('  nothing but city:', await measure(`${groups}.forEach((g) => g.lods.forEach((l) => (l.visible = false))); game.off = { shadows: 1, crowd: 1, ocean: 1 }`));
  }
  // Spikes while tiles stream vs after: wait until no tile is loading for 5 s
  const spikes = await win.webContents.executeJavaScript(`new Promise((done) => {
    const out = []; let last = performance.now(); let quiet = 0; let phase = 'loading'; const res = { loading: [], idle: [] };
    (function f() { const now = performance.now(); const t = now - last; last = now;
      const busy = game.city.loading || game.city.pending?.size;
      if (phase === 'loading') { res.loading.push(t); if (!busy) { quiet += t; if (quiet > 5000) phase = 'idle'; } else quiet = 0; }
      else res.idle.push(t);
      if (res.idle.length < 600 && res.loading.length < 6000) requestAnimationFrame(f);
      else { const stat = (a) => { const s = [...a].sort((x, y) => x - y); return a.length + ' frames, median ' + (s[s.length >> 1] ?? 0).toFixed(1) + ', >50ms: ' + a.filter((x) => x > 50).length + ', worst ' + (s[s.length - 1] ?? 0).toFixed(0); };
        done('while loading tiles: ' + stat(res.loading) + ' | after: ' + stat(res.idle) + ' | tiles ' + game.city.loaded.size); } })();
  })`);
  console.log('Spikes:', spikes);
  for (const cfg of process.env.CITY_DRIVE_QUICK ? [] : [{}, { crowd: 1 }, { minimap: 1 }, { ocean: 1 }, { shadows: 1 }, { crowd: 1, minimap: 1, ocean: 1, shadows: 1 }]) {
    const r = await win.webContents.executeJavaScript(`new Promise((done) => { game.off = ${JSON.stringify(cfg)};
      const a = []; let last = performance.now(); const start = last;
      (function f() { const now = performance.now(); a.push(now - last); last = now;
        if (now - start < 6000) requestAnimationFrame(f);
        else { a.shift(); const s = [...a].sort((x, y) => x - y); done(a.length + ' frames, median ' + s[s.length >> 1].toFixed(1) + ' ms, >40ms ' + a.filter((x) => x > 40).length + ', worst ' + s[s.length - 1].toFixed(0)); } })(); })`);
    console.log('Off ' + (Object.keys(cfg).join('+') || 'nothing') + ': ' + r);
  }
  // Drive: get in the car, full throttle for 15 s, record frame times
  const drive = await win.webContents.executeJavaScript(`new Promise((done) => {
    const key = (type, code) => dispatchEvent(new KeyboardEvent(type, { code, key: code }));
    game.off = {};
    game.player.position.set(game.car.position.x - 2, game.car.position.y, game.car.position.z);
    for (const k in game.prepStats) delete game.prepStats[k];
    setTimeout(() => game.enterCar(), 300);
    setTimeout(() => {
      key('keydown', 'KeyW');
      const times = []; let maxSpeed = 0; const start = performance.now(); let last = start; game.profile = {};
      (function f() { const now = performance.now(); times.push(now - last); last = now; maxSpeed = Math.max(maxSpeed, game.car.speed);
        if (now - start < 15000) requestAnimationFrame(f);
        else { key('keyup', 'KeyW'); times.sort((a, b) => a - b); const p = game.profile; const n = p.frames;
          done('frames ' + times.length + ', median ' + times[times.length >> 1].toFixed(1) + ' ms, 95% ' + times[Math.floor(times.length * 0.95)].toFixed(1)
            + ' ms, worst ' + times.slice(-5).map((t) => t.toFixed(0)).join('/') + ' ms | tiles total ' + (p.tiles ?? 0).toFixed(0) + ' ms, render avg ' + (p.render / n).toFixed(1)
            + ' ms, prep ' + JSON.stringify(Object.fromEntries(Object.entries(game.prepStats).map(([k, v]) => [k, Math.round(v)]))) + ', mode ' + game.mode() + ', max speed ' + Math.round(maxSpeed * 3.6) + ' km/h, tiles loaded ' + game.city.loaded.size); } })();
    }, 1500);
  })`);
  console.log('Driving:', drive);
  // CPU profile over 8 s: self time per function
  if (process.env.CITY_DRIVE_QUICK) { app.quit(); return; }
  const dbg = win.webContents.debugger;
  dbg.attach('1.3');
  await dbg.sendCommand('Profiler.enable');
  await dbg.sendCommand('Profiler.setSamplingInterval', { interval: 500 });
  await dbg.sendCommand('Profiler.start');
  await new Promise((r) => setTimeout(r, 8000));
  const { profile } = await dbg.sendCommand('Profiler.stop');
  const self = new Map();
  const dt = profile.timeDeltas;
  const byId = new Map(profile.nodes.map((n) => [n.id, n]));
  profile.samples.forEach((id, i) => {
    const n = byId.get(id);
    const key = (n.callFrame.functionName || '(anon)') + ' ' + n.callFrame.url.split('/').pop() + ':' + n.callFrame.lineNumber;
    self.set(key, (self.get(key) ?? 0) + (dt[i] ?? 0) / 1000);
  });
  const total = [...self.values()].reduce((a, b) => a + b, 0);
  console.log('Profile top (ms over 8 s, total ' + total.toFixed(0) + '):');
  [...self.entries()].sort((a, b) => b[1] - a[1]).slice(0, 25).forEach(([k, v]) => console.log('  ' + v.toFixed(0).padStart(6) + '  ' + k));
  app.quit();
}

async function captureWhenLoaded(win) {

  const loaded = "typeof window.game !== 'undefined' && document.getElementById('hint')?.textContent !== 'Chargement de la ville…'";
  await new Promise((resolve) => win.webContents.once('did-finish-load', resolve));
  for (let i = 0; i < 120 && !(await win.webContents.executeJavaScript(loaded)); i++) {
    await new Promise((r) => setTimeout(r, 1000));
  }
  // CITY_DRIVE_VIEW=x,z,camYaw,camPitch,camDistance: capture from there
  if (process.env.CITY_DRIVE_VIEW) {
    const [x, z, yaw, pitch, dist] = process.env.CITY_DRIVE_VIEW.split(',').map(Number);
    await win.webContents.executeJavaScript(`(async () => { const p = game.player.position; p.set(${x}, p.y, ${z});
      await game.city.loadAround(p); p.y = game.city.collider.groundHeight(${x}, 300, ${z}, 0); game.player.velY = 0;
      game.followCam.yaw = ${yaw}; game.followCam.pitch = ${pitch}; game.followCam.distance = ${dist}; })()`);
    await new Promise((r) => setTimeout(r, 5000));
  }
  await new Promise((r) => setTimeout(r, 3000));
  // CITY_DRIVE_EVAL=file.js: an expression run in the page, its result printed (diagnostics)
  if (process.env.CITY_DRIVE_EVAL) {
    const result = JSON.stringify(await win.webContents.executeJavaScript(fs.readFileSync(process.env.CITY_DRIVE_EVAL, 'utf8')));
    // (CITY_DRIVE_EVAL_OUT=file.json: written there, big results do not fit a console line)
    if (process.env.CITY_DRIVE_EVAL_OUT) fs.writeFileSync(process.env.CITY_DRIVE_EVAL_OUT, result);
    else console.log('EVAL', result);
  }
  fs.writeFileSync(SCREENSHOT, (await win.webContents.capturePage()).toPNG());
  app.quit();
}

app.whenReady().then(() => {
  if (relaunching) return;
  Menu.setApplicationMenu(null);
  protocol.handle('app', (request) => {
    const { pathname } = new URL(request.url);
    const file = path.normalize(path.join(ROOT, decodeURIComponent(pathname)));
    // Only serve files from the game folder
    if (!file.startsWith(ROOT + path.sep)) return new Response('Forbidden', { status: 403 });
    // Missing files answer 404 (optional files, e.g. a model's .collision.glb)
    if (!fs.existsSync(file)) return new Response('Not found', { status: 404 });
    return net.fetch(pathToFileURL(file).toString());
  });
  createWindow();
});

app.on('window-all-closed', () => { if (!relaunching) app.quit(); });
