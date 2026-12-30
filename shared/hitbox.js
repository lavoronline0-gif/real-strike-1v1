// Hitbox analitiche (testa, busto, gambe) + raggio del proiettile. Stesse formule su server e client.
import { bodyHeight } from './movement.js';
export const PART = { NONE: 0, HEAD: 1, TORSO: 2, LEGS: 3 };
export const HB = { headR: 0.145, torsoR: 0.235, legR: 0.20 };
/** Volumi per postura, misurati sul soldato disegnato: hf/tf/lf = avanzamento di testa, busto e gambe; il resto sono quote da terra. */
export function pose(p, o = _P) {
  const sl = p.slideT > 0, h = sl ? 0.80 : bodyHeight(p), run = !sl && p.sprint > 0; o.h = h;
  if (sl) { o.hy = 0.64; o.hf = -0.10; o.t0 = 0.26; o.t1 = 0.40; o.tf = -0.20; o.l0 = 0.16; o.l1 = 0.22; o.lf = 0.22; }
  else { o.hy = h * 0.915; o.hf = run ? 0.14 : 0; o.t0 = h * 0.55; o.t1 = h * 0.74; o.tf = run ? 0.06 : -0.05; o.l0 = 0.16; o.l1 = h * 0.46; o.lf = 0; }
  return o;
}
const _P = { h: 0, hy: 0, hf: 0, t0: 0, t1: 0, tf: 0, l0: 0, l1: 0, lf: 0 };
/** quota del petto: dove mirano i bot e l'aiuto alla mira */
export const chestY = (p) => (p.slideT > 0 ? 0.42 : bodyHeight(p) * 0.68);
/** p: {x,y,z,yaw,crouch,slideT,sprint} -> {t, part} oppure t=-1 */
export function rayPlayer(p, ox, oy, oz, dx, dy, dz, max, out) {
  const P = pose(p), h = P.h, fx = -Math.sin(p.yaw), fz = -Math.cos(p.yaw); out.t = -1; out.part = 0; let best = max;
  const cx = p.x, cz = p.z; // scarto con cilindro generoso
  const ex = cx - ox, ez = cz - oz, along = ex * dx + ez * dz + (p.y + h * 0.5 - oy) * dy, qx = ox + dx * along - cx, qy = oy + dy * along - (p.y + h * 0.5), qz = oz + dz * along - cz;
  if (along < -1.2 || along > max + 1.2 || qx * qx + qy * qy + qz * qz > 1.45) return out;
  let t = raySphere(ox, oy, oz, dx, dy, dz, cx + fx * P.hf, p.y + P.hy, cz + fz * P.hf, HB.headR); if (t >= 0 && t < best) { best = t; out.t = t; out.part = PART.HEAD; }
  t = rayCapsuleY(ox, oy, oz, dx, dy, dz, cx + fx * P.tf, p.y + P.t0, p.y + P.t1, cz + fz * P.tf, HB.torsoR); if (t >= 0 && t < best) { best = t; out.t = t; out.part = PART.TORSO; }
  t = rayCapsuleY(ox, oy, oz, dx, dy, dz, cx + fx * P.lf, p.y + P.l0, p.y + P.l1, cz + fz * P.lf, HB.legR); if (t >= 0 && t < best) { best = t; out.t = t; out.part = PART.LEGS; }
  return out;
}
export function raySphere(ox, oy, oz, dx, dy, dz, cx, cy, cz, r) {
  const px = ox - cx, py = oy - cy, pz = oz - cz, b = px * dx + py * dy + pz * dz, c = px * px + py * py + pz * pz - r * r; if (c > 0 && b > 0) return -1; const D = b * b - c; if (D < 0) return -1; const t = -b - Math.sqrt(D); return t < 0 ? 0 : t;
}
export function rayCapsuleY(ox, oy, oz, dx, dy, dz, cx, y0, y1, cz, r) {
  const px = ox - cx, pz = oz - cz, a = dx * dx + dz * dz, b = px * dx + pz * dz, c = px * px + pz * pz - r * r; let best = -1;
  if (a > 1e-12) { const D = b * b - a * c; if (D >= 0) { const t = (-b - Math.sqrt(D)) / a, y = oy + dy * t; if (t >= 0 && y >= y0 && y <= y1) best = t; } }
  const s0 = raySphere(ox, oy, oz, dx, dy, dz, cx, y0, cz, r), s1 = raySphere(ox, oy, oz, dx, dy, dz, cx, y1, cz, r);
  if (s0 >= 0 && (best < 0 || s0 < best)) best = s0; if (s1 >= 0 && (best < 0 || s1 < best)) best = s1; return best;
}
