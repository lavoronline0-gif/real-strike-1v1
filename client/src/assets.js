// Caricamento asset: geometrie GLB, texture (con versione ridotta per qualità basse), cubemap di riflessione, dati. Cache + progresso.
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { gunzipSync } from 'three/examples/jsm/libs/fflate.module.js';

/** dati compressi con gzip: decompressione del browser, o in JavaScript sui telefoni meno recenti */
async function gunzip(b) { const h = new Uint8Array(b, 0, 2); if (h[0] !== 0x1f || h[1] !== 0x8b) return b; if (typeof DecompressionStream === 'function') { try { return await new Response(new Blob([b]).stream().pipeThrough(new DecompressionStream('gzip'))).arrayBuffer(); } catch (e) { /* si prova in JavaScript */ } } const u = gunzipSync(new Uint8Array(b)); return u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength); }

/** Nella pagina ospitata da claude.ai i file binari non sono ammessi: la compilazione "--claude" li salva come JSON {type, encoding:'base64', data}. */
const PAGE = typeof __CLAUDE_PAGE__ !== 'undefined' && __CLAUDE_PAGE__, BIN = /\.(bin|glb)$/;
export const fileUrl = (u) => (PAGE && BIN.test(u) ? u + '.json' : u);
const unb64 = (s) => { if (Uint8Array.fromBase64) return Uint8Array.fromBase64(s).buffer; const b = atob(s), n = b.length, a = new Uint8Array(n); for (let i = 0; i < n; i++) a[i] = b.charCodeAt(i); return a.buffer; };

