// Avversario controllato dal computer per l'allenamento: naviga su una griglia ricavata dai collider.
import { PLAYER as P, B, DT } from './constants.js';
import { clamp, wrapAngle, Rng } from './math.js';
import { curWeapon, curMag, curRes, eyeHeight } from './movement.js';
import { chestY } from './hitbox.js';

// otto direzioni: le prime quattro si calcolano, le altre sono le opposte
const DX = [1, 0, 1, 1, -1, 0, -1, -1], DZ = [0, 1, 1, -1, 0, -1, -1, 1];

export class NavGrid {
  constructor(world, cell = 1) {
    const b = world.map.bounds; this.c = cell; this.x0 = b[0]; this.z0 = b[1]; this.nx = Math.ceil((b[2] - b[0]) / cell); this.nz = Math.ceil((b[3] - b[1]) / cell); this.h = new Float32Array(this.nx * this.nz).fill(NaN);
    const top = world.map.navTop ?? 6; const p = { x: 0, z: 0 };
    for (let j = 0; j < this.nz; j++) for (let i = 0; i < this.nx; i++) { const x = this.x0 + (i + 0.5) * cell, z = this.z0 + (j + 0.5) * cell; const g = world.ground(x, z, world.map.navMax ?? 0.8, -3, 0.1); if (g !== g) continue; if (world.ceiling(x, z, g + 0.3, g + 1.8, 0.3) < Infinity) continue; p.x = x; p.z = z; if (world.pushOut(p, null, g + P.step, g + 1.7, 0.36) && Math.hypot(p.x - x, p.z - z) > 0.12) continue; this.h[j * this.nx + i] = g; }
    // collegamenti: due celle libere possono essere divise da una parete sottile (recinzioni, vetrate), quindi si controlla anche il punto di mezzo
    this.lk = new Uint8Array(this.h.length); const { nx, nz, h } = this;
    for (let k = 0; k < h.length; k++) { if (h[k] !== h[k]) continue; const i = k % nx, j = (k / nx) | 0; for (let d = 0; d < 4; d++) { const x = i + DX[d], y = j + DZ[d]; if (x >= nx || y < 0 || y >= nz) continue; const n = y * nx + x, g = h[n]; if (g !== g || Math.abs(g - h[k]) > P.step || (d > 1 && (h[j * nx + x] !== h[j * nx + x] || h[y * nx + i] !== h[y * nx + i]))) continue; const mx = this.x0 + ((i + x) / 2 + 0.5) * cell, mz = this.z0 + ((j + y) / 2 + 0.5) * cell, my = Math.max(g, h[k]); p.x = mx; p.z = mz; if (world.pushOut(p, null, my + P.step, my + 1.7, 0.34) && Math.hypot(p.x - mx, p.z - mz) > 0.1) continue; this.lk[k] |= 1 << d; this.lk[n] |= 16 << d; } }
    this.top = top; // tieni solo la regione connessa agli spawn
    const seen = new Uint8Array(this.h.length), q = []; for (const s of world.map.spawns) { const k = this.idx(s.p[0], s.p[2]); if (k >= 0 && !seen[k] && this.h[k] === this.h[k]) { seen[k] = 1; q.push(k); } }
    while (q.length) { const k = q.pop(); this.nb(k, (n) => { if (!seen[n]) { seen[n] = 1; q.push(n); } }); } this.ok = []; for (let k = 0; k < seen.length; k++) if (!seen[k]) this.h[k] = NaN; else this.ok.push(k);
  }
  idx(x, z) { const i = Math.floor((x - this.x0) / this.c), j = Math.floor((z - this.z0) / this.c); return i < 0 || j < 0 || i >= this.nx || j >= this.nz ? -1 : j * this.nx + i; }
  pos(k) { return [this.x0 + ((k % this.nx) + 0.5) * this.c, this.h[k], this.z0 + (Math.floor(k / this.nx) + 0.5) * this.c]; }
  nb(k, f) { const L = this.lk[k]; for (let d = 0; d < 8; d++) if (L & (1 << d)) { const n = k + DX[d] + DZ[d] * this.nx; if (this.h[n] === this.h[n]) f(n, (d & 3) > 1 ? 1.414 : 1); } }
  near(x, z) { let k = this.idx(x, z); if (k >= 0 && this.h[k] === this.h[k]) return k; let best = -1, bd = 1e9; for (const o of this.ok) { const p = this.pos(o), d = (p[0] - x) ** 2 + (p[2] - z) ** 2; if (d < bd) { bd = d; best = o; } } return best; }
  path(a, b) {
    if (a < 0 || b < 0) return []; const G = new Map([[a, 0]]), from = new Map(), open = [[0, a]], tx = b % this.nx, tz = (b / this.nx) | 0, done = new Set(); let it = 0;
    while (open.length && it++ < 6000) { let m = 0; for (let i = 1; i < open.length; i++) if (open[i][0] < open[m][0]) m = i; const k = open[m][1]; open[m] = open[open.length - 1]; open.pop(); if (done.has(k)) continue; done.add(k); if (k === b) break; const g = G.get(k); this.nb(k, (n, c) => { const ng = g + c; if (ng < (G.get(n) ?? 1e9)) { G.set(n, ng); from.set(n, k); open.push([ng + Math.hypot((n % this.nx) - tx, ((n / this.nx) | 0) - tz), n]); } }); }
    if (!from.has(b)) return []; const out = []; let k = b; while (k !== a) { out.push(k); k = from.get(k); } return out.reverse();
  }
}

