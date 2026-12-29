// Comprime la geometria di una mappa: riordina i triangoli per la GPU, quantizza, codifica per differenze e comprime (gzip).
// Uso: node tools/packgeo.mjs <id> …   — riscrive client/static/maps/<id>/geo.bin e map.json (pk:1); l'originale resta in $RAW (se impostato)
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs'; import { gzipSync, constants } from 'node:zlib'; import { join, dirname } from 'node:path'; import { fileURLToPath } from 'node:url';
import { MeshoptEncoder } from 'meshoptimizer';
await MeshoptEncoder.ready; const R = join(dirname(fileURLToPath(import.meta.url)), '..'); const PS = 4096, US = 16384;
for (const id of process.argv.slice(2)) {
  const d = join(R, 'client/static/maps', id), J = JSON.parse(readFileSync(join(d, 'map.json'), 'utf8')); if (J.pk) { console.log(id, 'già compressa'); continue; }
  const file = readFileSync(join(d, 'geo.bin')), B = file.buffer.slice(file.byteOffset, file.byteOffset + file.byteLength); if (process.env.RAW) { mkdirSync(process.env.RAW, { recursive: true }); writeFileSync(join(process.env.RAW, `${id}_geo.bin`), file); writeFileSync(join(process.env.RAW, `${id}_map.json`), JSON.stringify(J)); }
  let N = 0, C = 0; for (const q of J.meshes) { N += q.n; C += q.c; } const V = new Uint8Array(N * 26), I = new Uint8Array(C * 3); let vo = 0, io = 0, NN = 0; const parts = [];
  for (const q of J.meshes) {
    const n = q.n, idx = q.w ? new Uint32Array(B.slice(q.i, q.i + q.c * 4)) : Uint32Array.from(new Uint16Array(B, q.i, q.c)), m = J.mats[q.m], keep = m.decal || m.blend; let map;
    if (keep) { map = new Uint32Array(n).fill(0xffffffff); let k = 0; for (let i = 0; i < idx.length; i++) { const v = idx[i]; if (map[v] === 0xffffffff) map[v] = k++; idx[i] = map[v]; } } else { const r = MeshoptEncoder.reorderMesh(idx, true, true); map = r[0]; }
    const inv = new Uint32Array(n); let used = 0; for (let v = 0; v < n; v++) if (map[v] !== 0xffffffff) { inv[map[v]] = v; used++; }
    parts.push({ q, idx, inv, used, P: new Float32Array(B.slice(q.p, q.p + n * 12)), nr: new Int8Array(B, q.nr, n * 4), uv: new Float32Array(B.slice(q.uv, q.uv + n * 8)), t: new Uint8Array(B, q.t, n * 4), e: q.k === 'lm' ? new Uint16Array(B.slice(q.e, q.e + n * 4)) : new Uint8Array(B, q.e, n * 4) }); NN += used;
  }
  const pl = (k) => k * NN, zz = (v) => (v << 1) ^ (v >> 31); let mxU = 0;
  for (const { q, idx, inv, used, P, nr, uv, t, e } of parts) {
    const o0 = [0, 1, 2].map((k) => Math.floor(q.b[k])), u0 = [Infinity, Infinity]; for (let i = 0; i < used; i++) for (let k = 0; k < 2; k++) u0[k] = Math.min(u0[k], uv[inv[i] * 2 + k]); u0[0] = Math.floor(u0[0]); u0[1] = Math.floor(u0[1]); const pr = new Int32Array(16);
    const w24 = (pp, i, v, k) => { const c = zz(v - pr[k]) >>> 0; pr[k] = v; if (c > 0xffffff) throw new Error('fuori scala ' + q.m); V[pl(pp) + vo + i] = c & 255; V[pl(pp + 1) + vo + i] = (c >> 8) & 255; V[pl(pp + 2) + vo + i] = c >> 16; }, w8 = (pp, i, v, k) => { V[pl(pp) + vo + i] = (v - pr[k]) & 255; pr[k] = v; };
    for (let i = 0; i < used; i++) {
      const s = inv[i]; for (let k = 0; k < 3; k++) w24(k * 3, i, Math.round((P[s * 3 + k] - o0[k]) * PS), k); for (let k = 0; k < 2; k++) { const U = Math.round((uv[s * 2 + k] - u0[k]) * US); mxU = Math.max(mxU, U / US); w24(9 + k * 3, i, U, 3 + k); }
      for (let k = 0; k < 3; k++) w8(15 + k, i, nr[s * 4 + k] & 255, 5 + k); for (let k = 0; k < 4; k++) w8(18 + k, i, t[s * 4 + k], 8 + k);
      if (q.k === 'lm') for (let k = 0; k < 2; k++) { const v = e[s * 2 + k], c = (v - pr[12 + k]) << 16 >> 16, z = zz(c) & 0xffff; pr[12 + k] = v; V[pl(22 + k * 2) + vo + i] = z & 255; V[pl(23 + k * 2) + vo + i] = z >> 8; } else for (let k = 0; k < 4; k++) w8(22 + k, i, e[s * 4 + k], 12 + k);
    }
    let hw = 0; for (let i = 0; i < idx.length; i++) { const c = hw - idx[i]; if (c < 0) throw new Error('ordine vertici'); if (c === 0) hw++; I[io + i] = c & 255; I[C + io + i] = (c >> 8) & 255; I[2 * C + io + i] = c >> 16; }
    vo += used; io += idx.length; q.n = used; q.o = o0; q.u = u0; for (const k of ['p', 'nr', 'uv', 't', 'e', 'i', 'w']) delete q[k];
  }
  const np = J.probes.n[0] * J.probes.n[1] * J.probes.n[2] * 18, pb = new Uint8Array(B, J.probes.at, np); J.probes.at = NN * 26 + C * 3; J.pk = 1; J.nv = NN; J.ni = C; const raw = Buffer.concat([Buffer.from(V.buffer, 0, NN * 26), Buffer.from(I.buffer), Buffer.from(pb)]), z = gzipSync(raw, { level: 9, memLevel: 9 });
  writeFileSync(join(d, 'geo.bin'), z); writeFileSync(join(d, 'map.json'), JSON.stringify(J)); console.log(id, `vertici ${N} → ${NN}, indici ${C}, ${(file.length / 1048576).toFixed(1)} MB (gzip ${(gzipSync(file).length / 1048576).toFixed(1)}) → ${(z.length / 1048576).toFixed(2)} MB, uv max ${mxU.toFixed(1)}`);
}
