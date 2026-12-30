// Partita autoritativa: l'unica fonte di verità per posizioni, colpi, danni, punteggio.
import { PLAYER as P, DT, TICK_RATE, EV, PHASE, MODES, COUNTDOWN_TIME, HISTORY_TICKS, MAX_REWIND } from './constants.js';
import { clamp, Rng, dirFromAngles } from './math.js';
import { World, F_SHOT, F_SIGHT } from './collision.js';
import { newPlayerState, copyState, giveLoadout, stepPlayer, curWeapon, eyeHeight, bodyHeight, pelletAngles } from './movement.js';
import { wById, W, NADE, BARREL, damageAt, sanitizeLoadout } from './weapons.js';
import { rayPlayer, PART } from './hitbox.js';
import { stepNade, throwNade } from './nade.js';

const MAX_QUEUE = 24, MAX_CREDIT = 18;
const _d = { x: 0, y: 0, z: 0 }, _a = { yaw: 0, pitch: 0 }, _h = { t: 0, part: 0 }, _r = { x: 0, y: 0, z: 0, yaw: 0, crouch: 0, slideT: 0, sprint: 0 };

export class MatchPlayer {
  constructor(id, info) {
    this.id = id; this.name = info.name; this.loadout = sanitizeLoadout(info.loadout); this.nextLoadout = null; this.skin = info.skin; this.connected = true; this.bot = !!info.bot;
    this.s = newPlayerState(); this.queue = []; this.lastSeq = 0; this.credit = MAX_CREDIT; this.last = { b: 0, mx: 0, my: 0, yaw: 0, pitch: 0, w: -1, rt: 0 };
    this.hist = Array.from({ length: HISTORY_TICKS }, () => ({ t: -1, x: 0, y: 0, z: 0, yaw: 0, crouch: 0, slideT: 0, sprint: 0, alive: 0 }));
    this.respawnT = 0; this.sinceHurt = 99; this.stats = { k: 0, d: 0, hs: 0, shots: 0, hits: 0, dmg: 0, streak: 0, best: 0 }; this.dropped = 0; this.starve = 0;
  }
}

export class Match {
  /** opts: {map, mode, seed} ; emit(evt, toId|null) riceve gli eventi affidabili */
  constructor(opts, emit) {
    this.map = opts.map; this.mode = MODES[opts.mode] || MODES.ten; this.world = new World(this.map); this.rng = new Rng(opts.seed || 1); this.emit = emit;
    this.tick = 0; this.phase = PHASE.COUNTDOWN; this.timer = COUNTDOWN_TIME; this.clock = this.mode.time; this.sudden = false; this.players = []; this.nades = []; this.nadeId = 1; this.winner = null;
    this.ents = (this.map.ents || []).map((e, i) => ({ i, type: e.type, x: e.p[0], y: e.p[1], z: e.p[2], col: -1, on: 1, hp: BARREL.hp, t: 0 }));
    this.world.list.forEach((c) => { if (c.ent >= 0 && this.ents[c.ent]) this.ents[c.ent].col = c.i; });
  }
  add(id, info) { const p = new MatchPlayer(id, info); this.players.push(p); this.spawn(p, true); return p; }
  get(id) { return this.players.find((p) => p.id === id); }
  other(p) { return this.players.find((q) => q !== p); }
  remove(id) { this.players = this.players.filter((p) => p.id !== id); }

  /** inputs: array di {seq,b,mx,my,yaw,pitch,w,rt}; valida e accoda */
  input(id, list) {
    const p = this.get(id); if (!p) return;
    for (const i of list) {
      if (!Number.isFinite(i.yaw + i.pitch + i.mx + i.my + i.rt) || !Number.isInteger(i.seq)) { p.dropped++; continue; }
      const last = p.queue.length ? p.queue[p.queue.length - 1].seq : p.lastSeq; if (i.seq <= last) continue; if (i.seq > last + 600) { p.dropped++; continue; }
      i.b &= 255; i.mx = clamp(i.mx, -1, 1); i.my = clamp(i.my, -1, 1); i.pitch = clamp(i.pitch, -1.5, 1.5); if (p.queue.length < MAX_QUEUE) p.queue.push(i); else p.dropped++;
    }
  }
  setLoadout(id, l) { const p = this.get(id); if (p) p.nextLoadout = sanitizeLoadout(l); }

