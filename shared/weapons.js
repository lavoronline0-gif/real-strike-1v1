// Definizione armi: statistiche, rinculo e tempi. I tempi pilotano anche le animazioni del client.
const D = Math.PI / 180;
export const W = {
  m4a1: { name: 'M4A1', cls: 'Fucile d’assalto', slot: 0, auto: true, rpm: 780, mag: 30, reserve: 150, dmg: 27, dmgMin: 18, near: 22, far: 60, head: 1.65, limb: 0.88, pellets: 1,
    hip: 2.3 * D, adsSp: 0.10 * D, move: 1.5 * D, bloom: 0.20 * D, bloomMax: 1.5 * D, kickP: 0.42 * D, kickY: 0.20 * D, kickMax: 5.2 * D, recover: 9, adsT: 0.22, reload: 2.15, reloadE: 2.75, equip: 0.55, mv: 0.97, zoom: 1.42, scope: 0, power: 62, control: 78, range: 66, mobility: 74 },
  ak47: { name: 'AK-47', cls: 'Fucile d’assalto', slot: 0, auto: true, rpm: 610, mag: 30, reserve: 120, dmg: 36, dmgMin: 24, near: 26, far: 68, head: 1.6, limb: 0.88, pellets: 1,
    hip: 2.7 * D, adsSp: 0.14 * D, move: 1.7 * D, bloom: 0.28 * D, bloomMax: 1.9 * D, kickP: 0.62 * D, kickY: 0.34 * D, kickMax: 6.6 * D, recover: 7.5, adsT: 0.26, reload: 2.45, reloadE: 3.1, equip: 0.62, mv: 0.94, zoom: 1.34, scope: 0, power: 78, control: 56, range: 72, mobility: 66 },
  sr762: { name: 'SR‑762', cls: 'Cecchino bolt‑action', slot: 0, auto: false, rpm: 48, mag: 5, reserve: 30, dmg: 96, dmgMin: 88, near: 40, far: 120, head: 2.4, limb: 0.86, pellets: 1, bolt: 1.05,
    hip: 5.5 * D, adsSp: 0.0, move: 3.2 * D, bloom: 0, bloomMax: 0, kickP: 2.6 * D, kickY: 0.7 * D, kickMax: 4 * D, recover: 6, adsT: 0.36, reload: 3.0, reloadE: 3.4, equip: 0.8, mv: 0.88, zoom: 4.2, scope: 1, power: 97, control: 38, range: 100, mobility: 42 },
  ksr29: { name: 'KSR‑29', cls: 'Cecchino semiautomatico', slot: 0, auto: false, rpm: 170, mag: 8, reserve: 32, dmg: 62, dmgMin: 54, near: 40, far: 120, head: 1.75, limb: 0.86, pellets: 1,
    hip: 5.2 * D, adsSp: 0.02 * D, move: 3.0 * D, bloom: 0.5 * D, bloomMax: 1.2 * D, kickP: 1.9 * D, kickY: 0.8 * D, kickMax: 5 * D, recover: 6.5, adsT: 0.34, reload: 2.9, reloadE: 3.5, equip: 0.8, mv: 0.87, zoom: 3.4, scope: 1, power: 84, control: 45, range: 92, mobility: 40 },
  m870: { name: 'M870', cls: 'Shotgun a pompa', slot: 0, auto: false, rpm: 78, mag: 6, reserve: 30, dmg: 15.5, dmgMin: 3.5, near: 7, far: 24, head: 1.25, limb: 0.92, pellets: 9, bolt: 0.55, shells: true,
    hip: 3.6 * D, adsSp: 2.3 * D, move: 0.6 * D, bloom: 0, bloomMax: 0, kickP: 2.9 * D, kickY: 0.9 * D, kickMax: 5 * D, recover: 7, adsT: 0.24, reload: 0.56, reloadE: 0.56, reloadIn: 0.45, reloadOut: 0.45, equip: 0.62, mv: 0.95, zoom: 1.22, scope: 0, power: 95, control: 48, range: 24, mobility: 68 },
  p9: { name: 'P9 Service', cls: 'Pistola', slot: 1, auto: false, rpm: 400, mag: 15, reserve: 75, dmg: 29, dmgMin: 17, near: 14, far: 40, head: 1.7, limb: 0.9, pellets: 1,
    hip: 1.7 * D, adsSp: 0.22 * D, move: 0.9 * D, bloom: 0.55 * D, bloomMax: 2.0 * D, kickP: 0.95 * D, kickY: 0.35 * D, kickMax: 5 * D, recover: 10, adsT: 0.16, reload: 1.55, reloadE: 1.95, equip: 0.35, mv: 1.04, zoom: 1.22, scope: 0, power: 44, control: 74, range: 38, mobility: 95 },
  m1911: { name: 'M1911', cls: 'Pistola', slot: 1, auto: false, rpm: 330, mag: 8, reserve: 48, dmg: 41, dmgMin: 25, near: 14, far: 42, head: 1.65, limb: 0.9, pellets: 1,
    hip: 1.8 * D, adsSp: 0.24 * D, move: 0.9 * D, bloom: 0.75 * D, bloomMax: 2.2 * D, kickP: 1.35 * D, kickY: 0.45 * D, kickMax: 5.5 * D, recover: 9, adsT: 0.17, reload: 1.6, reloadE: 2.0, equip: 0.38, mv: 1.03, zoom: 1.22, scope: 0, power: 58, control: 62, range: 40, mobility: 92 },
};
export const WLIST = Object.keys(W);
WLIST.forEach((k, i) => { W[k].id = i; W[k].key = k; });
export const wById = (i) => W[WLIST[i]] || W.m4a1;
export const PRIMARIES = WLIST.filter((k) => W[k].slot === 0);
export const SECONDARIES = WLIST.filter((k) => W[k].slot === 1);
export const NADE = { count: 2, windup: 0.42, recover: 0.38, fuse: 3.2, speed: 15.5, up: 2.6, r: 0.06, dmg: 145, rInner: 2.2, rOuter: 7.5 };
export const BARREL = { hp: 60, dmg: 130, rInner: 2.4, rOuter: 7.0, respawn: 25 };
export const DEFAULT_LOADOUT = { primary: 'm4a1', secondary: 'p9' };
export function sanitizeLoadout(l) { return { primary: PRIMARIES.includes(l?.primary) ? l.primary : 'm4a1', secondary: SECONDARIES.includes(l?.secondary) ? l.secondary : 'p9' }; }
export function damageAt(w, dist) { if (dist <= w.near) return w.dmg; if (dist >= w.far) return w.dmgMin; return w.dmg + (w.dmgMin - w.dmg) * ((dist - w.near) / (w.far - w.near)); }
