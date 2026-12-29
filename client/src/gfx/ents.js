// Oggetti interattivi della mappa: barili esplosivi, vetri, munizioni, medikit.
import * as THREE from 'three';
/** vetro rotto: frammenti appuntiti rimasti nella cornice, sul piano della lastra */
function shards(hx, hy, hz, seed) {
  let s = seed * 7919 + 17; const r = () => ((s = (s * 16807) % 2147483647) / 2147483647), z = hz > hx, W = z ? hz : hx, P = [], N = [], I = [], per = [[-W, -hy, 1, 0, W * 2], [W, -hy, 0, 1, hy * 2], [W, hy, -1, 0, W * 2], [-W, hy, 0, -1, hy * 2]];
  for (const [x, y, ux, uy, L] of per) { let a = 0; while (a < L - 0.02) { const w = Math.min(L - a, 0.05 + r() * r() * 0.26), gap = r() < 0.16; if (!gap) { const d = 0.02 + r() * r() * (r() < 0.2 ? 0.42 : 0.17), m = a + w * (0.15 + 0.7 * r()), k = P.length / 3, v = [[a, 0], [a + w, 0], [m + w * 0.12, d], [m - w * 0.05, d * 0.93]]; for (const [q, e] of v) { const X = x + ux * q - uy * e, Y = y + uy * q + ux * e; P.push(z ? 0 : X, Y, z ? X : 0); N.push(z ? 1 : 0, 0, z ? 0 : 1); } I.push(k, k + 1, k + 2, k, k + 2, k + 3); } a += w; } }
  const n = P.length / 3, T = 0.004; for (let i = 0; i < n; i++) { P.push(P[i * 3] - (z ? T : 0), P[i * 3 + 1], P[i * 3 + 2] - (z ? 0 : T)); N.push(-N[i * 3], 0, -N[i * 3 + 2]); } const m = I.length; for (let i = 0; i < m; i += 3) I.push(I[i] + n, I[i + 2] + n, I[i + 1] + n);
  if (z) for (let i = 0; i < I.length; i += 3) { const q = I[i + 1]; I[i + 1] = I[i + 2]; I[i + 2] = q; }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(P.length / 3 * 2), 2)); g.setIndex(I); return g;
}
export class Ents {
  constructor(gfx, assets) { this.g = gfx; this.a = assets; this.grp = new THREE.Group(); gfx.scene.add(this.grp); this.items = []; }
  async init() { const [J, t] = await Promise.all([this.a.json('models/items.json'), this.a.pbr('items')]); this.t = t; this.geo = {}; for (const k in J) { const q = J[k], G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(q.p, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(q.n, 3)); G.setAttribute('uv', new THREE.Float32BufferAttribute(q.u, 2)); G.setIndex(q.i); G.computeBoundingSphere(); this.geo[k] = G; } }
  build(level, map, world) {
    this.clear(); this.level = level; (map.ents || []).forEach((e, i) => { const it = { i, type: e.type, on: true, p: e.p, t: Math.random() * 6 }; const probe = this.g.probe(); level.sample(e.p[0], e.p[1] + 0.5, e.p[2], probe); const d = this.g.U.uSunDir.value; probe.uSunVis.value = world.ray(e.p[0], e.p[1] + 0.6, e.p[2], d.x, d.y, d.z, 60, 4) >= 0 ? 0 : 1; it.probe = probe;
      if (e.type === 'glass') { const c = map.colliders.find((c) => c.ent === i); if (c) { it.c = c; const g = new THREE.BoxGeometry(c.h[0] * 2, c.h[1] * 2, Math.max(0.012, c.h[2] * 0.5)); if (!this.gm) this.gm = this.g.mat({ name: 'pane', tint: [0.5, 0.6, 0.62], probe, rough: 0.12, glass: 0.10, nonormal: true, stat: false }); if (!this.gb) this.gb = this.g.mat({ name: 'cocci', tint: [0.80, 0.94, 0.95], probe, rough: 0.12, glass: 0.10, emit: 0.42, nonormal: true, stat: false }); it.m = new THREE.Mesh(g, this.gm); it.m.position.set(c.c[0], c.c[1], c.c[2]); it.m.rotation.y = c.y || 0; it.m.renderOrder = 7; it.own = g; it.brk = shards(c.h[0], c.h[1], c.h[2], i); } }
      else { const m = this.g.mat({ name: 'item', c: this.t.c, n: this.t.n, probe, rim: e.type === 'barrel' ? undefined : [0.30, 0.34, 0.30] }); it.mat = m; it.m = new THREE.Mesh(this.geo[e.type], m); it.m.position.fromArray(e.p); it.m.rotation.y = i * 1.7; if (e.type !== 'barrel') { it.m.scale.setScalar(e.type === 'ammo' ? 1.5 : 0.85); it.pick = true; } }
      if (it.m) this.grp.add(it.m); this.items[i] = it; }); }
  /** maschera di bit: 1 = attivo */
  sync(mask) { for (const it of this.items) if (it) this.set(it.i, !!((mask >>> it.i) & 1)); }
  set(i, on) { const it = this.items[i]; if (!it || it.on === on || !it.m) return null; it.on = on; if (it.type === 'barrel') { it.m.geometry = on ? this.geo.barrel : this.geo.burnt; it.m.scale.set(1, on ? 1 : 0.55, 1); it.m.rotation.z = on ? 0 : 0.12; } else if (it.brk) { it.m.geometry = on ? it.own : it.brk; it.m.material = on ? this.gm : this.gb; } else it.m.visible = on; return it; }
  update(dt) { for (const it of this.items) if (it && it.pick && it.on) { it.t += dt; it.m.rotation.y += dt * 1.1; it.m.position.y = it.p[1] + 0.32 + Math.sin(it.t * 2) * 0.05; it.m.rotation.x = it.type === 'med' ? 1.1 : 0; } }
  meshes() { return this.items.filter((i) => i && i.m && i.type === 'barrel').map((i) => i.m); }
  clear() { for (const it of this.items) if (it && it.m) { it.m.removeFromParent(); it.own && it.own.dispose(); it.brk && it.brk.dispose(); it.mat && this.g.freeMat(it.mat); } for (const k of ['gm', 'gb']) if (this[k]) { this.g.freeMat(this[k]); this[k] = null; } this.items = []; }
}
