// Scheletro Biped: IK a due ossa per le braccia, pose delle dita, riproduzione delle clip. Usato sia in prima sia in terza persona.
// Assi locali: X = lungo l'osso, mano: +Y = direzione del palmo, dita e gomito piegano attorno a Z.
import * as THREE from 'three';
const V3 = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4;
const _a = new V3(), _b = new V3(), _c = new V3(), _d = new V3(), _x = new V3(), _y = new V3(), _z = new V3(), _q = new Q(), _q2 = new Q(), _q3 = new Q(), _m = new M4(), _m2 = new M4(), ZA = new V3(0, 0, 1), YA = new V3(0, 1, 0), XA = new V3(1, 0, 0);
export const PALM = { x: 0.082, y: 0.030, z: 0.0 }; // centro del palmo nello spazio della mano
const D = Math.PI / 180;
// curve [base, media, punta] in gradi per indice, medio, anulare, mignolo + pollice [z base, z media, z punta, y base, x base]
export const POSES = {
  relax: { f: [[14, 18, 10], [18, 22, 12], [22, 26, 14], [26, 28, 14]], t: [0, 8, 8, 0, 0] },
  open:  { f: [[4, 6, 4], [4, 6, 4], [6, 8, 4], [8, 10, 6]], t: [-14, 0, 0, 0, 0] },
  grip:  { f: [[26, 40, 22], [52, 68, 34], [56, 70, 36], [58, 70, 36]], t: [12, 24, 22, -12, 0] },
  trig:  { f: [[20, 52, 28], [52, 68, 34], [56, 70, 36], [58, 70, 36]], t: [12, 24, 22, -12, 0] },
  fire:  { f: [[24, 62, 38], [54, 70, 34], [58, 72, 36], [60, 72, 36]], t: [14, 26, 24, -12, 0] },
  fore:  { f: [[38, 44, 26], [42, 48, 28], [46, 50, 28], [50, 52, 28]], t: [6, 14, 12, -20, 0] },
  wide:  { f: [[26, 36, 24], [30, 40, 26], [34, 42, 26], [38, 44, 26]], t: [2, 12, 10, -24, 0] },
  mag:   { f: [[34, 46, 26], [40, 50, 28], [44, 52, 28], [48, 52, 28]], t: [10, 16, 12, -18, 0] },
  pinch: { f: [[46, 50, 26], [52, 56, 30], [60, 62, 34], [64, 64, 34]], t: [22, 26, 18, -10, 0] },
  fist:  { f: [[70, 82, 44], [72, 84, 44], [74, 84, 44], [76, 84, 44]], t: [26, 34, 26, -8, 0] },
  nade:  { f: [[34, 44, 28], [38, 48, 30], [42, 50, 30], [48, 52, 30]], t: [10, 22, 18, -16, 0] },
  flat:  { f: [[8, 12, 8], [8, 12, 8], [10, 14, 8], [12, 16, 10]], t: [6, 10, 8, 0, 0] },
};
export function mixPose(a, b, k, out) { const A = POSES[a], B = POSES[b]; out = out || { f: [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]], t: [0, 0, 0, 0, 0] }; for (let i = 0; i < 4; i++) for (let j = 0; j < 3; j++) out.f[i][j] = A.f[i][j] + (B.f[i][j] - A.f[i][j]) * k; for (let j = 0; j < 5; j++) out.t[j] = A.t[j] + (B.t[j] - A.t[j]) * k; return out; }

