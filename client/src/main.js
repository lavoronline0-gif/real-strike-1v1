// REAL STRIKE 1V1 — avvio, ciclo principale, stanze e connessione.
import { Gfx, TIERS } from './gfx/gfx.js';
import { Assets, fileUrl } from './assets.js';
import { Astc } from './gfx/astc.js';
import { Sound } from './audio.js';
import { Input } from './input.js';
import { Profile } from './profile.js';
import { Hud } from './ui/hud.js';
import { Menu, ERR } from './ui/menu.js';
import { Showcase } from './gfx/showcase.js';
import { Viewmodel } from './gfx/viewmodel.js';
import { FX } from './gfx/fx.js';
import { Ents } from './gfx/ents.js';
import { Clips } from './gfx/rig.js';
import { Game } from './game.js';
import { Session } from './net/session.js';
import { WsTransport, LocalHost } from './net/transport.js';
import { claudeRoom } from './net/claude.js';
import { $ } from './ui/dom.js';
import { MAPS } from './data.js';

const isMobile = () => matchMedia('(pointer:coarse)').matches || navigator.maxTouchPoints > 1, sleep = (t) => new Promise((r) => setTimeout(r, t));
class App {
  constructor() {
    this.root = $('#app'); this.canvas = $('#c'); this.prof = new Profile(); this.coarse = isMobile(); this.session = null; this.res = null; this.online = null; this.mapIds = Object.keys(MAPS); this.W = 844; this.H = 390; this.u = 1; this.rot = false; this.q = new URLSearchParams(location.search);
    try { this.gfx = new Gfx(this.canvas); } catch (e) { this.fatal('Questo browser non supporta WebGL 2: aggiornalo o usa Chrome/Safari recente.'); throw e; }
    if ((this.coarse || this.q.has('astc')) && this.q.get('astc') !== '0') { const c = new Astc(this.gfx); if (c.ok) this.gfx.astc = c; } this.assets = new Assets(this.gfx); this.sound = new Sound(); this.game = null; this.hud = new Hud(this, $('#hud')); this.input = new Input(this, $('#hud')); this.show = new Showcase(this); this.game = new Game(this); this.menu = new Menu(this, $('#ui')); this.tier0(); this.applySettings();
    addEventListener('resize', () => this.layout()); addEventListener('orientationchange', () => setTimeout(() => this.layout(), 250)); setInterval(() => this.prof.beat(), 2000); addEventListener('pagehide', () => this.prof.beat(true)); document.addEventListener('visibilitychange', () => { const h = document.hidden; this.sound.suspend(h); if (!h) { this.t0 = 0; this.wake(); } else this.input.reset(); }); this.canvas.addEventListener('webglcontextlost', (e) => { e.preventDefault(); this.fatal('La scheda grafica è stata sospesa dal telefono. Ricarica la pagina per continuare.', true); });
    for (const e of ['touchend', 'pointerup', 'keydown']) addEventListener(e, () => this.gesture(), { passive: true }); addEventListener('contextmenu', (e) => e.preventDefault()); document.addEventListener('gesturestart', (e) => e.preventDefault()); document.addEventListener('dblclick', (e) => e.preventDefault(), { passive: false });
    this.layout(); this.frame = this.frame.bind(this);
  }
  fatal(t, reload) { const b = $('#boot'); b.classList.remove('out'); b.style.display = ''; $('#b-msg').textContent = t; if (reload) b.onclick = () => location.reload(); }