  spawn(p, first) {
    const o = this.other(p), S = this.map.spawns; let best = [], bs = -1e9;
    for (let i = 0; i < S.length; i++) {
      const q = S[i]; let sc = this.rng.next() * 4; if (o && (o.s.alive || first)) { const dx = q.p[0] - o.s.x, dz = q.p[2] - o.s.z, d = Math.hypot(dx, dz); sc += Math.min(d, 42) * 1.1; if (d < 14) sc -= 60; if (this.world.clear(q.p[0], q.p[1] + 1.5, q.p[2], o.s.x, o.s.y + 1.5, o.s.z)) sc -= 26; }
      if (p.lastSpawn === i) sc -= 12; for (const n of this.nades) if (Math.hypot(n.x - q.p[0], n.z - q.p[2]) < 8) sc -= 40; if (sc > bs) { bs = sc; best = i; }
    }
    const q = S[best] || { p: [0, 0, 0], yaw: 0 }; p.lastSpawn = best; if (p.nextLoadout) { p.loadout = p.nextLoadout; p.nextLoadout = null; }
    const shot = p.s.shot, prev = p.s.prev, s = Object.assign(p.s, newPlayerState()); s.shot = shot; s.prev = prev; s.x = q.p[0]; s.y = q.p[1]; s.z = q.p[2]; s.yaw = q.yaw; s.shield = P.spawnShield; giveLoadout(s, p.loadout); p.sinceHurt = 99; p.respawnT = 0;
    p.last = { ...p.last, yaw: q.yaw, pitch: 0, b: 0 }; for (const h of p.hist) h.t = -1;
    this.emit({ e: EV.SPAWN, p: p.id, x: s.x, y: s.y, z: s.z, yaw: q.yaw, l: p.loadout }, null);
  }

  step() {
    this.tick++; const live = this.phase === PHASE.LIVE;
    if (this.phase === PHASE.COUNTDOWN) { this.timer -= DT; if (this.timer <= 0) { this.phase = PHASE.LIVE; this.emit({ e: 'phase', v: PHASE.LIVE }, null); } }
    else if (live) { if (!this.mode.time) this.clock += DT; else { this.clock -= DT; if (this.clock <= 0) { this.clock = 0; this.timeUp(); } } } // senza limite di tempo: durata trascorsa
    for (const p of this.players) this.stepOne(p, live);
    if (live || this.phase === PHASE.OVER) { this.stepNades(); this.stepEnts(); }
    for (const p of this.players) { const h = p.hist[this.tick % HISTORY_TICKS], s = p.s; h.t = this.tick; h.x = s.x; h.y = s.y; h.z = s.z; h.yaw = s.yaw; h.crouch = s.crouch; h.slideT = s.slideT; h.sprint = s.sprint; h.alive = s.alive; }
  }

  stepOne(p, live) {
    p.credit = Math.min(MAX_CREDIT, p.credit + 1); let n = p.queue.length > 5 ? 3 : p.queue.length > 3 ? 2 : 1;
    if (!p.queue.length) p.starve++; else p.starve = 0;
    while (n-- > 0 && p.queue.length && p.credit > 0) {
      const i = p.queue.shift(); p.credit--; p.lastSeq = i.seq; p.last = i;
      if (this.phase === PHASE.COUNTDOWN) { i.mx = i.my = 0; i.b &= 0; } else if (this.phase === PHASE.OVER) { i.b &= ~(1 | 64); }
      stepPlayer(p.s, i, this.world, (t, a, b) => this.onSim(p, i, t, a, b));
      if (p.s.y < this.world.killY && p.s.alive) this.damage(p, p, 999, PART.NONE, 'void', 0, null);
    }
    const s = p.s; if (s.alive) { p.sinceHurt += DT; if (p.sinceHurt > P.regenDelay && s.hp < P.health) s.hp = Math.min(P.health, s.hp + P.regenRate * DT); }
    else if (live) { p.respawnT -= DT; if (p.respawnT <= 0) this.spawn(p, false); }
  }

  onSim(p, i, t, a, b) {
    const s = p.s;
    if (t === EV.FIRE) this.fire(p, i, a, b);
    else if (t === EV.THROW) { const n = throwNade(s, eyeHeight(s), a); n.id = this.nadeId++; n.o = p.id; n.f = Math.max(0.35, NADE.fuse - a); this.nades.push(n); this.emit({ e: EV.NADE, p: p.id, id: n.id, s: [n.x, n.y, n.z, n.vx, n.vy, n.vz], f: n.f, t: this.tick }, null); }
    else if (t === EV.DRY || t === EV.SWITCH || t === EV.RELOAD || t === EV.LAND || t === EV.JUMP || t === EV.SHELL || t === EV.SLIDE || t === EV.MANTLE) { const o = this.other(p); if (o) this.emit({ e: t, p: p.id, a, v: +(+b).toFixed(1) }, o.id); }
  }

