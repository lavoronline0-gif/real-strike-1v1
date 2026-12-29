// Stanza: lobby, avvio partita, rivincita, disconnessioni. Indipendente dal trasporto (WebSocket o stanza Claude).
import { PROTOCOL, DT, SNAP_EVERY, PHASE, MODES } from './constants.js';
import { Match } from './match.js';
import { Bot } from './bot.js';
import { decodeInputs, encodeSnapshot, PK_INPUT } from './protocol.js';
import { sanitizeLoadout } from './weapons.js';

const RECONNECT = 45, LOAD_TIMEOUT = 90;
const clean = (s, n = 16) => String(s ?? '').replace(/[\u0000-\u001f<>&"'`]/g, '').trim().slice(0, n);
export class RoomCore {
  /** hooks: {maps:{id:mapData}, rand():0..1, onResult(res), onEmpty(), now()} */
  constructor(code, hooks) { this.code = code; this.h = hooks; this.players = []; this.set = { map: hooks.defaultMap || Object.keys(hooks.maps)[0], mode: 'ten' }; this.host = null; this.phase = 'lobby'; this.match = null; this.acc = 0; this.last = hooks.now(); this.series = {}; this.nextId = 1; this.votes = new Set(); this.emptyT = 0; this.bots = []; this.games = 0; }
  pub() { return { code: this.code, phase: this.phase, host: this.host, set: this.set, players: this.players.map((p) => ({ id: p.id, pid: p.pid, name: p.name, skin: p.skin, loadout: p.loadout, ready: p.ready, on: !!p.link, ping: p.ping, bot: !!p.bot, wins: this.series[p.pid] || 0 })), h2h: this.h2h || null, votes: [...this.votes], games: this.games }; }
  all(o) { for (const p of this.players) if (p.link) p.link.sendJSON(o); }
  sync() { this.all({ t: 'room', r: this.pub() }); }

  /** ingresso o rientro. Ritorna il giocatore oppure {err} */
  join(link, hi) {
    if ((hi.v | 0) !== PROTOCOL) return { err: 'version' };
    let p = hi.token && this.players.find((q) => q.token === hi.token);
    if (p) { if (p.link && p.link !== link) p.link.close(); p.link = link; p.goneT = 0; if (this.match) { const mp = this.match.get(p.id); if (mp) { mp.connected = true; mp.queue.length = 0; } } }
    else {
      if (this.players.length >= 2) { const gone = this.players.find((q) => !q.link && !q.bot); if (gone && this.phase === 'lobby') this.drop(gone); else return { err: 'full' }; }
      p = { id: this.nextId++, pid: clean(hi.pid, 40) || 'anon' + this.nextId, token: hi.token && /^[\w-]{8,64}$/.test(hi.token) ? hi.token : Math.floor(this.h.rand() * 1e15).toString(36) + Math.floor(this.h.rand() * 1e15).toString(36), name: clean(hi.name) || 'Giocatore ' + this.nextId, skin: hi.skin || {}, loadout: sanitizeLoadout(hi.loadout), ready: false, loaded: false, ping: 0, link, goneT: 0, rate: 0 };
      if (this.players.some((q) => q.pid === p.pid)) p.pid += '-2'; this.players.push(p); if (this.host == null) this.host = p.id; this.h2h = null;
    }
    link.sendJSON({ t: 'welcome', id: p.id, token: p.token, room: this.pub() }); if (this.match && this.phase === 'match') link.sendJSON({ t: 'load', map: this.set.map, mode: this.set.mode, resume: 1 }); this.sync(); return p;
  }
  leave(p, forced) { p.link = null; p.ready = false; this.votes.delete(p.id); if (forced || this.phase === 'lobby') { this.drop(p); return; } p.goneT = RECONNECT; const mp = this.match && this.match.get(p.id); if (mp) mp.connected = false; this.all({ t: 'gone', id: p.id, wait: RECONNECT }); this.sync(); }
  drop(p) {
    this.players = this.players.filter((q) => q !== p); this.votes.delete(p.id); if (this.host === p.id) this.host = this.players.find((q) => !q.bot)?.id ?? null;
    if (this.match && this.phase === 'match') { const w = this.players.find((q) => q.link); if (w && this.match.phase !== PHASE.OVER) { this.match.finish(this.match.get(w.id)); this.abandoned = true; } if (!w) this.toLobby(); }
    this.all({ t: 'left', id: p.id }); this.sync();
  }
  toLobby() { this.phase = 'lobby'; this.match = null; this.bots = []; this.players = this.players.filter((p) => !p.bot); this.votes.clear(); for (const p of this.players) { p.ready = false; p.loaded = false; } }

  onJSON(p, m) {
    if (!m || typeof m !== 'object') return;
    switch (m.t) {
      case 'ping': p.link && p.link.sendJSON({ t: 'pong', c: m.c, s: this.match ? this.match.tick : 0 }); if (Number.isFinite(m.rtt)) p.ping = Math.min(999, Math.round(m.rtt)); break;
      case 'profile': p.name = clean(m.name) || p.name; if (m.skin && typeof m.skin === 'object') p.skin = JSON.parse(JSON.stringify(m.skin).slice(0, 400)); if (m.loadout) { p.loadout = sanitizeLoadout(m.loadout); if (this.match) this.match.setLoadout(p.id, p.loadout); } this.sync(); break;
      case 'h2h': if (m.w >= 0 && m.l >= 0 && this.players.length === 2) { const o = this.players.find((q) => q !== p), t = (m.w | 0) + (m.l | 0); if (!this.h2h || t > this.h2h.t) { this.h2h = { t, [p.pid]: m.w | 0, [o.pid]: m.l | 0 }; this.sync(); } } break;
      case 'ready': p.ready = !!m.v; this.sync(); break;
      case 'set': if (p.id === this.host && this.phase === 'lobby') { if (this.h.maps[m.map]) this.set.map = m.map; if (MODES[m.mode]) this.set.mode = m.mode; for (const q of this.players) if (q.id !== p.id) q.ready = false; this.sync(); } break;
      case 'start': if (p.id === this.host && this.phase === 'lobby') { if (m.bot != null && this.players.length === 1) this.players.push({ id: this.nextId++, pid: 'bot', name: ['Recluta', 'Veterano', 'Élite'][m.bot] || 'Bot', skin: { u: 'sand' }, loadout: sanitizeLoadout({ primary: ['m4a1', 'ak47', 'm4a1'][m.bot] }), bot: 1 + (m.bot | 0), ready: true, loaded: true, link: null, ping: 0 }); if (this.players.length === 2 && this.players.every((q) => q.ready || q.id === p.id)) this.begin(); } break;
      case 'loaded': p.loaded = true; break;
      case 'rematch': if (this.phase === 'match' && this.match?.phase === PHASE.OVER) { if (this.h.maps[m.map] && p.id === this.host) this.set.map = m.map; this.votes.add(p.id); this.sync(); if (this.players.length === 2 && this.players.every((q) => q.bot || this.votes.has(q.id))) this.begin(); } break;
      case 'lobby': if (this.phase === 'match' && this.match?.phase === PHASE.OVER) { this.toLobby(); this.all({ t: 'lobby' }); this.sync(); } break;
      case 'emote': this.all({ t: 'emote', id: p.id, i: m.i | 0 }); break;
      case 'leave': this.leave(p, true); break;
    }
  }
  onBin(p, bytes) { if (!this.match || bytes[0] !== PK_INPUT || bytes.length > 512) return; p.rate++; if (p.rate > 90) return; const l = decodeInputs(bytes); if (l.length) this.match.input(p.id, l); }

  begin() { this.phase = 'loading'; this.votes.clear(); this.match = null; this.loadT = 0; for (const p of this.players) p.loaded = !!p.bot; this.all({ t: 'load', map: this.set.map, mode: this.set.mode }); this.sync(); }
  launch() {
    this.phase = 'match'; this.abandoned = false; this.saved = false; const seed = Math.floor(this.h.rand() * 4294967295) >>> 0; this.match = new Match({ map: this.h.maps[this.set.map], mode: this.set.mode, seed }, (e, to) => { for (const p of this.players) if (p.link && (to == null || to === p.id)) (p.ev ||= []).push(e); });
    this.all({ t: 'begin', seed, map: this.set.map, mode: this.set.mode }); for (const p of this.players) this.match.add(p.id, { name: p.name, loadout: p.loadout, skin: p.skin, bot: p.bot }); this.bots = this.players.filter((p) => p.bot).map((p) => new Bot(this.match, p.id, p.bot - 1, seed)); this.acc = 0; this.last = this.h.now(); this.sync();
  }
  update() {
    const now = this.h.now(); let el = Math.min(0.25, (now - this.last) / 1000); this.last = now; if (el < 0) el = 0; const live = this.players.some((p) => p.link); this.emptyT = live ? 0 : this.emptyT + el; this.rT = (this.rT || 0) + el; if (this.rT >= 1) { this.rT = 0; for (const p of this.players) p.rate = 0; }
    if (this.phase === 'loading') { this.loadT += el; const need = this.players.filter((p) => !p.bot); if (this.players.length < 2) { this.toLobby(); this.all({ t: 'lobby' }); this.sync(); } else if (need.every((p) => p.loaded)) this.launch(); else if (this.loadT > LOAD_TIMEOUT) { this.toLobby(); this.all({ t: 'lobby', why: 'load' }); this.sync(); } return; }
    if (this.phase !== 'match' || !this.match) return; const m = this.match; let gone = false;
    for (const p of [...this.players]) if (!p.link && !p.bot) { p.goneT -= el; gone = true; if (p.goneT <= 0) { this.drop(p); if (!this.match) return; gone = false; } }
    m.paused = gone && m.phase !== PHASE.OVER; this.acc += el; let n = 0;
    while (this.acc >= DT && n++ < 15) { this.acc -= DT; if (!m.paused) { for (const b of this.bots) b.step(); m.step(); } else m.idle = (m.idle || 0) + 1; if (m.paused ? m.idle % 6 === 0 : m.tick % SNAP_EVERY === 0) this.flush(); }
    if (m.phase === PHASE.OVER && !this.saved) { this.saved = true; this.games++; const w = this.players.find((p) => p.id === m.winner); if (w) this.series[w.pid] = (this.series[w.pid] || 0) + 1; const res = { code: this.code, map: this.set.map, mode: this.set.mode, winner: w?.pid ?? null, abandoned: this.abandoned, players: m.players.map((q) => { const p = this.players.find((r) => r.id === q.id); return { pid: p?.pid, name: q.name, ...q.stats }; }) }; if (this.h2h && w) { this.h2h[w.pid] = (this.h2h[w.pid] || 0) + 1; this.h2h.t++; } this.h.onResult && this.h.onResult(res); this.all({ t: 'result', r: res, series: this.series }); this.sync(); }
  }
  flush() { for (const p of this.players) { if (!p.link) { p.ev = null; continue; } const mp = this.match.get(p.id); if (p.ev && p.ev.length) { p.link.sendJSON({ t: 'ev', k: this.match.tick, l: p.ev }); p.ev = []; } if (mp) p.link.sendBin(encodeSnapshot(this.match, mp)); } }
}