  // ---------- schermo ----------
  layout() {
    const w = innerWidth, h = innerHeight, rot = this.coarse && h > w * 1.08; this.rot = rot; const W = (this.W = rot ? h : w), H = (this.H = rot ? w : h), s = this.root.style; this.root.classList.toggle('rot', rot); s.width = W + 'px'; s.height = H + 'px'; s.transform = rot ? `translateX(${w}px) rotate(90deg)` : 'none'; const u = Math.min(W / 844, H / 390); this.u = this.coarse ? Math.max(0.62, Math.min(1.7, u)) : Math.max(0.62, Math.min(1.75, u)); document.documentElement.style.setProperty('--u', this.u + 'px'); document.documentElement.style.setProperty('--sh', H + 'px'); this.gfx.size();
  }
  canFull() { const d = document.documentElement; return !!(d.requestFullscreen || d.webkitRequestFullscreen) && !matchMedia('(display-mode: standalone),(display-mode: fullscreen)').matches; }
  async fullscreen(force) { const d = document, r = d.documentElement; try { if (d.fullscreenElement && !force) { await d.exitFullscreen(); return; } if (!d.fullscreenElement) await (r.requestFullscreen ? r.requestFullscreen({ navigationUI: 'hide' }) : r.webkitRequestFullscreen()); } catch (e) { /* non consentito qui */ } try { await screen.orientation.lock('landscape'); } catch (e) { /* iPhone: basta ruotare il telefono */ } }
  /** Schermo sempre acceso in stanza e in partita. Dove il blocco dello schermo non è concesso (pagina incorporata) si usa un minuscolo filmato nero con traccia audio muta. */
  async wake() {
    if (document.hidden || !((this.game && this.game.on) || (this.session && this.session.tr.kind !== 'local'))) return; if (this.wl && !this.wl.released) return;
    try { if (!navigator.wakeLock) throw new Error('assente'); this.wl = await navigator.wakeLock.request('screen'); } catch (e) {
      let v = this.film; if (!v) { v = this.film = document.createElement('video'); v.className = 'film'; v.setAttribute('playsinline', ''); v.muted = /iPhone|iPad|Macintosh/.test(navigator.userAgent); v.src = 'fx/sveglio.mp4'; v.addEventListener('timeupdate', () => { if (v.currentTime > 2.5) v.currentTime = 0.1; }); $('#app').append(v); } v.play().catch(() => { /* facoltativo */ });
    }
  }
  sleepy() { try { if (this.wl) this.wl.release(); } catch (e) { /* già rilasciato */ } this.wl = null; if (this.film) this.film.pause(); }
  gesture() { this.sound.unlock(); }
  buzz(ms) { if (ms > 0 && this.prof.s.vib && navigator.vibrate) { try { navigator.vibrate(ms); } catch (e) { /* facoltativo */ } } }

  // ---------- qualità e impostazioni ----------
  tier0() {
    let r = ''; try { const gl = this.gfx.gl, x = gl.getExtension('WEBGL_debug_renderer_info'); r = String(gl.getParameter(x ? x.UNMASKED_RENDERER_WEBGL : gl.RENDERER)); } catch (e) { /* nome GPU non disponibile */ } this.gpu = r; const mem = navigator.deviceMemory || 6, m = (x) => x.test(r); let t = 'high'; if (this.coarse) { t = 'medium'; if (m(/Apple/)) t = (navigator.hardwareConcurrency || 6) >= 6 ? 'high' : 'medium'; const a = /Adreno[^0-9]*(\d{3})/.exec(r), g = /Mali-G(\d+)/.exec(r); if (a) t = +a[1] >= 725 ? 'high' : +a[1] >= 610 ? 'medium' : 'low'; if (g) { const n = +g[1]; t = n === 77 || n === 78 || (n >= 610 && n !== 610) ? 'high' : n >= 57 ? 'medium' : 'low'; } if (m(/Immortalis|Xclipse/)) t = 'high'; if (mem < 4) t = 'low'; else if (mem < 6 && t === 'high') t = 'medium'; } else if (m(/SwiftShader|llvmpipe|Software/i)) t = 'low'; this.auto = t;
  }
  applySettings(k) {
    const s = this.prof.s, v = this.sound; const tier = s.q === 'auto' ? this.auto : TIERS[s.q] ? s.q : 'high'; if (this.gfx.tierName !== tier || this.first == null) { this.first = 1; if (this.gfx.tierName !== tier) this.gfx.setTier(tier); } v.set('master', s.vMaster / 100); v.set('sfx', s.vSfx / 100); v.set('music', (s.vMusic / 100) * 0.8); this.hud.opts(s, this.input.touch || this.coarse); if (this.K) this.K.fx.blood = s.blood; if (!this.game || !this.game.on) this.gfx.U.uExp.value = ((this.show.level && this.show.level.exp) || 1) * s.bright;
  }
  /** se il telefono non regge la qualità scelta in automatico, scende di un livello */
  autoTier(dt) { const g = this.gfx; if (this.prof.s.q !== 'auto' || !this.game.on || document.hidden) { this.bad = 0; return; } if (g.scale <= 0.60 && (g.fps || 60) < 48) this.bad = (this.bad || 0) + dt; else this.bad = Math.max(0, (this.bad || 0) - dt * 0.5); if (this.bad > 5) { this.bad = 0; const o = ['low', 'medium', 'high', 'ultra'], i = o.indexOf(g.tierName); if (i > 0) { this.auto = o[i - 1]; g.setTier(this.auto); g.scale = 0.8; this.hud.toast('Qualità grafica ridotta per mantenere il gioco fluido', '', 2600); } } }