  rewound(q, rt) { // stato del bersaglio al tick visualizzato dal tiratore
    const now = this.tick, t = clamp(rt || now, now - MAX_REWIND * TICK_RATE, now), t0 = Math.floor(t), f = t - t0, a = q.hist[((t0 % HISTORY_TICKS) + HISTORY_TICKS) % HISTORY_TICKS], b = q.hist[(((t0 + 1) % HISTORY_TICKS) + HISTORY_TICKS) % HISTORY_TICKS]; const s = q.s;
    if (a.t !== t0) { _r.x = s.x; _r.y = s.y; _r.z = s.z; _r.yaw = s.yaw; _r.crouch = s.crouch; _r.slideT = s.slideT; _r.sprint = s.sprint; return s.alive ? _r : null; }
    if (!a.alive) return null; const c = b.t === t0 + 1 && b.alive ? b : a; _r.x = a.x + (c.x - a.x) * f; _r.y = a.y + (c.y - a.y) * f; _r.z = a.z + (c.z - a.z) * f; _r.yaw = a.yaw; _r.crouch = a.crouch + (c.crouch - a.crouch) * f; _r.slideT = a.slideT; _r.sprint = a.sprint; return _r;
  }

  fire(p, i, shot, spread) {
    const s = p.s, w = curWeapon(s), o = this.other(p); p.stats.shots++; s.shield = 0;
    this.emit({ e: EV.FIRE, p: p.id, w: w.id, n: shot, y: +(s.yaw + s.py).toFixed(4), h: +(s.pitch + s.pp).toFixed(4), s: +spread.toFixed(4), o: [+s.x.toFixed(2), +(s.y + eyeHeight(s)).toFixed(2), +s.z.toFixed(2)] }, o ? o.id : null);
    if (this.phase !== PHASE.LIVE) return; const ex = s.x, ey = s.y + eyeHeight(s), ez = s.z, tgt = o && o.s.alive ? this.rewound(o, i.rt) : null; let dmg = 0, part = 0, dist = 0;
    for (let k = 0; k < w.pellets; k++) {
      pelletAngles(s, w, shot, k, spread, _a); dirFromAngles(_a.yaw, _a.pitch, _d); let t = this.world.ray(ex, ey, ez, _d.x, _d.y, _d.z, 160, F_SHOT); const wall = t < 0 ? 160 : t, ho = t >= 0 ? this.world.hit.o : null, ent = ho && ho.ent >= 0 ? this.ents[ho.ent] : null;
      if (tgt) { rayPlayer(tgt, ex, ey, ez, _d.x, _d.y, _d.z, wall, _h); if (_h.t >= 0) { const m = _h.part === PART.HEAD ? w.head : _h.part === PART.LEGS ? w.limb : 1; dmg += damageAt(w, _h.t) * m; if (!part || _h.part < part) part = _h.part; dist = _h.t; continue; } }
      if (ent) this.hitEnt(ent, damageAt(w, wall), p);
    }
    if (dmg > 0) { p.stats.hits++; this.damage(o, p, dmg, part, w.key, dist, [ex, ey, ez]); }
  }

  damage(v, by, amount, part, cause, dist, from) {
    const s = v.s; if (!s.alive || this.phase === PHASE.OVER) return; if (s.shield > 0 && cause !== 'void') { if (by !== v) this.emit({ e: EV.HIT, v: v.id, d: 0, r: part, x: 1 }, by.id); return; }
    const d = Math.min(s.hp, Math.max(1, Math.round(amount))); s.hp -= d; v.sinceHurt = 0; if (by !== v) by.stats.dmg += d;
    this.emit({ e: EV.HIT, v: v.id, by: by.id, d, r: part, hp: Math.max(0, Math.round(s.hp)), k: s.hp <= 0 ? 1 : 0, f: from }, null); if (s.hp > 0) return;
    s.hp = 0; s.alive = 0; s.ads = 0; s.nadeT = 0; v.respawnT = P.respawn; v.stats.d++; v.stats.streak = 0;
    if (by !== v) { by.stats.k++; if (part === PART.HEAD) by.stats.hs++; by.stats.streak++; by.stats.best = Math.max(by.stats.best, by.stats.streak); } else if (v.stats.k > 0) v.stats.k--;
    this.emit({ e: EV.DEATH, v: v.id, by: by.id, c: cause, r: part, m: Math.round(dist), hp: Math.round(by.s.hp), f: from, s: this.players.map((q) => [q.id, q.stats.k, q.stats.d]), st: by.stats.streak }, null);
    if (this.phase === PHASE.LIVE) { if (this.sudden && by !== v) this.finish(by); else if (this.mode.kills && by.stats.k >= this.mode.kills) this.finish(by); }
  }

