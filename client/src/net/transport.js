// Trasporti intercambiabili: stesso contratto {onJSON,onBin,onClose,sendJSON,sendBin,close}
import { RoomCore } from '../../../shared/roomcore.js';

export class WsTransport {
  constructor(url) { this.url = url; this.kind = 'server'; this.redundancy = 0; this.onJSON = this.onBin = this.onClose = () => {}; }
  open(timeout = 9000) {
    return new Promise((ok, ko) => {
      const ws = (this.ws = new WebSocket(this.url)); ws.binaryType = 'arraybuffer'; let done = false; const t = setTimeout(() => { if (!done) { done = true; try { ws.close(); } catch {} ko(new Error('timeout')); } }, timeout);
      ws.onopen = () => { done = true; clearTimeout(t); ok(); }; ws.onerror = () => { if (!done) { done = true; clearTimeout(t); ko(new Error('net')); } };
      ws.onmessage = (e) => { if (typeof e.data === 'string') { let m; try { m = JSON.parse(e.data); } catch { return; } this.onJSON(m); } else this.onBin(new Uint8Array(e.data)); };
      ws.onclose = (e) => { if (done && !this.closed) { this.closed = true; this.onClose(e.code); } };
    });
  }
  sendJSON(o) { if (this.ws.readyState === 1) this.ws.send(JSON.stringify(o)); }
  sendBin(b) { if (this.ws.readyState === 1) this.ws.send(b); }
  close() { this.closed = true; try { this.ws.close(1000); } catch {} }
}

/** Autorità nella stessa pagina: allenamento offline e telefono che ospita la stanza Claude */
export class LocalHost {
  constructor(code, maps, map, mode, onResult) { this.core = new RoomCore(code, { maps, defaultMap: map, now: () => performance.now(), rand: () => { const a = new Uint32Array(1); crypto.getRandomValues(a); return a[0] / 4294967296; }, onResult }); if (mode) this.core.set.mode = mode; this.timer = setInterval(() => this.core.update(), 1000 / 60); }
  connect() { const t = { kind: 'local', redundancy: 0, host: this, onJSON() {}, onBin() {}, onClose() {} }; let me = null; const core = this.core, link = { sendJSON: (o) => { const s = JSON.stringify(o); queueMicrotask(() => t.onJSON(JSON.parse(s))); }, sendBin: (b) => queueMicrotask(() => t.onBin(b)), close: () => {} };
    t.sendJSON = (o) => { if (o.t === 'hello') { const p = core.join(link, o); if (p.err) link.sendJSON({ t: 'err', e: p.err }); else me = p; } else if (me) core.onJSON(me, JSON.parse(JSON.stringify(o))); }; t.sendBin = (b) => { if (me) core.onBin(me, b); }; t.open = async () => {}; t.close = () => { if (me) core.leave(me, true); this.stop(); }; return t; }
  stop() { clearInterval(this.timer); }
}
