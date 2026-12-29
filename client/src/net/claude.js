// Partita online dentro una pagina Claude: niente server esterno. Chi crea la stanza ospita la simulazione autorevole (RoomCore) nella propria pagina;
// l'altro telefono le parla attraverso lo stato "presence" della stanza condivisa: ~30 aggiornamenti al secondo, senza garanzia di consegna,
// quindi i messaggi importanti viaggiano in una coda con conferma e i pacchetti binari (input, istantanee) sono ridondanti.
import { LocalHost } from './transport.js';
import { b64, unb64 } from '../../../shared/protocol.js';
import { PROTOCOL } from '../../../shared/constants.js';

const ABC = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', BUDGET = 2700, SILENCE = 9000, enc = new TextEncoder(), sleep = (t) => new Promise((r) => setTimeout(r, t)), now = () => performance.now();
const rnd = () => { const a = new Uint32Array(1); crypto.getRandomValues(a); return a[0]; }, isObj = (d) => !!d && typeof d === 'object';

/** Canale tra due pagine dentro un oggetto di stato riscritto per intero: coda affidabile di messaggi + ultimo pacchetto binario */
export class Pipe {
  constructor() { this.s = rnd().toString(36); this.q = []; this.n = 0; this.a = 0; this.b = null; this.bn = 0; this.rs = null; this.rb = 0; this.dirty = true; this.onJSON = this.onBin = () => {}; }
  sendJSON(o) { const t = JSON.stringify(o); this.q.push([++this.n, JSON.parse(t), enc.encode(t).length + 12]); this.dirty = true; }
  sendBin(b) { this.b = b64(b); this.bn = (this.bn + 1) >>> 0; this.dirty = true; }
  out(max = BUDGET) { const r = []; let z = 0; for (const m of this.q) { if (r.length && z + m[2] > max) break; z += m[2]; r.push([m[0], m[1]]); } this.dirty = false; return { s: this.s, p: this.rs, a: this.a, r, b: this.b, n: this.bn }; }
  /** d arriva da un'altra pagina: si controlla tutto e si lavora su copie (gli oggetti ricevuti sono congelati) */
  in(d) {
    if (!isObj(d) || typeof d.s !== 'string') return; if (this.rs !== d.s) { this.rs = d.s; this.a = 0; this.rb = 0; this.dirty = true; }
    if (d.p === this.s && Number.isFinite(d.a)) while (this.q.length && this.q[0][0] <= d.a) { this.q.shift(); this.dirty = true; }
    if (Array.isArray(d.r)) for (const m of d.r) if (Array.isArray(m) && m[0] === this.a + 1 && isObj(m[1])) { this.a++; this.dirty = true; this.onJSON(JSON.parse(JSON.stringify(m[1]))); }
    if (typeof d.b === 'string' && d.n !== this.rb && d.b.length < 1600) { this.rb = d.n; let u = null; try { u = unb64(d.b); } catch (e) { /* pacchetto rovinato */ } if (u && u.length) this.onBin(u); }
  }
}

/** Tutte le pagine aperte condividono un'unica stanza della piattaforma: il campo "c" dello stato (il codice) dice chi gioca con chi.
 *  Le stanze con nome non sono concesse ovunque, quindi non si usano. Lo stato è uno solo per pagina: scrive soltanto l'ultimo canale aperto. */
const BLANK = { c: null, h: null, v: null, k: null, l: null, to: null, g: null, x: null }; let cur = null;
class Channel {
  constructor(ns, code) { this.ns = ns; this.code = code; this.tick = () => {}; this.dead = false; }
  open() { if (cur && cur !== this) cur.leave(); cur = this; this.un = this.ns.onPeers(() => this.tick(), () => { if (this.dead) return; this.dead = true; this.onDead && this.onDead(); }); return this; }
  all() { return this.ns.peers(); }
  peers() { return this.ns.peers().filter((p) => isObj(p.presence) && p.presence.c === this.code); }
  me() { if (!this.id) { const p = this.ns.peers().find((q) => q.sameTab); if (p) this.id = p.peer; } return this.id; }
  set(o) { if (cur === this && !this.dead) this.ns.presence({ ...BLANK, c: this.code, ...o }).catch((e) => { this.err = e && e.code; }); }
  leave() { if (this.dead) return; this.dead = true; try { this.un && this.un(); } catch (e) { /* già chiusa */ } if (cur === this) { cur = null; this.ns.presence({ ...BLANK }).catch(() => {}); } }
}

/** Telefono che entra: un solo canale verso chi ospita */
class Guest {
  constructor(ch, host) { this.kind = 'claude'; this.redundancy = 14; this.ch = ch; this.host = host; this.p = new Pipe(); this.onJSON = this.onBin = this.onClose = () => {}; this.p.onJSON = (m) => this.onJSON(m); this.p.onBin = (b) => this.onBin(b); this.seen = now(); this.t = 0; this.k = 0; ch.tick = () => this.poll(); ch.onDead = () => this.fail(1006); this.iv = setInterval(() => this.poll(), 33); }
  sendJSON(o) { this.p.sendJSON(o); }
  sendBin(b) { this.p.sendBin(b); }
  poll() {
    if (this.closed) return; const t = now(), any = this.ch.all().find((q) => q.peer === this.host), h = any && isObj(any.presence) && any.presence.c === this.ch.code ? any : null, me = this.ch.me(); if (any && !h) { if (t - (this.away ||= t) > 1500) { this.fail(4002); return; } } else this.away = 0; // chi ospita è ancora sulla pagina ma ha chiuso la stanza
    if (h && h.presence !== this.ref) { this.ref = h.presence; const l = isObj(h.presence.l) && me ? h.presence.l[me] : null; if (h.presence.x) { this.fail(4002); return; } this.seen = t; if (isObj(l) && l.p === this.p.s) this.p.in(l); if (this.closed) return; }
    if (t - this.seen > SILENCE) { this.fail(1006); return; } if (this.p.dirty || t - this.t > 700) { this.t = t; this.ch.set({ v: PROTOCOL, to: this.host, k: ++this.k, g: this.p.out() }); }
  }
  fail(c) { if (this.closed) return; this.stop(); this.ch.leave(); this.onClose(c); }
  stop() { this.closed = true; clearInterval(this.iv); }
  close() { if (this.closed) return; this.ch.set({ g: this.p.out(), k: ++this.k, x: this.p.q.length ? null : 1 }); this.stop(); setTimeout(() => this.ch.leave(), 600); }
}