  explode(x, y, z, by, cfg, cause) {
    this.emit({ e: EV.BOOM, x: +x.toFixed(2), y: +y.toFixed(2), z: +z.toFixed(2), c: cause }, null);
    for (const q of this.players) {
      const s = q.s; if (!s.alive) continue; const h = bodyHeight(s); let vis = 0; for (const k of [0.25, 0.6, 0.9]) if (this.world.clear(x, y + 0.12, z, s.x, s.y + h * k, s.z, F_SHOT)) vis++; if (!vis) continue;
      const dx = s.x - x, dy = s.y + h * 0.5 - y, dz = s.z - z, d = Math.max(0, Math.sqrt(dx * dx + dy * dy + dz * dz) - 0.3); if (d >= cfg.rOuter) continue;
      const k = d <= cfg.rInner ? 1 : 1 - (d - cfg.rInner) / (cfg.rOuter - cfg.rInner), dm = cfg.dmg * k * (0.4 + 0.2 * vis) * (q === by ? 0.7 : 1); this.damage(q, by, dm, PART.TORSO, cause, d, [x, y, z]);
    }
    for (const e of this.ents) if (e.on && e.type === 'barrel') { const d = Math.hypot(e.x - x, e.y + 0.45 - y, e.z - z); if (d < 5 && d > 0.2) { e.hp = 0; e.t = 0.18 + d * 0.05; e.by = by; } }
  }
  stepNades() {
    for (let i = this.nades.length - 1; i >= 0; i--) { const n = this.nades[i]; stepNade(n, this.world); n.f -= DT; if (n.f <= 0) { this.nades.splice(i, 1); this.explode(n.x, n.y, n.z, this.get(n.o) || this.players[0], NADE, 'frag'); } }
  }
  hitEnt(e, dmg, by) {
    if (!e.on) return; if (e.type === 'barrel') { e.hp -= dmg; if (e.hp <= 0 && !e.t) { e.t = 0.02; e.by = by; } }
    else if (e.type === 'glass') { e.on = 0; e.t = 40; if (e.col >= 0) this.world.disabled[e.col] = 1; this.emit({ e: EV.ENT, i: e.i, on: 0 }, null); }
  }
  stepEnts() {
    for (const e of this.ents) {
      if (e.type === 'barrel') {
        if (e.on) { if (e.hp <= 0) { e.t -= DT; if (e.t <= 0) { e.on = 0; e.t = BARREL.respawn; if (e.col >= 0) this.world.disabled[e.col] = 1; this.emit({ e: EV.ENT, i: e.i, on: 0 }, null); this.explode(e.x, e.y + 0.45, e.z, e.by || this.players[0], BARREL, 'barrel'); } } }
        else { e.t -= DT; if (e.t <= 0 && !this.players.some((p) => Math.hypot(p.s.x - e.x, p.s.z - e.z) < 1.4)) { e.on = 1; e.t = 0; e.hp = BARREL.hp; if (e.col >= 0) this.world.disabled[e.col] = 0; this.emit({ e: EV.ENT, i: e.i, on: 1 }, null); } }
      } else if (e.type === 'glass') { if (!e.on) { e.t -= DT; if (e.t <= 0 && !this.players.some((p) => Math.hypot(p.s.x - e.x, p.s.z - e.z) < 3)) { e.on = 1; if (e.col >= 0) this.world.disabled[e.col] = 0; this.emit({ e: EV.ENT, i: e.i, on: 1 }, null); } } }
      else if (e.type === 'ammo' || e.type === 'med') {
        if (!e.on) { e.t -= DT; if (e.t <= 0) { e.on = 1; this.emit({ e: EV.ENT, i: e.i, on: 1 }, null); } continue; }
        for (const p of this.players) {
          const s = p.s; if (!s.alive || Math.abs(s.y - e.y) > 1.2 || Math.hypot(s.x - e.x, s.z - e.z) > 1.05) continue;
          if (e.type === 'med') { if (s.hp >= P.health) continue; s.hp = Math.min(P.health, s.hp + 60); }
          else { const a = wById(s.wa), b = wById(s.wb); if (s.resA >= a.reserve && s.resB >= b.reserve && s.nades >= NADE.count) continue; s.resA = a.reserve; s.resB = b.reserve; s.nades = NADE.count; }
          e.on = 0; e.t = e.type === 'med' ? 25 : 20; this.emit({ e: EV.PICKUP, i: e.i, p: p.id, k: e.type }, null); this.emit({ e: EV.ENT, i: e.i, on: 0 }, null); break;
        }
      }
    }
  }
  timeUp() { const [a, b] = this.players; if (a && b && a.stats.k === b.stats.k) { if (!this.sudden) { this.sudden = true; this.emit({ e: 'sudden' }, null); } } else this.finish(!b || (a && a.stats.k > b.stats.k) ? a : b); }
  finish(winner) { if (this.phase === PHASE.OVER) return; this.phase = PHASE.OVER; this.winner = winner ? winner.id : null; this.emit({ e: 'over', w: this.winner, st: this.players.map((q) => ({ id: q.id, name: q.name, ...q.stats })) }, null); }
  entBits() { let b = 0; for (let i = 0; i < this.ents.length && i < 32; i++) if (this.ents[i].on) b |= 1 << i; return b >>> 0; }
}
export { copyState };
