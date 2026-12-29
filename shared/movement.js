// Passo di simulazione del giocatore: movimento + macchina a stati delle armi.
// Funzione pura rispetto a (stato, input, mondo): il client la usa per la predizione, il server come autorità.
import { PLAYER as P, B, DT, EV } from './constants.js';
import { clamp, approach, hash32, wrapAngle } from './math.js';
import { wById, W, NADE } from './weapons.js';

export function newPlayerState() {
  return {
    x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, yaw: 0, pitch: 0, ground: 1, surf: 0,
    crouch: 0, ads: 0, sprint: 0, slideT: 0, slideCd: 0, sdx: 0, sdz: 0, mantleT: 0, mx: 0, my: 0, mz: 0, m0y: 0, m0x: 0, m0z: 0,
    hp: P.health, alive: 1, shield: 0,
    wa: 0, wb: 5, cur: 0, magA: 0, resA: 0, magB: 0, resB: 0, chA: 1, chB: 1,
    cd: 0, bolt: 0, rel: 0, relN: 0, sw: 0, swTo: -1, eq: 0, heat: 0, pp: 0, py: 0, shot: 0, burst: 0, since: 9,
    nades: NADE.count, nadeT: 0, nadeHeld: 0, nadeOut: 0, prev: 0, sprOut: 0, buf: 0,
  };
}
export const STATE_KEYS = Object.keys(newPlayerState());
export function copyState(a, b) { for (let i = 0; i < STATE_KEYS.length; i++) { const k = STATE_KEYS[i]; b[k] = a[k]; } return b; }

export function giveLoadout(s, l) {
  const a = W[l.primary], b = W[l.secondary];
  s.wa = a.id; s.wb = b.id; s.cur = 0; s.magA = a.mag; s.resA = a.reserve; s.magB = b.mag; s.resB = b.reserve; s.chA = s.chB = 1;
  s.cd = s.bolt = s.rel = s.relN = s.sw = s.heat = s.pp = s.py = s.burst = 0; s.swTo = -1; s.eq = a.equip; s.since = 9; s.nades = NADE.count; s.nadeT = s.nadeHeld = s.nadeOut = 0; s.sprOut = 0; s.buf = 0;
}
export const curWeapon = (s) => wById(s.cur ? s.wb : s.wa);
export const curMag = (s) => (s.cur ? s.magB : s.magA);
export const curRes = (s) => (s.cur ? s.resB : s.resA);
export const bodyHeight = (s) => P.height + (P.crouchHeight - P.height) * s.crouch;
export const eyeHeight = (s) => (s.slideT > 0 ? P.slideEye + (P.crouchEye - P.slideEye) * (1 - Math.min(1, s.slideT * 4)) * 0.5 : P.eye + (P.crouchEye - P.eye) * s.crouch);

/** input: {b: bitmask, mx,my: -1..1, yaw, pitch, w: slot desiderato (0/1)} ; ev(type, a, b) callback */
export function stepPlayer(s, inp, world, ev) {
  const b = inp.b, pressed = b & ~s.prev; s.yaw = wrapAngle(inp.yaw); s.pitch = clamp(inp.pitch, -1.5, 1.5);
  if (!s.alive) { s.prev = b; return; }
  if (s.shield > 0) s.shield = Math.max(0, s.shield - DT);
  stepWeapon(s, inp, b, pressed, ev);
  stepMove(s, inp, b, pressed, world, ev);
  s.prev = b;
}