export class Bot {
  constructor(match, me, level = 1, seed = 7) { this.m = match; this.id = me; this.rng = new Rng(seed); this.nav = new NavGrid(match.world); this.seq = 0; this.path = []; this.repath = 0; this.yaw = 0; this.pitch = 0; this.seen = 0; this.lost = 9; this.strafe = 1; this.sT = 0; this.burst = 0; this.pause = 0; this.b = 0; this.stuck = 0; this.err = [0, 0]; this.eT = 0; this.goal = null; this.roam = -1; this.look = 0; this.lookD = 1; this.dodge = 0; this.dodgeA = 0;
    this.lv = [{ turn: 3.2, err: 0.075, react: 0.55, burst: 5 }, { turn: 5, err: 0.042, react: 0.34, burst: 8 }, { turn: 8, err: 0.02, react: 0.2, burst: 12 }][clamp(level, 0, 2)]; }
  /** true se si può camminare in linea retta fino alla cella k (stessa quota, nessun ostacolo per un corpo largo 72 cm) */
  free(s, k) { const q = this.nav.pos(k); if (Math.abs(q[1] - s.y) > 0.12) return false; const dx = q[0] - s.x, dz = q[2] - s.z, n = Math.max(1, Math.ceil(Math.hypot(dx, dz) / 0.45)), c = this._c || (this._c = { x: 0, z: 0 }); for (let i = 1; i <= n; i++) { const x = s.x + dx * i / n, z = s.z + dz * i / n; c.x = x; c.z = z; if (this.m.world.pushOut(c, null, s.y + P.step, s.y + 1.7, 0.36) && Math.hypot(c.x - x, c.z - z) > 0.03) return false; const g = this.m.world.ground(x, z, s.y + P.step, s.y - 1.5, 0.1); if (!(Math.abs(g - s.y) < 0.2)) return false; } return true; }
  step() {
    const m = this.m, p = m.get(this.id); if (!p) return; const s = p.s, o = m.other(p), R = this.rng; let b = 0, mx = 0, my = 0, w = 0; const eye = s.y + eyeHeight(s);
    if (!s.alive) { this.yaw = s.yaw; this.pitch = 0; this.path = []; this.seen = 0; this.lost = 9; }
    else {
      if (this.spawnT !== p.lastSpawn) { this.spawnT = p.lastSpawn; this.yaw = s.yaw; }
      const e = o && o.s.alive ? o.s : null; let vis = false, dist = 99, ty = this.yaw, tp = 0;
      if (e) { const dx = e.x - s.x, dy = e.y + chestY(e) - eye, dz = e.z - s.z; dist = Math.hypot(dx, dy, dz); ty = Math.atan2(-dx, -dz); tp = Math.asin(clamp(dy / dist, -1, 1)); vis = (Math.abs(wrapAngle(ty - this.yaw)) < 1.15 || dist < 5) && m.world.clear(s.x, eye, s.z, e.x, e.y + chestY(e) + 0.15, e.z, 2); }
      if (vis) { this.seen += DT; this.lost = 0; this.goal = [e.x, e.y, e.z]; } else { this.seen = Math.max(0, this.seen - DT * 2); this.lost += DT; }
      this.eT -= DT; if (this.eT <= 0) { this.eT = 0.25 + R.next() * 0.35; this.err = [(R.next() - 0.5) * 2 * this.lv.err, (R.next() - 0.5) * 1.4 * this.lv.err]; }
      const wp = curWeapon(s), far = dist > 26;
      if (vis && this.seen > this.lv.react) {
        const k = 1 - Math.exp(-this.lv.turn * DT); this.yaw += wrapAngle(ty + this.err[0] - s.py * 0.7 - this.yaw) * k; this.pitch += (tp + this.err[1] - s.pp * 0.75 - this.pitch) * k; this.sT -= DT; if (this.sT <= 0) { this.sT = 0.4 + R.next() * 0.9; this.strafe = R.next() < 0.5 ? -1 : 1; }
        mx = this.strafe * 0.85; my = far ? 0.4 : dist < 6 ? -0.5 : 0; if (dist > 9 || wp.scope) b |= B.ADS; const on = Math.abs(wrapAngle(ty - this.yaw)) < 0.035 + 0.5 / dist + (wp.pellets > 1 ? 0.05 : 0); this.pause -= DT;
        if (on && this.pause <= 0 && (!wp.scope || s.ads > 0.9)) { if (wp.auto) { b |= B.FIRE; this.burst += DT; if (this.burst > this.lv.burst * 60 / wp.rpm) { this.burst = 0; this.pause = 0.18 + R.next() * 0.3; } } else if (m.tick % 2) { b |= B.FIRE; this.pause = 0.1 + R.next() * 0.16; } }
        this.path = [];
      } else {
        this.repath -= DT; const here = this.nav.near(s.x, s.z);
        if (!this.path.length || this.repath <= 0) {
          this.repath = 2.5 + R.next() * 2; let g = -1; if (this.goal && this.lost < 7) { g = this.nav.near(this.goal[0], this.goal[2]); if (g === here) { g = -1; this.goal = null; this.look = 0.5 + R.next() * 0.6; this.lookD = R.next() < 0.5 ? -1 : 1; } }
          if (g < 0) { // giro della mappa: tiene la meta finché non ci arriva; tra tre mete preferisce quella più vicina alla zona dell'avversario
            if (this.roam < 0 || this.roam === here || !this.path.length) { let bd = 1e9; for (let i = 0; i < 3; i++) { const c = this.nav.ok[(R.next() * this.nav.ok.length) | 0], q = this.nav.pos(c), d = e ? Math.hypot(q[0] - e.x, q[2] - e.z) : 0; if (c !== here && d < bd) { bd = d; this.roam = c; } } } g = this.roam;
          }
          this.path = this.nav.path(here, g); if (!this.path.length) this.roam = -1;
        }
        while (this.path.length > 1) { const q = this.nav.pos(this.path[0]); if (Math.hypot(q[0] - s.x, q[2] - s.z) < 0.4) this.path.shift(); else break; }
        if (this.path.length > 1 && (m.tick + this.id * 3) % 6 === 0) for (let i = Math.min(5, this.path.length - 1); i > 0; i--) if (this.free(s, this.path[i])) { this.path.splice(0, i); break; } // taglia gli angoli solo se la linea retta è libera
        if (this.path.length) {
          const q = this.nav.pos(this.path[0]), dx = q[0] - s.x, dz = q[2] - s.z; let want = Math.atan2(-dx, -dz); const k = 1 - Math.exp(-6 * DT); if (this.path.length === 1 && Math.hypot(dx, dz) < 0.5) this.path = [];
          if (this.dodge > 0) { this.dodge -= DT; want += this.dodgeA; } this.yaw += wrapAngle(want - this.yaw) * k; this.pitch *= 0.95; const rel = wrapAngle(want - this.yaw); my = Math.cos(rel); mx = -Math.sin(rel); if (my > 0.8 && this.lost > 1) b |= B.SPRINT;
        }
        if (this.look > 0) { this.look -= DT; this.yaw += this.lookD * 3.2 * DT; mx = my = 0; b &= ~B.SPRINT; }
        const sp = Math.hypot(s.vx, s.vz); this.stuck = sp < 0.6 && Math.hypot(mx, my) > 0.3 ? this.stuck + DT : Math.max(0, this.stuck - DT * 2); if (this.stuck > 0.35 && !(this.dodge > 0)) { this.dodge = 0.35 + R.next() * 0.35; this.dodgeA = (R.next() < 0.5 ? -1 : 1) * (0.9 + R.next() * 1.4); } if (this.stuck > 0.5) { b |= m.tick % 20 < 2 ? B.JUMP : 0; if (this.stuck > 1.6) { this.path = []; this.repath = 0; this.stuck = 0; this.goal = null; this.roam = -1; } }
        if (curMag(s) < curWeapon(s).mag * 0.5 && curRes(s) > 0 && this.lost > 1.2 && m.tick % 30 === 0) b |= B.RELOAD;
        if (this.lost > 1 && this.lost < 1.3 && this.goal && s.nades > 0 && R.next() < 0.02) this.nade = 0.5;
      }
      if (this.nade > 0) { this.nade -= DT; b |= B.NADE; if (this.goal) { const dx = this.goal[0] - s.x, dz = this.goal[2] - s.z; this.yaw += wrapAngle(Math.atan2(-dx, -dz) - this.yaw) * 0.12; this.pitch += (0.12 - this.pitch) * 0.1; } }
      w = curMag(s) + curRes(s) <= 0 ? 1 - s.cur : s.cur;
    }
    m.input(this.id, [{ seq: ++this.seq, b, mx, my, yaw: this.yaw, pitch: clamp(this.pitch, -1.4, 1.4), w, rt: m.tick - 1 }]);
  }
}
