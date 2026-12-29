// Dati di impugnatura e animazioni procedurali per ogni arma (spazio arma: -Z avanti, +Y alto, +X destra; origine sull'impugnatura).
// Le animazioni sono funzioni del progresso della simulazione: restano sempre sincronizzate con il server.
import * as THREE from 'three';
import { Rig, mixPose, POSES } from './rig.js';
const V3 = THREE.Vector3, Q = THREE.Quaternion, M4 = THREE.Matrix4, E = THREE.Euler;
const h = (p, f, n) => ({ p, f, n });
// rh/lh: punto del palmo, direzione dita, normale del palmo. sight: linea di mira. hip: posizione dell'arma rispetto alla camera.
export const WR = {
  m4a1: { rh: h([0.016, 0.016, 0.002], [-0.04, -0.30, -1], [-1, -0.05, 0.08]), lh: h([-0.010, 0.066, -0.300], [0.80, 0.22, -0.60], [0.10, 1, 0.10]), lp: 'fore', muzzle: [0, 0.095, -0.625], eject: [0.024, 0.100, -0.115], sight: [0, 0.1655, 0], eye: 0.115, hip: [0.084, -0.148, -0.290], rot: [0.0, 0.03, 0], magOut: [0, -0.17, 0.035], magG: h([-0.006, -0.055, -0.135], [0.55, 0.62, -0.32], [0.90, 0.05, -0.10]), charge: { part: 'charge', d: [0, 0, 0.075], g: h([-0.012, 0.118, 0.040], [0.75, -0.25, -0.5], [0.1, -0.9, -0.3]) }, bolt: { part: 'bolt', d: [0, 0, 0.06] }, cls: 'rifle', snd: 'ar' },
  ak47: { rh: h([0.016, 0.006, -0.010], [-0.04, -0.30, -1], [-1, -0.05, 0.08]), lh: h([-0.010, 0.062, -0.350], [0.80, 0.22, -0.60], [0.10, 1, 0.10]), lp: 'fore', muzzle: [0, 0.092, -0.630], eject: [0.022, 0.112, -0.200], sight: [0, 0.1435, -0.17], eye: 0.34, hip: [0.086, -0.146, -0.250], rot: [0, 0.035, 0], magOut: [0, -0.17, -0.05], magG: h([-0.008, -0.060, -0.215], [0.55, 0.62, -0.32], [0.90, 0.05, -0.10]), rock: 0.5, charge: { part: 'bolt', d: [0, 0, 0.085], g: h([0.040, 0.105, -0.200], [0.25, 0.75, -0.55], [-0.85, 0.2, 0.35]) }, bolt: { part: 'bolt', d: [0, 0, 0.085] }, cls: 'rifle', snd: 'ak' },
  sr762: { rh: h([0.016, -0.010, 0.016], [-0.06, -0.48, -0.9], [-1, -0.1, 0.1]), lh: h([-0.010, 0.020, -0.330], [0.80, 0.22, -0.60], [0.10, 1, 0.10]), lp: 'fore', muzzle: [0, 0.057, -0.945], eject: [0.018, 0.062, -0.13], sight: [-0.0005, 0.0859, -0.10], eye: 0.10, hip: [0.092, -0.118, -0.300], rot: [0, 0.035, 0], magOut: [0, -0.15, 0.02], magG: h([-0.004, -0.045, -0.13], [0.55, 0.62, -0.32], [0.90, 0.05, -0.10]), charge: null, boltA: { part: 'bolt', d: [0, 0, 0.088], rot: 1.15, g: h([0.052, 0.052, -0.122], [-0.35, 0.15, -0.9], [-0.55, -0.8, 0.1]) }, cls: 'rifle', snd: 'sniper' },
  ksr29: { rh: h([0.016, 0.000, 0.000], [-0.04, -0.30, -1], [-1, -0.05, 0.08]), lh: h([-0.010, 0.030, -0.400], [0.80, 0.22, -0.60], [0.10, 1, 0.10]), lp: 'wide', muzzle: [0, 0.083, -0.995], eject: [0.026, 0.09, -0.16], sight: [0, 0.2274, 0.10], eye: 0.13, hip: [0.115, -0.225, -0.360], rot: [0, 0.035, 0], magOut: [0, -0.17, 0.02], magG: h([-0.008, -0.030, -0.185], [0.55, 0.62, -0.32], [0.90, 0.05, -0.10]), charge: { part: null, d: [0, 0, 0.07], g: h([-0.03, 0.095, -0.18], [0.55, 0.45, -0.5], [0.8, 0.1, 0.1]) }, cls: 'rifle', snd: 'heavy' },
  m870: { rh: h([0.016, 0.000, 0.000], [-0.04, -0.34, -1], [-1, -0.05, 0.08]), lh: h([-0.010, 0.022, -0.392], [0.80, 0.22, -0.60], [0.10, 1, 0.10]), lp: 'fore', muzzle: [0, 0.0665, -0.705], eject: [0.022, 0.062, -0.145], sight: [0, 0.0985, -0.05], eye: 0.24, hip: [0.088, -0.128, -0.250], rot: [0, 0.03, 0], port: h([-0.004, 0.000, -0.140], [0.35, 0.75, -0.75], [0.35, 0.85, -0.1]), pump: { part: 'pump', d: [0, 0, 0.095] }, bolt: { part: 'bolt', d: [0, 0, 0.07] }, cls: 'shotgun', snd: 'shotgun' },
  p9: { rh: h([0.012, 0.012, 0.020], [-0.10, -0.22, -1], [-1, -0.05, 0.10]), lh: h([-0.020, -0.002, -0.004], [0.50, -0.18, -0.85], [0.92, 0.02, 0.30]), lp: 'wide', muzzle: [0, 0.062, -0.176], eject: [0.012, 0.075, -0.05], sight: [0, 0.0815, 0.03], eye: 0.40, hip: [0.070, -0.104, -0.345], rot: [0, 0.03, 0], magOut: [0, -0.13, 0.035], magG: h([-0.004, -0.085, 0.022], [0.45, 0.75, -0.4], [0.55, 0.55, 0.0]), charge: { part: 'slide', d: [0, 0, 0.034], g: h([-0.012, 0.082, 0.020], [0.78, -0.12, -0.5], [0.15, -0.95, 0.0]) }, bolt: { part: 'slide', d: [0, 0, 0.034], lock: 1 }, cls: 'pistol', snd: 'p9' },
  m1911: { rh: h([0.012, 0.014, 0.018], [-0.10, -0.24, -1], [-1, -0.05, 0.10]), lh: h([-0.020, 0.000, -0.006], [0.50, -0.18, -0.85], [0.92, 0.02, 0.30]), lp: 'wide', muzzle: [0, 0.074, -0.175], eject: [0.012, 0.085, -0.05], sight: [0, 0.092, 0.03], eye: 0.40, hip: [0.070, -0.106, -0.345], rot: [0, 0.03, 0], magOut: [0, -0.13, 0.035], magG: h([-0.004, -0.095, 0.030], [0.45, 0.75, -0.4], [0.55, 0.55, 0.0]), charge: { part: 'slide', d: [0, 0, 0.038], g: h([-0.012, 0.092, 0.020], [0.78, -0.12, -0.5], [0.15, -0.95, 0.0]) }, bolt: { part: 'slide', d: [0, 0, 0.038], lock: 1 }, cls: 'pistol', snd: 'm1911' },
};
const _p = new V3(), _f = new V3(), _n = new V3(), _p2 = new V3(), _f2 = new V3(), _n2 = new V3(), _m = new M4(), _m2 = new M4(), _e = new E(), _q = new Q(), _q2 = new Q();
export const sm = (a, b, x) => { x = Math.min(1, Math.max(0, (x - a) / (b - a))); return x * x * (3 - 2 * x); };
export const bump = (a, b, c, d, x) => sm(a, b, x) * (1 - sm(c, d, x));
/** interpolazione su chiavi [t, ...valori] con easing */
export function keys(K, t, out) { let i = 0; while (i < K.length - 1 && t > K[i + 1][0]) i++; const a = K[i], b = K[Math.min(i + 1, K.length - 1)], u = a === b ? 0 : sm(a[0], b[0], t); for (let j = 1; j < a.length; j++) out[j - 1] = a[j] + (b[j] - a[j]) * u; return out; }

