// Vetrina 3D del menu: hangar con il soldato del giocatore, l'avversario in stanza e il banco armi con modelli ruotabili.
import * as THREE from 'three';
import { Level } from './level.js';
import { Soldier } from './soldier.js';
import { WeaponModel, WR, lensMat } from './weaponrig.js';
import { W } from '../../../shared/weapons.js';
import { clamp } from '../../../shared/math.js';
const V3 = THREE.Vector3, sm = (x) => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };
// viste: posizione camera, punto guardato, campo visivo verticale, posizione dei soldati [x,z,rotazione]
const VIEWS = {
  main: { p: [0.10, 1.42, 3.05], t: [-0.42, 1.12, 0], f: 36, me: [0, 0, 0.30] },
  play: { p: [-0.55, 1.52, 2.55], t: [-0.62, 1.22, 0], f: 36, me: [0, 0, 0.42] },
  soldier: { p: [0.05, 1.20, 3.55], t: [-0.02, 0.96, 0], f: 33, me: [0, 0, 0.25] },
  stats: { p: [-0.75, 1.62, 1.95], t: [-0.62, 1.42, 0], f: 34, me: [0, 0, 0.55] },
  settings: { p: [-1.15, 1.62, 1.75], t: [-0.95, 1.40, 0], f: 34, me: [0, 0, 0.75] },
  arsenal: { p: [0.0, 1.45, 5.2], t: [0.0, 1.28, 4.2], f: 34, me: [0, 0, 0.30], gun: 1 },
  room: { p: [0.0, 1.42, 4.10], t: [0.0, 1.06, 0], f: 34, me: [-0.72, 0, 0.32], op: [0.72, 0, -0.32] },
  result: { p: [0.0, 1.30, 3.60], t: [0.0, 1.14, 0], f: 34, me: [-0.62, 0.10, 0.30], op: [0.72, -0.45, -0.35] },
};
export class Showcase {
  constructor(app) { this.app = app; this.g = app.gfx; this.a = app.assets; this.view = 'main'; this.k = 1; this.pos = new V3(...VIEWS.main.p); this.tgt = new V3(...VIEWS.main.t); this.fov = VIEWS.main.f; this.rot = 0; this.rotV = 0; this.gr = { x: 0.1, y: 0.5, vx: 0, vy: 0, z: 1 }; this.t = 0; this.on = false; this.guns = {}; this.gp = new THREE.Group(); this.gin = new THREE.Group(); this.gp.add(this.gin); this.S = {}; this.look = { y: 0, p: 0, ty: 0, tp: 0, n: 2 }; }
  async init(step = () => {}) {
    const app = this.app, K = await app.kit(); this.K = K; const l = (this.level = new Level(this.g, this.a)); await Promise.all([l.load('lobby'), this.me(app.prof.skin, app.prof.loadout.primary)]); if (l.dead) return; this.g.scene.add(this.gp); this.gp.visible = false; this.on = true; K.fx.setLevel(l, null); K.fx.motesOn(true); this.g.casters[0] = this.g.casters[1] = null; this.apply(true);
  }
  /** aggiorna un soldato (me | op) */
  async set(who, skin, weapon) {
    const K = await this.app.kit(); let s = this.S[who]; if (!s) { s = this.S[who] = { s: new Soldier(this.g, this.a, K.clips), n: 0 }; s.s.root.visible = false; } const n = ++s.n, S = s.s, body = ['m4', 'm1', 'm3', 'f1', 'f2'].includes(skin && skin.body) ? skin.body : 'm4', key = W[weapon] ? weapon : 'm4a1'; s.busy = 1;
    await Promise.all([S.body === body && S.mesh ? 0 : S.load(body, 'orig'), S.model(key)]); if (n !== s.n) return; S.setCamo((skin && skin.camo) || 'orig'); s.key = key; s.ready = true; s.busy = 0; this.g.scene.add(S.root); s.flash = 1;
  }
  me(skin, weapon) { return this.set('me', skin, weapon); }
  op(skin, weapon) { return this.set('op', skin, weapon); }
  async gun(key) {
    this.gunKey = key; let m = this.guns[key]; if (!m) { const names = { ak47: ['ak47', 'ak47mag'], sr762: ['sr762', 'sr762acc'] }[key] || [key]; const [g, ...T] = await Promise.all([this.a.glb(`models/${key}.glb`), ...names.map((n) => this.a.pbr(n))]); const M = {}; this.gProbe ||= this.g.probe(); names.forEach((n, i) => { M[n] = this.g.mat({ name: 'show_' + n, c: T[i].c, n: T[i].n, probe: this.gProbe, stat: false, shadows: false }); }); m = this.guns[key] || (this.guns[key] = new WeaponModel(key, g, (n) => M[n.split('.')[0]] || M[names[0]])); const b = new THREE.Box3().setFromObject(m.g), c = b.getCenter(new V3()); m.c = c; m.len = b.max.z - b.min.z; m.g.position.copy(c).multiplyScalar(-1); m.mats = Object.values(M); }
    if (this.gunKey !== key) return; this.gin.clear(); this.gin.add(m.g); this.gin.scale.setScalar(clamp(0.80 / m.len, 0.66, 2.4)); this.gs = 0; this.gr.vx = 0; this.gr.vy = 0; this.gr.x = 0.12; this.gr.y = -1.15;
  }
  go(v) { if (!VIEWS[v] || v === this.view) return; this.view = v; this.rotV = 0; if (v !== 'soldier') this.rot = 0; }
  drag(dx, dy) { if (this.view === 'arsenal') { this.gr.vy = dx * 0.35; this.gr.vx = dy * 0.25; this.gr.y += dx * 0.0085; this.gr.x = clamp(this.gr.x + dy * 0.006, -1.1, 1.1); this.gr.idle = 0; } else { this.rot += dx * 0.009; this.rotV = dx * 0.4; } }
  zoom(k) { this.gr.z = clamp(this.gr.z * k, 0.75, 1.7); }
  apply() { const V = VIEWS[this.view]; this.pos.set(...V.p); this.tgt.set(...V.t); this.fov = V.f; }
  update(dt) {
    if (!this.on) return; const g = this.g, V = VIEWS[this.view], q = 1 - Math.exp(-dt * 4.2); this.t += dt; g.U.uTime.value = this.t; const wide = clamp(g.aspect / 2.16, 0.5, 1.25), nar = Math.max(0, 1 - wide); this.pos.lerp(_v.set(V.p[0], V.p[1], V.p[2] * (1 + nar * 0.55)), q); this.tgt.lerp(_v.set(V.t[0] * (1 - nar * 0.5), V.t[1], V.t[2]), q); this.fov += (V.f - this.fov) * q; const c = g.cam, t = this.t; c.position.copy(this.pos); c.position.x += Math.sin(t * 0.23) * 0.035; c.position.y += Math.sin(t * 0.31) * 0.018; c.lookAt(this.tgt); c.fov = this.fov; c.updateMatrixWorld(true); c.updateProjectionMatrix();
    if (Math.abs(this.rotV) > 0.01) { this.rot += this.rotV * dt * 1.2; this.rotV *= Math.exp(-dt * 3.5); } const L = this.look; L.n -= dt; if (L.n <= 0) { L.n = 2.2 + Math.random() * 3.5; L.ty = (Math.random() - 0.5) * 0.7; L.tp = (Math.random() - 0.4) * 0.16; } L.y += (L.ty - L.y) * (1 - Math.exp(-dt * 2.2)); L.p += (L.tp - L.p) * (1 - Math.exp(-dt * 2.2));
    let i = 0; for (const who of ['me', 'op']) {
      const s = this.S[who], P = V[who]; if (!s) { g.casters[i++] = null; continue; } const show = !!P && s.ready && !(who === 'op' && !this.showOp) && !V.gun; s.s.root.visible = show; if (!show) { g.casters[i++] = null; continue; } s.x = s.x == null ? P[0] : s.x + (P[0] - s.x) * q; s.z = s.z == null ? P[1] : s.z + (P[1] - s.z) * q; s.r = s.r == null ? P[2] : s.r + (P[2] - s.r) * q; const e = (s.e ||= { vx: 0, vy: 0, vz: 0, crouch: 0, ads: 0, f: 3, alive: 1, wa: 0, wb: 5, pp: 0 }); e.x = s.x; e.y = 0; e.z = s.z; const yaw = Math.PI + s.r + (who === 'me' ? this.rot : 0); e.yaw = yaw + (who === 'me' ? L.y : -L.y * 0.8) * 0.5; e.pitch = -0.06 + L.p; s.s.setWeapon(s.key); s.s.yaw = yaw; s.s.update(dt, e, { key: s.key, low: this.view === 'result' ? 0.85 : 0.72, tilt: 0 }); this.level.sample(s.x, 1.2, s.z, s.s.probe); g.casters[i++] = { on: true, pos: s.s.root.position, meshes: s.s.meshes(), r: 1.5, k: 1 };
    }
    this.gp.visible = !!V.gun && !!this.gProbe && this.gin.children.length > 0; if (this.gp.visible) { const G = this.gr; G.idle = (G.idle || 0) + dt; G.y += G.vy * dt; G.x = clamp(G.x + G.vx * dt, -1.1, 1.1); G.vy *= Math.exp(-dt * 3); G.vx *= Math.exp(-dt * 4); if (G.idle > 1.6) G.y += dt * 0.28; this.gs = Math.min(1, (this.gs || 0) + dt * 2.6); const k = sm(this.gs); this.gp.position.set(0.0, 1.30 - (1 - k) * 0.25 + Math.sin(t * 0.9) * 0.006, 4.2 - (G.z - 1) * -0.45); this.gp.rotation.set(0, 0, 0); this.gp.rotation.order = 'XYZ'; this.gp.rotation.x = G.x; this.gin.rotation.y = G.y + (1 - k) * 1.4; this.level.sample(0, 1.5, 3.6, this.gProbe); for (const v of this.gProbe.uAC.value) v.multiplyScalar(1.25); this.gProbe.uSunVis.value = 0.9; }
    this.K.fx.update(dt, c); const U = g.U, A = U.uPLp.value, C = U.uPLc.value, gun = !!V.gun; // luci da studio: controluce caldo e riempimento freddo
    if (gun) { A[0].set(1.35, 2.15, 3.35, 1 / 30); C[0].set(15, 9.8, 5.6); A[1].set(-0.95, 1.95, 5.15, 1 / 30); C[1].set(5.2, 6.6, 8.6); } else { const x = V.op ? 0 : s0(this.S.me); A[0].set(x + (V.op ? 0.05 : 1.45), 2.35, -1.35, 1 / 26); C[0].set(24, 14.5, 7.2).multiplyScalar(V.op ? 1.25 : 1); A[1].set(x - 1.7, 2.1, 2.2, 1 / 40); C[1].set(4.6, 6.0, 8.2); }
  }
  hide() { this.on = false; for (const k in this.S) this.S[k].s.root.visible = false; this.gp.visible = false; if (this.level) { this.level.dispose(); this.level = null; } this.g.casters[0] = this.g.casters[1] = null; }
}
const _v = new V3(), s0 = (s) => (s && s.x) || 0; export { VIEWS, WR };
