import { DT } from './constants.js';
import { NADE } from './weapons.js';
/** Fisica deterministica della granata: rimbalzi sul mondo. n = {x,y,z,vx,vy,vz,rest,bounce} */
export function stepNade(n, world, onBounce) {
  if (n.rest) return; n.vy -= 14 * DT; let left = DT;
  for (let i = 0; i < 3 && left > 1e-5; i++) {
    const sp = Math.sqrt(n.vx * n.vx + n.vy * n.vy + n.vz * n.vz); if (sp < 1e-4) break; const dx = n.vx / sp, dy = n.vy / sp, dz = n.vz / sp, dist = sp * left;
    const t = world.ray(n.x, n.y, n.z, dx, dy, dz, dist + NADE.r, 3);
    if (t < 0) { n.x += dx * dist; n.y += dy * dist; n.z += dz * dist; break; }
    const H = world.hit, mv = Math.max(0, t - NADE.r); n.x += dx * mv; n.y += dy * mv; n.z += dz * mv; left -= mv / sp;
    const vn = n.vx * H.nx + n.vy * H.ny + n.vz * H.nz; if (vn >= 0) { n.x += H.nx * 0.01; n.y += H.ny * 0.01; n.z += H.nz * 0.01; continue; }
    const e = 0.42, f = H.ny > 0.7 ? 0.74 : 0.86; n.vx = (n.vx - H.nx * vn) * f - H.nx * vn * e; n.vy = (n.vy - H.ny * vn) * f - H.ny * vn * e; n.vz = (n.vz - H.nz * vn) * f - H.nz * vn * e;
    n.x += H.nx * 0.004; n.y += H.ny * 0.004; n.z += H.nz * 0.004; if (onBounce && vn < -1) onBounce(-vn, H.m);
    if (H.ny > 0.7 && Math.abs(vn) < 0.9 && n.vx * n.vx + n.vz * n.vz < 0.35) { n.rest = 1; n.vx = n.vy = n.vz = 0; break; }
  }
}
export function throwNade(s, eye, held) {
  const c = Math.cos(s.pitch), fx = -Math.sin(s.yaw) * c, fy = Math.sin(s.pitch), fz = -Math.cos(s.yaw) * c, rx = Math.cos(s.yaw), rz = -Math.sin(s.yaw);
  return { x: s.x + fx * 0.35 + rx * 0.16, y: s.y + eye + fy * 0.35 - 0.04, z: s.z + fz * 0.35 + rz * 0.16, vx: fx * NADE.speed + s.vx * 0.6, vy: fy * NADE.speed + NADE.up + Math.max(0, s.vy) * 0.5, vz: fz * NADE.speed + s.vz * 0.6, rest: 0 };
}
