// Braccia e arma in prima persona: posa procedurale (mira, corsa, oscillazione, rinculo) + IK delle mani.
import * as THREE from 'three';
import { SkeletonUtils } from './skel.js';
import { Rig, POSES } from './rig.js';
import { WR, HoldPose, WeaponModel, sm, bump, lensMat } from './weaponrig.js';
import { W } from '../../../shared/weapons.js';
import { CAMOS } from './soldier.js';
import { clamp } from '../../../shared/math.js';
const V3 = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4, E = THREE.Euler;
const _v = new V3(), _q = new Q(), _q2 = new Q(), _m = new M4(), _m2 = new M4(), _e = new E(0, 0, 0, 'YXZ'), PR = new V3(0.55, -0.85, 0.25), PL = new V3(-0.62, -0.78, 0.15), _pole = new V3();
class Spring { constructor(k, c) { this.k = k; this.c = c; this.x = 0; this.v = 0; } step(dt, t = 0) { const n = Math.max(1, Math.ceil(dt / 0.008)), h = dt / n; for (let i = 0; i < n; i++) { this.v += ((t - this.x) * this.k - this.v * this.c) * h; this.x += this.v * h; } return this.x; } }

export class Viewmodel {
  constructor(gfx, assets) {
    this.g = gfx; this.a = assets; this.root = new THREE.Group(); this.root.name = 'vm'; this.probe = gfx.probe(); this.rimU = { value: new THREE.Vector3() }; this.hold = new HoldPose(); this.models = {}; this.key = null; this.cur = null; this.wg = new THREE.Group(); this.root.add(this.wg); this.t = 0; this.bob = 0; this.vis = true;
    this.s = { kz: new Spring(320, 26), kp: new Spring(260, 19), ky: new Spring(240, 18), kr: new Spring(210, 15), sx: new Spring(130, 17), sy: new Spring(130, 17), land: new Spring(170, 16) }; this.pos = new V3(); this.rot = new E(0, 0, 0, 'YXZ'); this.muzzle = new V3(); this.eject = new V3(); this.sprintK = 0; this.crK = 0; this.airK = 0; this.eqK = 1; this.pitchV = this.yawV = 0; this.fireT = 9; this.camKick = new V3();
  }
  async init(skin) {
    const [g, t, mk] = await Promise.all([this.a.glb('models/arms.glb'), this.a.pbr('arms'), this.a.tex('tex/arms_m.webp')]); const o = SkeletonUtils.clone(g.scene); this.armRoot = new THREE.Group(); this.armRoot.add(o); this.root.add(this.armRoot); o.updateMatrixWorld(true); this.rig = new Rig(o);
    this.camo = { uCamo: { value: [new V3(), new V3(), new V3()] }, uCamoT: { value: mk }, uCamoK: { value: 0 } }; this.armMat = this.g.mat({ name: 'arms', c: t.c, n: t.n, probe: this.probe, rimU: this.rimU, vm: true, vt: true, nofog: true, bump: 1.0, rough: 1.0, camo: this.camo }); o.traverse((m) => { if (m.isMesh) { m.geometry.setAttribute('tint', m.geometry.attributes.color); m.material = this.armMat; m.frustumCulled = false; m.renderOrder = -10; this.arms = m; } });
    // spalle: allinea il centro clavicole alla camera
    const L = this.rig.b['L UpperArm'], R = this.rig.b['R UpperArm']; const l = new V3().setFromMatrixPosition(L.matrixWorld), r = new V3().setFromMatrixPosition(R.matrixWorld); this.sh = l.add(r).multiplyScalar(0.5); this.nade = await this.model('mk2'); this.nade.g.visible = false; this.root.add(this.nade.g); if (skin) this.setArms(skin);
  }
  /** colori della tenuta sulle maniche */
  setArms(skin) { const c = CAMOS[(skin && skin.camo) || 'orig'] || CAMOS.orig; this.camo.uCamoK.value = c.k; if (c.c) c.c.forEach((x, i) => this.camo.uCamo.value[i].fromArray(x)); }
  async model(key) {
    if (this.models[key]) return this.models[key]; const names = { ak47: ['ak47', 'ak47mag'], sr762: ['sr762', 'sr762acc'] }[key] || [key]; const [g, ...T] = await Promise.all([this.a.glb(`models/${key}.glb`), ...names.map((n) => this.a.pbr(n))]); if (this.models[key]) return this.models[key]; const M = {};
    names.forEach((n, i) => { M[n] = this.g.mat({ name: 'vm_' + n, c: T[i].c, n: T[i].n, probe: this.probe, rimU: this.rimU, vm: true, nofog: true }); }); const m = new WeaponModel(key, g, (n) => M[n.split('.')[0]] || (n === 'lens' ? (this.lens ||= lensMat(this.g.U, (this.eyeL = new V3()), true)) : /glass/.test(n) ? (this.glass ||= this.g.mat({ tint: [0.02, 0.025, 0.03], probe: this.probe, rimU: this.rimU, vm: true, nofog: true, rough: 0.1 })) : M[names[0]])); m.meshes.forEach((x) => { x.renderOrder = x.material === this.lens ? -9 : -10; }); this.models[key] = m; return m;
  }
  /** cambia arma mostrata (il modello deve essere stato precaricato, altrimenti appare appena pronto) */
  setWeapon(key) { if (this.key === key) return; this.key = key; const m = this.models[key]; if (m) this.show(m); else this.model(key).then((x) => { if (this.key === key) this.show(x); }); }
  show(m) { if (this.cur) this.wg.remove(this.cur.g); this.cur = m; this.wg.add(m.g); }
  kick(w, ads) { const p = { m4a1: [1, 1], ak47: [1.35, 1.3], sr762: [3.2, 3], ksr29: [2.5, 2.4], m870: [3.0, 3.0], p9: [1.5, 1.9], m1911: [1.9, 2.5] }[w.key] || [1, 1], k = 1 - 0.55 * ads, s = this.s; s.kz.v += 1.15 * p[0] * (1 - 0.3 * ads); s.kp.v += 1.9 * p[1] * k; s.ky.v += (Math.random() - 0.5) * 1.6 * p[1] * k; s.kr.v += (Math.random() - 0.4) * 2.6 * p[1] * k; this.fireT = 0; this.camKick.x += 0.0035 * p[1]; this.camKick.z += (Math.random() - 0.5) * 0.009 * p[1]; }
  /** st: {w, ads, sprint, crouch, speed, ground, rel, relN, bolt, sw, eq, nadeT, nadeOut, mag, trig, slide, mantle, dyaw, dpitch, landV} ; cam: camera del mondo */
  update(dt, cam, st) {
    this.t += dt; const w = st.w, R = WR[w.key], s = this.s, ads = sm(0, 1, st.ads); this.setWeapon(w.key); if (st.landV > 0) s.land.v -= Math.min(2.6, st.landV * 0.28);
    const H = this.h || (this.h = {}); H.rel = 0; H.shellPhase = 0; H.empty = 0; H.bolt = 0; H.trig = st.trig; H.magEmpty = st.mag <= 0; if (w.shells) { if (st.rel > 0) { const T = st.relN === 1 ? w.reloadIn : st.relN === 2 ? w.reload : w.reloadOut; H.shellPhase = st.relN; H.rel = clamp(1 - st.rel / T, 0, 1); } } else if (st.rel > 0) { H.empty = st.relN === 2; H.rel = clamp(1 - st.rel / (H.empty ? w.reloadE : w.reload), 0, 1); }
    if (w.bolt && st.bolt > 0 && !(st.rel > 0)) H.bolt = clamp(1 - st.bolt / w.bolt, 0.001, 1); this.fireT += dt; H.fire = !w.bolt && this.fireT < 0.09 ? this.fireT / 0.09 : 0; H.nade = st.nadeT > 0 ? Math.min(1, st.nadeT / 0.42) : st.nadeOut > 0 ? 1 + (1 - st.nadeOut / 0.38) : 0; const P = this.hold.eval(w.key, H);
    // posa base: fianco <-> mira
    const k = (a, b, r) => a + (b - a) * (1 - Math.exp(-dt * r)); this.sprintK = k(this.sprintK, st.sprint ? 1 : 0, 10); this.crK = k(this.crK, st.crouch, 9); this.airK = k(this.airK, st.ground ? 0 : 1, 8); this.slK = k(this.slK || 0, st.slide ? 1 : 0, 10); const S = R.sight, ax = -S[0], ay = -S[1], az = -R.eye - S[2], pos = this.pos, rot = this.rot; const hk = 1 - ads; pos.set(R.hip[0] * hk + ax * ads, R.hip[1] * hk + ay * ads, R.hip[2] * hk + az * ads); rot.set(R.rot[0] * hk, R.rot[1] * hk, R.rot[2] * hk);
    pos.y += -0.012 * Math.sin(ads * Math.PI); rot.z += -0.10 * Math.sin(ads * Math.PI) + 0.05 * this.crK * hk; pos.x -= 0.006 * this.crK * hk; pos.y += 0.008 * this.crK * hk;
    // camminata, corsa, respiro
    const sp = Math.min(1.5, st.speed / 4.5) * (st.ground && !st.slide ? 1 : 0); this.bob += dt * (st.sprint ? 10.6 : 8.4) * (0.35 + 0.65 * Math.min(1, sp)) * (sp > 0.05 ? 1 : 0); this.bobA = k(this.bobA || 0, sp, 8); const b = this.bob, am = this.bobA * (1 - 0.90 * ads), sk = this.sprintK * hk; pos.x += Math.cos(b) * 0.0075 * am * (1 + sk * 1.6); pos.y += -Math.abs(Math.sin(b)) * 0.0085 * am * (1 + sk) + 0.004 * am; rot.z += Math.cos(b) * 0.016 * am * (1 + sk * 1.2); rot.y += Math.cos(b) * 0.012 * am * (1 + sk * 2); rot.x += Math.sin(b * 2) * 0.007 * am * (1 + sk * 1.5);
    const br = Math.sin(this.t * 1.55), b2 = Math.sin(this.t * 0.93 + 1); pos.y += br * 0.0016 * (1 - 0.75 * ads); rot.x += br * 0.0032 * (1 - 0.8 * ads); rot.z += b2 * 0.005 * (1 - 0.8 * ads);
    if (sk > 0.001) { const pis = R.cls === 'pistol'; pos.x += (pis ? -0.035 : -0.012) * sk; pos.y += (pis ? -0.045 : -0.022) * sk; pos.z += (pis ? 0.045 : 0.012) * sk; rot.x += (pis ? 0.55 : 0.16) * sk; rot.y += (pis ? 0.15 : 0.66) * sk; rot.z += (pis ? 0.10 : 0.34) * sk; if (w.key === 'ksr29') { pos.x += 0.035 * sk; pos.y -= 0.055 * sk; pos.z -= 0.04 * sk; } }
    if (this.slK > 0.001) { pos.y += -0.02 * this.slK; rot.z += 0.30 * this.slK * hk; pos.x -= 0.02 * this.slK * hk; } pos.y += 0.012 * this.airK * hk; rot.x += -0.05 * this.airK * hk;
    // inerzia della visuale
    const sl = 1 - 0.72 * ads; s.sx.step(dt, clamp(-st.dyaw * 0.055, -0.055, 0.055) * sl); s.sy.step(dt, clamp(-st.dpitch * 0.05, -0.045, 0.045) * sl); pos.x += s.sx.x * 0.35; pos.y += s.sy.x * 0.30; rot.y -= s.sx.x * 0.9; rot.x += -s.sy.x * 0.9; rot.z += s.sx.x * 1.6; const ld = s.land.step(dt); pos.y += ld * 0.09; rot.x += ld * 0.22;
    // rinculo a molla
    pos.z += s.kz.step(dt) * 1.0; rot.x += s.kp.step(dt); rot.y += s.ky.step(dt) * 0.6; rot.z += s.kr.step(dt); pos.y += s.kp.x * 0.05 * hk;
    // estrazione / cambio / scavalcamento
    const eq = st.sw > 0 ? 1 - st.sw / 0.24 : st.eq > 0 ? st.eq / w.equip : 0, eo = st.sw > 0 ? sm(0, 1, eq) : sm(0, 1, eq); pos.y -= 0.24 * eo; pos.x += 0.05 * eo; rot.x += (st.sw > 0 ? 0.55 : -0.75) * eo; rot.z += 0.45 * eo; rot.y -= 0.35 * eo; this.mnK = k(this.mnK || 0, st.mantle ? 1 : 0, 14); pos.y -= 0.16 * this.mnK; rot.x += 0.5 * this.mnK; rot.z -= 0.4 * this.mnK;
    // composizione: offset della posa procedurale attorno al centro dell'arma
    pos.x += P.off.x; pos.y += P.off.y; pos.z += P.off.z; _e.copy(rot); _q.setFromEuler(_e); _e.set(P.rot.x, P.rot.y, P.rot.z, 'YXZ'); _q2.setFromEuler(_e); _q.multiply(_q2);
    this.root.position.copy(cam.position); this.root.quaternion.copy(cam.quaternion); this.wg.position.copy(pos); this.wg.quaternion.copy(_q); this.root.updateMatrixWorld(true); if (this.cur) this.cur.apply(P);
    // braccia
    this.armRoot.rotation.set(0, Math.PI, 0); const sh = this.sh; this.armRoot.position.set(sh.x + pos.x * 0.25, -sh.y - 0.235 + pos.y * 0.30, sh.z + 0.10 + pos.z * 0.12); this.armRoot.updateMatrixWorld(true); const WM = this.wg.matrixWorld; _m.multiplyMatrices(WM, P.R); _pole.copy(PR).applyQuaternion(cam.quaternion); this.rig.arm('R', _m, _pole, 1, 1); _m.multiplyMatrices(WM, P.L); _pole.copy(PL).applyQuaternion(cam.quaternion); this.rig.arm('L', _m, _pole, 1, 1); this.rig.fingers('R', P.rp); this.rig.fingers('L', P.lp);
    // oggetti in mano: granata, cartuccia
    const N = this.nade; N.g.visible = !!P.nade && this.vis; if (P.nade) { this.handItem('L', N.g, 0.085, 0.062, -0.005, 1.4); if (N.p.pin) N.p.pin.o.visible = !!P.pin; } if (this.cur && this.cur.p.shell) { const so = this.cur.p.shell.o; so.visible = !!P.shell; if (P.shell) { _m.copy(WM).invert().multiply(this.handM('L', 0.115, 0.045, -0.012)); so.position.setFromMatrixPosition(_m); so.quaternion.set(0, 0, 0, 1); so.rotation.x = 0.35 * (1 - (P.shellK || 0)); } }
    const hide = st.scoped; this.root.visible = this.vis && !hide; if (this.lens && w.key === 'm4a1') this.eyeL.copy(cam.position).applyMatrix4(_m.copy(WM).invert()); _v.fromArray(R.muzzle); this.muzzle.copy(_v).applyMatrix4(WM); _v.fromArray(R.eject); this.eject.copy(_v).applyMatrix4(WM); this.camKick.multiplyScalar(Math.exp(-dt * 16));
  }
  handM(side, x, y, z) { const H = this.rig.b[side + ' Hand']; H.updateWorldMatrix(true, false); return _m2.copy(H.matrixWorld).multiply(new M4().makeTranslation(x, y, z)); }
  handItem(side, o, x, y, z, rz) { const M = this.handM(side, x, y, z); _m.copy(this.root.matrixWorld).invert().multiply(M); _m.decompose(o.position, o.quaternion, _v); o.quaternion.multiply(_q.setFromAxisAngle(_v.set(0, 0, 1), rz)); }
  /** posizione della bocca corretta dalla FOV dell'arma a quella del mondo */
  toWorld(v, out, cam, vmCam) { _v.copy(v).sub(cam.position).applyQuaternion(_q.copy(cam.quaternion).invert()); const k = Math.tan(cam.fov * Math.PI / 360) / Math.tan(vmCam.fov * Math.PI / 360); _v.x *= k; _v.y *= k; return out.copy(_v).applyQuaternion(cam.quaternion).add(cam.position); }
}
