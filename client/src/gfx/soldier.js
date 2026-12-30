// Soldato in terza persona: miscela di camminate, mira con IK sulle armi, morte, salto, scivolata. Usato per avversario, ombra del giocatore e menu.
import * as THREE from 'three';
import { SkeletonUtils } from './skel.js';
import { Rig, newAcc, applyAcc } from './rig.js';
import { WR, HoldPose, WeaponModel, sm } from './weaponrig.js';
import { W, wById } from '../../../shared/weapons.js';
import { F } from '../../../shared/protocol.js';
import { clamp, wrapAngle } from '../../../shared/math.js';
const V3 = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4, E = THREE.Euler;
const _v = new V3(), _v2 = new V3(), _q = new Q(), _q2 = new Q(), _m = new M4(), _m2 = new M4(), _e = new E(0, 0, 0, 'YXZ'), UP = new V3(0, 1, 0), RX = new V3(1, 0, 0);
export const BODIES = { m4: 'Raider', m1: 'Sentinel', m3: 'Ghost', f1: 'Viper', f2: 'Nova' };
// tenute: tre tinte mimetiche (scura, media, chiara)
export const CAMOS = { orig: { name: 'ACU', k: 0 }, sand: { name: 'Deserto', k: 0.92, c: [[0.16, 0.105, 0.055], [0.34, 0.24, 0.135], [0.52, 0.40, 0.25]] }, forest: { name: 'Foresta', k: 0.92, c: [[0.030, 0.040, 0.020], [0.085, 0.115, 0.045], [0.21, 0.20, 0.095]] }, night: { name: 'Notte', k: 0.95, c: [[0.010, 0.012, 0.016], [0.035, 0.040, 0.050], [0.095, 0.105, 0.125]] }, arctic: { name: 'Artico', k: 0.92, c: [[0.20, 0.23, 0.27], [0.46, 0.50, 0.55], [0.76, 0.79, 0.82]] }, crimson: { name: 'Cremisi', k: 0.94, c: [[0.030, 0.008, 0.008], [0.16, 0.022, 0.020], [0.34, 0.065, 0.050]] } };

