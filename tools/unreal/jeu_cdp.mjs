// Lance le jeu (Electron, fenêtre cachée) et le pilote par le protocole DevTools (CDP).
// Utilisé par l'export vers Unreal (export_ville.mjs) et par sonde.mjs.
//   const jeu = await lancerJeu({ query: 'ktx2=0', spawn: '0,0' });
//   await jeu.eval('1 + 1');  await jeu.fermer();
import { spawn } from 'node:child_process';
import { mkdtemp, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';

const pause = (ms) => new Promise((r) => setTimeout(r, ms));

class CDP {
  static async connect(url) {
    const c = new CDP();
    c.ws = new WebSocket(url);
    await new Promise((ok, no) => { c.ws.onopen = ok; c.ws.onerror = no; });
    c.id = 0; c.pending = new Map(); c.events = [];
    c.ws.onmessage = (e) => {
      const m = JSON.parse(e.data);
      if (m.id && c.pending.has(m.id)) {
        const p = c.pending.get(m.id); clearTimeout(p.timer); c.pending.delete(m.id);
        m.error ? p.no(Error(JSON.stringify(m.error))) : p.ok(m.result);
      } else if (m.method === 'Runtime.consoleAPICalled' && process.env.UNREAL_LOG === '1') {
        console.log('  [jeu]', m.params.args.map((a) => a.value ?? a.description).join(' ').slice(0, 300));
      } else if (m.method === 'Inspector.targetCrashed') c.crashed = true;
    };
    return c;
  }
  call(method, params = {}, timeout = 10000) {
    return new Promise((ok, no) => {
      const id = ++this.id;
      const timer = setTimeout(() => { this.pending.delete(id); no(Error('Timeout ' + method)); }, timeout);
      this.pending.set(id, { ok, no, timer });
      this.ws.send(JSON.stringify({ id, method, params }));
    });
  }
  close() { this.ws.close(); }
}

export async function lancerJeu({ query = '', spawn: spawnAt = '', port = 9251, timeoutS = 240 } = {}) {
  const profile = await mkdtemp(join(tmpdir(), 'city-unreal-'));
  const env = { ...process.env };
  for (const k of ['CITY_DRIVE_SCREENSHOT', 'CITY_DRIVE_GPUINFO', 'CITY_DRIVE_VIEW', 'CITY_DRIVE_EVAL']) delete env[k];
  if (spawnAt) env.CITY_DRIVE_SPAWN = spawnAt; else delete env.CITY_DRIVE_SPAWN;
  env.CITY_DRIVE_QUERY = query;
  const exe = resolve('node_modules/electron/dist/electron.exe');
  const child = spawn(exe, ['.', `--user-data-dir=${profile}`, `--remote-debugging-port=${port}`, '--remote-debugging-address=127.0.0.1'],
    { cwd: resolve('.'), env, stdio: ['ignore', 'ignore', 'ignore'] });
  let pages;
  for (let i = 0; i < 200; i++) {
    try { pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json(); if (pages.some((p) => p.type === 'page')) break; } catch { /* pas encore */ }
    await pause(150);
  }
  const page = pages?.find((p) => p.type === 'page');
  if (!page) { child.kill(); throw Error('Pas de page Electron'); }
  const c = await CDP.connect(page.webSocketDebuggerUrl);
  await c.call('Runtime.enable');
  const evaluate = async (expression, timeout = 60000) => {
    if (c.crashed) throw Error('Le jeu a planté');
    const r = await c.call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true }, timeout);
    if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description ?? JSON.stringify(r.exceptionDetails));
    return r.result.value;
  };
  const t0 = Date.now();
  let pret = false;
  while (Date.now() - t0 < timeoutS * 1000) {
    try { pret = await evaluate(`!!window.game && document.getElementById('hint')?.textContent !== 'Chargement de la ville…'`, 5000); } catch { /* chargement */ }
    if (pret) break;
    await pause(1000);
  }
  if (!pret) { child.kill(); throw Error('Le jeu ne s\'est pas chargé'); }
  return {
    eval: evaluate,
    call: (methode, params, timeout) => c.call(methode, params, timeout),
    secondes: (Date.now() - t0) / 1000,
    async fermer() { try { c.close(); } catch { /* */ } child.kill(); await pause(1500); await rm(profile, { recursive: true, force: true }).catch(() => {}); },
  };
}
