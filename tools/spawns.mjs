// Controllo e orientamento dei punti di rientro di una mappa: node tools/spawns.mjs <id> [--write]
import { readFileSync, writeFileSync } from 'node:fs';
import { World, F_SHOT, F_SIGHT, F_MOVE } from '../shared/collision.js';
import { NavGrid } from '../shared/bot.js';
const id = process.argv[2], wr = process.argv.includes('--write'), file = `shared/maps/${id}.json`, map = JSON.parse(readFileSync(file, 'utf8')), W = new World(map), N = new NavGrid(W);
const [x0, z0, x1, z1] = map.bounds, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2; let bad = 0; const out = [];
for (const s of map.spawns) {
  const [x, y, z] = s.p, g = W.ground(x, z, y + 1.2, y - 1, 0.3), eye = (Number.isNaN(g) ? y : g) + 1.6; const D = []; for (let i = 0; i < 72; i++) { const a = (i / 72) * Math.PI * 2, t = W.ray(x, eye, z, -Math.sin(a), 0, -Math.cos(a), 45, F_SIGHT); D.push(t < 0 ? 45 : t); }
  const toC = Math.atan2(-(cx - x), -(cz - z)); let best = 0, bs = -1; for (let i = 0; i < 72; i++) { let v = 0; for (let k = -4; k <= 4; k++) v += Math.min(24, D[(i + k + 72) % 72]) * (1 - Math.abs(k) * 0.12); const a = (i / 72) * Math.PI * 2, c = Math.cos(a - toC); v *= 1 + 0.45 * c; if (v > bs) { bs = v; best = a; } }
  const yaw = +(Math.atan2(Math.sin(best), Math.cos(best))).toFixed(3), near = Math.min(...D), old = s.yaw; const ok = !Number.isNaN(g) && near > 0.42; if (!ok) bad++;
  out.push({ p: s.p, terra: Number.isNaN(g) ? null : +g.toFixed(2), vicino: +near.toFixed(2), prima: old, yaw, avanti: +D[Math.round(((best % 6.28318) / 6.28318) * 72) % 72].toFixed(1), ok }); s.yaw = yaw;
}
console.table(out); let vis = 0, n = 0; const S = map.spawns; for (let i = 0; i < S.length; i++) for (let j = i + 1; j < S.length; j++) { n++; if (W.clear(S[i].p[0], S[i].p[1] + 1.6, S[i].p[2], S[j].p[0], S[j].p[1] + 1.4, S[j].p[2])) { vis++; console.log('si vedono', i, j, Math.hypot(S[i].p[0] - S[j].p[0], S[i].p[2] - S[j].p[2]).toFixed(1) + ' m'); } }
console.log(`${S.length} rientri, ${bad} non validi, coppie in vista ${vis}/${n}, caselle percorribili ${N.ok.length}`);
if (wr) for (const f of [file, `client/static/maps/${id}.col.json`]) { const j = JSON.parse(readFileSync(f, 'utf8')); j.spawns = map.spawns; writeFileSync(f, JSON.stringify(j)); console.log('scritto', f); }