  // ---------- risorse condivise ----------
  kit() { return (this.kitP ||= (async () => { const g = this.gfx, a = this.assets, K = { fx: new FX(g, a), ents: new Ents(g, a), vm: new Viewmodel(g, a) }; const [an] = await Promise.all([a.json('data/anims.json'), K.fx.init(), K.ents.init(), K.vm.init(this.prof.skin)]); K.clips = new Clips(an); g.onTier = () => K.fx.motesOn(true); this.K = K; return K; })()); }
  async boot() {
    const bar = $('.b-bar s'), msg = $('#b-msg'), A = this.assets; A.onProgress = (d, t) => { const k = Math.min(1, d / Math.max(t, 24)); bar.style.transform = `scaleX(${k})`; if (this.menu.ld) this.menu.prog(k); }; msg.textContent = 'Carico armi, soldati e ambiente…'; this.probe();
    try { await Promise.all([this.show.init(), document.fonts ? document.fonts.ready : 0]); } catch (e) { console.error(e); this.fatal('Non riesco a caricare i file del gioco. Controlla la connessione e tocca per riprovare.', true); return; }
    bar.style.transform = 'scaleX(1)'; this.t0 = 0; requestAnimationFrame(this.frame); this.show.update(0.016); try { this.gfx.render(0.016); } catch (e) { console.error(e); } this.menu.open('main'); await sleep(120); $('#boot').classList.add('out'); setTimeout(() => ($('#boot').style.display = 'none'), 700); this.sound.loop('music', true, 1); this.ready = true; const c = (this.q.get('r') || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 5); if (c.length === 5) { this.menu.code = c; this.menu.open('join'); } this.preload();
  }
  /** scarica in anticipo la mappa scelta, così la partita parte prima */
  async preload(id = this.prof.map) {
    if (!MAPS[id] || (this.pre ||= new Set()).has(id) || (navigator.connection && navigator.connection.saveData)) return; this.pre.add(id); const get = (u) => fetch(fileUrl(u), { priority: 'low' }), d = `maps/${id}/`;
    try { const J = await (await get(d + 'map.json')).json(), l = new Set([`maps/${id}.col.json`, d + 'geo.bin', d + 'sky.webp', d + 'lm_c.webp', d + 'lm_s.webp']); for (let i = 0; i < J.env; i++) l.add(`${d}env${i}.bin`); if (J.splat) l.add(d + 'splat.webp'); for (const m of Object.values(J.mats)) { if (m.tex) { l.add(m.tex + '_c.webp'); l.add(m.tex + '_n.jpg'); } if (m.ground) { l.add(m.ground.t + '_c.webp'); l.add(m.ground.t + '_n.jpg'); } } for (const u of l) { if (this.game.level && this.game.level.id === id) return; await get(u).then((r) => r.arrayBuffer()); } } catch (e) { this.pre.delete(id); }
  }

