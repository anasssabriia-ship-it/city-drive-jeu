// Read-only audit of the sibling repository. All database state is in memory;
// Request/Response are used directly, with no server or network connection.
import assert from 'node:assert/strict';
import { pathToFileURL } from 'node:url';
const root = process.env.SAINTS_REBORN_ROOT ?? '/home/videtics/Documents/videtics/gitlab/SaintsReborn';
const source = await import(pathToFileURL(root + '/server/gangs/worker.js'));
const { makeD1 } = await import(pathToFileURL(root + '/server/gangs/d1shim.mjs'));
const { BitWriter, BitReader, frame, splitFrames } = source;
const env = { DB: makeD1(':memory:') };
let checks = 0;
function check(name, fn) { fn(); checks++; console.log('PASS ' + name); }
const idA = '0000000000000001', idB = '0000000000000002';
const keyA = 'a'.repeat(32), keyB = 'b'.repeat(32), sessionA = '1'.repeat(32), sessionB = '2'.repeat(32);
function login(id, name) {
  const ticket = new Uint8Array(128);
  let value = BigInt('0x' + id);
  for (let i = 0; i < 8; i++) { ticket[25 + i] = Number(value & 255n); value >>= 8n; }
  ticket.set(new TextEncoder().encode(name), 33);
  const writer = new BitWriter(false).bits(325, 32);
  for (const b of ticket) writer.bits(b, 8);
  return frame(7, writer.bytes());
}
function request(body, session = sessionA, key = keyA) {
  return source.default.fetch(new Request('https://audit.invalid/dw', { method: 'POST', body,
    headers: { 'x-sr-session': session, 'x-sr-key': key } }), env);
}
async function task(service, number, fill = () => {}, session = sessionA, key = keyA) {
  const w = new BitWriter(true).u8(0).u8(1).u8(number).u8(0); fill(w);
  const response = await request(frame(service, w.bytes()), session, key);
  assert.equal(response.status, 200);
  const frames = splitFrames(new Uint8Array(await response.arrayBuffer()));
  assert.equal(frames.length, 1);
  const r = new BitReader(frames[0].payload); r.u8(); r.u8();
  const error = r.u32(); assert.equal(r.u8(), number);
  return { error, r };
}

const w = new BitWriter(true).u8(255).u16(65535).u32(0xffffffff).u64(0xffffffffffffffffn).i32(-123).str('Casablanca café').bool(true);
const r = new BitReader(w.bytes());
check('binary scalar and UTF-8 round trip', () => {
  assert.equal(r.u8(), 255); assert.equal(r.u16(), 65535); assert.equal(r.u32(), 0xffffffff);
  assert.equal(r.u64(), 0xffffffffffffffffn); assert.equal(r.i32(), -123); assert.equal(r.str(), 'Casablanca café'); assert.equal(r.bool(), true);
});
const response = await request(login(idA, 'AuditA'));
check('login creates an in-memory account', () => assert.equal(response.status, 200));
const denied = await request(login(idA, 'AuditA'), sessionA, keyB);
check('an existing account rejects the wrong key', () => assert.equal(denied.status, 403));
const created = await task(3, 1, (w) => w.str('AuditTeam'));
check('gang creation', () => assert.equal(created.error, 0));
const team = created.r.u64();
const memberships = await task(3, 20);
check('owner membership is returned', () => { assert.equal(memberships.error, 0); assert.equal(memberships.r.u32(), 1); assert.equal(memberships.r.u64(), team); assert.equal(memberships.r.str(), 'AuditTeam'); assert.equal(memberships.r.u8(), 2); });
const duplicate = await task(3, 1, (w) => w.str('AnotherTeam'));
check('one-gang membership rule', () => assert.equal(duplicate.error, 5));
await request(login(idB, 'AuditB'), sessionB, keyB);
const outsider = await task(3, 16, (w) => w.u64(team).str('forbidden edit'), sessionB, keyB);
check('outsider cannot change gang profile', () => assert.equal(outsider.error, 2));
const stats = await task(4, 3);
check('leaderboard reads are still an empty stub', () => { assert.equal(stats.error, 0); assert.equal(stats.r.u32(), 0); });
const oversized = await request(new Uint8Array(65537));
check('HTTP body size limit', () => assert.equal(oversized.status, 413));
const invalid = await request(new Uint8Array(), 'bad', keyA);
check('malformed session header rejected', () => assert.equal(invalid.status, 400));
// Check the compound membership invariant under concurrent requests as well
// as sequential requests. This is a local-only business-rule probe.
const sessionC = '3'.repeat(32), keyC = 'c'.repeat(32);
await request(login('0000000000000003', 'AuditRace'), sessionC, keyC);
const raced = await Promise.all([
  task(3, 1, (w) => w.str('ConcurrentA'), sessionC, keyC),
  task(3, 1, (w) => w.str('ConcurrentB'), sessionC, keyC),
]);
const membershipsAfterRace = await task(3, 20, () => {}, sessionC, keyC);
console.log('OBSERVATION ' + JSON.stringify({ scenario: 'concurrent gang creation by one account',
  replyErrors: raced.map((r) => r.error), memberships: membershipsAfterRace.r.u32() }));
console.log(JSON.stringify({ checks, failures: 0, database: ':memory:', network: 'none' }));
