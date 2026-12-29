// Profilo, impostazioni e statistiche del giocatore: salvati sul telefono.
import { sanitizeLoadout } from '../../shared/weapons.js';
const KEY = 'realstrike1v1', NAMES = ['Falco', 'Vipera', 'Lupo', 'Aquila', 'Tigre', 'Corvo', 'Lince', 'Cobra', 'Pantera', 'Ombra', 'Fulmine', 'Fenice'];
const SEAT = 'realstrike1v1-posto';
const rid = () => Array.from({ length: 4 }, () => Math.random().toString(36).slice(2, 7)).join('');
export const DEF = { q: 'auto', fov: 88, bright: 1, fps: false, sens: 50, adsSens: 60, scopeSens: 50, invert: false, hold: false, assist: true, autofire: false, autosprint: true, left2: false, btn: 100, op: 85, vMaster: 90, vSfx: 100, vMusic: 55, vib: true, blood: true, shake: true };
const TAB = rid();
export class Profile {
  constructor() { let d = {}; try { d = JSON.parse(localStorage.getItem(KEY) || '{}') || {}; } catch (e) { d = {}; } this.pid = d.pid || rid(); this.name = d.name || NAMES[(Math.random() * NAMES.length) | 0] + ((Math.random() * 90 + 10) | 0); this.skin = { body: 'm4', camo: 'orig', ...(d.skin || {}) }; this.loadout = sanitizeLoadout(d.loadout); this.s = { ...DEF, ...(d.s || {}) }; this.stats = { games: 0, wins: 0, kills: 0, deaths: 0, heads: 0, shots: 0, hits: 0, best: 0, time: 0, wk: {}, ...(d.stats || {}) }; this.h2h = d.h2h || {}; this.seated = null; this.map = d.map || 'industrial'; this.mode = d.mode || 'ten'; this.tut = d.tut || 0; this.isNew = !d.pid; this.save(); }
  save() { try { localStorage.setItem(KEY, JSON.stringify({ pid: this.pid, name: this.name, skin: this.skin, loadout: this.loadout, s: this.s, stats: this.stats, h2h: this.h2h, map: this.map, mode: this.mode, tut: this.tut })); } catch (e) { /* memoria non disponibile: si gioca lo stesso */ } }
  /** Posto occupato in una stanza: serve a rientrare dopo un ricaricamento della pagina. Finché questa scheda è viva, un'altra scheda dello stesso browser conta come un secondo giocatore. */
  seat(code, token) { if (!code) { if (this.seated) { this.seated = null; try { localStorage.removeItem(SEAT); } catch (e) { /* niente memoria */ } } return; } this.seated = { code, token: token || (this.seated && this.seated.token), tab: TAB }; this.beat(); }
  beat(end) { if (this.seated) try { localStorage.setItem(SEAT, JSON.stringify({ ...this.seated, t: Date.now(), end: end ? 1 : 0 })); } catch (e) { /* niente memoria */ } }
  free() { try { const q = JSON.parse(localStorage.getItem(SEAT)); return q && q.code && (q.tab === TAB || q.end || Date.now() - q.t > 5000) ? q : null; } catch (e) { return null; } }
  seatFor(code) { const q = this.free(); return q && q.code === code ? q.token : undefined; }
  /** codice della stanza lasciata da poco (partita ancora recuperabile) */
  lastRoom() { const q = this.free(); return q && Date.now() - q.t < 90000 ? q.code : null; }
  hello() { return { pid: this.pid, name: this.name, skin: this.skin, loadout: this.loadout }; }
  vs(pid, name) { const r = this.h2h[pid] || (this.h2h[pid] = { w: 0, l: 0, name }); r.name = name || r.name; return r; }
}