  // ---------- connessione ----------
  async probe() {
    this.online = null; this.offMsg = ''; let ok = false; if (window.claude && window.claude.use) { this.cl = this.cl || claudeRoom(this); this.sharing(); const r = await this.cl.ready(); ok = r.ok; this.offMsg = r.msg || ''; } else if (/^https?:$/.test(location.protocol)) { try { const c = new AbortController(), t = setTimeout(() => c.abort(), 7000), r = await fetch('healthz', { cache: 'no-store', signal: c.signal }); clearTimeout(t); ok = r.ok && !!(await r.json()).ok; } catch (e) { ok = false; } } this.online = ok; if (this.menu && ['main', 'play'].includes(this.menu.page)) this.menu.render();
  }
  wsUrl() { const u = new URL('ws', location.href); u.protocol = u.protocol === 'https:' ? 'wss:' : 'ws:'; u.search = ''; u.hash = ''; return u.href; }
  async transport(create, code) { if (this.cl) return this.cl.transport(create, code); const t = new WsTransport(this.wsUrl()); await t.open(); return t; }
  async create() { this.menu.wait('Creo la stanza…', '', 'closeov'); await this.link({ create: true, map: this.mapIds.includes(this.prof.map) ? this.prof.map : this.mapIds[0], mode: this.prof.mode }); }
  async join(code, again) { if (!code || code.length !== 5) return; this.menu.wait('Entro nella stanza…', `Codice ${code}`, 'closeov'); await this.link({ code, token: this.prof.seatFor(code) }); }
  async link(o) {
    const n = (this.ln = (this.ln || 0) + 1); this.drop(); let tr; try { tr = await this.transport(!!o.create, o.code); } catch (e) { if (n !== this.ln) return; this.menu.msg('Connessione non riuscita', ERR[e.message] || ERR.net); return; } if (n !== this.ln || !this.menu.ov.firstChild) { tr.close(); return; }
    const S = (this.session = new Session(tr)); this.wire(S); S.hello({ ...o, ...this.prof.hello() }); S.wd = setTimeout(() => { if (this.session === S && !S.room) { this.drop(); this.menu.msg('Connessione non riuscita', ERR.timeout); } }, 12000);
  }
  async training(lv, map) { const id = this.mapIds.includes(map) ? map : this.mapIds[0]; const col = await this.assets.json(`maps/${id}.col.json`); this.drop(); const h = new LocalHost('SOLO', { [id]: col }, id, 'ten'), tr = h.connect(), S = (this.session = new Session(tr)); this.wire(S); S.bot = 1 + lv; S.hello(this.prof.hello()); }
  drop() { const S = this.session; if (!S) return; this.sleepy(); clearTimeout(S.wd); S.dead = true; this.session = null; try { S.tr.onClose = () => {}; S.tr.close(); } catch (e) { /* già chiusa */ } }
  leave() { const S = this.session; if (S) { try { S.send({ t: 'leave' }); } catch (e) { /* già chiusa */ } } this.prof.seat(); this.drop(); this.menu.over(''); this.toMenu('main'); }
  /** torna alla scena del menu */
  async toMenu(page) { const G = this.game; G.end(); G.menuOpen = false; document.exitPointerLock && document.pointerLockElement && document.exitPointerLock(); if (!this.show.on) { this.menu.loading(this.lastMap || 'industrial', 'Torno al menu…'); G.dispose(); this.assets.resetProgress(); await sleep(30); try { await this.show.init(); } catch (e) { console.error(e); } this.show.view = 'main'; this.show.apply(); this.menu.loaded(); } this.menu.stack = []; this.menu.open(page, false); this.sound.loop('music', true, 1); this.syncOp(); }
  wins() { const S = this.session, r = S && S.room; if (!r) return [0, 0]; const me = r.players.find((p) => p.id === S.id), op = r.players.find((p) => p.id !== S.id); if (!me || !op || op.bot) return [me ? me.wins : 0, op ? op.wins : 0]; const h = r.h2h, l = this.prof.vs(op.pid, op.name); if (h && h[me.pid] != null) return [h[me.pid] | 0, h[op.pid] | 0]; return [l.w, l.l]; }
  pushProfile() { const S = this.session; if (S && S.room) S.send({ t: 'profile', name: this.prof.name, skin: this.prof.skin, loadout: this.prof.loadout }); }
  syncOp() { const S = this.session, r = S && S.room, op = r && r.players.find((p) => p.id !== S.id && !p.bot); this.show.showOp = !!op; if (op) { const k = JSON.stringify([op.skin, op.loadout.primary]); if (k !== this.opK) { this.opK = k; this.show.op(op.skin, op.loadout.primary); } } }
  wire(S) {
    const live = () => this.session === S, on = S.on;
    on.welcome = (m) => { if (!live()) return; clearTimeout(S.wd); this.menu.over(''); if (S.tr.kind === 'local') { S.send({ t: 'start', bot: S.bot - 1 }); return; } this.prof.seat(m.room.code, m.token); this.wake(); this.sentH = null; this.preload(m.room.set.map); if (!S.rec) { this.menu.stack = []; this.menu.open('room', false); this.syncOp(); } S.rec = 0; if (this.game.on) this.menu.over(''); this.h2h(); };
    on.room = (r) => { if (!live()) return; if (S.tr.kind !== 'local') { this.h2h(); this.prof.seat(r.code); if (r.phase === 'lobby') this.preload(r.set.map); } if (this.menu.page === 'room') { const n = r.players.length; if (n > (this.pn || 0) && n === 2) this.sound.ui('uiok', 0.8); this.pn = n; this.syncOp(); this.menu.render(); } else if (this.menu.page === 'result') this.menu.render(); };
    on.load = (m) => { if (live()) this.loadMatch(S, m); };
    on.begin = () => { if (!live()) return; this.menu.loaded(); this.menu.close(); this.menu.over(''); this.res = null; this.remap = null; this.game.begin(false); this.wake(); };
    on.ev = (e) => { if (live() && this.game.ready) this.game.event(e); }; on.snap = (s) => { if (live() && this.game.ready) this.game.snap(s); };
    on.result = (m) => { if (live()) this.result(S, m); };
    on.gone = (m) => { if (!live() || m.id === S.id) return; if (this.game.on) this.hud.toast(`L’altro giocatore ha perso la connessione: attendo ${m.wait} secondi`, 'warn', 6000); };
    on.left = (m) => { if (!live() || m.id === S.id) return; if (this.menu.page === 'result' && this.res) { this.res.gone = true; this.menu.render(); } else if (this.menu.page === 'room') { this.pn = 1; this.syncOp(); this.menu.render(); } else if (this.game.on) this.hud.toast('L’altro giocatore ha lasciato la partita', 'warn', 4000); };
    on.lobby = (m) => { if (!live()) return; this.toMenu('room'); if (m.why === 'load') this.menu.msg('Caricamento interrotto', 'Uno dei due telefoni non è riuscito a caricare la mappa in tempo. Riprovate.'); };
    on.emote = (m) => { if (!live() || !this.game.on) return; const p = S.room.players.find((q) => q.id === m.id); this.hud.emote(m.i, m.id === S.id, p ? p.name : ''); if (m.id !== S.id) this.sound.ui('beep', 0.4); };
    on.err = (m) => { if (!live()) return; clearTimeout(S.wd); if (S.rec) { this.lost(S, m.e); return; } this.drop(); this.prof.seat(); this.menu.msg('Non riesco a entrare', ERR[m.e] || ERR.net); if (this.menu.page !== 'join') this.menu.render(); };
    on.close = (c) => { if (live()) this.reconnect(S, c); };
  }
  h2h() { const S = this.session, r = S && S.room; if (!r || r.players.length < 2) { this.sentH = null; return; } const op = r.players.find((p) => p.id !== S.id); if (!op || op.bot || this.sentH === op.pid) return; this.sentH = op.pid; const h = this.prof.vs(op.pid, op.name); this.prof.save(); if (h.w + h.l > 0) S.send({ t: 'h2h', w: h.w, l: h.l }); }
  emote(i) { if (this.session) this.session.send({ t: 'emote', i }); }
  async reconnect(S, code) {
    if (S.rec || S.dead) return; if (!S.room || code === 4001 || code === 4002) { this.drop(); if (code === 4002) this.prof.seat(); this.menu.over(''); this.toMenu('main').then(() => { if (code === 4001) this.menu.msg('Sessione aperta altrove', 'Questa partita è stata ripresa da un’altra pagina.'); if (code === 4002) this.menu.msg('Stanza chiusa', 'Il giocatore che ospitava la partita è uscito.'); }); return; } S.rec = 1; const t0 = performance.now(); this.menu.wait('Connessione persa', 'Provo a rientrare nella partita…', 'cancelrec');
    while (this.session === S && performance.now() - t0 < 42000) { try { const tr = await this.transport(false, S.room.code); if (this.session !== S) { tr.close(); return; } S.bind(tr); S.hello({ code: S.room.code, token: S.token, ...this.prof.hello() }); await sleep(3500); if (!S.rec) return; tr.onClose = () => {}; tr.close(); } catch (e) { /* si riprova */ } await sleep(1200); } if (this.session === S) this.lost(S);
  }
  lost(S, e) { this.drop(); this.prof.seat(); this.menu.over(''); this.toMenu('main').then(() => this.menu.msg('Partita terminata', e === 'noroom' ? 'La stanza non esiste più.' : 'Non sono riuscito a ristabilire la connessione in tempo.')); }