function stepMove(s, inp, b, pressed, world, ev) {
  if (s.mantleT > 0) { // scavalcamento: spostamento guidato fino al bordo
    s.mantleT = Math.max(0, s.mantleT - DT); const k = 1 - s.mantleT / 0.42, u = Math.min(1, k * 1.45), v = Math.max(0, (k - 0.35) / 0.65);
    s.y = s.m0y + (s.my - s.m0y) * (1 - (1 - u) * (1 - u)); s.x = s.m0x + (s.mx - s.m0x) * v * v * (3 - 2 * v); s.z = s.m0z + (s.mz - s.m0z) * v * v * (3 - 2 * v);
    s.vx = s.vy = s.vz = 0; if (s.mantleT === 0) { s.x = s.mx; s.y = s.my; s.z = s.mz; s.ground = 1; s.vx = -Math.sin(s.yaw) * 2.5; s.vz = -Math.cos(s.yaw) * 2.5; } return;
  }
  let mx = inp.mx, my = inp.my; const ml = Math.sqrt(mx * mx + my * my); if (ml > 1) { mx /= ml; my /= ml; }
  const w = curWeapon(s), sy = Math.sin(s.yaw), cy = Math.cos(s.yaw);
  let wx = cy * mx - sy * my, wz = -sy * mx - cy * my; // avanti = (-sin, -cos), destra = (cos, -sin)
  const wantCrouch = (b & B.CROUCH) !== 0; if (s.slideCd > 0) s.slideCd = Math.max(0, s.slideCd - DT);
  // scatto: solo in avanti, non mentre si mira/spara/ricarica una carica
  const canSprint = (b & B.SPRINT) && my > 0.55 && Math.abs(mx) < 0.8 && !(b & (B.ADS | B.FIRE)) && s.nadeT <= 0 && s.slideT <= 0 && s.crouch < 0.5;
  if (canSprint && s.ground) s.sprint = 1; else if (!canSprint) { if (s.sprint) s.sprOut = 0.16; s.sprint = 0; }
  if (s.sprOut > 0) s.sprOut = Math.max(0, s.sprOut - DT);
  const hs = Math.sqrt(s.vx * s.vx + s.vz * s.vz);
  // scivolata
  if ((pressed & B.CROUCH) && s.ground && hs > 5.4 && s.slideCd <= 0 && s.slideT <= 0) { s.slideT = P.slideTime; s.sdx = s.vx / hs; s.sdz = s.vz / hs; s.sprint = 0; ev && ev(EV.SLIDE, 0, 0); }
  if (s.slideT > 0) { s.slideT = Math.max(0, s.slideT - DT); if (!s.ground && s.vy < -3) s.slideT = 0; if (s.slideT === 0) s.slideCd = P.slideCooldown; }
  // accucciata (richiede spazio per rialzarsi)
  const target = wantCrouch || s.slideT > 0 ? 1 : 0;
  if (target < s.crouch) { const top = s.y + bodyHeight(s); if (world.ceiling(s.x, s.z, top - 0.05, s.y + P.height + 0.02, P.radius * 0.9) > s.y + P.height) s.crouch = approach(s.crouch, 0, DT / 0.2); }
  else s.crouch = approach(s.crouch, target, DT / 0.16);
  // velocità desiderata
  let sp = P.walk; if (s.sprint) sp = P.sprint; else if (s.crouch > 0.5) sp = P.crouch; sp *= w.mv; if (s.ads > 0.1) sp = Math.min(sp, P.ads + (sp - P.ads) * (1 - s.ads));
  if (my < 0) sp *= 0.86;
  if (s.slideT > 0) { const k = s.slideT / P.slideTime, v = 2.6 + (P.slideSpeed - 2.6) * Math.sqrt(k); s.vx = s.sdx * v + wx * 0.6; s.vz = s.sdz * v + wz * 0.6; }
  else {
    const tx = wx * sp, tz = wz * sp;
    if (s.ground) {
      const dx = tx - s.vx, dz = tz - s.vz, d = Math.sqrt(dx * dx + dz * dz), a = (ml > 0.05 ? P.accel : P.friction) * DT;
      if (d <= a) { s.vx = tx; s.vz = tz; } else { s.vx += (dx / d) * a; s.vz += (dz / d) * a; }
    } else if (ml > 0.05) {
      const a = P.airAccel * DT; s.vx += clamp(tx - s.vx, -a, a); s.vz += clamp(tz - s.vz, -a, a);
    }
  }
  // salto / scavalcamento
  if (pressed & B.JUMP) {
    if (my > -0.2 && tryMantle(s, world, ev)) return;
    if (s.ground) { s.vy = P.jump; s.ground = 0; s.slideT = 0; ev && ev(EV.JUMP, s.surf, 0); }
  } else if (!s.ground && (b & B.JUMP) && my > 0.3 && s.vy < 2.5 && tryMantle(s, world, ev)) return;
  // orizzontale
  const h = bodyHeight(s), step = s.ground ? P.step : P.airStep; s.x += s.vx * DT; s.z += s.vz * DT; _p.x = s.x; _p.z = s.z; _v.x = s.vx; _v.z = s.vz;
  world.pushOut(_p, _v, s.y + step, s.y + h, P.radius); s.x = _p.x; s.z = _p.z; if (s.slideT <= 0) { s.vx = _v.x; s.vz = _v.z; }
  else if (Math.sqrt(_v.x * _v.x + _v.z * _v.z) < 1.5) { s.slideT = 0; s.vx = _v.x; s.vz = _v.z; }
  // verticale
  if (s.ground) {
    const g = world.ground(s.x, s.z, s.y + step + 0.01, s.y - 0.42, P.probe);
    if (g === g) { s.y = g; s.vy = 0; s.surf = world.gSurf; } else { s.ground = 0; s.vy = 0; }
  } else {
    s.vy = Math.max(-P.maxFall, s.vy - P.gravity * DT); const dy = s.vy * DT;
    if (dy > 0) { const c = world.ceiling(s.x, s.z, s.y + h - 0.02, s.y + h + dy + 0.02, P.radius * 0.8); if (c < s.y + h + dy + 0.01) { s.y = Math.max(s.y, c - h - 0.01); s.vy = 0; } else s.y += dy; }
    else {
      const g = world.ground(s.x, s.z, s.y + step, s.y + dy, P.probe);
      if (g === g) { const v = -s.vy; s.y = g; s.vy = 0; s.ground = 1; s.surf = world.gSurf; ev && ev(EV.LAND, s.surf, v); } else s.y += dy;
    }
  }
}
const _p = { x: 0, z: 0 }, _v = { x: 0, z: 0 };

