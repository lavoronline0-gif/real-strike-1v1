// Oggetti interattivi della mappa: barili esplosivi, vetri, munizioni, medikit.
import * as THREE from 'three';
export class Ents {
  constructor(gfx, assets) { this.g = gfx; this.a = assets; this.grp = new THREE.Group(); gfx.scene.add(this.grp); this.items = []; }
  async init() { const [J, t] = await Promise.all([this.a.json('models/items.json'), this.a.pbr('items')]); this.t = t; this.geo = {}; for (const k in J) { const q = J[k], G = new THREE.BufferGeometry(); G.setAttribute('position', new THREE.Float32BufferAttribute(q.p, 3)); G.setAttribute('normal', new THREE.Float32BufferAttribute(q.n, 3)); G.setAttribute('uv', new THREE.Float32BufferAttribute(q.u, 2)); G.setIndex(q.i); G.computeBoundingSphere(); this.geo[k] = G; } }
  build(level, map, world) {
    this.clear(); this.level = level; (map.ents || []).forEach((e, i) => { const it = { i, type: e.type, on: true, p: e.p, t: Math.random() * 6 }; const probe = this.g.probe(); level.sample(e.p[0], e.p[1] + 0.5, e.p[2], probe); const d = this.g.U.uSunDir.value; probe.uSunVis.value = world.ray(e.p[0], e.p[1] + 0.6, e.p[2], d.x, d.y, d.z, 60, 4) >= 0 ? 0 : 1; it.probe = probe;
      if (e.type === 'glass') { const c = map.colliders.find((c) => c.ent === i); if (c) { it.c = c; const g = new THREE.BoxGeometry(c.h[0] * 2, c.h[1] * 2, Math.max(0.012, c.h[2] * 0.5)); if (!this.gm) this.gm = this.g.mat({ name: 'pane', tint: [0.5, 0.6, 0.62], probe, rough: 0.12, glass: 0.10, nonormal: true, stat: false }); it.m = new THREE.Mesh(g, this.gm); it.m.position.set(c.c[0], c.c[1], c.c[2]); it.m.rotation.y = c.y || 0; it.m.renderOrder = 7; it.own = g; } }
      else { const m = this.g.mat({ name: 'item', c: this.t.c, n: this.t.n, probe, rim: e.type === 'barrel' ? undefined : [0.30, 0.34, 0.30] }); it.mat = m; it.m = new THREE.Mesh(this.geo[e.type], m); it.m.position.fromArray(e.p); it.m.rotation.y = i * 1.7; if (e.type !== 'barrel') { it.m.scale.setScalar(e.type === 'ammo' ? 1.5 : 0.85); it.pick = true; } }
      if (it.m) this.grp.add(it.m); this.items[i] = it; }); }
  /** maschera di bit: 1 = attivo */
  sync(mask) { for (const it of this.items) if (it) this.set(it.i, !!((mask >>> it.i) & 1)); }
  set(i, on) { const it = this.items[i]; if (!it || it.on === on || !it.m) return null; it.on = on; if (it.type === 'barrel') { it.m.geometry = on ? this.geo.barrel : this.geo.burnt; it.m.scale.set(1, on ? 1 : 0.55, 1); it.m.rotation.z = on ? 0 : 0.12; } else it.m.visible = on; return it; }
  update(dt) { for (const it of this.items) if (it && it.pick && it.on) { it.t += dt; it.m.rotation.y += dt * 1.1; it.m.position.y = it.p[1] + 0.32 + Math.sin(it.t * 2) * 0.05; it.m.rotation.x = it.type === 'med' ? 1.1 : 0; } }
  meshes() { return this.items.filter((i) => i && i.m && i.type === 'barrel').map((i) => i.m); }
  clear() { for (const it of this.items) if (it && it.m) { it.m.removeFromParent(); it.own && it.own.dispose(); it.mat && this.g.freeMat(it.mat); } if (this.gm) { this.g.freeMat(this.gm); this.gm = null; } this.items = []; }
}