  // ---------- partita ----------
  async loadMatch(S, m) {
    this.lastMap = m.map; const same = this.game.level && this.game.level.id === m.map; this.menu.over(''); if (!same || !this.game.on) this.menu.loading(m.map); this.game.end(); this.sound.loop('music', false); this.assets.resetProgress(); await sleep(40); if (this.show.on) this.show.hide();
    try { const ok = await this.game.load(S, m.map, (t) => this.menu.prog(t === 'Shader' ? 1 : 0, t === 'Shader' ? 'Preparo la grafica…' : 'Carico la mappa…')); if (!ok || this.session !== S) return; } catch (e) { console.error(e); if (this.session !== S) return; this.leave(); this.menu.msg('Caricamento non riuscito', 'Alcuni file della mappa non sono arrivati. Controlla la connessione e riprova.'); return; }
    S.send({ t: 'loaded' }); if (m.resume) { this.menu.loaded(); this.menu.close(); this.game.begin(true); this.wake(); } else this.menu.prog(1, 'In attesa dell’avversario…');
  }
  pause(v) { const G = this.game; if (!G.on || G.over) return; G.menuOpen = v; this.input.enable(!v); this.hud.r.classList.toggle('dim', v); if (v) { this.menu.r.classList.remove('off'); this.menu.pause(); } else this.menu.over(''); }
  result(S, m) {
    const r = m.r, room = S.room, G = this.game, me = room.players.find((p) => p.id === S.id), op = room.players.find((p) => p.id !== S.id) || G.op, find = (p) => (p ? r.players.find((q) => q.pid === p.pid) : null), a = find(me) || { name: this.prof.name }, b = find(op) || r.players.find((q) => q !== a), win = r.winner != null && r.winner === me.pid, bot = !!(op && op.bot); this.res = { me: a, op: b, win, draw: r.winner == null, map: r.map, mode: r.mode, abandoned: r.abandoned, bot, gone: !room.players.some((p) => p.id !== S.id) };
    const s = this.prof.stats; s.games++; if (win) s.wins++; s.kills += a.k | 0; s.deaths += a.d | 0; s.heads += a.hs | 0; s.shots += a.shots | 0; s.hits += a.hits | 0; s.best = Math.max(s.best, a.best | 0); s.time += Math.round((performance.now() - (G.stats0 || performance.now())) / 1000); for (const k in G.wk || {}) s.wk[k] = (s.wk[k] || 0) + G.wk[k]; G.wk = {}; if (!bot && op) { const h = this.prof.vs(op.pid, op.name); if (r.winner != null) win ? h.w++ : h.l++; } this.prof.save();
    clearTimeout(this.rt); this.rt = setTimeout(async () => { if (this.session !== S || !this.res) return; this.menu.over(''); G.menuOpen = false; this.menu.r.classList.remove('off'); await this.toResult(S); }, G.on ? 3300 : 0);
  }
  async toResult(S) { if (this.session !== S || !this.res) return; this.game.on && this.input.enable(false); this.hud.show(false); this.menu.stack = []; this.menu.page = 'result'; this.menu.r.dataset.p = 'result'; this.menu.render(true); }
  rematch() { const S = this.session; if (!S) return; if (this.res && this.res.bot) { S.send({ t: 'rematch' }); return; } S.send({ t: 'rematch', map: this.remap || undefined }); this.menu.render(); }
  canShare() { return !!navigator.share && !this.cl; }
  /** pagina su claude.ai: il tasto "Invita" apre la condivisione e compare solo a chi può usarla */
  async sharing() {
    if (this.shc !== undefined) return; this.shc = null; const upd = () => { const k = `${this.canInvite()}${this.isPrivate()}`; if (k !== this.shk && this.menu && ['play', 'room'].includes(this.menu.page)) this.menu.render(); this.shk = k; };
    try { const ui = await window.claude.use('ui'); if (!ui || !ui.share) return; this.shc = await ui.share({ change: (s) => { this.shs = s; if (this.shc) upd(); } }); upd(); } catch (e) { this.shc = null; }
  }
  canInvite() { const s = this.shs; return !!(this.shc && s && !s.disabled && s.action !== 'export' && s.action !== 'copy'); }
  isPrivate() { return this.canInvite() && this.shs.access === 'owner'; }
  invitePage() { if (this.shc) this.shc.set({ open: true }).catch(() => { /* rifiutato: resta il tasto della pagina */ }); }
  invite() { const c = this.session.room.code; return this.cl ? { text: `REAL STRIKE 1V1 — entra con il codice ${c}` } : { text: `REAL STRIKE 1V1 — entra con il codice ${c}`, url: `${location.origin}${location.pathname}?r=${c}` }; }
  async copy() { const c = this.session.room.code; let ok = false; try { await navigator.clipboard.writeText(c); ok = true; } catch (e) { try { const t = document.createElement('textarea'); t.value = c; t.style.cssText = 'position:fixed;opacity:0'; document.body.appendChild(t); t.select(); ok = document.execCommand('copy'); t.remove(); } catch (x) { ok = false; } } const b = document.querySelector('[data-a="copy"]'); if (b) b.lastChild.textContent = ok ? 'Copiato' : c; }
  async share() { try { await navigator.share({ title: 'Real Strike 1v1', ...this.invite() }); } catch (e) { /* annullato */ } }

  // ---------- ciclo ----------
  frame(t) { requestAnimationFrame(this.frame); if (!this.t0) this.t0 = t - 16; const dt = Math.min(0.1, (t - this.t0) / 1000); this.t0 = t; if (dt <= 0) return; this.step(dt); }
  step(dt) { const g = this.gfx, G = this.game; if (G.on && G.ready) G.frame(dt); else if (this.show.on) this.show.update(dt); else return; if (this.session && this.session.tr.poll) this.session.tr.poll(); g.render(dt); g.adapt(dt); this.autoTier(dt); }
}
const app = (window.app = new App()); app.boot();
