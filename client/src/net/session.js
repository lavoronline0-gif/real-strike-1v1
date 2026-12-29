// Sessione di gioco lato client: predizione, riconciliazione, interpolazione dell'avversario.
import { DT, TICK_RATE, PROTOCOL } from '../../../shared/constants.js';
import { newPlayerState, copyState, stepPlayer } from '../../../shared/movement.js';
import { encodeInputs, decodeSnapshot, quantInput, PK_SNAP } from '../../../shared/protocol.js';
import { lerpAngle, clamp } from '../../../shared/math.js';

export class Session {
  constructor(tr) {
    this.id = 0; this.room = null; this.on = {}; this.rtt = 0; this.pingT = 0; this.world = null; this.reset(); this.seq = 0;
    this.bind(tr);
  }
  /** collega un trasporto (anche dopo una riconnessione) */
  bind(tr) { this.tr = tr; tr.onJSON = (m) => { if (this.tr === tr) this.json(m); }; tr.onBin = (b) => { if (this.tr === tr && b[0] === PK_SNAP) this.snapshot(decodeSnapshot(b)); }; tr.onClose = (c) => { if (this.tr === tr) this.fire('close', c); }; }
  reset() { this.pred = newPlayerState(); this.prevPred = newPlayerState(); this.pending = []; this.snaps = []; this.last = null; this.off = null; this.jit = 1; this.delay = 5; this.ex = this.ey = this.ez = 0; this.evq = []; this.outq = []; this.alive = false; this.enemy = { x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, yaw: 0, pitch: 0, crouch: 0, ads: 0, f: 0, alive: 0, wa: 0, wb: 5, pp: 0, ok: false }; }
  fire(k, ...a) { const f = this.on[k]; if (f) f(...a); }
  hello(o) { this.tr.sendJSON({ t: 'hello', v: PROTOCOL, ...o }); }
  send(o) { this.tr.sendJSON(o); }
  json(m) {
    switch (m.t) {
      case 'welcome': this.id = m.id; this.token = m.token; this.room = m.room; this.fire('welcome', m); break;
      case 'room': this.room = m.r; this.fire('room', m.r); break;
      case 'pong': { const r = performance.now() - m.c; this.rtt = this.rtt ? this.rtt * 0.7 + r * 0.3 : r; break; }
      case 'ev': for (const e of m.l) { e.k = m.k; const other = e.p != null && e.p !== this.id && typeof e.e === 'number' && e.e !== 4 && e.e !== 8; if (other && this.last) this.evq.push(e); else this.fire('ev', e); } break;
      case 'load': case 'begin': this.reset(); this.fire(m.t, m); break;
      default: this.fire(m.t, m);
    }
  }
  get now() { return performance.now() * 0.001 * TICK_RATE; }
  snapshot(s) {
    if (this.last && s.tick <= this.last.tick && !s.paused) return; const t = this.now, sample = s.tick - t;
    if (this.off == null || Math.abs(sample - this.off) > 40) { this.off = sample; this.jit = 1.5; } else { const d = sample - this.off; this.jit += (Math.abs(d) - this.jit) * 0.06; this.off += d * (d > 0 ? 0.12 : 0.03); }
    this.delay += (clamp(2.6 + this.jit * 2.2, 3.2, 16) - this.delay) * 0.04; this.last = s; if (s.enemy) { s.enemy.tick = s.tick; this.snaps.push(s.enemy); if (this.snaps.length > 30) this.snaps.shift(); }
    // riconciliazione: riparti dallo stato autorevole e riapplica gli input non ancora confermati
    if (this.world) {
      while (this.pending.length && this.pending[0].seq <= s.ack) this.pending.shift(); const p = this.pred, ox = p.x, oy = p.y, oz = p.z, wasAlive = p.alive; copyState(s.self, p);
      if (s.phase !== 1) for (const i of this.pending) stepPlayer(p, i, this.world, null); const dx = ox - p.x, dy = oy - p.y, dz = oz - p.z, d = dx * dx + dy * dy + dz * dz;
      if (wasAlive && p.alive && d < 4) { this.ex += dx; this.ey += dy; this.ez += dz; copyState(p, this.prevPred); this.prevPred.x = p.x - p.vx * DT; this.prevPred.y = p.y - p.vy * DT * (p.ground ? 0 : 1); this.prevPred.z = p.z - p.vz * DT; } else { this.ex = this.ey = this.ez = 0; copyState(p, this.prevPred); }
      this.err = Math.sqrt(d);
    }
    this.fire('snap', s);
  }
  /** Un tick di simulazione locale. inp: {b,mx,my,yaw,pitch,w} ; ev: callback eventi predetti */
  tick(inp, ev) {
    if (!this.last || !this.world) return; const i = quantInput({ seq: ++this.seq, b: inp.b, mx: inp.mx, my: inp.my, yaw: inp.yaw, pitch: inp.pitch, w: inp.w, rt: this.renderTick() });
    this.pending.push(i); if (this.pending.length > 120) this.pending.shift(); copyState(this.pred, this.prevPred);
    if (this.last.phase !== 1 && !this.last.paused) stepPlayer(this.pred, this.last.phase === 3 ? { ...i, b: i.b & ~65 } : i, this.world, ev); else { this.pred.yaw = i.yaw; this.pred.pitch = i.pitch; }
    this.outq.push(i); if (this.outq.length >= 2) { const n = this.tr.redundancy, l = n ? this.pending.slice(-Math.min(this.pending.length, 2 + n)) : this.outq; this.tr.sendBin(encodeInputs(l)); this.outq = []; }
  }
  renderTick() { return Math.max(0, this.now + (this.off ?? 0) - this.delay); }
  /** per frame: decadimento errore visivo, ping, eventi ritardati, interpolazione avversario */
  frame(dt) {
    const k = Math.exp(-dt * 14); this.ex *= k; this.ey *= k; this.ez *= k; this.pingT -= dt; if (this.pingT <= 0) { this.pingT = 1; this.tr.sendJSON({ t: 'ping', c: performance.now(), rtt: this.rtt }); }
    const rt = this.renderTick(), S = this.snaps; while (this.evq.length && this.evq[0].k <= rt + 0.5) this.fire('ev', this.evq.shift()); if (this.evq.length > 60) this.fire('ev', this.evq.shift());
    const e = this.enemy; if (!S.length) { e.ok = false; return e; } e.ok = true; let a = S[0], b = null; for (let i = S.length - 1; i >= 0; i--) if (S[i].tick <= rt) { a = S[i]; b = S[i + 1] || null; break; }
    if (b && b.alive === a.alive && Math.abs(b.x - a.x) + Math.abs(b.z - a.z) + Math.abs(b.y - a.y) < 4) { const f = clamp((rt - a.tick) / (b.tick - a.tick), 0, 1), L = (p, q) => p + (q - p) * f; e.x = L(a.x, b.x); e.y = L(a.y, b.y); e.z = L(a.z, b.z); e.vx = L(a.vx, b.vx); e.vy = L(a.vy, b.vy); e.vz = L(a.vz, b.vz); e.yaw = lerpAngle(a.yaw, b.yaw, f); e.pitch = L(a.pitch, b.pitch); e.crouch = L(a.crouch, b.crouch); e.ads = L(a.ads, b.ads); e.pp = L(a.pp, b.pp); }
    else { const f = b ? 0 : clamp(rt - a.tick, 0, 7) * DT * (a.alive ? 1 : 0); e.x = a.x + a.vx * f; e.y = a.y + (a.f & 2 ? 0 : a.vy * f); e.z = a.z + a.vz * f; e.vx = a.vx; e.vy = a.vy; e.vz = a.vz; e.yaw = a.yaw; e.pitch = a.pitch; e.crouch = a.crouch; e.ads = a.ads; e.pp = a.pp; }
    e.f = a.f; e.alive = a.alive; e.wa = a.wa; e.wb = a.wb; e.conn = a.conn; return e;
  }
}
