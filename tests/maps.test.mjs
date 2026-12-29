// Le mappe vere: collisori validi, barili e vetri colpibili da ogni lato libero, rientri appoggiati a terra, oggetti raggiungibili.
import test from 'node:test'; import assert from 'node:assert/strict'; import { readFileSync, existsSync } from 'node:fs';
import { World } from '../shared/collision.js'; import { Match } from '../shared/match.js'; import { B, PHASE } from '../shared/constants.js';
for (const id of ['industrial', 'base', 'city']) test('mappa ' + id, () => {
  const J = JSON.parse(readFileSync(new URL(`../shared/maps/${id}.json`, import.meta.url))), w = new World(J), m = new Match({ map: J, mode: 'dm', seed: 5 }, () => {});
  for (const c of w.list) assert.ok([c.x, c.y, c.z, c.minY, c.maxY, c.ax, c.az].every(Number.isFinite), `collisore ${c.i} non valido`);
  assert.ok(J.ents.length <= 32); assert.ok(J.spawns.length >= 8);
  for (const s of J.spawns) { const g = w.ground(s.p[0], s.p[2], s.p[1] + 0.6, s.p[1] - 0.6, 0.3); assert.ok(Math.abs(g - s.p[1]) < 0.35, `rientro sospeso ${s.p}`); }
  for (const e of m.ents) {
    if (e.type !== 'barrel' && e.type !== 'glass') continue; assert.ok(e.col >= 0, `oggetto ${e.i} senza collisore`); let hit = 0; const h = e.type === 'barrel' ? 0.45 : 0;
    for (let a = 0; a < 16; a++) { const y = (a / 16) * Math.PI * 2, t = w.ray(e.x + Math.cos(y) * 1.2, e.y + h + 0.3, e.z + Math.sin(y) * 1.2, -Math.cos(y) * 0.97, -0.24, -Math.sin(y) * 0.97, 3, 2); if (t >= 0 && w.hit.o && w.hit.o.ent === e.i) hit++; } assert.ok(hit >= 6, `oggetto ${e.i} ${e.type} colpibile solo da ${hit}/16 lati`);
  }
});
test('un barile della mappa industriale esplode sotto i colpi', () => {
  const J = JSON.parse(readFileSync(new URL('../shared/maps/industrial.json', import.meta.url))), evs = [], m = new Match({ map: J, mode: 'dm', seed: 5 }, (e) => evs.push(e)); const a = m.add(1, { name: 'a' }), b = m.add(2, { name: 'b' });
  for (let i = 0; i < 60 * 8 && m.phase !== PHASE.LIVE; i++) m.step(); assert.equal(m.phase, PHASE.LIVE); const q = m.players[0], s = q.s, e = m.ents[11]; Object.assign(s, { x: e.x - 5, y: 0, z: e.z, vx: 0, vy: 0, vz: 0 }); Object.assign(m.players[1].s, { x: 20, y: 0, z: -15 });
  let n = 0; for (let i = 0; i < 90 && e.on; i++) { m.input(q.id, [{ seq: ++n, rt: m.tick, b: B.FIRE, mx: 0, my: 0, yaw: Math.atan2(-(e.x - s.x), -(e.z - s.z)) - s.py, pitch: Math.atan2(e.y + 0.45 - s.y - 1.66, 5) - s.pp, w: 0 }]); m.step(); } assert.equal(e.on, 0);
});

test('dati grafici delle mappe: suono d\'ambiente, luce minima e file citati esistono', () => {
  const D = new URL('../client/static/', import.meta.url), has = (f) => existsSync(new URL(f, D));
  for (const id of ['industrial', 'base', 'city', 'lobby']) {
    const J = JSON.parse(readFileSync(new URL(`maps/${id}/map.json`, D), 'utf8')); assert.equal(typeof J.amb, 'string', id + ': amb'); assert.ok(has(`audio/amb_${J.amb}.mp3`), id + ': manca il suono ' + J.amb);
    if (J.fill) assert.ok(J.fill.length === 3 && J.fill.every((v) => v >= 0 && v < 0.3), id + ': fill'); for (const f of ['geo.bin', 'sky.webp', 'lm_c.webp', 'lm_s.webp']) assert.ok(has(`maps/${id}/${f}`), `${id}: manca ${f}`);
    for (const [k, m] of Object.entries(J.mats)) if (m.tex) for (const e of ['_c.webp', '_n.jpg']) assert.ok(has(m.tex + e), `${id}/${k}: manca ${m.tex + e}`);
    if (id !== 'lobby') assert.ok(has(`ui/map_${id}.webp`), 'manca l\'anteprima di ' + id);
  }
});
