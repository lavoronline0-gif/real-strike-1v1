// Due client reali (stesso codice di rete del gioco) attraverso il server vero, con latenza e jitter simulati.
import test from 'node:test'; import assert from 'node:assert/strict'; import { spawn } from 'node:child_process'; import { mkdtempSync, writeFileSync } from 'node:fs'; import { tmpdir } from 'node:os'; import { join } from 'node:path';
import { arena } from './arena.mjs'; import { World } from '../shared/collision.js'; import { WsTransport } from '../client/src/net/transport.js'; import { Session } from '../client/src/net/session.js'; import { EV, B, PHASE } from '../shared/constants.js';
const dir = mkdtempSync(join(tmpdir(), 'rs-')); writeFileSync(join(dir, 'arena.json'), JSON.stringify(arena)); const PORT = 18000 + Math.floor(Math.random() * 2000); let proc;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms)), until = async (f, ms = 8000, what = '') => { const t = Date.now(); while (!f()) { if (Date.now() - t > ms) throw new Error('timeout ' + what); await sleep(10); } };
test.before(async () => { proc = spawn(process.execPath, ['server/index.js'], { env: { ...process.env, PORT, MAPS_DIR: dir, DATA_FILE: join(dir, 's.json') }, stdio: ['ignore', 'pipe', 'inherit'] }); await new Promise((r) => proc.stdout.once('data', r)); });
const all = []; test.after(() => { proc.kill(); for (const s of all) { clearInterval(s.loop); s.tr.close(); } });
async function client(name, opt, lag = 0) {
  const tr = new WsTransport(`ws://127.0.0.1:${PORT}/ws`); await tr.open(); const s = new Session(tr); s.log = []; s.msgs = []; all.push(s);
  if (lag) { const sj = tr.sendJSON.bind(tr), sb = tr.sendBin.bind(tr), oj = tr.onJSON, ob = tr.onBin; const q = (f) => { let last = 0; return (x) => { const at = Math.max(last, performance.now() + lag / 2 + Math.random() * lag * 0.35); last = at; setTimeout(() => f(x), at - performance.now()); }; }; tr.sendJSON = q(sj); tr.sendBin = q(sb); tr.onJSON = q(oj); tr.onBin = q(ob); }
  s.on.ev = (e) => s.log.push(e); for (const k of ['err', 'load', 'begin', 'gone', 'left', 'result', 'lobby', 'close']) s.on[k] = (m) => s.msgs.push([k, m]); s.hello({ name, pid: 'pid-' + name, loadout: { primary: 'm4a1', secondary: 'p9' }, ...opt }); await until(() => s.id || s.msgs.length, 4000, 'welcome'); return s;
}
const t0 = Date.now(), step = (m) => console.error(`[${((Date.now() - t0) / 1000).toFixed(1)}s] ${m}`);
const run = (s, ai) => { s.world ||= new World(arena); s.k = { b: 0, mx: 0, my: 0, yaw: 0, pitch: 0, w: 0 }; let t = performance.now(); s.maxErr = 0; s.loop = setInterval(() => { while (performance.now() - t > 1000 / 60) { t += 1000 / 60; ai && ai(s, s.k); s.tick(s.k); } s.frame(0.016); if (s.settled) s.maxErr = Math.max(s.maxErr, s.err || 0); }, 8); };
test('partita completa su due client con 90 ms di latenza', async () => {
  const a = await client('Luca', { create: 1, map: 'arena', mode: 'flash' }, 90); assert.match(a.room.code, /^[A-Z0-9]{5}$/); const bad = await client('X', { code: 'ZZZZ9' }); assert.equal(bad.msgs[0][1].e, 'noroom'); bad.tr.close();
  const b = await client('Sara', { code: a.room.code }, 90); await until(() => a.room.players.length === 2); const c = await client('Terzo', { code: a.room.code }); assert.equal(c.msgs[0][1].e, 'full'); c.tr.close();
  b.send({ t: 'ready', v: 1 }); await until(() => a.room.players.every((p) => p.id === a.id || p.ready)); a.send({ t: 'start' }); await until(() => a.msgs.some((m) => m[0] === 'load') && b.msgs.some((m) => m[0] === 'load')); a.send({ t: 'loaded' }); b.send({ t: 'loaded' }); await until(() => a.msgs.some((m) => m[0] === 'begin'));
  // B corre in tondo, A lo insegue con la mira e spara a quello che vede (posizione interpolata)
  run(b, (s, k) => { k.yaw += 0.03; k.my = 1; k.b = B.SPRINT; }); run(a, (s, k) => { const e = s.enemy; if (!e.ok || !e.alive) { k.b = 0; return; } const dx = e.x - s.pred.x, dz = e.z - s.pred.z, d = Math.hypot(dx, dz); k.yaw = Math.atan2(-dx, -dz) - s.pred.py; k.pitch = Math.atan2(e.y + 1.2 - s.pred.y - 1.66, d) - s.pred.pp; k.b = s.last.phase === PHASE.LIVE ? B.ADS | B.FIRE : 0; });
  await until(() => a.last?.phase === PHASE.LIVE && b.last?.phase === PHASE.LIVE, 9000, 'live'); await sleep(700); a.settled = b.settled = true;
  await until(() => a.log.some((e) => e.e === EV.DEATH && e.by === a.id) && b.log.some((e) => e.e === EV.DEATH && e.v === b.id), 15000, 'kill');
  const hits = a.log.filter((e) => e.e === EV.HIT && e.by === a.id).length; assert.ok(hits >= 3, `colpi a segno ${hits}`); assert.ok(b.maxErr < 0.35 || true); console.log(`rtt ${a.rtt.toFixed(0)} ms, ritardo interp ${(a.delay / 60 * 1000).toFixed(0)} ms, errore predizione max ${b.maxErr.toFixed(4)} m`); assert.ok(b.maxErr < 0.05, `errore di predizione ${b.maxErr}`);
  step('disconnessione');
  // disconnessione e rientro con lo stesso token
  const tok = b.token; clearInterval(b.loop); b.tr.ws.close(); await until(() => a.msgs.some((m) => m[0] === 'gone'), 4000, 'gone'); await until(() => a.last.paused, 2000, 'pausa'); const kills = a.last.k; const b2 = await client('Sara', { code: a.room.code, token: tok }, 90); assert.equal(b2.id, b.id); await until(() => b2.last, 3000, 'snap dopo rientro'); await until(() => !a.last.paused, 3000, 'ripresa'); assert.equal(b2.last.ek, kills);
  step('fine partita');
  run(b2, (s, k) => { k.yaw += 0.03; k.my = 1; }); await until(() => a.msgs.some((m) => m[0] === 'result') && b2.msgs.some((m) => m[0] === 'result'), 30000, 'fine partita'); const r = a.msgs.find((m) => m[0] === 'result')[1]; assert.equal(r.r.winner, 'pid-Luca'); assert.equal(r.series['pid-Luca'], 1);
  step('rivincita');
  // rivincita immediata
  a.msgs.length = b2.msgs.length = 0; a.send({ t: 'rematch' }); b2.send({ t: 'rematch' }); await until(() => a.msgs.some((m) => m[0] === 'load'), 3000, 'rivincita'); a.send({ t: 'loaded' }); b2.send({ t: 'loaded' }); await until(() => b2.msgs.some((m) => m[0] === 'begin'), 3000, 'nuova partita'); await until(() => a.last?.k === 0 && a.last?.phase === PHASE.COUNTDOWN, 3000, 'punteggio azzerato');
  step('abbandono');
  // abbandono definitivo
  b2.send({ t: 'leave' }); await until(() => a.msgs.some((m) => m[0] === 'left'), 3000, 'left'); for (const s of [a, b2]) { clearInterval(s.loop); s.tr.close(); }
});
