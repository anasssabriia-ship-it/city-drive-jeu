// Headless browser smoke test for module-worker imports and collision handoff.
// Uses an isolated /tmp Firefox profile and a local-only HTTP server.
import http from 'node:http';
import { spawn } from 'node:child_process';
import { readFile, mkdtemp, rm } from 'node:fs/promises';
import { resolve, extname, sep } from 'node:path';
import { tmpdir } from 'node:os';

const root = resolve('.');
const profile = await mkdtemp(resolve(tmpdir(), 'city-worker-firefox-'));
const html = `<!doctype html><script type="importmap">{"imports":{
  "three":"/vendor/three/three.module.js",
  "three-mesh-bvh":"/vendor/three-mesh-bvh/index.module.js"
}}</script><script type="module">
try {
  const THREE = await import('three');
  const { CollisionBuilder } = await import('/src/collisionBuilder.js');
  const b = new CollisionBuilder({ timeoutMs: 10000 });
  const g = new THREE.BoxGeometry(10,10,10,30,30,30).translate(0,5,0);
  g.clearGroups();
  const original = g.attributes.position.array.slice();
  const [a,c] = await Promise.all([b.build(g),b.build(g.clone())]);
  const origin = new THREE.Vector3(-10,5,0), direction = new THREE.Vector3(1,0,0);
  const report = { stats: b.stats, ray: a.raycast(origin,direction,20),
    secondRay: c.raycast(origin,direction,20), ground: a.groundHeight(0,20,0,0),
    inputPreserved: original.every((v,i)=>v===g.attributes.position.array[i]) };
  report.ok = report.stats.workerBuilds===2 && report.stats.failures===0 &&
    report.ray===5 && report.secondRay===5 && report.ground===10 && report.inputPreserved;
  b.dispose();
  await fetch('/result',{method:'POST',body:JSON.stringify(report)});
} catch(e) { await fetch('/result',{method:'POST',body:JSON.stringify({ok:false,error:e.stack})}); }
</script>`;
let child, finish;
const result = new Promise((resolveResult) => { finish = resolveResult; });
const server = http.createServer(async (req, res) => {
  try {
    if (req.url === '/result') {
      let body = ''; for await (const data of req) body += data;
      res.end('ok'); finish(JSON.parse(body)); return;
    }
    if (req.url === '/') { res.setHeader('Content-Type', 'text/html'); res.end(html); return; }
    const path = resolve(root, '.' + new URL(req.url, 'http://localhost').pathname);
    if (!path.startsWith(root + sep)) { res.writeHead(403).end(); return; }
    res.setHeader('Content-Type', extname(path) === '.js' ? 'text/javascript' : 'application/octet-stream');
    res.end(await readFile(path));
  } catch { res.writeHead(404).end(); }
});
try {
  await new Promise((ready, reject) => { server.once('error', reject); server.listen(0, '127.0.0.1', ready); });
  const url = `http://127.0.0.1:${server.address().port}/`;
  child = spawn('/usr/bin/firefox', ['--headless', '--no-remote', '--profile', profile, url], { stdio: ['ignore', 'ignore', 'pipe'] });
  let stderr = '';
  child.stderr.on('data', (data) => { stderr = (stderr + data).slice(-3000); });
  child.on('error', (error) => finish({ ok: false, error: error.message }));
  child.on('exit', (code) => finish({ ok: false, error: `Firefox exited ${code}`, stderr }));
  const timer = setTimeout(() => finish({ ok: false, error: 'Browser smoke test timed out', stderr }), 25000);
  const report = await result; clearTimeout(timer);
  console.log(JSON.stringify(report, null, 2));
  process.exitCode = report.ok ? 0 : 1;
} catch (error) {
  console.log(JSON.stringify({ ok: false, error: error.message }, null, 2));
  process.exitCode = 1;
} finally {
  if (child?.exitCode === null) {
    const exited = new Promise((done) => child.once('exit', done));
    child.kill('SIGTERM');
    await exited;
  }
  await new Promise((done) => server.close(done));
  await rm(profile, { recursive: true, force: true });
}