const FRONT = { f1: 0.09, f2: 0.09 }, TALL = { f1: 1.055, f2: 1.055 }; // stessa altezza per tutti gli operatori: il server colpisce la testa alla stessa quota
/** ombra di contatto: macchie morbide sotto piedi, bacino e torace; tiene il corpo attaccato al suolo anche dove il sole non arriva */
const BLOB = [['L Foot', 'L Toe0', 0.62, 30, 0.10, 0.10], ['R Foot', 'R Toe0', 0.62, 30, 0.10, 0.10], ['Pelvis', 'Pelvis', 0.46, 4.6, 0.10, 0.85], ['Spine2', 'Spine2', 0.40, 6.5, 0.12, 0.35]]; // ossa, forza, strettezza, quota a riposo, quota a cui svanisce
let _blobG = null, _blobP = null;
function blobMesh() {
  _blobG ||= new THREE.PlaneGeometry(3.6, 3.6).rotateX(-Math.PI / 2); const u = { uB: { value: BLOB.map(() => new THREE.Vector4()) } };
  const m = new THREE.ShaderMaterial({ transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1, polygonOffsetUnits: -4, uniforms: u, vertexShader: 'varying vec2 vP; void main(){ vec4 w=modelMatrix*vec4(position,1.); vP=w.xz; gl_Position=projectionMatrix*viewMatrix*w; }', fragmentShader: `uniform vec4 uB[4]; varying vec2 vP; void main(){ float a=1.; for(int i=0;i<4;i++){ vec2 d=vP-uB[i].xy; a*=1.-uB[i].w*exp(-dot(d,d)*uB[i].z); } a=1.-a; if(a<.004) discard;
#ifdef LDR_OUT
 a=1.-pow(1.-a,.4545);
#endif
 gl_FragColor=vec4(0.,0.,0.,a); }` });
  const o = new THREE.Mesh(_blobG, m); o.renderOrder = 5.5; o.name = 'ombra'; return o;
}
export class Soldier {
  /** arma abbassata (menu, corsa): quanto il busto torna frontale, verso del gomito destro, poi per classe beccheggio, imbardata, rollio e spostamento a destra, in alto e indietro in metri. Tiene calcio e avambraccio davanti al giubbotto. */
  static LOW = { twist: 0.8, pole: [0.85, -0.65, 0.05], rifle: [-0.50, 0.80, 0.20, 0.06, -0.14, -0.21], pistol: [-0.55, 0.05, 0, -0.08, -0.15, 0.05] };
  constructor(gfx, assets, clips) { this.g = gfx; this.a = assets; this.clips = clips; this.root = new THREE.Group(); this.root.name = 'soldier'; this.blob = blobMesh(); gfx.tuneMat(this.blob.material); gfx.mats.add(this.blob.material); this.root.add(this.blob); this.probe = gfx.probe(); this.rimU = { value: new V3() }; this.hold = new HoldPose(); this.acc = newAcc(); this.models = {}; this.key = null; this.yaw = 0; this.phase = 0; this.t = 0; this.w = { idle: 1 }; this.dead = 0; this.landT = 9; this.air = 0; this.recoil = 0; this.recV = 0; this.legYaw = 0; this.aimK = 1; this.camo = { uCamo: { value: [new V3(), new V3(), new V3()] }, uCamoT: { value: null }, uCamoK: { value: 0 } }; this.muzzle = new V3(); this.eject = new V3(); this.head = new V3(); this.sm = { run: 0, crouch: 0, slide: 0, ads: 0 }; this.throwT = 0; this.flinch = 0; this.lod = 0; }
  async load(body = 'm4', camo = 'orig') {
    const [g, t, mk] = await Promise.all([this.a.glb(`models/${body}.glb`), this.a.pbr(body), this.a.tex(`tex/${body}_m.webp`, { max: 1024 })]); if (this.mesh) { this.inner.removeFromParent(); this.g.freeMat(this.mat); } const o = SkeletonUtils.clone(g.scene); o.scale.setScalar(TALL[body] || 1); this.inner = o; this.root.add(o); this.camo.uCamoT.value = mk; this.body = body;
    this.mat = this.g.mat({ name: 'sold_' + body, c: t.c, n: t.n, probe: this.probe, bump: 1.0, camo: this.camo, rimU: this.rimU }); o.traverse((m) => { if (m.isMesh) { m.material = this.mat; m.frustumCulled = false; this.mesh = m; } }); this.rig = new Rig(o); this.p0 = this.rig.b.Pelvis.userData.p0.clone(); this.setCamo(camo); try { const mk = await this.a.tex(`tex/${body}_m.webp`, { keep: false }); this.camo.uCamoT.value = mk; } catch {} return this;
  }
  /** luce della mappa nel punto; in ombra l'avversario viene schiarito e riceve un filo di controluce, così resta leggibile anche con mimetica scura */
  light(level, x, y, z) {
    const L = level.sample(x, y, z, this.probe), k = Math.min(2.4, Math.max(1.25, 0.36 / Math.max(L, 1e-3))), q = this.probe.uAC.value; let r = 0, g = 0, b = 0; for (const c of q) { c.multiplyScalar(k); r += c.x; g += c.y; b += c.z; }
    const m = 0.62 * Math.max(0.24, (r + g + b) / 18) / Math.max(1e-3, (r + g + b) / 18) / 6; this.rimU.value.set(r * m * 0.94, g * m, b * m * 1.08); return L;
  }
  setCamo(id) { const c = CAMOS[id] || CAMOS.orig; this.camo.uCamoK.value = c.k; if (c.c) c.c.forEach((x, i) => this.camo.uCamo.value[i].fromArray(x)); }
  async model(key) { if (this.models[key]) return this.models[key]; const names = { ak47: ['ak47', 'ak47mag'], sr762: ['sr762', 'sr762acc'] }[key] || [key]; const [g, ...T] = await Promise.all([this.a.glb(`models/${key}.glb`), ...names.map((n) => this.a.pbr(n, { max: 1024 }))]); if (this.models[key]) return this.models[key]; const M = {}; names.forEach((n, i) => { M[n] = this.g.mat({ name: 'tp_' + n, c: T[i].c, n: T[i].n, probe: this.probe }); }); const m = new WeaponModel(key, g, (n) => M[n.split('.')[0]] || M[names[0]]); if (m.p.lens) { m.p.lens.o.visible = false; m.meshes = m.meshes.filter((x) => x !== m.p.lens.o); } this.models[key] = m; return m; }
  setWeapon(key) { if (this.key === key) return; this.key = key; const m = this.models[key]; if (m) this.show(m); else this.model(key).then((x) => { if (this.key === key) this.show(x); }); }
  show(m) { if (this.cur) this.root.remove(this.cur.g); this.cur = m; this.root.add(m.g); this.list = null; }
  meshes() { if (!this.list) { this.list = [this.mesh]; if (this.cur) this.list.push(...this.cur.meshes); } return this.list; }
  kick(k = 1) { this.recV += 5.5 * k; }
  hit() { this.flinch = 1; }
  /** e: stato interpolato {x,y,z,vx,vz,yaw,pitch,crouch,ads,f,alive,wa,wb,pp} ; extra: {rel, bolt, empty} progressi locali */
  update(dt, e, x = {}) {
    const S = this.sm, C = this.clips, acc = this.acc, b = this.rig.b, k = (a, t, r) => a + (t - a) * (1 - Math.exp(-dt * r)); this.t += dt; const fl = e.f | 0, alive = !!e.alive; const w = wById(fl & F.CUR ? e.wb : e.wa); this.setWeapon(x.key || w.key); const R = WR[this.key];
    this.rig.rest(); if (!alive) { if (!this.dead) { this.dead = 1e-4; this.deadYaw = this.yaw; } this.dead += dt; } else if (this.dead) { this.dead = 0; this.yaw = e.yaw; this.w = { idle: 1 }; }
    // velocità nello spazio del corpo
    const sp = Math.hypot(e.vx, e.vz); let fwd = 0, rgt = 0; if (sp > 0.15) { fwd = (-Math.sin(e.yaw) * e.vx - Math.cos(e.yaw) * e.vz) / sp; rgt = (Math.cos(e.yaw) * e.vx - Math.sin(e.yaw) * e.vz) / sp; }
    const grounded = !!(fl & F.GROUND) || !!(fl & F.MANTLE); this.air = k(this.air, grounded ? 0 : 1, grounded ? 14 : 10); if (!grounded) this.airT = (this.airT || 0) + dt; else { if (this.airT > 0.25) this.landT = 0; this.airT = 0; } this.landT += dt; S.crouch = k(S.crouch, e.crouch, 16); S.slide = k(S.slide, fl & F.SLIDE ? 1 : 0, 14); S.ads = k(S.ads, e.ads, 16); const mv = sm(0.2, 1.3, sp) * (1 - S.slide), run = sm(4.9, 6.2, sp) * (fl & F.SPRINT ? 1 : 0.3); S.run = k(S.run, run, 9);
    // gambe orientate verso la direzione di marcia, all'indietro inverte il passo
    const back = fwd < -0.25; let ly = sp > 0.3 ? Math.atan2(-rgt, fwd) : 0; if (back) ly = wrapAngle(ly + Math.PI); if (back && S.slide > 0.5) ly = wrapAngle(ly + Math.PI); ly = clamp(ly, -1.15, 1.15); this.legYaw = k(this.legYaw, ly * Math.max(mv, S.slide), 10); let dy = wrapAngle(e.yaw - this.yaw); if (sp < 0.3 && !this.turn && Math.abs(dy) < 0.75 && !x.snap) { /* piedi fermi */ } else { this.turn = Math.abs(dy) > 0.08; this.yaw = wrapAngle(this.yaw + dy * (1 - Math.exp(-dt * (sp > 0.3 ? 14 : 7)))); } if (x.snap) this.yaw = e.yaw; dy = wrapAngle(e.yaw - this.yaw);
    const cw = S.crouch, vj = C.c.jog.v, vw = C.c.walk.v * 1.35, vs = C.c.sprint.v, vc = C.c.crouchwalk.v * 1.8; const cyc = (cw > 0.5 ? sp / (vc * C.c.crouchwalk.d) : sp < 2.6 ? sp / (vw * C.c.walk.d) : S.run > 0.5 ? sp / (vs * C.c.sprint.d) : sp / (vj * C.c.jog.d)) * (cw > 0.5 ? 0.9 : 1.05); this.phase = (this.phase + dt * Math.min(cyc, 2.4) * (back ? -1 : 1) + 1) % 1; const ph = this.phase; acc.w = 0;
    if (this.dead) { C.sample('death', Math.min(this.dead * 1.15, C.c.death.d - 0.02), false, acc, 1); }
    else {
      const st = (1 - cw) * (1 - S.slide), g = 1 - this.air, jw = sm(2.0, 3.6, sp); C.sample('idle', this.t, true, acc, st * (1 - mv) * g + 1e-4); C.sample('crouch', this.t, true, acc, cw * (1 - mv) * (1 - S.slide) * g); C.sample('walk', ph * C.c.walk.d, true, acc, st * mv * (1 - jw) * g); C.sample('jog', ph * C.c.jog.d, true, acc, st * mv * jw * (1 - S.run) * g); C.sample('sprint', ph * C.c.sprint.d, true, acc, st * mv * jw * S.run * g); C.sample('crouchwalk', ph * C.c.crouchwalk.d, true, acc, cw * mv * (1 - S.slide) * g); C.sample('slide', this.t, true, acc, S.slide * g); C.sample('air', this.t, true, acc, this.air); if (this.landT < 0.4 && st > 0.5) C.sample('land', 0.12 + this.landT * 1.6, false, acc, (1 - this.landT / 0.4) * 0.8 * (1 - mv * 0.7));
    }
    applyAcc(this.rig, acc); b.Pelvis.position.copy(acc.p); b.Pelvis.position.x *= 0.5; b.Pelvis.position.z = b.Pelvis.position.z * (this.dead ? 1 : 0.4) + (FRONT[this.body] || 0.02); b.Pelvis.position.x -= 0.06 * cw * (1 - S.slide); // testa sulla verticale degli occhi, come la vede il server
    this.root.position.set(e.x, e.y, e.z); this.root.rotation.set(0, (this.dead ? this.deadYaw : this.yaw) + Math.PI, 0); if (this.dead) { this.root.updateMatrixWorld(true); this.dropWeapon(dt, e); this.finish(e); return; }
    // torsione del bacino per camminata laterale, compensata dalla colonna
    if (Math.abs(this.legYaw) > 0.01) { _q.setFromAxisAngle(UP, this.legYaw); b.Pelvis.quaternion.premultiply(_q); b.Pelvis.position.applyQuaternion(_q); }
    this.root.updateMatrixWorld(true);
    // busto verso la mira: rotazione mondo distribuita sulle vertebre. Il busto resta quasi eretto, l'arma guida.
    const pitch = clamp(e.pitch + (e.pp || 0), -1.25, 1.2), aimY = this.yaw + dy; this.flinch *= Math.exp(-dt * 9); for (let i = 0, m = Math.max(1, Math.ceil(dt / 0.008)), h = dt / m; i < m; i++) { this.recV += (-this.recoil * 260 - this.recV * 22) * h; this.recoil += this.recV * h; } const spine = ['Spine', 'Spine1', 'Spine2'], lean = 0.10 + 0.10 * S.run + 0.12 * cw + 0.34 * S.slide + this.flinch * 0.12; const twist = 0.42 * (1 - S.run * 0.55) * (1 - Soldier.LOW.twist * (this.lowK || 0)); // spalla destra arretrata in posizione di tiro
    _e.set(0, aimY + Math.PI - twist, 0, 'YXZ'); const want = this._w || (this._w = new Q()); want.setFromEuler(_e); _q2.setFromAxisAngle(RX, lean - pitch * 0.55); want.multiply(_q2); // orientamento desiderato del torace (avanti = +Z modello)
    const s2 = b.Spine2; _q.setFromRotationMatrix(_m.extractRotation(s2.matrixWorld)); const chest = this._cr || (this._cr = new Q()); if (!this.chest0) { this.rig.rest(); this.root.updateMatrixWorld(true); const r0 = new Q().setFromRotationMatrix(new M4().extractRotation(s2.matrixWorld)), rq = this.root.quaternion.clone().invert(); this.chest0 = rq.multiply(r0); applyAcc(this.rig, acc); this.root.updateMatrixWorld(true); _q.setFromRotationMatrix(_m.extractRotation(s2.matrixWorld)); }
    chest.copy(want).multiply(this.chest0); _q2.copy(chest).multiply(_q.invert()); // delta mondo
    const id = this._i || (this._i = new Q()), part = this._p || (this._p = new Q()); const TH = this._th || (this._th = ['L Thigh', 'R Thigh'].map((n) => ({ o: b[n], q: new Q(), p: new V3() }))); for (const h of TH) { h.o.getWorldQuaternion(h.q); h.p.setFromMatrixPosition(h.o.matrixWorld); }
    for (let i = 0; i < 3; i++) { const o = b[spine[i]]; part.copy(id.identity()).slerp(_q2, i < 2 ? 0.333 : 0.3334); const pw = o.parent.getWorldQuaternion(_q); part.premultiply(_q.clone().invert()).multiply(pw); o.quaternion.premultiply(part); o.updateMatrixWorld(true); }
    for (const h of TH) { const P = h.o.parent; h.o.quaternion.copy(P.getWorldQuaternion(_q).invert().multiply(h.q)); h.o.position.copy(P.worldToLocal(_v.copy(h.p))); h.o.updateMatrixWorld(true); } // nel Biped le cosce sono figlie della prima vertebra: tornano dove le vuole il passo, piedi a terra
    // testa verso la direzione di sguardo
    const hd = b.Head; if (!this.head0) { this.rig.rest(); this.root.updateMatrixWorld(true); const r0 = new Q().setFromRotationMatrix(new M4().extractRotation(hd.matrixWorld)); this.head0 = this.root.quaternion.clone().invert().multiply(r0); this.rig.rest(); return this.update(0, e, x); } _e.set(-pitch * 0.75 + 0.10 * S.ads, aimY + Math.PI, -0.16 * S.ads * (x.tilt ?? 1), 'YXZ'); _q.setFromEuler(_e).multiply(this.head0); const pq = b.Neck.getWorldQuaternion(_q2).invert(); hd.quaternion.copy(pq.multiply(_q)); b['Neck'].updateMatrixWorld(true);
    // arma: posizione dalla spalla destra lungo la direzione di mira
    const low = Math.max(S.run * (fl & F.SPRINT ? 1 : 0), fl & F.MANTLE ? 1 : 0, x.low || 0); this.lowK = k(this.lowK || 0, low, 9); const H = this.h || (this.h = {}); H.rel = x.rel || 0; H.empty = x.empty || 0; H.bolt = x.bolt || 0; H.shellPhase = x.shellPhase || 0; H.trig = x.trig ? 1 : 0; H.fire = x.fire || 0; H.magEmpty = 0; H.nade = x.nade || 0; const P = this.hold.eval(this.key, H), pis = R.cls === 'pistol'; const L = this.lowK;
    _v.setFromMatrixPosition(b['R UpperArm'].matrixWorld); _v2.setFromMatrixPosition(b['L UpperArm'].matrixWorld); const cx = _v.x + (_v2.x - _v.x) * (pis ? 0.42 : 0.24), cz = _v.z + (_v2.z - _v.z) * (pis ? 0.42 : 0.24), cy = _v.y + (_v2.y - _v.y) * 0.3 + 0.06 + 0.02 * S.ads; const dz = (pis ? 0.44 : R.cls === 'rifle' ? 0.27 : 0.26) - this.recoil * 0.05;
    const LP = pis ? Soldier.LOW.pistol : Soldier.LOW.rifle; _e.set(pitch * (1 - L) + LP[0] * L + this.recoil * 0.05, aimY + LP[1] * L, LP[2] * L, 'YXZ'); _q.setFromEuler(_e); const o = this._o || (this._o = new V3()); o.set(-R.sight[0] * 0.5, -R.sight[1] + 0.075 - (pis ? 0.02 : 0), -dz); o.add(P.off); o.applyQuaternion(_q); _e.copy(P.rot); _e.order = 'YXZ'; _q2.setFromEuler(_e); _q.multiply(_q2);
    const G = this.cur && this.cur.g; const sy = Math.sin(aimY), cY = Math.cos(aimY); o.x += (LP[3] * cY + LP[5] * sy) * L; o.y += LP[4] * L; o.z += (-LP[3] * sy + LP[5] * cY) * L; _m.compose(o.set(cx + o.x, cy + o.y, cz + o.z), _q, _v2.set(1, 1, 1)); const WM = this.WM || (this.WM = new M4()); WM.copy(_m); if (G) { _m2.copy(this.root.matrixWorld).invert().multiply(WM); _m2.decompose(G.position, G.quaternion, G.scale); this.cur.apply(P); G.updateMatrixWorld(true); }
    _q2.setFromAxisAngle(UP, aimY); _m.multiplyMatrices(WM, P.R); const PL = Soldier.LOW.pole; this.rig.arm('R', _m, _v.set(0.75 + (PL[0] - 0.75) * L, -0.62 + (PL[1] + 0.62) * L, 0.35 + (PL[2] - 0.35) * L).applyQuaternion(_q2), 1, 1); _m.multiplyMatrices(WM, P.L); this.rig.arm('L', _m, _v.set(-0.55, -0.85, 0.1).applyQuaternion(_q2), 1, 1); this.rig.fingers('R', P.rp); this.rig.fingers('L', P.lp); this.finish(e);
  }
  /** e.gy = quota del suolo sotto il soldato (se manca: i suoi piedi) */
  ground(e) {
    const gy = e.gy ?? e.y, u = this.blob.material.uniforms.uB.value; _blobP ||= new V3(); this.blob.position.y = gy - e.y + 0.012; BLOB.forEach((q, i) => { const A = this.rig.b[q[0]], B = this.rig.b[q[1]]; _v.setFromMatrixPosition(A.matrixWorld); _blobP.setFromMatrixPosition(B.matrixWorld); const h = Math.max(0, _v.y - gy - q[4]); u[i].set((_v.x + _blobP.x) / 2, (_v.z + _blobP.z) / 2, q[3] / (1 + h * 2.2), q[2] * Math.exp(-h / q[5])); });
  }
  finish(e) { this.root.updateMatrixWorld(true); this.ground(e); this.head.setFromMatrixPosition(this.rig.b.Head.matrixWorld); const R = WR[this.key]; if (R && this.WM) { this.muzzle.fromArray(R.muzzle).applyMatrix4(this.WM); this.eject.fromArray(R.eject).applyMatrix4(this.WM); } }
  dropWeapon(dt, e) { // l'arma cade accanto al corpo
    const G = this.cur && this.cur.g; if (!G) return; if (this.dead <= dt * 1.5 || !this.dv) { this.dv = { v: new V3(e.vx * 0.3 || 0, 1.2, e.vz * 0.3 || 0), w: new V3(2.5, 1.5, -3), rest: 0 }; } const D = this.dv; if (this.dead < 0.05) D.rest = 0; if (!D.rest) { D.v.y -= 9.8 * dt; _v.copy(D.v).multiplyScalar(dt); _q.setFromRotationMatrix(_m.extractRotation(this.root.matrixWorld)).invert(); _v.applyQuaternion(_q); G.position.add(_v); _q2.setFromEuler(_e.set(D.w.x * dt, D.w.y * dt, D.w.z * dt)); G.quaternion.multiply(_q2); if (G.position.y < 0.05) { G.position.y = 0.05; D.rest = 1; _e.setFromQuaternion(G.quaternion, 'YXZ'); _e.x = 0; _e.z = Math.PI / 2 * (Math.sign(_e.z) || 1); G.quaternion.setFromEuler(_e); } } G.updateMatrixWorld(true);
  }
}
