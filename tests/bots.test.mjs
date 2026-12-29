// Partite intere computer contro computer su ogni mappa: nessuno deve incastrarsi, cadere fuori o restare senza duello.
import test from 'node:test'; import assert from 'node:assert'; import { readFileSync } from 'node:fs';
import { Match } from '../shared/match.js'; import { Bot } from '../shared/bot.js'; import { DT, PHASE } from '../shared/constants.js';
const W = [['m4a1', 'p9'], ['ak47', 'm1911'], ['m870', 'p9'], ['sr762', 'p9'], ['ksr29', 'm1911']];
export function duel(id, secs, seed = 5) {
  const map = JSON.parse(readFileSync(new URL(`../shared/maps/${id}.json`, import.meta.url), 'utf8')), m = new Match({ map, mode: 'dm', seed }, () => {}), a = W[seed % 5], b = W[(seed + 1) % 5];
  m.add(1, { name: 'A', loadout: { primary: a[0], secondary: a[1] }, skin: {}, bot: true }); m.add(2, { name: 'B', loadout: { primary: b[0], secondary: b[1] }, skin: {}, bot: true });
  const bots = [new Bot(m, 1, 2, seed), new Bot(m, 2, 1, seed + 9)], st = [0, 1].map(() => ({ x: 0, z: 0, t: 0, worst: 0, at: null, cells: new Set(), dist: 0, lx: null, lz: 0, top: -9 }));
  for (let i = 0; i < secs / DT; i++) {
    for (const q of bots) q.step(); m.step();
    m.players.forEach((p, k) => { const s = p.s, q = st[k]; assert.ok(Number.isFinite(s.x + s.y + s.z), 'posizione non valida'); if (!s.alive) { q.t = 0; q.lx = null; return; } assert.ok(s.y > map.killY - 1 && s.x > map.bounds[0] - 1.5 && s.x < map.bounds[2] + 1.5 && s.z > map.bounds[1] - 1.5 && s.z < map.bounds[3] + 1.5, `fuori mappa ${s.x} ${s.y} ${s.z}`); if (q.lx !== null) q.dist += Math.hypot(s.x - q.lx, s.z - q.lz); q.lx = s.x; q.lz = s.z; q.top = Math.max(q.top, s.y); q.cells.add(((s.x / 2) | 0) * 1000 + ((s.z / 2) | 0)); if (Math.hypot(s.x - q.x, s.z - q.z) > 1.0) { q.x = s.x; q.z = s.z; q.t = 0; } else { q.t += DT; if (q.t > q.worst) { q.worst = q.t; q.at = [s.x, s.y, s.z].map((v) => +v.toFixed(1)); } } });
    if (m.phase === PHASE.OVER) break;
  }
  return { id, seed, tempo: Math.round(m.tick * DT), fase: m.phase, uccisioni: m.players.map((p) => p.stats.k), fermo: st.map((q) => +q.worst.toFixed(1)), dove: st.map((q) => q.at), celle: st.map((q) => q.cells.size), metri: st.map((q) => Math.round(q.dist)), quota: st.map((q) => +q.top.toFixed(1)) };
}
if (process.argv[2] === 'prova') { const [, , , id, n = 3, secs = 300] = process.argv; for (let s = 0; s < +n; s++) console.log(JSON.stringify(duel(id, +secs, 5 + s))); }
else for (const id of ['industrial', 'base', 'city']) test(`due computer si affrontano su ${id} senza incastrarsi`, () => { const r = duel(id, 180, 6); assert.ok(r.uccisioni[0] + r.uccisioni[1] >= 4, 'poche eliminazioni: ' + JSON.stringify(r)); assert.ok(Math.max(...r.fermo) < 14, 'incastrato: ' + JSON.stringify(r)); });