/** Stato visivo di un'arma impugnata: calcola offset dell'arma, bersagli delle mani e parti mobili. */
export class HoldPose {
  constructor() { this.off = new V3(); this.rot = new E(); this.R = new M4(); this.L = new M4(); this.rp = mixPose('trig', 'trig', 0); this.lp = mixPose('fore', 'fore', 0); this.parts = {}; this.mag = 1; this.magHand = 0; this.shell = 0; this.nade = 0; this.lk = 1; this.o = [0, 0, 0, 0, 0, 0]; }
  hand(H, out) { _p.fromArray(H.p); _f.fromArray(H.f); _n.fromArray(H.n); return Rig.handMatrix(_p, _f, _n, out); }
  mix(A, B, k, out) { _p.fromArray(A.p).lerp(_p2.fromArray(B.p), k); _f.fromArray(A.f).normalize().lerp(_f2.fromArray(B.f).normalize(), k); _n.fromArray(A.n).normalize().lerp(_n2.fromArray(B.n).normalize(), k); return Rig.handMatrix(_p, _f, _n, out); }
  /** key arma, s = {rel (0..1 progresso), empty, bolt (0..1), shellPhase, fire (0..1 ciclo otturatore), trig, magEmpty} */
  eval(key, s) {
    const w = WR[key], o = this.o; o.fill(0); this.mag = 1; this.magHand = 0; this.shell = 0; const parts = this.parts; for (const k in parts) { parts[k][0] = parts[k][1] = parts[k][2] = 0; parts[k][3] = 0; } const part = (n) => parts[n] || (parts[n] = [0, 0, 0, 0]);
    this.hand(w.rh, this.R); this.hand(w.lh, this.L); mixPose('trig', 'fire', s.trig || 0, this.rp); mixPose(w.lp, w.lp, 0, this.lp); const back = (P, k) => { const d = part(P.part); d[0] += P.d[0] * k; d[1] += P.d[1] * k; d[2] += P.d[2] * k; };
    if (w.bolt && s.fire > 0) back(w.bolt, Math.sin(Math.PI * Math.min(1, s.fire)) * 1); else if (w.bolt && w.bolt.lock && s.magEmpty && !(s.rel > 0.72)) back(w.bolt, 0.92);
    const down = h([-0.10, -0.42, 0.10], [0.3, 0.6, -0.7], [0.8, 0.4, 0.1]);
    if (s.bolt > 0 && w.boltA) { // otturatore manuale: alza, arretra, avanza, abbassa
      const b = s.bolt, A = w.boltA, lift = bump(0.20, 0.32, 0.76, 0.88, b), pull = bump(0.32, 0.50, 0.56, 0.74, b), go = bump(0.02, 0.20, 0.86, 1.0, b); const d = part(A.part); d[2] += A.d[2] * pull; d[3] = -A.rot * lift; const g = { p: [A.g.p[0] - 0.012 * lift, A.g.p[1] + 0.045 * lift, A.g.p[2] + A.d[2] * pull], f: A.g.f, n: A.g.n }; this.mix(w.rh, g, go, this.R); mixPose('trig', 'pinch', go, this.rp); o[0] = -0.012 * go; o[1] = -0.012 * go; o[3] = 0.05 * go + 0.04 * pull; o[5] = 0.16 * go;
    }
    if (s.bolt > 0 && w.pump) { const b = s.bolt, k = bump(0.12, 0.42, 0.48, 0.80, b), P = w.pump; back(P, k); if (w.bolt) back(w.bolt, k); const g = { p: [w.lh.p[0], w.lh.p[1], w.lh.p[2] + P.d[2] * k], f: w.lh.f, n: w.lh.n }; this.hand(g, this.L); o[3] = 0.075 * k; o[1] = -0.012 * k; o[2] = 0.018 * k; o[5] = 0.05 * k; }
    if (w.port && s.shellPhase) { // ricarica a cartucce: 1 = entra, 2 = cartuccia, 3 = esce
      const ph = s.shellPhase, t = s.rel, K = ph === 1 ? sm(0, 1, t) : ph === 3 ? 1 - sm(0, 1, t) : 1; o[0] = -0.045 * K; o[1] = 0.030 * K; o[2] = 0.02 * K; o[3] = 0.28 * K; o[4] = 0.10 * K; o[5] = -0.42 * K;
      const lo = h([-0.03, -0.16, -0.04], [0.35, 0.75, -0.6], [0.5, 0.8, 0]), at = w.port; if (ph === 2) { const up = bump(0.10, 0.52, 0.66, 0.98, t); this.mix(lo, at, up, this.L); this.shell = t < 0.62 ? 1 : 0; this.shellK = up; o[3] += 0.02 * bump(0.5, 0.58, 0.6, 0.75, t); } else if (ph === 1) this.mix(w.lh, lo, K, this.L); else this.mix(w.lh, lo, K, this.L); mixPose(w.lp, 'pinch', K, this.lp);
    } else if (s.rel > 0 && w.magG) {
      const t = s.rel, em = s.empty, sc = em ? 0.78 : 1, T = t / sc, pis = w.cls === 'pistol'; const tilt = bump(0.02, 0.20, em ? 0.90 : 0.84, 1.0, t);
      if (pis) { const lw = em ? sm(0.58, 0.70, t) : 0; o[0] = (-0.050 + 0.030 * lw) * tilt; o[1] = (0.088 - 0.074 * lw) * tilt; o[2] = (0.035 - 0.105 * lw) * tilt; o[3] = (0.34 - 0.20 * lw) * tilt; o[4] = (0.30 - 0.18 * lw) * tilt; o[5] = (-0.36 + 0.10 * lw) * tilt; } else { o[0] = -0.030 * tilt; o[1] = 0.035 * tilt; o[2] = 0.025 * tilt; o[3] = 0.20 * tilt; o[4] = 0.16 * tilt; o[5] = -0.50 * tilt; }
      const jerk = bump(0.60, 0.645, 0.66, 0.76, T); o[1] += 0.022 * jerk; o[3] += 0.05 * jerk; const pullj = bump(0.20, 0.25, 0.27, 0.36, T); o[1] -= 0.014 * pullj; o[5] += 0.05 * pullj;
      const out = sm(0.20, 0.36, T), inn = sm(0.44, 0.635, T), mo = w.magOut, k = T < 0.42 ? out : 1 - inn; const M = part('mag'); // caricatore lungo la corsa di estrazione
      const far = Math.max(0, k - 0.45) / 0.55, near = Math.min(1, k / 0.45); M[0] = mo[0] * near - 0.10 * far; M[1] = mo[1] * near - 0.30 * far; M[2] = mo[2] * near + 0.12 * far; M[3] = (w.rock || 0.12) * near + 0.5 * far; this.mag = pis && T > 0.16 && T < 0.42 ? (T < 0.36 ? 2 : 0) : T > 0.385 && T < 0.43 ? 0 : 1; // 2 = caduta libera
      if (pis && T < 0.42) { const fall = sm(0.14, 0.36, T); M[0] = 0; M[1] = -0.55 * fall * fall; M[2] = 0.10 * fall; M[3] = 0.2 * fall; }
      const G = w.magG, onMag = { p: [G.p[0] + M[0], G.p[1] + M[1], G.p[2] + M[2]], f: G.f, n: G.n };
      if (T < (pis ? 0.42 : 0.18)) { const kk = pis ? sm(0.05, 0.34, T) : sm(0.02, 0.17, T); this.mix(w.lh, pis ? { p: [G.p[0] - 0.10, G.p[1] - 0.36, G.p[2] + 0.12], f: G.f, n: G.n } : G, kk, this.L); mixPose(w.lp, 'mag', kk, this.lp); }
      else if (T < 0.68) { this.hand(onMag, this.L); mixPose('mag', 'mag', 0, this.lp); }
      else if (em && w.charge) { const c = t, C = w.charge, to = sm(0.55, 0.68, c), pull = bump(0.70, 0.78, 0.79, 0.835, c), ret = sm(0.85, 0.99, c); const g = { p: [C.g.p[0], C.g.p[1], C.g.p[2] + C.d[2] * pull], f: C.g.f, n: C.g.n }; if (ret <= 0) this.mix(G, g, to, this.L); else this.mix(g, w.lh, ret, this.L); mixPose('mag', 'pinch', to * (1 - ret), this.lp); if (C.part) { if (w.bolt && w.bolt.lock) { part(C.part)[2] = 0; back(C, c < 0.70 ? 0.92 : Math.max(pull, c < 0.79 ? 0.92 : 0)); } else back(C, pull); if (w.bolt && w.bolt.part !== C.part) back(w.bolt, pull); } o[5] += 0.12 * bump(0.6, 0.7, 0.84, 0.95, c); o[1] -= 0.01 * pull; o[2] += 0.012 * pull; }
      else { const kk = sm(0.70, 0.97, T); this.mix(G, w.lh, kk, this.L); mixPose('mag', w.lp, kk, this.lp); if (em && w.boltA) { const b = Math.min(1, Math.max(0, (t - 0.62) / 0.36)); const A = w.boltA, lift = bump(0.18, 0.32, 0.74, 0.88, b), pull = bump(0.32, 0.50, 0.56, 0.72, b), go = bump(0.0, 0.18, 0.86, 1, b), d = part(A.part); d[2] += A.d[2] * pull; d[3] = -A.rot * lift; this.mix(w.rh, { p: [A.g.p[0] - 0.012 * lift, A.g.p[1] + 0.045 * lift, A.g.p[2] + A.d[2] * pull], f: A.g.f, n: A.g.n }, go, this.R); mixPose('trig', 'pinch', go, this.rp); } }
    }
    if (s.nade > 0) { // granata nella mano sinistra: 0..1 carica, 1..2 lancio
      const t = s.nade, a = sm(0, 0.55, t), th = sm(1.0, 1.38, t), bk = sm(1.45, 2, t); o[0] += 0.10 * a * (1 - bk); o[1] -= 0.13 * a * (1 - bk); o[3] -= 0.25 * a * (1 - bk); o[5] -= 0.35 * a * (1 - bk);
      this.nadeH = h([-0.25 + 0.15 * th, 0.17 + 0.05 * a - 0.05 * th, -0.19 + 0.07 * a - 0.34 * th], [0.18, 0.90 - 0.9 * th, -0.25 - 0.7 * th], [0.85, 0.0 - 0.5 * th, -0.5]); this.mix(w.lh, this.nadeH, a * (1 - bk), this.L); mixPose(w.lp, t > 1.18 ? 'open' : 'nade', a * (1 - bk), this.lp); this.nade = t < 1.2 && t > 0.12 ? 1 : 0; this.pin = t > 0.55 ? 0 : 1;
    } else this.nade = 0;
    this.off.set(o[0], o[1], o[2]); this.rot.set(o[3], o[4], o[5]); return this;
  }
}

