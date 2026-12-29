// Server di gioco: file statici + WebSocket. L'autorità sulla partita è qui (shared/match.js).
import http from 'node:http';
import { createReadStream, existsSync, readdirSync, readFileSync, statSync } from 'node:fs';
import { extname, join, normalize, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { randomInt, randomBytes } from 'node:crypto';
import zlib from 'node:zlib';
import { WebSocketServer } from 'ws';
import { RoomCore } from '../shared/roomcore.js';
import { Store } from './store.js';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '..'), DIST = join(ROOT, 'dist'), PORT = +(process.env.PORT || 8080);
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.glb': 'model/gltf-binary', '.mp4': 'video/mp4', '.bin': 'application/octet-stream', '.jpg': 'image/jpeg', '.png': 'image/png', '.webp': 'image/webp', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.woff2': 'font/woff2', '.wasm': 'application/wasm', '.ktx2': 'image/ktx2', '.svg': 'image/svg+xml', '.webmanifest': 'application/manifest+json', '.ico': 'image/x-icon' };
const maps = {}; const MD = process.env.MAPS_DIR || join(ROOT, 'shared/maps'); for (const f of existsSync(MD) ? readdirSync(MD) : []) if (f.endsWith('.json')) maps[f.slice(0, -5)] = JSON.parse(readFileSync(join(MD, f), 'utf8'));
const store = new Store(process.env.DATA_FILE || join(ROOT, 'data/stats.json'));

// ---------- file statici con compressione in cache ----------
const gz = new Map();
const server = http.createServer((req, res) => {
  let p; try { p = decodeURIComponent(new URL(req.url, 'http://x').pathname); } catch { res.writeHead(400).end(); return; }
  if (p === '/healthz') { res.writeHead(200, { 'content-type': 'application/json' }).end(JSON.stringify({ ok: 1, rooms: rooms.size })); return; }
  if (req.method !== 'GET' && req.method !== 'HEAD') { res.writeHead(405).end(); return; }
  if (p.endsWith('/')) p += 'index.html'; const f = normalize(join(DIST, p)); if (!f.startsWith(DIST)) { res.writeHead(403).end(); return; }
  let st; try { st = statSync(f); if (!st.isFile()) throw 0; } catch { res.writeHead(404, { 'content-type': 'text/plain' }).end('404'); return; }
  const ext = extname(f), tag = `"${st.size.toString(36)}-${Math.floor(st.mtimeMs).toString(36)}"`, h = { 'content-type': MIME[ext] || 'application/octet-stream', etag: tag, 'cache-control': ext === '.html' ? 'no-cache' : 'public, max-age=3600, stale-while-revalidate=604800', 'x-content-type-options': 'nosniff' };
  if (req.headers['if-none-match'] === tag) { res.writeHead(304, h).end(); return; }
  if (/\.(html|js|css|json|glb|bin|svg|wasm|wav)$/.test(ext) && /\bgzip\b/.test(req.headers['accept-encoding'] || '')) {
    let z = null; try { z = statSync(f + '.gz'); if (!z.isFile() || z.mtimeMs + 2000 < st.mtimeMs) z = null; } catch { z = null; }
    if (z) { h['content-encoding'] = 'gzip'; h.vary = 'accept-encoding'; h['content-length'] = z.size; res.writeHead(200, h); req.method === 'HEAD' ? res.end() : createReadStream(f + '.gz').pipe(res); return; } // versione già compressa da build.mjs
    const k = f + tag; let b = gz.get(k); if (!b) { b = zlib.gzipSync(readFileSync(f), { level: 6 }); gz.set(k, b); } h['content-encoding'] = 'gzip'; h.vary = 'accept-encoding'; h['content-length'] = b.length; res.writeHead(200, h); req.method === 'HEAD' ? res.end() : res.end(b); return;
  }
  h['content-length'] = st.size; h['accept-ranges'] = 'bytes'; const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
  if (m && (m[1] || m[2])) { const a = m[1] ? +m[1] : st.size - +m[2], b = m[1] && m[2] ? Math.min(+m[2], st.size - 1) : st.size - 1; if (a > b || a < 0) { res.writeHead(416).end(); return; } h['content-range'] = `bytes ${a}-${b}/${st.size}`; h['content-length'] = b - a + 1; res.writeHead(206, h); if (req.method === 'HEAD') res.end(); else createReadStream(f, { start: a, end: b }).pipe(res); return; }
  res.writeHead(200, h); req.method === 'HEAD' ? res.end() : createReadStream(f).pipe(res);
});

