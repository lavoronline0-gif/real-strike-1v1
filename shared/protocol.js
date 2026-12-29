// Pacchetti binari compatti: input (client -> autorità) e snapshot (autorità -> client).
import { STATE_KEYS, newPlayerState } from './movement.js';
import { TAU, clamp } from './math.js';
const buf = new ArrayBuffer(2048), dv = new DataView(buf), u8 = new Uint8Array(buf);
export const PK_INPUT = 1, PK_SNAP = 2;
const qYaw = (y) => Math.round((((y % TAU) + TAU) % TAU) / TAU * 65536) & 65535, dYaw = (q) => { const a = (q / 65536) * TAU; return a > Math.PI ? a - TAU : a; };
const qPitch = (p) => Math.round(clamp(p, -1.6, 1.6) * 20000), dPitch = (q) => q / 20000;
/** quantizza un input come verrà ricevuto dal server (predizione identica) */
export function quantInput(i) { i.yaw = dYaw(qYaw(i.yaw)); i.pitch = dPitch(qPitch(i.pitch)); i.mx = Math.round(clamp(i.mx, -1, 1) * 120) / 120; i.my = Math.round(clamp(i.my, -1, 1) * 120) / 120; i.rt = Math.fround(i.rt); return i; }
export function encodeInputs(list) {
  let o = 0; dv.setUint8(o++, PK_INPUT); dv.setUint8(o++, list.length); dv.setUint32(o, list[0].seq); o += 4;
  for (const i of list) { dv.setUint8(o++, i.b); dv.setUint8(o++, i.w & 255); dv.setInt8(o++, Math.round(i.mx * 120)); dv.setInt8(o++, Math.round(i.my * 120)); dv.setUint16(o, qYaw(i.yaw)); o += 2; dv.setInt16(o, qPitch(i.pitch)); o += 2; dv.setFloat32(o, i.rt); o += 4; }
  return u8.slice(0, o);
}
export function decodeInputs(bytes) {
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength), n = v.getUint8(1); if (n > 24 || bytes.byteLength < 6 + n * 12) return []; let o = 6; const seq = v.getUint32(2), out = [];
  for (let k = 0; k < n; k++) { out.push({ seq: seq + k, b: v.getUint8(o), w: v.getUint8(o + 1), mx: v.getInt8(o + 2) / 120, my: v.getInt8(o + 3) / 120, yaw: dYaw(v.getUint16(o + 4)), pitch: dPitch(v.getInt16(o + 6)), rt: v.getFloat32(o + 8) }); o += 12; }
  return out;
}
const N = STATE_KEYS.length;
export const F = { ALIVE: 1, GROUND: 2, SPRINT: 4, SLIDE: 8, MANTLE: 16, CUR: 32, SHIELD: 64, NADE: 128, RELOAD: 256, SWITCH: 512, BOLT: 1024 };
export function encodeSnapshot(m, p) {
  const o2 = m.other(p); let o = 0; dv.setUint8(o++, PK_SNAP); dv.setUint8(o++, m.phase); dv.setUint8(o++, (m.sudden ? 1 : 0) | (o2 ? 2 : 0) | (m.paused ? 4 : 0)); dv.setUint32(o, m.tick); o += 4; dv.setUint32(o, p.lastSeq); o += 4;
  dv.setFloat32(o, m.clock); o += 4; dv.setFloat32(o, m.timer); o += 4; dv.setUint32(o, m.entBits()); o += 4; dv.setUint8(o++, p.stats.k); dv.setUint8(o++, o2 ? o2.stats.k : 0); dv.setFloat32(o, p.respawnT); o += 4;
  for (let i = 0; i < N; i++) { dv.setFloat32(o, p.s[STATE_KEYS[i]]); o += 4; }
  if (o2) {
    const s = o2.s; dv.setFloat32(o, s.x); dv.setFloat32(o + 4, s.y); dv.setFloat32(o + 8, s.z); o += 12; dv.setInt16(o, clamp(s.vx, -100, 100) * 256); dv.setInt16(o + 2, clamp(s.vy, -100, 100) * 256); dv.setInt16(o + 4, clamp(s.vz, -100, 100) * 256); o += 6;
    dv.setUint16(o, qYaw(s.yaw)); dv.setInt16(o + 2, qPitch(s.pitch)); o += 4;
    dv.setUint16(o, (s.alive ? 1 : 0) | (s.ground ? 2 : 0) | (s.sprint ? 4 : 0) | (s.slideT > 0 ? 8 : 0) | (s.mantleT > 0 ? 16 : 0) | (s.cur ? 32 : 0) | (s.shield > 0 ? 64 : 0) | (s.nadeT > 0 || s.nadeOut > 0 ? 128 : 0) | (s.rel > 0 ? 256 : 0) | (s.sw > 0 || s.eq > 0 ? 512 : 0) | (s.bolt > 0 ? 1024 : 0)); o += 2;
    dv.setUint8(o++, Math.round(s.crouch * 255)); dv.setUint8(o++, Math.round(s.ads * 255)); dv.setUint8(o++, s.wa); dv.setUint8(o++, s.wb); dv.setUint8(o++, Math.round(clamp(s.pp, 0, 0.25) * 1000)); dv.setUint8(o++, o2.connected ? 1 : 0);
  }
  const n = Math.min(6, m.nades.length); dv.setUint8(o++, n); for (let i = 0; i < n; i++) { const g = m.nades[i]; dv.setUint16(o, g.id & 65535); dv.setFloat32(o + 2, g.x); dv.setFloat32(o + 6, g.y); dv.setFloat32(o + 10, g.z); o += 14; }
  return u8.slice(0, o);
}
export function decodeSnapshot(bytes) {
  const v = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength); let o = 1; const r = { phase: v.getUint8(o++), self: newPlayerState(), enemy: null, nades: [] }, fl = v.getUint8(o++); r.sudden = !!(fl & 1); r.paused = !!(fl & 4); r.tick = v.getUint32(o); o += 4; r.ack = v.getUint32(o); o += 4;
  r.clock = v.getFloat32(o); o += 4; r.timer = v.getFloat32(o); o += 4; r.ents = v.getUint32(o); o += 4; r.k = v.getUint8(o++); r.ek = v.getUint8(o++); r.respawn = v.getFloat32(o); o += 4;
  for (let i = 0; i < N; i++) { r.self[STATE_KEYS[i]] = v.getFloat32(o); o += 4; }
  if (fl & 2) {
    const e = (r.enemy = {}); e.x = v.getFloat32(o); e.y = v.getFloat32(o + 4); e.z = v.getFloat32(o + 8); o += 12; e.vx = v.getInt16(o) / 256; e.vy = v.getInt16(o + 2) / 256; e.vz = v.getInt16(o + 4) / 256; o += 6; e.yaw = dYaw(v.getUint16(o)); e.pitch = dPitch(v.getInt16(o + 2)); o += 4;
    e.f = v.getUint16(o); o += 2; e.crouch = v.getUint8(o++) / 255; e.ads = v.getUint8(o++) / 255; e.wa = v.getUint8(o++); e.wb = v.getUint8(o++); e.pp = v.getUint8(o++) / 1000; e.conn = v.getUint8(o++); e.alive = e.f & 1;
  }
  const n = v.getUint8(o++); for (let i = 0; i < n; i++) { r.nades.push({ id: v.getUint16(o), x: v.getFloat32(o + 2), y: v.getFloat32(o + 6), z: v.getFloat32(o + 10) }); o += 14; }
  return r;
}
export function b64(bytes) { let s = ''; for (let i = 0; i < bytes.length; i++) s += String.fromCharCode(bytes[i]); return btoa(s); }
export function unb64(str) { const s = atob(str), a = new Uint8Array(s.length); for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i); return a; }