/** modello dell'arma: nodi per le parti mobili */
export class WeaponModel {
  constructor(key, gltf, matFor) {
    this.key = key; this.g = new THREE.Group(); this.p = {}; this.meshes = [];
    for (const c of gltf.scene.children) c.traverse((o) => { if (!o.isMesh) return; }); const src = gltf.scene.clone(true); src.updateMatrixWorld(true); const ch = [...src.children]; for (const c of ch) { this.g.add(c); this.p[c.name.replace(/[._]?\d+$/, '') || c.name] = { o: c, p0: c.position.clone(), q0: c.quaternion.clone() }; c.traverse((o) => { if (o.isMesh) { o.material = matFor(o.material.name); o.frustumCulled = false; this.meshes.push(o); } }); }
  }
  /** applica le parti mobili di una HoldPose */
  apply(pose) {
    for (const n in this.p) { const P = this.p[n], d = pose.parts[n]; if (d) { P.o.position.set(P.p0.x + d[0], P.p0.y + d[1], P.p0.z + d[2]); if (d[3]) { _q.setFromAxisAngle(n === 'mag' ? _p.set(1, 0, 0) : _p.set(0, 0, 1), d[3]); P.o.quaternion.copy(P.q0).multiply(_q); } else P.o.quaternion.copy(P.q0); } else if (P.moved !== 0) { P.o.position.copy(P.p0); P.o.quaternion.copy(P.q0); } }
    if (this.p.boltb && this.p.bolt) { const a = pose.parts.bolt; if (a) this.p.boltb.o.position.z = this.p.boltb.p0.z + a[2]; } if (this.p.mag) this.p.mag.o.visible = pose.mag !== 0; if (this.p.shell) this.p.shell.o.visible = false; if (this.p.trigger) this.p.trigger.o.rotation.x = 0;
  }
}
/** lente collimata: il punto resta sulla linea di tiro anche se l'occhio o l'arma si spostano */
export function lensMat(U, eye, vm) {
  return new THREE.ShaderMaterial({ transparent: true, depthWrite: false, premultipliedAlpha: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneMinusSrcAlphaFactor, uniforms: { uVMProj: U.uVMProj, uExp: U.uExp, uEye: { value: eye }, uOn: { value: 1 } },
    vertexShader: `uniform mat4 uVMProj; varying vec3 vL; void main(){ vL=position; vec4 mv=modelViewMatrix*vec4(position,1.); gl_Position=${vm ? 'uVMProj*mv; gl_Position.z=gl_Position.z*.04-gl_Position.w*.96' : 'projectionMatrix*mv'}; }`,
    fragmentShader: `precision highp float; varying vec3 vL; uniform vec3 uEye; uniform float uOn; void main(){ vec3 d=vL-uEye; vec2 a=d.xy/max(-d.z,.001); float r=length(a),w=fwidth(r),k=smoothstep(.0046+w,.0046-w,r); vec2 q=(vL.xy-vec2(0.,.1655))/.0178; float e=dot(q,q); vec3 c=vec3(.05,.10,.13)*(.10+.5*pow(e,4.))+vec3(11.,.42,.16)*k*uOn+vec3(1.1,.05,.02)*exp(-r*r*14000.)*uOn; gl_FragColor=vec4(c,.10+.22*pow(e,4.)+k); }` });
}
export { POSES };
