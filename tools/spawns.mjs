// Controllo e orientamento dei punti di rientro di una mappa: node tools/spawns.mjs <id> [--find[=12]] [--sym] [--write]
// --find sceglie da solo i punti meno esposti e ben distribuiti (con --sym a coppie speculari rispetto al centro)
import { readFileSync, writeFileSync } from 'node:fs';
import { World, F_SHOT, F_SIGHT, F_MOVE } from '../shared/collision.js';
import { NavGrid } from '../shared/bot.js';
const id = process.argv[2], wr = process.argv.includes('--write'), file = `shared/maps/${id}.json`, map = JSON.parse(readFileSync(file, 'utf8')), W = new World(map), N = new NavGrid(W);
const [x0, z0, x1, z1] = map.bounds, cx = (x0 + x1) / 2, cz = (z0 + z1) / 2; let bad = 0; const out = [];
const fa = process.argv.find((a) => a.startsWith('--find')); if (fa) {
  const want = +(fa.split('=')[1] || 12), sym = process.argv.includes('--sym'), C = N.ok.map((k) => N.pos(k)).filter((p) => p[1] < 0.35), T = C.filter((_, i) => i % 3 === 0), see = (a, b) => W.clear(a[0], a[1] + 1.6, a[2], b[0], b[1] + 1.3, b[2]);
  const info = (p) => { if (p.i) return p.i; let near = 99; for (let i = 0; i < 24; i++) { const a = (i / 24) * Math.PI * 2; for (const h of [0.5, 1.5]) { const t = W.ray(p[0], p[1] + h, p[2], Math.sin(a), 0, Math.cos(a), 6, F_MOVE); if (t >= 0) near = Math.min(near, t); } } let e = 0; for (const q of T) if (see(p, q)) e++; const under = W.ray(p[0], p[1] + 1.7, p[2], 0, 1, 0, 30, F_SHOT); return (p.i = { near, exp: e / T.length, roof: under >= 0 }); };
  const cand = C.filter((p) => Math.hypot(p[0] - cx, p[2] - cz) > 11).map((p) => [+(p[0]).toFixed(2), +p[1].toFixed(2), +(p[2]).toFixed(2)]); const ok = cand.filter((p) => { const i = info(p); return i.near > 0.95; }), pick = []; const twin = (p) => [2 * cx - p[0], p[1], 2 * cz - p[2]];
  while (pick.length < want) { let best = null, bs = 1e9; for (const p of ok) { if (pick.some((q) => Math.hypot(q[0] - p[0], q[2] - p[2]) < 9.5)) continue; const g = sym ? [p, twin(p)] : [p]; if (sym && Math.hypot(p[0] - g[1][0], p[2] - g[1][2]) < 18) continue; if (sym && (() => { const y = W.ground(g[1][0], g[1][2], 1.2, -1, 0.3); g[1][1] = y; return y !== y || info(g[1]).near < 0.8; })()) continue; let s = 0; for (const q of g) { s += info(q).exp * 6 / g.length; for (const o of pick) if (see(q, o)) s += 0.55 + 6 / Math.max(6, Math.hypot(q[0] - o[0], q[2] - o[2])); } if (sym && see(g[0], g[1])) s += 1; const m = pick.length ? Math.min(...pick.map((o) => Math.hypot(o[0] - p[0], o[2] - p[2]))) : 20; s -= Math.min(m, 20) * 0.03; if (s < bs) { bs = s; best = g; } } if (!best) break; pick.push(...best); }
  map.spawns = pick.map((p) => ({ p: [p[0], +p[1].toFixed(3), p[2]], yaw: 0 })); console.log('scelti', pick.length, 'esposizione media', (pick.reduce((s, p) => s + info(p).exp, 0) / pick.length).toFixed(3));
}
for (const s of map.spawns) {
  const [x, y, z] = s.p, g = W.ground(x, z, y + 1.2, y - 1, 0.3), eye = (Number.isNaN(g) ? y : g) + 1.6; const D = []; for (let i = 0; i < 72; i++) { const a = (i / 72) * Math.PI * 2, t = W.ray(x, eye, z, -Math.sin(a), 0, -Math.cos(a), 45, F_SIGHT); D.push(t < 0 ? 45 : t); }
  const toC = Math.atan2(-(cx - x), -(cz - z)); let best = 0, bs = -1; for (let i = 0; i < 72; i++) { let v = 0; for (let k = -4; k <= 4; k++) v += Math.min(24, D[(i + k + 72) % 72]) * (1 - Math.abs(k) * 0.12); const a = (i / 72) * Math.PI * 2, c = Math.cos(a - toC); v *= 1 + 0.45 * c; if (v > bs) { bs = v; best = a; } }
  const yaw = +(Math.atan2(Math.sin(best), Math.cos(best))).toFixed(3), near = Math.min(...D), old = s.yaw; const ok = !Number.isNaN(g) && near > 0.42; if (!ok) bad++;
  out.push({ p: s.p, terra: Number.isNaN(g) ? null : +g.toFixed(2), vicino: +near.toFixed(2), prima: old, yaw, avanti: +D[Math.round(((best % 6.28318) / 6.28318) * 72) % 72].toFixed(1), ok }); s.yaw = yaw;
}
console.table(out); let vis = 0, n = 0; const S = map.spawns; for (let i = 0; i < S.length; i++) for (let j = i + 1; j < S.length; j++) { n++; if (W.clear(S[i].p[0], S[i].p[1] + 1.6, S[i].p[2], S[j].p[0], S[j].p[1] + 1.4, S[j].p[2])) { vis++; console.log('si vedono', i, j, Math.hypot(S[i].p[0] - S[j].p[0], S[i].p[2] - S[j].p[2]).toFixed(1) + ' m'); } }
console.log(`${S.length} rientri, ${bad} non validi, coppie in vista ${vis}/${n}, caselle percorribili ${N.ok.length}`);
if (wr) for (const f of [file, `client/static/maps/${id}.col.json`]) { const j = JSON.parse(readFileSync(f, 'utf8')); j.spawns = map.spawns; writeFileSync(f, JSON.stringify(j)); console.log('scritto', f); }
