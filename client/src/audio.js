// Audio: un solo file di effetti con indice (calibrato dopo la decodifica), suoni 3D, riverbero degli interni, ambienti e musica in loop.
const cl = (x, a, b) => Math.min(b, Math.max(a, x));
export class Sound {
  constructor(base = '') { this.base = base; this.ctx = null; this.vol = { master: 0.9, sfx: 1, music: 0.55 }; this.idx = null; this.buf = null; this.off = 0; this.loops = {}; this.last = {}; this.nv = 0; this.muf = 0; }
  /** da chiamare in un gesto dell'utente (tocco): sblocca l'audio su iOS/Android */
  unlock() {
    try { if (!this.ctx) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return; this.ctx = new C({ latencyHint: 'interactive' }); this.graph(); this.load(); } if (this.ctx.state !== 'running') this.ctx.resume().catch(() => {}); } catch (e) { /* audio non disponibile: il gioco continua muto */ }
  }
  graph() {
    const c = this.ctx; this.out = c.createGain(); const comp = c.createDynamicsCompressor(); comp.threshold.value = -14; comp.knee.value = 12; comp.ratio.value = 5; comp.attack.value = 0.002; comp.release.value = 0.16; this.lp = c.createBiquadFilter(); this.lp.type = 'lowpass'; this.lp.frequency.value = 20000; this.sfx = c.createGain(); this.mus = c.createGain(); this.amb = c.createGain(); this.sfx.connect(this.lp); this.amb.connect(this.lp); this.lp.connect(comp); this.mus.connect(comp); comp.connect(this.out); this.out.connect(c.destination);
    this.rev = c.createConvolver(); this.rev.normalize = true; this.rev.buffer = this.ir(1.5, 0.35); this.revG = c.createGain(); this.revG.gain.value = 0; this.sfx.connect(this.revG); this.revG.connect(this.rev); this.rev.connect(this.lp); this.applyVol();
  }
  ir(d, br) { const c = this.ctx, n = (d * c.sampleRate) | 0, b = c.createBuffer(2, n, c.sampleRate); for (let k = 0; k < 2; k++) { const a = b.getChannelData(k); let l = 0; for (let i = 0; i < n; i++) { const t = i / n; l += (Math.random() * 2 - 1 - l) * (br + 0.5 * (1 - t)); a[i] = l * Math.pow(1 - t, 2.6) * (i < 220 ? i / 220 : 1); } } return b; }
  applyVol() { if (!this.ctx) return; const t = this.ctx.currentTime, v = this.vol; this.out.gain.setTargetAtTime(v.master, t, 0.03); this.sfx.gain.setTargetAtTime(v.sfx, t, 0.03); this.amb.gain.setTargetAtTime(v.sfx * 0.55, t, 0.03); this.mus.gain.setTargetAtTime(v.music, t, 0.05); }
  set(k, v) { this.vol[k] = v; this.applyVol(); }
  async dec(u) { const r = await fetch(this.base + u); if (!r.ok) throw new Error(u); const a = await r.arrayBuffer(); return new Promise((ok, no) => { const p = this.ctx.decodeAudioData(a, ok, no); if (p && p.then) p.then(ok, no); }); }
  async load() {
    if (this.loading) return this.loading; return (this.loading = (async () => { try { const [j, b] = await Promise.all([fetch(this.base + 'audio/sfx.json').then((r) => r.json()), this.dec('audio/sfx.mp3')]); const d = b.getChannelData(0), n = Math.min(d.length, (0.4 * b.sampleRate) | 0); let m = 0, at = 0; for (let i = 0; i < n; i++) { const v = Math.abs(d[i]); if (v > m) m = v; } for (let i = 0; i < n; i++) if (Math.abs(d[i]) > m * 0.5) { at = i; break; } this.off = m > 0.1 ? at / b.sampleRate - j.sync : 0; this.idx = j.s; this.buf = b; for (const k in this.want || {}) this.loop(k, this.want[k]); } catch (e) { this.loading = null; } })());
  }
  now() { return this.ctx ? this.ctx.currentTime : 0; }
  /** ascoltatore: posizione e direzione della camera */
  listen(x, y, z, yaw) { this.lx = x; this.ly = y; this.lz = z; this.lyaw = yaw; }
  /** o: {v volume, r intonazione, p:[x,y,z], d ritardo, lo filtro passa-basso, ref distanza di riferimento, max} */
  play(k, o = {}) {
    const c = this.ctx; if (!c || !this.buf || c.state !== 'running') return null; const L = this.idx[k]; if (!L) return null; if (this.nv > 34 && !o.pri) return null; let i = (Math.random() * L.length) | 0; if (L.length > 1 && this.last[k] === i) i = (i + 1) % L.length; this.last[k] = i; const [t0, d] = L[i], t = c.currentTime + (o.d || 0); let g = o.v ?? 1, pan = 0, lo = o.lo || 0, dl = 0;
    if (o.p) { const dx = o.p[0] - this.lx, dy = o.p[1] - this.ly, dz = o.p[2] - this.lz, D = Math.hypot(dx, dy, dz), ref = o.ref || 4; g *= ref / (ref + Math.max(0, D - ref * 0.5) * (o.roll ?? 1)); if (g < 0.004) return null; const s = Math.sin(this.lyaw), q = Math.cos(this.lyaw), rx = dx * q - dz * s, f = -(dx * s + dz * q); pan = D > 0.3 ? cl((rx / Math.max(D, 0.5)) * 0.9, -0.95, 0.95) : 0; const back = f < 0 ? 0.35 * Math.min(1, -f / Math.max(D, 0.5)) : 0; const hf = 19000 * Math.exp(-D / (o.air || 60)) * (1 - back) * (o.occ ? 0.16 : 1); lo = lo ? Math.min(lo, hf) : hf; if (o.occ) g *= 0.62; dl = D > 12 ? D / 340 : 0; }
    const s = c.createBufferSource(); s.buffer = this.buf; s.playbackRate.value = (o.r || 1) * (1 + (Math.random() - 0.5) * (o.j ?? 0.05)); const G = c.createGain(); G.gain.value = g; let n = s; if (lo && lo < 17000) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = Math.max(180, lo); n.connect(f); n = f; } n.connect(G); n = G; if (pan && c.createStereoPanner) { const p = c.createStereoPanner(); p.pan.value = pan; n.connect(p); n = p; } n.connect(o.ui ? this.out : this.sfx); s.start(t + dl, Math.max(0, t0 + this.off), d + 0.02); this.nv++; s.onended = () => { this.nv--; try { G.disconnect(); } catch (e) { /* già scollegato */ } }; return { s, G };
  }
  ui(k, v = 1) { return this.play(k, { v, ui: true, j: 0, pri: 1 }); }
  /** loop: 'music' o 'amb_<mappa>' con dissolvenza */
  async loop(k, on, v = 1) {
    this.want = this.want || {}; this.want[k] = on; const c = this.ctx; if (!c) return; const cur = this.loops[k]; if (!on) { if (cur) { const t = c.currentTime; cur.G.gain.cancelScheduledValues(t); cur.G.gain.setTargetAtTime(0, t, 0.35); cur.s.stop(t + 1.6); delete this.loops[k]; } return; } if (cur || (this.lp_ && this.lp_[k])) return; (this.lp_ ||= {})[k] = 1;
    try { const b = (this.lb ||= {})[k] || (this.lb[k] = await this.dec(`audio/${k}.mp3`)); if (!this.want[k]) return; const s = c.createBufferSource(), G = c.createGain(); s.buffer = b; s.loop = true; const pad = 0.055; if (b.duration > 3) { s.loopStart = pad; s.loopEnd = b.duration - pad * 0.4; } G.gain.value = 0; G.gain.setTargetAtTime(v, c.currentTime, 0.8); s.connect(G); G.connect(k === 'music' ? this.mus : this.amb); s.start(0, pad); this.loops[k] = { s, G }; } catch (e) { /* loop facoltativo */ } finally { this.lp_[k] = 0; }
  }
  /** riverbero (interni) e ovattamento (esplosioni, salute bassa, morte) */
  env(indoor, muffle = 0) { if (!this.ctx) return; const t = this.ctx.currentTime; this.revG.gain.setTargetAtTime(indoor ? 0.30 : 0.05, t, 0.25); if (Math.abs(muffle - this.muf) > 0.02) { this.muf = muffle; this.lp.frequency.setTargetAtTime(20000 * Math.pow(0.03, muffle), t, 0.08); } }
  suspend(v) { if (this.ctx) { v ? this.ctx.suspend().catch(() => {}) : this.ctx.resume().catch(() => {}); } }
}