function tryMantle(s, world, ev) {
  // cerca un bordo davanti fra 0.55 e 1.65 m sopra i piedi con spazio per il corpo
  const fx = -Math.sin(s.yaw), fz = -Math.cos(s.yaw); if (s.sw > 0 || s.nadeT > 0) return false;
  const hitL = world.ray(s.x, s.y + 0.6, s.z, fx, 0, fz, P.radius + 0.62, 1); let d = hitL, o = d >= 0 ? world.hit.o : null;
  if (d < 0) { d = world.ray(s.x, s.y + 1.05, s.z, fx, 0, fz, P.radius + 0.62, 1); o = d >= 0 ? world.hit.o : null; }
  if (d < 0 || !o || o.t === 'r') return false; const top = o.maxY, rise = top - s.y; if (rise < 0.5 || rise > 1.65) return false;
  const px = s.x + fx * (d + P.radius + 0.12), pz = s.z + fz * (d + P.radius + 0.12), g = world.ground(px, pz, top + 0.35, top - 0.05, 0.12); if (g !== g) return false;
  if (world.ceiling(px, pz, g + 0.05, g + P.crouchHeight + 0.05, P.radius * 0.8) < Infinity || world.ceiling(s.x, s.z, s.y + 1.2, g + P.crouchHeight, P.radius * 0.7) < Infinity) return false;
  _p.x = px; _p.z = pz; if (world.pushOut(_p, null, g + 0.3, g + P.crouchHeight, P.radius) && (Math.abs(_p.x - px) + Math.abs(_p.z - pz) > 0.25)) return false;
  s.m0x = s.x; s.m0y = s.y; s.m0z = s.z; s.mx = _p.x; s.my = g; s.mz = _p.z; s.mantleT = 0.42; s.ground = 0; s.slideT = 0; ev && ev(EV.MANTLE, o.m, 0); return true;
}