const ua = navigator.userAgent, SAFARI = /^((?!chrome|android|crios).)*safari/i.test(ua) || /iPhone|iPad/.test(ua);
export class Assets {
  constructor(gfx, base = '') { this.g = gfx; this.base = base; this.cache = new Map(); this.gltf = new GLTFLoader(); this.total = 0; this.done = 0; this.onProgress = null; this.live = 0; this.q = []; }
  track(p) { this.total++; const f = () => { this.done++; this.onProgress && this.onProgress(this.done, this.total); }; p.then(f, f); return p; }
  resetProgress() { this.total = this.done = 0; }
  once(k, f) { let p = this.cache.get(k); if (!p) { p = this.track(f()); this.cache.set(k, p); p.catch(() => this.cache.delete(k)); } return p; }
  async slot(f) { while (this.live >= 8) await new Promise((r) => this.q.push(r)); this.live++; try { return await f(); } finally { this.live--; const n = this.q.shift(); if (n) n(); } }
  async raw(url, kind) { return this.slot(async () => { let err; for (let i = 0; i < 3; i++) { try { const u = fileUrl(url), r = await fetch(this.base + u); if (!r.ok) throw new Error(u + ' ' + r.status); return u === url ? await r[kind]() : unb64((await r.json()).data); } catch (e) { err = e; await new Promise((r) => setTimeout(r, 400 * (i + 1))); } } throw err; }); }
  json(url) { return this.once(url, () => this.raw(url, 'json')); }
  bin(url, gz) { return this.once(url, async () => { const b = await this.raw(url, 'arrayBuffer'); return gz ? gunzip(b) : b; }); }
  glb(url) { return this.once(url, async () => { const b = await this.raw(url, 'arrayBuffer'); return new Promise((ok, ko) => this.gltf.parse(b, '', ok, ko)); }); }
  async image(url, max) {
    const blob = await this.raw(url, 'blob'); let im;
    if (!SAFARI && typeof createImageBitmap === 'function') im = await createImageBitmap(blob, { colorSpaceConversion: 'none', premultiplyAlpha: 'none' });
    else { im = new Image(); im.decoding = 'async'; const u = URL.createObjectURL(blob); im.src = u; try { await im.decode(); } finally { im.onload = null; setTimeout(() => URL.revokeObjectURL(u), 1000); } }
    const w = im.width, h = im.height; if (typeof max === 'function') max = max(w, h); if (max && Math.max(w, h) > max) { const k = max / Math.max(w, h), c = document.createElement('canvas'); c.width = Math.max(1, Math.round(w * k)); c.height = Math.max(1, Math.round(h * k)); const x = c.getContext('2d', { alpha: true }); x.imageSmoothingQuality = 'high'; x.drawImage(im, 0, 0, c.width, c.height); im.close && im.close(); return c; } return im;
  }
  /** o: {srgb, wrap, max, mips, keep}. Sui telefoni il colore resta a piena risoluzione ma compresso in ASTC; i rilievi si riducono secondo la qualità. */
  tex(url, o = {}) {
    const G = this.g, T = G.tier, ph = G.astc && !o.keep, comp = ph && o.srgb && !o.raw, nrm = ph && !o.srgb && /_n\.jpg$/.test(url), gun = /tex\/(m4a1|ak47|ak47mag|sr762|sr762acc|ksr29|m870|p9|m1911|arms)_n/.test(url), half = T.half && !o.keep && !comp && !nrm;
    const lim = comp ? (T.low ? 1024 : o.max || 0) : nrm ? (w, h) => { const L = Math.max(w, h); return T.low ? Math.min(512, L) : gun ? (T.half ? 1024 : L) : L > 1024 ? 1024 : T.half ? Math.max(256, L / 2) : L; } : o.max ? (half ? o.max / 2 : o.max) : half ? 512 : 0;
    const pol = comp ? (T.low ? '#cl' : '#c') : nrm ? '#n' + (T.low ? 0 : T.half ? 1 : 2) : half ? '#h' : '', k0 = url + pol, k = !comp && !nrm && o.max && o.max < 2048 && !this.cache.has(k0) ? k0 + '#' + o.max : k0;
    return this.once(k, async () => { const im = await this.image(url, lim); let t = new THREE.Texture(im); t.flipY = false; t.wrapS = o.clamp ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.wrapT = o.clamp || o.clampT ? THREE.ClampToEdgeWrapping : THREE.RepeatWrapping; t.userData = { w: im.width, h: im.height }; t.colorSpace = THREE.NoColorSpace; t.internalFormat = null; t.generateMipmaps = o.mips !== false; t.minFilter = o.mips === false ? THREE.LinearFilter : THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.anisotropy = o.aniso === 0 ? 1 : Math.min(T.aniso, G.maxAniso); if (o.srgb) t.colorSpace = THREE.SRGBColorSpace; t.needsUpdate = true; t.name = url; G.r.initTexture(t); if (im.close) setTimeout(() => im.close(), 50); if (comp && o.mips !== false) t = G.astc.convert(t); return t; });
  }
  /** coppia di texture PBR <nome>_c.webp / <nome>_n.jpg */
  async pbr(name, o = {}) { const d = o.dir || 'tex/'; const [c, n] = await Promise.all([this.tex(`${d}${name}_c.webp`, { srgb: true, ...o }), this.tex(`${d}${name}_n.jpg`, o)]); return { c, n }; }
  /** cubemap prefiltrata (RGB9E5): livelli = ruvidità crescente */
  cube(url) {
    return this.once(url, async () => {
      const b = await this.raw(url, 'arrayBuffer'), dv = new DataView(b), size = dv.getUint32(0, true), nl = dv.getUint32(4, true); let o = 8; const lv = [];
      for (let l = 0, s = size; l < nl; l++, s = Math.max(1, s >> 1)) { const f = []; for (let i = 0; i < 6; i++) { f.push(new THREE.DataTexture(new Uint32Array(b.slice(o, o + s * s * 4)), s, s, THREE.RGBFormat, THREE.UnsignedInt5999Type)); o += s * s * 4; } lv.push(f); }
      const t = new THREE.CubeTexture(lv[0]); t.format = THREE.RGBFormat; t.type = THREE.UnsignedInt5999Type; t.internalFormat = 'RGB9_E5'; t.mipmaps = lv.slice(1).map((f) => ({ image: f })); t.generateMipmaps = false; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.colorSpace = THREE.NoColorSpace; t.flipY = false; t.needsUpdate = true; t.levels = nl; return t;
    });
  }
  drop(test) { for (const [k, p] of this.cache) if (test(k)) { this.cache.delete(k); p.then((v) => { if (v && v.isTexture) v.dispose(); else if (v && v.scene) v.scene.traverse((m) => m.geometry && m.geometry.dispose()); }).catch(() => {}); } }
}
