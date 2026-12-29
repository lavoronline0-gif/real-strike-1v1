export const clamp = (v, a, b) => (v < a ? a : v > b ? b : v);
export const lerp = (a, b, t) => a + (b - a) * t;
export const TAU = Math.PI * 2;
export function wrapAngle(a) { a = a % TAU; if (a > Math.PI) a -= TAU; else if (a < -Math.PI) a += TAU; return a; }
export function lerpAngle(a, b, t) { return a + wrapAngle(b - a) * t; }
export function approach(v, target, step) { return v < target ? Math.min(target, v + step) : Math.max(target, v - step); }
export function hash32(a, b = 0) {
  let h = (a | 0) ^ Math.imul((b | 0) + 0x9e3779b9, 0x85ebca6b);
  h = Math.imul(h ^ (h >>> 16), 0x7feb352d); h = Math.imul(h ^ (h >>> 15), 0x297a2d39); return (h ^ (h >>> 16)) >>> 0;
}
export class Rng {
  constructor(seed = 1) { this.s = seed >>> 0 || 1; }
  next() { let t = (this.s = (this.s + 0x6d2b79f5) >>> 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }
  range(a, b) { return a + (b - a) * this.next(); }
}
// yaw 0 guarda verso -Z, yaw positivo ruota a sinistra (convenzione three.js)
export function dirFromAngles(yaw, pitch, out) {
  const c = Math.cos(pitch); out.x = -Math.sin(yaw) * c; out.y = Math.sin(pitch); out.z = -Math.cos(yaw) * c; return out;
}