// ---------- stanze ----------
const rooms = new Map(), ABC = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789', tries = new Map();
const newCode = () => { for (;;) { let c = ''; for (let i = 0; i < 5; i++) c += ABC[randomInt(ABC.length)]; if (!rooms.has(c)) return c; } };
class WsLink { constructor(ws) { this.ws = ws; } sendJSON(o) { if (this.ws.readyState === 1) this.ws.send(JSON.stringify(o)); } sendBin(b) { if (this.ws.readyState === 1 && this.ws.bufferedAmount < 65536) this.ws.send(b); } close() { this.ws.close(4001, 'replaced'); } }
const wss = new WebSocketServer({ server, path: '/ws', maxPayload: 4096, perMessageDeflate: false });
wss.on('connection', (ws, req) => {
  const ip = String(req.headers['x-forwarded-for'] || req.socket.remoteAddress).split(',')[0].trim(); let room = null, me = null, link = new WsLink(ws), msgs = 0; ws.alive = true; req.socket.setNoDelay(true);
  const rate = setInterval(() => { msgs = 0; }, 1000); ws.on('pong', () => { ws.alive = true; });
  ws.on('message', (data, bin) => {
    if (++msgs > 200) { ws.close(4008, 'rate'); return; } ws.alive = true;
    try {
      if (bin) { if (room && me) room.onBin(me, new Uint8Array(data.buffer, data.byteOffset, data.byteLength)); return; }
      const m = JSON.parse(data.toString());
      if (m.t === 'hello' && !me) {
        let code = String(m.code || '').toUpperCase().replace(/[^A-Z0-9]/g, '').slice(0, 5);
        if (m.create) { if (rooms.size > 400) { link.sendJSON({ t: 'err', e: 'busy' }); return; } code = newCode(); room = new RoomCore(code, { maps, now: () => performance.now(), rand: () => randomBytes(4).readUInt32LE() / 4294967296, onResult: (r) => store.record(r) }); if (maps[m.map]) room.set.map = m.map; if (m.mode) room.set.mode = m.mode; rooms.set(code, room); }
        else { const t = tries.get(ip) || { n: 0, at: Date.now() }; if (Date.now() - t.at > 60000) { t.n = 0; t.at = Date.now(); } if (++t.n > 30) { link.sendJSON({ t: 'err', e: 'slow' }); return; } tries.set(ip, t); room = rooms.get(code); if (!room) { link.sendJSON({ t: 'err', e: 'noroom' }); room = null; return; } }
        const p = room.join(link, m); if (p.err) { link.sendJSON({ t: 'err', e: p.err }); room = null; return; } me = p; if (room.players.length === 2) { const [a, b] = room.players, h = store.pair(a.pid, b.pid); if (h && (!room.h2h || h.t > room.h2h.t)) { room.h2h = h; room.sync(); } } return;
      }
      if (me) { room.onJSON(me, m); if (m.t === 'leave') { me = null; room = null; } }
    } catch (e) { if (process.env.DEBUG) console.error(e); }
  });
  ws.on('close', () => { clearInterval(rate); if (room && me && me.link === link) room.leave(me, false); me = null; });
  ws.on('error', () => {});
});
setInterval(() => { for (const ws of wss.clients) { if (!ws.alive) { ws.terminate(); continue; } ws.alive = false; ws.ping(); } for (const [k, t] of tries) if (Date.now() - t.at > 120000) tries.delete(k); }, 12000).unref();
// ciclo di simulazione: tick fisso a 60 Hz con correzione della deriva
let next = performance.now(); (function loop() { const now = performance.now(); for (const [c, r] of rooms) { try { r.update(); } catch (e) { console.error('room', c, e); rooms.delete(c); } if (r.emptyT > 60) rooms.delete(c); } next += 1000 / 60; if (next < now - 100) next = now; setTimeout(loop, Math.max(0, next - performance.now())); })();
server.listen(PORT, () => console.log(`REAL STRIKE 1V1 → http://localhost:${PORT}  (mappe: ${Object.keys(maps).join(', ') || 'nessuna'})`));
export { server, rooms, wss };