/** Telefono che ospita: arbitro della partita + un canale per ogni pagina che si collega */
function host(ch, core, tr) {
  const L = new Map(); let t0 = 0, k = 0, closed = false;
  const link = (peer) => { const p = new Pipe(), l = { p, me: null, seen: now(), ref: null }; const w = (l.w = { sendJSON: (o) => p.sendJSON(o), sendBin: (b) => p.sendBin(b), close: () => {} }); p.onJSON = (m) => { if (m.t === 'hello') { if (l.me) return; const r = core.join(w, m); if (r.err) w.sendJSON({ t: 'err', e: r.err }); else l.me = r; } else if (l.me) { core.onJSON(l.me, m); if (m.t === 'leave') l.me = null; } }; p.onBin = (b) => { if (l.me) core.onBin(l.me, b); }; L.set(peer, l); return l; };
  const drop = (peer, l) => { L.delete(peer); if (l.me && l.me.link === l.w) core.leave(l.me, false); l.me = null; };
  const tick = () => {
    if (closed) return; const t = now(), me = ch.me(), P = ch.peers(), here = new Set(); let dirty = false;
    if (me) for (const q of P) { const d = q.presence; if (q.sameTab || q.kind !== 'viewer' || !isObj(d) || d.to !== me || !isObj(d.g) || typeof d.g.s !== 'string') continue; here.add(q.peer); let l = L.get(q.peer); if (l && l.p.rs && l.p.rs !== d.g.s) { drop(q.peer, l); l = null; } if (!l) { if (L.size >= 4) continue; l = link(q.peer); } if (l.ref !== d) { l.ref = d; l.seen = t; l.p.in(d.g); } }
    for (const [q, l] of L) { if (t - l.seen > SILENCE || (!here.has(q) && t - l.seen > 2500)) drop(q, l); else if (l.p.dirty) dirty = true; }
    if (dirty || t - t0 > 700) { t0 = t; const o = {}, mx = Math.floor(BUDGET / Math.max(1, L.size)); for (const [q, l] of L) o[q] = l.p.out(mx); ch.set({ h: 1, v: PROTOCOL, k: ++k, l: o }); }
  };
  ch.tick = tick; ch.onDead = () => { const c = tr.onClose; closed = true; clearInterval(iv); c && c(1006); }; const iv = setInterval(tick, 16); const end = tr.close; tr.poll = tick;
  tr.close = () => { if (closed) return; end(); tick(); closed = true; clearInterval(iv); setTimeout(() => ch.set({ x: 1, k: ++k }), 350); setTimeout(() => ch.leave(), 1100); }; return tr;
}

const MSG = { off: 'Il gioco online in questa pagina richiede l’accesso a Claude con un account invitato. Intanto puoi allenarti contro il computer.', slow: 'La stanza condivisa di Claude non risponde. Riprova tra qualche secondo, oppure allenati contro il computer.' };
export function claudeRoom(app) {
  let ns = null, bad = null;
  const get = async () => { if (ns) return ns; try { ns = await window.claude.use('room'); } catch (e) { ns = null; } if (ns) ns.onConnection(() => {}, (e) => { bad = (e && e.code) || 'off'; }); return ns; };
  const up = async (ms) => { const t = now(); while (!ns.connected() && !bad && now() - t < ms) await sleep(80); return ns.connected(); };
  return {
    async ready() { const n = await get(); if (!n || bad) return { ok: false, msg: MSG.off }; if (await up(15000)) return { ok: true }; return { ok: false, msg: bad ? MSG.off : MSG.slow }; },
    async transport(create, code) {
      const n = await get(); if (!n || bad) throw new Error('guest'); if (!(await up(9000))) throw new Error(bad ? 'guest' : 'net');
      try {
        if (!create) { const ch = new Channel(n, code).open(), t = now(); let h = null; while (!h && now() - t < 9000) { h = ch.peers().find((p) => !p.sameTab && p.presence && p.presence.h === 1 && !p.presence.x); if (!h) await sleep(60); } if (!h) { ch.leave(); throw new Error('noroom'); } return new Guest(ch, h.peer); }
        const maps = {}; await Promise.all(app.mapIds.map(async (id) => { maps[id] = await app.assets.json(`maps/${id}.col.json`); }));
        for (let i = 0; i < 5; i++) { let c = ''; for (let j = 0; j < 5; j++) c += ABC[rnd() % 32]; const ch = new Channel(n, c).open(); await sleep(350); if (ch.peers().some((p) => !p.sameTab)) { ch.leave(); continue; } const pr = app.prof, id = app.mapIds.includes(pr.map) ? pr.map : app.mapIds[0], lh = new LocalHost(c, maps, id, pr.mode), tr = lh.connect(); tr.kind = 'host'; return host(ch, lh.core, tr); } throw new Error('busy');
      } catch (e) { if (e && e.code) throw new Error(e.code === 'not_permitted' || e.code === 'not_granted' || e.code === 'revoked' ? 'guest' : 'net'); throw e; }
    },
  };
}
