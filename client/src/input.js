// Comandi: touch (levetta mobile, visuale, pulsanti), mouse+tastiera e gamepad. Produce un campione per ogni tick della simulazione.
import { B } from '../../shared/constants.js';
import { clamp, wrapAngle } from '../../shared/math.js';
const PL = 1.50;
export class Input {
  constructor(app, root) { this.app = app; this.root = root; this.on = false; this.yaw = 0; this.pitch = 0; this.mx = this.my = 0; this.b = 0; this.latch = 0; this.adsOn = false; this.crOn = false; this.slot = -1; this.slotT = 0; this.keys = {}; this.t = new Map(); this.touch = false; this.zoom = 1; this.scoped = 0; this.lookV = 0; this.dyaw = this.dpitch = 0; this.fireT = 0; this.stick = null; this.aimK = 1; this.bind(); }
  get s() { return this.app.prof.s; }
  /** converte le coordinate dello schermo in quelle del gioco (anche con interfaccia ruotata) */
  pt(x, y) { return this.app.rot ? [y, innerWidth - x] : [x, y]; }
  reset() { this.t.clear(); this.mx = this.my = 0; this.b = 0; this.latch = 0; this.adsOn = false; this.crOn = false; this.slot = -1; this.stick = null; this.knob(null); this.root.querySelectorAll('.btn.dn').forEach((e) => e.classList.remove('dn')); }
  enable(v) { if (this.on === v) return; this.on = v; this.reset(); if (!v && document.pointerLockElement) document.exitPointerLock?.(); }
  bind() {
    const R = this.root, opt = { passive: false };
    R.addEventListener('touchstart', (e) => { this.touch = true; if (!this.on) return; e.preventDefault(); this.app.gesture(); for (const t of e.changedTouches) this.down(t.identifier, t.clientX, t.clientY, t.target); }, opt);
    R.addEventListener('touchmove', (e) => { if (!this.on) return; e.preventDefault(); for (const t of e.changedTouches) this.move(t.identifier, t.clientX, t.clientY); }, opt);
    const up = (e) => { for (const t of e.changedTouches) this.up(t.identifier); if (this.on && e.cancelable) e.preventDefault(); }; R.addEventListener('touchend', up, opt); R.addEventListener('touchcancel', up, opt);
    addEventListener('keydown', (e) => { if (e.repeat || !this.on) { if (this.on && ['Tab', 'Space'].includes(e.code)) e.preventDefault(); return; } this.keys[e.code] = 1; const k = e.code; if (k === 'KeyR') this.latch |= B.RELOAD; else if (k === 'Digit1') this.want(0); else if (k === 'Digit2') this.want(1); else if (k === 'KeyQ') this.want(-2); else if (k === 'KeyC' || k === 'ControlLeft') this.crouch(); else if (k === 'Space') this.latch |= B.JUMP; else if (k === 'Tab') { e.preventDefault(); this.app.hud.board(true); } else if (k === 'Escape' || k === 'KeyP') this.app.pause(true); });
    addEventListener('keyup', (e) => { delete this.keys[e.code]; if (e.code === 'Tab') this.app.hud.board(false); }); addEventListener('blur', () => { this.keys = {}; this.b = 0; });
    R.addEventListener('mousedown', (e) => { if (!this.on || this.touch) return; this.app.gesture(); if (!document.pointerLockElement && !e.target.closest('.btn')) { try { const p = this.app.canvas.requestPointerLock?.(); p && p.catch && p.catch(() => {}); } catch (x) { /* blocco del mouse non disponibile */ } } this.mouse = (this.mouse || 0) | (1 << e.button); this.drag = 1; }); addEventListener('mouseup', (e) => { this.mouse = (this.mouse || 0) & ~(1 << e.button); if (!this.mouse) this.drag = 0; });
    addEventListener('mousemove', (e) => { if (!this.on || this.touch || !(document.pointerLockElement || this.drag)) return; const k = 0.0011 * (0.25 + this.s.sens / 66) * this.sens(); this.look(e.movementX * k * 1.7, e.movementY * k * 1.7); }); R.addEventListener('contextmenu', (e) => e.preventDefault()); R.addEventListener('wheel', (e) => { if (this.on) this.want(-2); }, { passive: true });
  }
  /** sensibilità relativa allo zoom corrente */
  sens() { const s = this.s; if (this.zoom <= 1.02) return 1; const k = this.scoped ? s.scopeSens / 50 : s.adsSens / 50; return Math.pow(1 / this.zoom, 0.82) * k; }
  look(dx, dy) { const i = this.s.invert ? -1 : 1; this.yaw = wrapAngle(this.yaw - dx); this.pitch = clamp(this.pitch - dy * i, -PL, PL); this.dyaw += -dx; this.dpitch += -dy * i; }
  want(k) { const p = this.app.game && this.app.game.pred(); const cur = p ? p.cur : 0; this.slot = k === -2 ? (this.slot >= 0 ? 1 - this.slot : 1 - cur) : k; this.slotT = 0.7; }
  crouch() { this.crOn = !this.crOn; if (this.crOn) this.latch |= B.CROUCH; }
  down(id, x, y, target) {
    const b = target.closest && target.closest('.btn'), [px, py] = this.pt(x, y), W = this.app.W; const o = { x: px, y: py, k: b ? b.dataset.k : px < W * 0.42 ? 'move' : 'look', el: b }; if (o.k === 'move' && this.stick) o.k = 'look'; this.t.set(id, o); if (b) { b.classList.add('dn'); this.app.buzz(8); this.press(o.k, true); } else if (o.k === 'move') { this.stick = { id, x: px, y: py }; this.knob(o); }
  }
  move(id, x, y) {
    const o = this.t.get(id); if (!o) return; const [px, py] = this.pt(x, y), dx = px - o.x, dy = py - o.y;
    if (o.k === 'move') { const R = 46 * this.app.u, s = this.stick; let ax = px - s.x, ay = py - s.y; const L = Math.hypot(ax, ay); if (L > R * 1.7) { const k = (L - R * 1.7) / L; s.x += ax * k; s.y += ay * k; ax = px - s.x; ay = py - s.y; } const l = Math.hypot(ax, ay), m = Math.min(1, l / R), dz = 0.12; const v = m < dz ? 0 : (m - dz) / (1 - dz); this.mx = l > 0 ? (ax / l) * v : 0; this.my = l > 0 ? (-ay / l) * v : 0; this.over = l / R; this.knob({ x: s.x, y: s.y }, ax, ay, R); return; }
    if (o.k === 'pause' || o.k === 'board') return; o.x = px; o.y = py; const s = this.s, u = this.app.u; const sp = Math.hypot(dx, dy) / u, acc = 1 + Math.min(0.55, Math.max(0, sp - 3) * 0.028); const k = (0.0052 * (0.22 + s.sens / 64) * acc * this.sens() * this.aimK) / u; this.look(dx * k, dy * k * 0.86);
  }
  up(id) { const o = this.t.get(id); if (!o) return; this.t.delete(id); if (o.el) { let more = false; this.t.forEach((q) => { if (q.el === o.el) more = true; }); if (!more) { o.el.classList.remove('dn'); this.press(o.k, false); } } if (o.k === 'move') { this.stick = null; this.mx = this.my = 0; this.over = 0; this.knob(null); } }
  press(k, v) {
    switch (k) {
      case 'fire': case 'fire2': if (v) { this.b |= B.FIRE; this.latch |= B.FIRE; } else { let still = false; this.t.forEach((q) => { if (q.k === 'fire' || q.k === 'fire2') still = true; }); if (!still) this.b &= ~B.FIRE; } break;
      case 'ads': if (this.s.hold) this.adsOn = v; else if (v) this.adsOn = !this.adsOn; break;
      case 'jump': if (v) { this.b |= B.JUMP; this.latch |= B.JUMP; if (this.crOn) this.crOn = false; } else this.b &= ~B.JUMP; break;
      case 'crouch': if (v) this.crouch(); break; case 'reload': if (v) this.latch |= B.RELOAD; break; case 'swap': if (v) this.want(-2); break;
      case 'nade': if (v) { this.b |= B.NADE; this.latch |= B.NADE; } else this.b &= ~B.NADE; break;
      case 'pause': if (v) this.app.pause(true); break; case 'board': this.app.hud.board(v); break; case 'emote': if (v) this.app.hud.emotes(); break;
    }
  }
  knob(o, ax = 0, ay = 0, R = 1) { const h = this.app.hud; if (h) h.stick(o, ax, ay, R, this.over); }
  pad(dt) { const G = navigator.getGamepads ? navigator.getGamepads() : []; let g = null; for (const x of G) if (x && x.connected && x.axes.length >= 4) { g = x; break; } if (!g) { this.gp = null; return; } const d = (v) => (Math.abs(v) < 0.14 ? 0 : (v - Math.sign(v) * 0.14) / 0.86), P = (i) => g.buttons[i] && g.buttons[i].value > 0.35, o = this.gp || { p: [] }, n = { x: d(g.axes[0]), y: -d(g.axes[1]), b: 0, p: [] }; const rx = d(g.axes[2]), ry = d(g.axes[3]), k = 3.6 * dt * (0.4 + this.s.sens / 80) * this.sens() * this.aimK; if (rx || ry) this.look(rx * Math.abs(rx) * k, ry * Math.abs(ry) * k * 0.7); if (P(7)) n.b |= B.FIRE; if (P(6)) n.b |= B.ADS; if (P(0)) n.b |= B.JUMP; if (P(5)) n.b |= B.NADE; if (P(10)) n.spr = 1; for (const [i, f] of [[2, () => (this.latch |= B.RELOAD)], [3, () => this.want(-2)], [1, () => this.crouch()], [9, () => this.app.pause(true)]]) { n.p[i] = P(i); if (n.p[i] && !o.p[i]) f(); } this.gp = n; }
  frame(dt) { this.fireT = Math.max(0, this.fireT - dt); if (this.slotT > 0) { this.slotT -= dt; const p = this.app.game.pred(); if (this.slotT <= 0 || (p && p.cur === this.slot && p.sw <= 0)) { this.slot = -1; this.slotT = 0; } } if (this.on) this.pad(dt); }
  /** campione per il tick corrente */
  sample(p) {
    const K = this.keys, s = this.s; let b = this.b | this.latch, mx = this.mx, my = this.my, spr = false; this.latch = 0; if (!this.on) return { b: 0, mx: 0, my: 0, yaw: this.yaw, pitch: this.pitch, w: p.cur };
    if (K.KeyW || K.ArrowUp) my += 1; if (K.KeyS || K.ArrowDown) my -= 1; if (K.KeyA || K.ArrowLeft) mx -= 1; if (K.KeyD || K.ArrowRight) mx += 1; if (K.ShiftLeft || K.ShiftRight) spr = true; if (K.KeyG) b |= B.NADE; if (K.Space) b |= B.JUMP; if (!this.touch && this.mouse) { if (this.mouse & 1) b |= B.FIRE; if (this.mouse & 4) b |= B.ADS; } if (this.gp) { mx += this.gp.x; my += this.gp.y; b |= this.gp.b; if (this.gp.spr || (this.gp.y > 0.95 && s.autosprint)) spr = true; }
    const l = Math.hypot(mx, my); if (l > 1) { mx /= l; my /= l; } if (this.touch && this.stick && my > 0.55 && Math.abs(mx) < 0.75 && (s.autosprint ? this.over > 1.02 : this.over > 1.5)) spr = true; if (this.adsOn) b |= B.ADS; if (this.crOn) b |= B.CROUCH; if (this.auto) b |= B.FIRE; if (spr && !(b & (B.FIRE | B.ADS))) { b |= B.SPRINT; if (this.crOn && p.slideT <= 0 && p.crouch > 0.9) { this.crOn = false; b &= ~B.CROUCH; } }
    return { b, mx, my, yaw: this.yaw, pitch: this.pitch, w: this.slot >= 0 ? this.slot : p.cur };
  }
}