export class Rig {
  constructor(root) {
    this.root = root; this.b = {}; root.traverse((o) => { if (o.isBone) { const n = o.name.replace(/^Bip01_/, '').replace(/_/g, ' '); this.b[n] = o; o.userData.q0 = o.quaternion.clone(); o.userData.p0 = o.position.clone(); } });
    this.len = {}; for (const s of ['L', 'R']) this.len[s] = [this.b[s + ' Forearm'].position.length(), this.b[s + ' Hand'].position.length()];
    this.twist = 0.55;
  }
  rest() { for (const k in this.b) { const o = this.b[k]; o.quaternion.copy(o.userData.q0); o.position.copy(o.userData.p0); } }
  /** pose dita: side 'L'|'R', pose = {f,t} */
  fingers(side, P) {
    for (let i = 0; i < 4; i++) { const f = P.f[i]; for (let j = 0; j < 3; j++) { const o = this.b[`${side} Finger${i + 1}${j || ''}`]; _q.setFromAxisAngle(ZA, f[j] * D); o.quaternion.copy(o.userData.q0).multiply(_q); } }
    const t = P.t, s = side === 'R' ? 1 : -1; for (let j = 0; j < 3; j++) { const o = this.b[`${side} Finger0${j || ''}`]; o.quaternion.copy(o.userData.q0); if (!j) { _q.setFromAxisAngle(YA, t[3] * D * s); o.quaternion.multiply(_q); } _q.setFromAxisAngle(ZA, t[j] * D); o.quaternion.multiply(_q); }
  }
  /** matrice mondo della mano dato punto del palmo P, direzione dita f, normale del palmo n */
  static handMatrix(P, f, n, out) { _x.copy(f).normalize(); _y.copy(n).addScaledVector(_x, -_x.dot(n)).normalize(); _z.crossVectors(_x, _y); out.makeBasis(_x, _y, _z); _a.copy(P).addScaledVector(_x, -PALM.x).addScaledVector(_y, -PALM.y).addScaledVector(_z, -PALM.z); out.setPosition(_a); return out; }
  /** IK braccio: M = matrice mondo desiderata della mano, pole = direzione (mondo) verso cui punta il gomito. k = peso */
  arm(side, M, pole, k = 1, slide = 0) {
    const U = this.b[side + ' UpperArm'], F = this.b[side + ' Forearm'], H = this.b[side + ' Hand'], cl = U.parent; cl.updateWorldMatrix(true, false); _m.copy(cl.matrixWorld); _a.copy(U.userData.p0).applyMatrix4(_m); // spalla
    const sc = _x.setFromMatrixColumn(_m, 0).length(), a = this.len[side][0] * sc, b = this.len[side][1] * sc; _b.setFromMatrixPosition(M); _c.subVectors(_b, _a); let d = _c.length(); if (slide) { const mx = (a + b) * 0.955; if (d > mx || U.userData.slid) { U.userData.slid = d > mx; const o = Math.max(0, d - mx); _a.addScaledVector(_c, o / d); _c.multiplyScalar((d - o) / d); d -= o; U.position.copy(_a).applyMatrix4(_m2.copy(_m).invert()); } } _c.multiplyScalar(1 / Math.max(d, 1e-5)); d = Math.min(Math.max(d, Math.abs(a - b) + 0.01), (a + b) * 0.998);
    _d.copy(pole).addScaledVector(_c, -_c.dot(pole)); if (_d.lengthSq() < 1e-6) _d.set(0, -1, 0).addScaledVector(_c, _c.y); _d.normalize(); const x = (a * a - b * b + d * d) / (2 * d), y = Math.sqrt(Math.max(0, a * a - x * x));
    // osso superiore
    _x.copy(_c).multiplyScalar(x / a).addScaledVector(_d, y / a); _z.crossVectors(_c, _d).normalize(); _y.crossVectors(_z, _x); _m2.makeBasis(_x, _y, _z); _q.setFromRotationMatrix(_m2); cl.getWorldQuaternion(_q2); _q3.copy(_q2).invert().multiply(_q); if (k < 1) U.quaternion.slerp(_q3, k); else U.quaternion.copy(_q3); if (k < 1) { cl.updateWorldMatrix(false, false); U.updateWorldMatrix(false, false); U.getWorldQuaternion(_q); }
    // avambraccio con parte della torsione del polso
    const Ux = _a.addScaledVector(_x, a); _x.subVectors(_b, Ux).normalize(); _y.crossVectors(_z, _x).normalize(); _m2.makeBasis(_x, _y, _z); _q2.setFromRotationMatrix(_m2); _d.setFromMatrixColumn(M, 1).normalize(); const ty = _d.dot(_y), tz = _d.dot(_z); let ang = Math.atan2(tz, ty); if (ang > 2.7) ang = 2.7; else if (ang < -2.7) ang = -2.7;
    _q3.setFromAxisAngle(XA, ang * this.twist); _q2.multiply(_q3); _q3.copy(_q).invert().multiply(_q2); if (k < 1) F.quaternion.slerp(_q3, k); else F.quaternion.copy(_q3);
    if (k < 1) { U.updateWorldMatrix(false, false); F.updateWorldMatrix(false, false); F.getWorldQuaternion(_q2); } _q.setFromRotationMatrix(_m2.extractRotation(M)); _q3.copy(_q2).invert().multiply(_q); if (k < 1) H.quaternion.slerp(_q3, k); else H.quaternion.copy(_q3);
  }
}

// ---------- clip di animazione (quaternioni int16, locali) ----------
export class Clips {
  constructor(json) { this.fps = json.fps; this.c = {}; const dec = (s) => { const b = atob(s), u = new Uint8Array(b.length); for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; }; for (const k in json.clips) { const c = json.clips[k], o = { n: c.n, d: c.d, v: c.v, p: new Float32Array(dec(c.p)), b: {} }; for (const n in c.b) o.b[n.replace('Bip01 ', '')] = new Int16Array(dec(c.b[n])); this.c[k] = o; } }
  /** somma pesata su un accumulatore {q:{bone:Q}, p:V3, w} */
  sample(name, t, loop, acc, w) {
    const c = this.c[name]; if (!c || w <= 0) return; const N = c.n - 1; let f = (t / c.d) * N; if (loop) { f %= N; if (f < 0) f += N; } else f = Math.min(Math.max(f, 0), N - 1e-4); const i = Math.floor(f), u = f - i, k = 1 / 32767, tot = acc.w + w, r = w / tot;
    for (const n in c.b) { const a = c.b[n], o = i * 4; _q.set(a[o] * k, a[o + 1] * k, a[o + 2] * k, a[o + 3] * k); _q2.set(a[o + 4] * k, a[o + 5] * k, a[o + 6] * k, a[o + 7] * k); _q.slerp(_q2, u); const t2 = acc.q[n] || (acc.q[n] = new Q()); if (acc.w <= 0) t2.copy(_q); else t2.slerp(_q, r); }
    const o = i * 3; _a.set(c.p[o] + (c.p[o + 3] - c.p[o]) * u, c.p[o + 1] + (c.p[o + 4] - c.p[o + 1]) * u, c.p[o + 2] + (c.p[o + 5] - c.p[o + 2]) * u); if (acc.w <= 0) acc.p.copy(_a); else acc.p.lerp(_a, r); acc.w = tot;
  }
}
export const newAcc = () => ({ q: {}, p: new V3(), w: 0 });
export function applyAcc(rig, acc, filter) { for (const n in acc.q) { const b = rig.b[n]; if (b && (!filter || filter(n))) b.quaternion.copy(acc.q[n]); } }
