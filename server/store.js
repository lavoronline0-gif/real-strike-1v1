// Archivio risultati testa a testa su file JSON (scrittura atomica e differita).
import { readFileSync, writeFileSync, renameSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
export class Store {
  constructor(file) { this.file = file; this.d = { pairs: {} }; try { this.d = JSON.parse(readFileSync(file, 'utf8')); } catch {} this.t = null; }
  key(a, b) { return [a, b].sort().join('|'); }
  record(res) { const [a, b] = res.players; if (!a?.pid || !b?.pid || a.pid === 'bot' || b.pid === 'bot' || !res.winner) return; const k = this.key(a.pid, b.pid), e = (this.d.pairs[k] ||= { w: {}, n: 0 }); e.n++; e.w[res.winner] = (e.w[res.winner] || 0) + 1; e.last = Date.now(); this.save(); }
  pair(a, b) { const e = this.d.pairs[this.key(a, b)]; return e ? { t: e.n, [a]: e.w[a] || 0, [b]: e.w[b] || 0 } : null; }
  save() { clearTimeout(this.t); this.t = setTimeout(() => { try { mkdirSync(dirname(this.file), { recursive: true }); writeFileSync(this.file + '.tmp', JSON.stringify(this.d)); renameSync(this.file + '.tmp', this.file); } catch (e) { console.error('store', e.message); } }, 500); this.t.unref?.(); }
}