function stepWeapon(s, inp, b, pressed, ev) {
  const w = curWeapon(s); s.since += DT;
  if (s.cd > 0) s.cd -= DT; if (s.eq > 0) s.eq = Math.max(0, s.eq - DT);
  if (s.bolt > 0) { s.bolt = Math.max(0, s.bolt - DT); }
  // recupero del rinculo
  if (s.since > 0.10) { const k = Math.exp(-w.recover * DT); s.pp *= k; s.py *= k; s.heat = Math.max(0, s.heat - w.bloomMax * 3.2 * DT); if (s.since > 0.28) s.burst = 0; }
  // granata
  if (s.nadeOut > 0) { s.nadeOut = Math.max(0, s.nadeOut - DT); if (s.nadeOut === 0) s.eq = Math.max(s.eq, w.equip * 0.55); }
  else if (s.nadeT > 0) {
    s.nadeT += DT; if (s.nadeT > NADE.windup) { s.nadeHeld += DT; if (!(b & B.NADE) || s.nadeHeld > NADE.fuse - 0.5) { ev && ev(EV.THROW, s.nadeHeld, 0); s.nades--; s.nadeT = 0; s.nadeOut = NADE.recover; } }
  } else if ((pressed & B.NADE) && s.nades > 0 && s.sw <= 0) { s.nadeT = 0.001; s.nadeHeld = 0; s.rel = 0; s.relN = 0; s.ads = 0; }
  const busyNade = s.nadeT > 0 || s.nadeOut > 0;
  // cambio arma
  if (s.sw > 0) { s.sw -= DT; if (s.sw <= 0) { s.sw = 0; s.cur = s.swTo; s.swTo = -1; const n = curWeapon(s); s.eq = n.equip; s.cd = 0; s.heat = s.burst = 0; if (s.bolt > 0) s.bolt = 0; } }
  else if ((inp.w === 0 || inp.w === 1) && inp.w !== s.cur && !busyNade) { s.swTo = inp.w; s.sw = 0.24; s.rel = 0; s.relN = 0; ev && ev(EV.SWITCH, inp.w, 0); }
  // mira
  const canAds = s.sw <= 0 && s.eq <= 0.1 && !busyNade && s.rel <= 0 && s.mantleT <= 0 && !(w.scope && w.bolt && s.bolt > 0.12 && s.bolt < w.bolt - 0.12);
  s.ads = approach(s.ads, (b & B.ADS) && canAds ? 1 : 0, DT / w.adsT);
  const mag = curMag(s), res = curRes(s);
  // ricarica
  if (s.rel > 0) {
    s.rel -= DT;
    if (w.shells) {
      if (s.relN === 1 && s.rel <= 0) { s.relN = 2; s.rel = w.reload; } // braccio in posizione: prima cartuccia
      else if (s.relN === 2 && s.rel <= 0) { addMag(s, 1); ev && ev(EV.SHELL, 0, 0); if (curMag(s) >= w.mag || curRes(s) <= 0 || (b & B.FIRE)) { s.relN = 3; s.rel = w.reloadOut; } else s.rel = w.reload; }
      else if (s.relN === 3 && s.rel <= 0) { s.rel = 0; s.relN = 0; }
      if (s.relN === 2 && (pressed & B.FIRE) && mag > 0) { s.relN = 3; s.rel = w.reloadOut * 0.6; }
    } else if (s.rel <= 0) { s.rel = 0; s.relN = 0; const n = Math.min(w.mag - mag, res); addMag(s, n); }
  } else if (((pressed & B.RELOAD) || (mag === 0 && res > 0 && s.cd <= 0 && s.bolt <= 0 && s.since > 0.25)) && mag < w.mag && res > 0 && s.sw <= 0 && s.eq <= 0 && !busyNade && s.bolt <= 0) {
    if (w.shells) { s.relN = 1; s.rel = w.reloadIn; } else { s.relN = mag === 0 ? 2 : 1; s.rel = mag === 0 ? w.reloadE : w.reload; }
    ev && ev(EV.RELOAD, mag === 0 ? 1 : 0, 0);
  }
  // fuoco
  const trig = w.auto ? b & B.FIRE : (b & B.FIRE) && (pressed & B.FIRE || s.buf > 0);
  if (!w.auto) { if (pressed & B.FIRE) s.buf = 0.16; else if (s.buf > 0) s.buf -= DT; if (!(b & B.FIRE) && s.buf > 0 && !(pressed & B.FIRE)) { /* tocco breve: il colpo resta in coda */ } }
  const want = w.auto ? trig : s.buf > 0;
  if (want && s.sw <= 0 && s.eq <= 0 && !busyNade && s.rel <= 0 && s.mantleT <= 0 && s.sprOut <= 0 && !s.sprint) {
    if (mag <= 0) { if (pressed & B.FIRE) { ev && ev(EV.DRY, 0, 0); s.buf = 0; } }
    else if (s.cd <= 0 && s.bolt <= 0) {
      s.buf = 0; s.shot = (s.shot + 1) & 0xffff; if (s.cur) s.magB--; else s.magA--;
      ev && ev(EV.FIRE, s.shot, currentSpread(s, w));
      s.cd = Math.max(s.cd, -DT) + 60 / w.rpm; if (w.bolt) s.bolt = w.bolt; s.since = 0; s.shield = 0;
      // rinculo a schema deterministico: sale e oscilla lateralmente
      const n = s.burst++, h = hash32(s.shot, 77), r1 = (h & 0xffff) / 65535, r2 = (h >>> 16) / 65535; const adsK = 1 - 0.32 * s.ads, cr = 1 - 0.2 * s.crouch;
      const climb = n < 3 ? 1.25 : n < 9 ? 1 : 0.55; s.pp = Math.min(w.kickMax, s.pp + w.kickP * climb * (0.85 + 0.3 * r1) * adsK * cr);
      const sway = Math.sin(n * 0.62 + (w.id % 3)) * Math.min(1, n / 5); s.py = clamp(s.py + w.kickY * (sway * 0.9 + (r2 - 0.5) * 1.1) * adsK * cr, -w.kickMax * 0.5, w.kickMax * 0.5);
      s.heat = Math.min(w.bloomMax, s.heat + w.bloom);
    }
  }
}
function addMag(s, n) { if (s.cur) { s.magB += n; s.resB -= n; } else { s.magA += n; s.resA -= n; } }

export function currentSpread(s, w) {
  const hs = Math.min(1, Math.sqrt(s.vx * s.vx + s.vz * s.vz) / P.walk); let hip = w.hip + w.move * hs + s.heat; if (s.crouch > 0.5) hip *= 0.78; if (!s.ground) hip += w.move * 1.6 + 0.02;
  const ads = w.adsSp + s.heat * 0.18 + (s.ground ? w.move * 0.12 * hs : w.move * 0.9 + 0.01); const k = s.ads * s.ads; return hip + (ads - hip) * k;
}
/** Direzione deterministica del proiettile i-esimo di un colpo: angoli (yaw, pitch) */
export function pelletAngles(s, w, shot, i, spread, out) {
  const h = hash32(shot * 31 + i, 1337 + w.id), a = ((h & 0xffff) / 65535) * Math.PI * 2; let r = Math.sqrt((h >>> 16) / 65535); if (w.pellets > 1) r = i === 0 ? r * 0.35 : 0.35 + 0.65 * r;
  out.yaw = s.yaw + s.py + Math.cos(a) * r * spread; out.pitch = clamp(s.pitch + s.pp + Math.sin(a) * r * spread, -1.55, 1.55); return out;
}
