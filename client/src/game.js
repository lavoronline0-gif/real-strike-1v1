// Partita vista dal giocatore: telecamera, arma, avversario, effetti e suoni, guidati dalla sessione di rete.
import * as THREE from 'three';
import { DT, EV, PHASE, PLAYER as P } from '../../shared/constants.js';
import { wById, W } from '../../shared/weapons.js';
import { World, F_SHOT, F_SIGHT } from '../../shared/collision.js';
import { curWeapon, curMag, curRes, eyeHeight, currentSpread, pelletAngles } from '../../shared/movement.js';
import { dirFromAngles, clamp, wrapAngle, lerpAngle } from '../../shared/math.js';
import { rayPlayer, chestY } from '../../shared/hitbox.js';
import { stepNade, throwNade } from '../../shared/nade.js';
import { F } from '../../shared/protocol.js';
import { Level } from './gfx/level.js';
import { Soldier } from './gfx/soldier.js';

const V3 = THREE.Vector3, R = Math.random, sm = (a, b, x) => { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); };
const FAR = { m4a1: 'far_r', ak47: 'far_r', m870: 'far_r', sr762: 'far_s', ksr29: 'far_s', p9: 'far_p', m1911: 'far_p' };
const STEP = ['st_conc', 'st_metal', 'st_wood', 'st_dirt', 'st_conc', 'st_dirt', 'st_conc', 'st_conc', 'st_dirt', 'st_dirt', 'st_dirt', 'st_conc'];
const IMP = ['i_conc', 'i_metal', 'i_wood', 'i_dirt', 'i_glass', 'i_dirt', 'i_conc', 'i_conc', 'i_dirt', 'i_dirt', 'i_flesh', 'i_dirt'];
const FLASH = { m4a1: 1, ak47: 1.2, sr762: 1.7, ksr29: 1.5, m870: 1.6, p9: 0.75, m1911: 0.85 };
const SHELL = { m870: 'shell', p9: 'pistol', m1911: 'pistol' };
const STREAK = { 2: 'Doppietta', 3: 'Tripletta', 4: 'Quattro di fila', 5: 'Inarrestabile', 7: 'Dominio totale', 10: 'Leggenda' };
const _a = { yaw: 0, pitch: 0 }, _d = { x: 0, y: 0, z: 0 }, _h = { t: 0, part: 0 }, _v = new V3(), _w = new V3(), _q = new V3();

/** momenti della ricarica (frazione del tempo totale) in cui si sentono i meccanismi */
function reloadCues(w, empty) {
  const k = empty ? 0.78 : 1; if (w.slot === 1) return empty ? [[0.12 * k, 'pmagout'], [0.60 * k, 'pmagin'], [0.80, 'pslide']] : [[0.12, 'pmagout'], [0.60, 'pmagin']];
  const c = [[0.21 * k, 'magout'], [0.60 * k, 'magin']]; if (empty) { if (w.key === 'sr762') c.push([0.68, 'boltup'], [0.84, 'boltdn']); else c.push([0.74, 'bolt']); } return c;
}

export class Game {
  constructor(app) {
    this.app = app; this.g = app.gfx; this.a = app.assets; this.snd = app.sound; this.hud = app.hud; this.inp = app.input; this.level = null; this.world = null; this.S = null; this.on = false; this.t = 0; this.clear();
    this._sim = (t, a, b) => this.sim(t, a, b); this.muz = new V3(); this.fwd = new V3(); this.right = new V3();
  }
  clear() {
    this.acc = 0; this.stepY = 0; this.eye = P.eye; this.landV = 0; this.landX = 0; this.landS = 0; this.trauma = 0; this.muff = 0; this.dead = 0; this.dmg = 0; this.deadK = 0; this.fl = [0, 0, 0, 0]; this.sprF = 0; this.q = []; this.shots = []; this.nades = this.nades || []; this.killer = 0; this.stepN = 0; this.cd = -1; this.ping = 0; this.over = null; this.last = null; this.relI = 0; this.relC = null; this.boltI = 0; this.heart = 0; this.aimB = null; this.seen = 0; this.hud0 = 0; this.fireT = 9; this.exp = 0; this.enDead = 9; this.streak = 0;
    this.en = { rel: 0, dur: 1, empty: 0, phase: 0, bolt: 0, nade: 0, thrown: 0, trig: 9, dist: 0, cues: null, ci: 0, bi: 0, vis: 0 };
  }
  pred() { return this.S ? this.S.pred : null; }

  // ---------- caricamento ----------
  /** prepara mappa, armi e avversario; chiama onStep(testo) per la schermata di caricamento */
  async load(S, map, onStep = () => {}) {
    const app = this.app, g = this.g, a = this.a; this.S = S; this.ready = false; this.on = false; onStep('Mappa'); const K = (this.K = await app.kit()); const room = S.room, me = room.players.find((p) => p.id === S.id), op = room.players.find((p) => p.id !== S.id); this.me = me; this.op = op;
    const lvJob = (async () => { if (this.level && this.level.id === map && !this.level.dead) return; if (this.level) { K.ents.clear(); K.fx.clear(); this.level.dispose(); this.level = null; } const l = new Level(g, a); this.level = l; await l.load(map); })();
    const skin = op ? op.skin || {} : {}, body = ['m4', 'm1', 'm3', 'f1', 'f2'].includes(skin.body) ? skin.body : op && op.bot ? { Recluta: 'm4', Veterano: 'm1' }[op.name] || 'm3' : 'm1', camo = skin.camo || (op && op.bot ? { Recluta: 'sand', Veterano: 'forest' }[op.name] || 'night' : 'orig');
    const solJob = (async () => { if (!this.sol) { this.sol = new Soldier(g, a, K.clips); } const s = this.sol; if (s.body !== body) { await s.load(body, camo); s.body = body; } s.setCamo(camo); if (op) await Promise.all([s.model(op.loadout.primary), s.model(op.loadout.secondary)]); g.scene.add(s.root); s.root.visible = false; })();
    const vmJob = (async () => { await Promise.all([K.vm.model(me.loadout.primary), K.vm.model(me.loadout.secondary)]); K.vm.setArms(me.skin || {}); g.scene.add(K.vm.root); K.vm.root.visible = false; })();
    const nadeJob = this.nadeKit(); this.female = /^f/.test((me.skin || {}).body || ''); this.opFem = /^f/.test(body);
    await Promise.all([lvJob, solJob, vmJob, nadeJob]); if (app.session !== S) return false;
    this.world = new World(this.level.col); this.entCol = []; this.world.list.forEach((c) => { if (c.ent >= 0) this.entCol[c.ent] = c.i; }); this.hud.setMap(this.level.col); K.fx.blood = app.prof.s.blood; K.fx.setLevel(this.level, this.world); K.ents.build(this.level, this.level.col, this.world); K.fx.motesOn(true); g.casters[0] = g.casters[1] = null;
    onStep('Shader'); await this.warm(); S.world = this.world; this.ready = true; return true;
  }
  async nadeKit() { if (this.nMat) return; const [m, t] = await Promise.all([this.a.glb('models/mk2.glb'), this.a.pbr('mk2')]); this.nProbe = this.g.probe(); this.nMat = this.g.mat({ name: 'nade', c: t.c, n: t.n, probe: this.nProbe }); this.nPool = []; for (let i = 0; i < 5; i++) { const o = m.scene.clone(true); o.traverse((x) => { if (x.isMesh) { x.material = this.nMat; } if (/pin/i.test(x.name)) x.visible = false; }); const G = new THREE.Group(); G.add(o); G.visible = false; this.g.scene.add(G); this.nPool.push(G); } }
  /** compila gli shader e carica le texture prima di iniziare, per evitare scatti al primo sparo */
  async warm() {
    const g = this.g, K = this.K, s = this.level.col.spawns[0], c = g.cam; c.position.set(s.p[0], s.p[1] + 1.6, s.p[2]); c.rotation.set(0, s.yaw, 0, 'YXZ'); c.updateMatrixWorld(true); c.fov = 55; const f = new V3(-Math.sin(s.yaw), 0, -Math.cos(s.yaw)), p = c.position.clone().addScaledVector(f, 4); this.sol.root.visible = true; this.sol.setWeapon(this.op ? this.op.loadout.primary : 'm4a1'); this.nPool[0].visible = true; this.nPool[0].position.copy(p);
    const st = this.vmState(null, 0); st.w = W[this.me.loadout.primary]; K.vm.update(0.016, c, st); K.vm.root.visible = true; K.fx.boom(p.x, 0.5, p.z, 'frag'); K.fx.impact(p.x, 0.02, p.z, 0, 1, 0, 1); K.fx.casing(p, f, 'rifle', 0); K.fx.update(0.03, c); this.sol.update(0.016, { x: p.x, y: 0, z: p.z, vx: 0, vy: 0, vz: 0, yaw: 0, pitch: 0, crouch: 0, ads: 0, f: 3, alive: 1, wa: st.w.id, wb: 5, pp: 0 }, {}); g.casters[0] = { on: true, pos: this.sol.root.position, meshes: this.sol.meshes(), r: 1.6, k: 1 };
    try { if (g.r.compileAsync) await Promise.race([g.r.compileAsync(g.scene, c), new Promise((r) => setTimeout(r, 9000))]); } catch (e) { /* compilazione al volo */ } g.render(0.016); K.fx.clear(); this.nPool[0].visible = false; this.sol.root.visible = false; await new Promise((r) => setTimeout(r, 30));
  }
  begin(resume) {
    const S = this.S; this.clear(); this.nades.forEach((n) => (n.m.visible = false)); this.nades = []; this.world.disabled.fill(0); this.K.ents.sync(0xffffffff); this.K.fx.clear(); this.on = true; const room = S.room; this.me = room.players.find((p) => p.id === S.id) || this.me; this.op = room.players.find((p) => p.id !== S.id) || this.op; this.mode = room.set.mode; this.hud.names(this.me.name, this.op ? this.op.name : '—'); this.hud.show(true); this.hud.dead(null); this.hud.opts(this.app.prof.s, this.inp.touch || this.app.coarse); this.inp.reset(); this.inp.enable(true); this.snd.loop('music', false); this.snd.loop('amb_' + (this.level.J.amb || 'industrial'), true, 1); if (!resume) this.hud.banner(`${this.me.name}  vs  ${this.op ? this.op.name : '—'}`, this.level.J.name || '', '', 2600); this.stats0 = performance.now();
  }
  end() { this.on = false; this.inp.enable(false); this.hud.show(false); if (this.K) { this.K.vm.root.visible = false; this.K.fx.clear(); } if (this.sol) this.sol.root.visible = false; this.nades.forEach((n) => (n.m.visible = false)); this.nades = []; this.g.casters[0] = this.g.casters[1] = null; this.g.F.uFx.value.x = this.g.F.uFx.value.y = 0; if (this.level) this.snd.loop('amb_' + (this.level.J.amb || 'industrial'), false); this.snd.env(false, 0); }
  dispose() { this.end(); if (this.level) { this.K && this.K.ents.clear(); this.level.dispose(); this.level = null; } this.world = null; }

  // ---------- simulazione locale ----------
  tick() {
    const S = this.S, p = S.pred, y0 = p.y, g0 = p.ground, a0 = p.alive, i = this.inp.sample(p); if (this.menuOpen || this.over) { i.b = this.over ? i.b & 16 : 0; if (this.menuOpen) i.mx = i.my = 0; } S.tick(i, this._sim);
    if (g0 && p.ground && a0 && p.alive) { const d = p.y - y0; if (Math.abs(d) > 0.07 && Math.abs(d) < 0.65) { this.stepY = clamp(this.stepY - d, -0.6, 0.6); S.prevPred.y = p.y; } }
    for (const n of this.nades) { n.f -= DT; if (n.f > -0.6) stepNade(n, this.world, (v) => this.snd.play('nbounce', { p: [n.x, n.y, n.z], v: Math.min(1, v / 6), ref: 3 })); n.r += (Math.hypot(n.vx, n.vz) * 1.6 + 0.2) * DT; }
  }
  later(t, f) { this.q.push({ t, f }); }
  sim(t, a, b) {
    const p = this.S.pred, w = curWeapon(p), s = this.snd;
    switch (t) {
      case EV.FIRE: this.shoot(p, w, a, b); break;
      case EV.DRY: s.play('dry', { v: 0.8 }); this.hud.toast(curRes(p) > 0 ? 'Ricarica!' : 'Munizioni finite: cambia arma', 'warn', 1100); break;
      case EV.SWITCH: s.play('swap', { v: 0.55 }); this.relC = null; break;
      case EV.RELOAD: this.relC = w.shells ? null : reloadCues(w, a); this.relI = 0; break;
      case EV.SHELL: s.play('shell', { v: 0.8 }); break;
      case EV.LAND: this.landV = b; if (b > 3) { s.play('land', { v: Math.min(1, b / 9) }); this.app.buzz(b > 8 ? 18 : 0); } this.foot(0.55, a); break;
      case EV.JUMP: s.play('jump', { v: 0.45 }); break; case EV.SLIDE: s.play('slide', { v: 0.7 }); break; case EV.MANTLE: s.play('jump', { v: 0.5 }); this.later(0.22, () => this.foot(0.6, a)); break;
      case EV.THROW: { s.play('toss', { v: 0.7 }); const n = throwNade(p, eyeHeight(p), a); this.addNade(n, null, Math.max(0.35, 3.2 - a), true); break; }
    }
  }
  foot(v, surf) { this.snd.play(STEP[surf] || 'st_conc', { v, r: 0.96 + R() * 0.08 }); }
  addNade(n, id, f, own) { const m = this.nPool.find((q) => !q.visible); if (!m) return; m.visible = true; this.nades.push({ ...n, id, f, own, m, r: R() * 6 }); }
  /** colpo del giocatore: effetti immediati; il danno lo decide il server */
  shoot(p, w, shot, spread) {
    const K = this.K, ex = p.x, ey = p.y + eyeHeight(p), ez = p.z, e = this.S.enemy, H = this.world.hit; e.slideT = e.f & F.SLIDE ? 1 : 0; e.sprint = e.f & F.SPRINT ? 1 : 0; this.fireT = 0; this.boltI = 0; K.vm.kick(w, p.ads); this.trauma = Math.min(0.5, this.trauma + (w.power > 80 ? 0.22 : 0.035)); this.snd.play(w.key, { v: 0.80, pri: 1, j: 0.03 }); if (!this.inside) this.snd.play(FAR[w.key], { v: 0.20, d: 0.03, lo: 5000 }); this.app.buzz(w.power > 80 ? 30 : w.slot ? 14 : 10); const q = { w, ads: p.ads, pts: [] }; let snd = 0;
    for (let k = 0; k < w.pellets; k++) {
      pelletAngles(p, w, shot, k, spread, _a); dirFromAngles(_a.yaw, _a.pitch, _d); const dx = _d.x, dy = _d.y, dz = _d.z, t = this.world.ray(ex, ey, ez, dx, dy, dz, 160, F_SHOT), wall = t < 0 ? 160 : t, nx = H.nx, ny = H.ny, nz = H.nz, m = H.m; let far = wall;
      if (e.ok && e.alive) { rayPlayer(e, ex, ey, ez, dx, dy, dz, wall, _h); if (_h.t >= 0) { far = _h.t; if (!(e.f & F.SHIELD) && this.S.last.phase === PHASE.LIVE) K.fx.bleed(ex + dx * far, ey + dy * far, ez + dz * far, -dx, -dy * 0.3 + 0.2, -dz, w.pellets > 1 ? 0.7 : 1); q.pts.push(new V3(ex + dx * far, ey + dy * far, ez + dz * far)); continue; } }
      if (k < 3 || k % 3 === 0) q.pts.push(new V3(ex + dx * far, ey + dy * far, ez + dz * far)); if (t < 0) continue; const x = ex + dx * t, y = ey + dy * t, z = ez + dz * t; K.fx.impact(x, y, z, nx, ny, nz, m, w.pellets > 1 ? 0.6 : w.power > 80 ? 1.35 : 1, t); if (snd++ < 1) this.impactSnd(x, y, z, m, t);
    }
    this.shots.push(q);
  }
  impactSnd(x, y, z, m, d) { this.snd.play(IMP[m] || 'i_conc', { p: [x, y, z], v: 0.75, ref: 5, d: Math.min(0.1, d / 700) }); if ((m === 1 || m === 0 || m === 7) && R() < 0.22) this.snd.play('ric', { p: [x, y, z], v: 0.45, ref: 6, d: 0.02 }); }
  /** colpo dell'avversario, ricostruito dal seme del server */
  enemyShot(e) {
    const w = wById(e.w), s = this.sol, K = this.K, p = this.S.pred, cam = this.g.cam.position, H = this.world.hit, st = { yaw: e.y, pitch: e.h, py: 0, pp: 0 }; const [ox, oy, oz] = e.o, en = this.en, live = s && s.root.visible; en.trig = 0; en.bolt = 0; en.bi = 0; this.ping = 1.6; let best = 9, bx = 0, by = 0, bz = 0, snd = 0;
    const mz = live ? s.muzzle : _q.set(ox, oy - 0.1, oz); dirFromAngles(e.y, e.h, _d); K.fx.muzzle(mz, _w.set(_d.x, _d.y, _d.z), FLASH[w.key], false); if (s) s.kick(w.power > 80 ? 1.8 : 1);
    for (let k = 0; k < w.pellets; k++) {
      pelletAngles(st, w, e.n, k, e.s, _a); dirFromAngles(_a.yaw, _a.pitch, _d); const dx = _d.x, dy = _d.y, dz = _d.z, t = this.world.ray(ox, oy, oz, dx, dy, dz, 160, F_SHOT); let far = t < 0 ? 160 : t; const nx = H.nx, ny = H.ny, nz = H.nz, m = H.m; let hitMe = false; if (p.alive) { rayPlayer(p, ox, oy, oz, dx, dy, dz, far, _h); if (_h.t >= 0) { far = _h.t; hitMe = true; } }
      if (k < 3 || k % 3 === 0) K.fx.tracer(mz, _v.set(ox + dx * far, oy + dy * far, oz + dz * far), false); if (hitMe) { best = 9; continue; } const al = clamp((cam.x - ox) * dx + (cam.y - oy) * dy + (cam.z - oz) * dz, 0, far), cx = ox + dx * al, cy = oy + dy * al, cz = oz + dz * al, D = Math.hypot(cx - cam.x, cy - cam.y, cz - cam.z); if (al > 3 && D < best) { best = D; bx = cx; by = cy; bz = cz; }
      if (t >= 0) { const x = ox + dx * t, y = oy + dy * t, z = oz + dz * t; K.fx.impact(x, y, z, nx, ny, nz, m, w.pellets > 1 ? 0.6 : w.power > 80 ? 1.35 : 1, Math.hypot(x - cam.x, z - cam.z)); if (snd++ < 1) this.impactSnd(x, y, z, m, 0); }
    }
    if (best < 1.9) { this.snd.play('whiz', { p: [bx, by, bz], v: 1, ref: 1.5 }); this.trauma = Math.min(0.5, this.trauma + 0.05); }
    const D = Math.hypot(ox - cam.x, oy - cam.y, oz - cam.z), occ = !this.world.clear(ox, oy, oz, cam.x, cam.y, cam.z, F_SIGHT); this.snd.play(w.key, { p: [ox, oy, oz], v: 1.05, ref: 13, roll: 0.8, air: 70, occ, pri: 1, j: 0.03 }); if (D > 18) this.snd.play(FAR[w.key], { p: [ox, oy, oz], v: Math.min(1, D / 50), ref: 30, air: 160, occ });
    const kind = SHELL[w.key] || 'rifle'; if (live && D < 22) this.later(w.bolt ? w.bolt * 0.36 : 0.015, () => { const a = s.yaw; K.fx.casing(s.eject, _v.set(Math.cos(a) * 1.9 + R() * 0.5, 1.5 + R(), -Math.sin(a) * 1.9), kind, this.S.enemy.y, null); });
  }

  // ---------- eventi dal server ----------
  event(e) {
    const S = this.S, me = S.id, h = this.hud, K = this.K, s = this.snd; if (!this.world || !K) return;
    switch (e.e) {
      case EV.FIRE: this.enemyShot(e); break;
      case EV.HIT:
        if (e.v === me) { if (e.d <= 0) break; this.dmg = Math.min(1, this.dmg + 0.22 + e.d / 90); this.fl[2] += (0.5 + e.d / 40) * 0.9; this.fl[3] += (R() - 0.5) * 2.4; this.trauma = Math.min(0.8, this.trauma + e.d / 130); if (e.f && e.by !== me) h.hurt(e.f[0], e.f[2], e.d); s.play('i_flesh', { v: 0.8 }); if (!e.k && R() < 0.75) s.play(this.female ? 'pain_f' : 'pain_m', { v: 0.55, d: 0.04 }); if (e.r === 1) s.play('head', { v: 0.6 }); this.app.buzz(35); }
        else { const mine = e.by === me || e.x, head = e.r === 1; if (mine) { h.hit(head, e.k, e.x); if (!e.k) s.ui(head ? 'hithead' : 'hit', e.x ? 0.35 : 0.75); } if (e.d > 0) { if (this.sol) this.sol.hit(); const q = S.enemy; s.play('i_flesh', { p: [q.x, q.y + 1.2, q.z], v: 0.8, ref: 6 }); if (!e.k && R() < 0.4) s.play(this.opFem ? 'pain_f' : 'pain_m', { p: [q.x, q.y + 1.6, q.z], v: 0.6, ref: 5 }); } }
        break;
      case EV.DEATH: this.death(e); break;
      case EV.SPAWN: if (e.p === me) { this.inp.yaw = e.yaw; this.inp.pitch = 0; this.inp.adsOn = false; this.inp.crOn = false; this.dead = 0; this.dmg = 0; this.stepY = 0; this.eye = P.eye; h.dead(null); S.ex = S.ey = S.ez = 0; this.K.vm.models[e.l.primary] || this.K.vm.model(e.l.primary); this.K.vm.models[e.l.secondary] || this.K.vm.model(e.l.secondary); if (S.last && S.last.phase === PHASE.LIVE) s.play('bolt', { v: 0.5, d: 0.25 }); } else { this.enDead = 9; if (this.sol) { this.sol.model(e.l.primary); this.sol.model(e.l.secondary); } } break;
      case EV.NADE: { const [x, y, z, vx, vy, vz] = e.s; if (e.p === me) { const n = this.nades.find((q) => q.own && q.id == null); if (n) { n.id = e.id; break; } } this.addNade({ x, y, z, vx, vy, vz, rest: 0 }, e.id, e.f, e.p === me); if (e.p !== me) { this.en.thrown = 1; s.play('toss', { p: [x, y, z], v: 0.8, ref: 4 }); } break; }
      case EV.BOOM: this.boom(e); break;
      case EV.ENT: this.ent(e.i, !!e.on, true); break;
      case EV.PICKUP: { const it = this.level.col.ents[e.i]; if (e.p === me) { s.play(e.k === 'med' ? 'med' : 'ammo', { v: 0.8 }); h.toast(e.k === 'med' ? '+60 salute' : 'Munizioni e granate rifornite', '', 1500); this.app.buzz(12); } else s.play(e.k === 'med' ? 'med' : 'ammo', { p: it.p, v: 0.7, ref: 4 }); break; }
      case EV.RELOAD: { const w = this.enW(), n = this.en; n.rel = 1e-4; n.empty = e.a; n.phase = w.shells ? 1 : 0; n.dur = w.shells ? w.reloadIn : e.a ? w.reloadE : w.reload; n.cues = w.shells ? null : reloadCues(w, e.a); n.ci = 0; break; }
      case EV.SHELL: { const w = this.enW(), n = this.en; n.phase = 2; n.rel = 1e-4; n.dur = w.reload; this.enSnd('shell', 0.8); break; }
      case EV.SWITCH: this.en.rel = 0; this.enSnd('swap', 0.6); break; case EV.DRY: this.enSnd('dry', 0.6); break; case EV.LAND: if (e.v > 3) this.enSnd('land', Math.min(1, e.v / 8), 5); break; case EV.JUMP: this.enSnd('jump', 0.6); break; case EV.SLIDE: this.enSnd('slide', 0.9, 5); break; case EV.MANTLE: this.enSnd('jump', 0.6); break;
      case 'phase': if (e.v === PHASE.LIVE) { h.count(null); h.banner('COMBATTI!', '', 'good', 1300); s.ui('go', 0.8); this.cd = 0; } break;
      case 'sudden': h.banner('MORTE IMPROVVISA', 'Il prossimo che colpisce vince', 'badd', 3200); s.ui('go', 0.9); break;
      case 'over': { const win = e.w === me; this.over = { win, st: e.st }; this.inp.adsOn = false; h.banner(win ? 'VITTORIA' : e.w == null ? 'PAREGGIO' : 'SCONFITTA', win ? 'Partita vinta' : 'Partita conclusa', win ? 'good' : 'badd', 3600); s.ui(win ? 'win' : 'lose', 0.8); this.app.buzz(win ? 120 : 60); break; }
    }
  }
  enW() { const e = this.S.enemy; return wById(e.f & F.CUR ? e.wb : e.wa); }
  enSnd(k, v, ref = 3.2) { const e = this.S.enemy, c = this.g.cam.position; if (!e.ok) return; const occ = !this.world.clear(e.x, e.y + 1.2, e.z, c.x, c.y, c.z, F_SIGHT); this.snd.play(k, { p: [e.x, e.y + 1, e.z], v, ref, occ, air: 40 }); }
  death(e) {
    const S = this.S, me = S.id, h = this.hud, s = this.snd, wk = W[e.c], name = (id) => (id === me ? this.me.name : this.op ? this.op.name : '—'), head = e.r === 1, self = e.v === e.by, what = wk ? wk.name : e.c === 'frag' ? 'granata' : e.c === 'barrel' ? 'barile esplosivo' : 'caduta';
    h.feed(self ? name(e.v) : name(e.by), self ? (e.c === 'void' ? 'caduto' : 'autoeliminazione') : name(e.v), wk ? e.c : null, head, e.by === me && !self);
    if (e.v === me) {
      this.dead = 1e-3; this.killer = self ? 0 : e.by; this.dY = this.inp.yaw; this.dP = this.inp.pitch; this.streak = 0; s.play(this.female ? 'die_f' : 'die_m', { v: 0.8 }); this.app.buzz(90); h.dead({ by: self ? 'Hai commesso un errore' : name(e.by), with: self ? 'Ti sei eliminato con: ' + what : `con ${what}${head ? ' · colpo alla testa' : ''}${e.m > 1 ? ' · ' + e.m + ' m' : ''}${e.hp > 0 ? ' · gli restavano ' + e.hp + ' di salute' : ''}` }); this.inp.adsOn = false;
    } else {
      this.enDead = 0; const q = S.enemy; s.play(this.opFem ? 'die_f' : 'die_m', { p: [q.x, q.y + 1.2, q.z], v: 0.9, ref: 7 }); if (e.by === me) { s.ui('kill', 0.9); this.app.buzz(45); this.streak = e.st; h.points('Eliminazione', 'k'); if (head) h.points('Colpo alla testa'); if (wk && e.m >= 35) h.points(`Tiro da ${e.m} m`); if (e.c === 'barrel') h.points('Barile esplosivo'); if (STREAK[e.st]) h.banner(STREAK[e.st], '', 'good', 1700); }
    }
  }
  boom(e) {
    const c = this.g.cam.position, D = Math.hypot(e.x - c.x, e.y - c.y, e.z - c.z); let bi = -1, bd = 5; this.nades.forEach((n, i) => { const d = Math.hypot(n.x - e.x, n.y - e.y, n.z - e.z); if (d < bd) { bd = d; bi = i; } }); if (e.c === 'frag') { if (bi < 0) bi = this.nades.findIndex((n) => n.f < 0.3); if (bi >= 0) { this.nades[bi].m.visible = false; this.nades.splice(bi, 1); } }
    this.K.fx.boom(e.x, e.y, e.z, e.c); this.snd.play('boom', { p: [e.x, e.y, e.z], v: 1.3, ref: 16, roll: 0.8, air: 90, pri: 1 }); if (D > 22) this.snd.play('boomfar', { p: [e.x, e.y, e.z], v: 0.9, ref: 40, air: 200 }); this.trauma = Math.min(1, this.trauma + clamp(1.15 - D / 20, 0, 1)); if (D < 6) this.muff = Math.max(this.muff, 0.85 * (1 - D / 7)); if (D < 14) this.app.buzz(70);
  }
  ent(i, on, live) { const col = this.entCol[i]; if (col >= 0) this.world.disabled[col] = on ? 0 : 1; const it = this.K.ents.set(i, on); if (!it || on || !live) return; if (it.type === 'glass' && it.c) { this.K.fx.glassBreak(it.c.c, it.c.h, it.c.y || 0); this.snd.play('glassb', { p: it.c.c, v: 0.9, ref: 7 }); } }
  snap(s) {
    if (!this.world) return; const m = s.ents >>> 0; if (m !== this.entM) { this.entM = m; const n = (this.level.col.ents || []).length; for (let i = 0; i < n && i < 32; i++) { const it = this.K.ents.items[i], on = !!((m >>> i) & 1); if (it && it.on !== on) this.ent(i, on, false); } }
    if (s.phase === PHASE.COUNTDOWN) { const n = Math.ceil(s.timer); if (n !== this.cd && n > 0 && n < 4) { this.cd = n; this.hud.count(n); this.snd.ui('beep', 0.7); } }
  }

  // ---------- fotogramma ----------
  vmState(p, a) {
    const st = this._st || (this._st = {}); if (!p) return Object.assign(st, { w: W.m4a1, ads: 0, sprint: 0, crouch: 0, speed: 0, ground: 1, rel: 0, relN: 1, bolt: 0, sw: 0, eq: 0, nadeT: 0, nadeOut: 0, mag: 10, trig: 0, slide: 0, mantle: 0, dyaw: 0, dpitch: 0, landV: 0, scoped: false });
    const s = a * DT, c = (v) => (v > 0 ? Math.max(1e-4, v - s) : 0); st.w = curWeapon(p); st.sprint = p.sprint && p.ground ? 1 : 0; st.crouch = p.crouch; st.speed = Math.hypot(p.vx, p.vz); st.ground = p.ground; st.rel = c(p.rel); st.relN = p.relN; st.bolt = c(p.bolt); st.sw = c(p.sw); st.eq = c(p.eq); st.nadeT = p.nadeT > 0 ? p.nadeT + s : 0; st.nadeOut = c(p.nadeOut); st.mag = curMag(p); st.trig = this.fireT < 0.12 ? 1 : 0; st.slide = p.slideT > 0; st.mantle = p.mantleT > 0; return st;
  }
  frame(dt) {
    const S = this.S, app = this.app, g = this.g, inp = this.inp, K = this.K, s = app.prof.s, snd = this.snd; if (!this.on || !this.ready) return; this.t += dt; g.U.uTime.value = this.t % 3600; inp.dyaw = inp.dpitch = 0; const y00 = this._ly ?? inp.yaw, p00 = this._lp ?? inp.pitch; inp.frame(dt);
    this.acc += dt; let n = 0; while (this.acc >= DT && n < 8) { this.acc -= DT; n++; this.tick(); } if (n >= 8) this.acc = 0; const e = S.frame(dt); if (!S.last) return; for (let i = this.q.length - 1; i >= 0; i--) { const q = this.q[i]; q.t -= dt; if (q.t <= 0) { this.q.splice(i, 1); q.f(); } }
    const p = S.pred, o = S.prevPred, a = clamp(this.acc / DT, 0, 1), L = (x, y) => x + (y - x) * a, w = curWeapon(p), alive = !!p.alive, last = S.last; this.fireT += dt; const ez = 1 - Math.exp(-dt * 24);
    // ---- posizione e direzione della visuale
    this.stepY *= Math.exp(-dt * 13); this.eye += (eyeHeight(p) - this.eye) * ez; let x = L(o.x, p.x) + S.ex, y = L(o.y, p.y) + S.ey + this.stepY + this.eye, z = L(o.z, p.z) + S.ez; let yaw = inp.yaw + L(o.py, p.py), pitch = clamp(inp.pitch + L(o.pp, p.pp), -1.55, 1.55), roll = 0; const ads = L(o.ads, p.ads), az = sm(0, 1, ads), vm = K.vm;
    const am = (vm.bobA || 0) * (1 - 0.88 * ads), b = vm.bob; y += (0.5 - Math.abs(Math.sin(b))) * 0.020 * am; roll += Math.cos(b) * 0.0030 * am * (1 + (p.sprint ? 0.8 : 0)); roll += (p.slideT > 0 ? -0.05 : 0) * 1; this.rl = (this.rl || 0) + (-(Math.cos(yaw) * p.vx - Math.sin(yaw) * p.vz) * 0.0022 - (this.rl || 0)) * (1 - Math.exp(-dt * 9)); roll += this.rl * (1 - ads * 0.7);
    // molle a passi fissi: stabili anche a pochi FPS
    if (this.landV > 0) { this.landS -= Math.min(2.2, this.landV * 0.22); vm._land = this.landV; } const fl = this.fl; for (let i = 0, m = Math.max(1, Math.ceil(dt / 0.008)), q = dt / m; i < m; i++) { this.landS += (-this.landX * 190 - this.landS * 19) * q; this.landX += this.landS * q; fl[2] += (-fl[0] * 220 - fl[2] * 20) * q; fl[3] += (-fl[1] * 220 - fl[3] * 20) * q; fl[0] += fl[2] * q; fl[1] += fl[3] * q; } y += this.landX * 0.55; roll += fl[1] * 0.35; const vpitch = pitch + fl[0] * 0.22;
    let sh = 0, sx = 0, sy = 0, sr = 0; if (this.trauma > 0) { this.trauma = Math.max(0, this.trauma - dt * 1.5); sh = s.shake ? this.trauma * this.trauma : 0; const T = this.t * 31; sx = (Math.sin(T * 1.13) + Math.sin(T * 0.71 + 2)) * 0.012 * sh; sy = (Math.sin(T * 0.97 + 1) + Math.sin(T * 1.37)) * 0.012 * sh; sr = Math.sin(T * 0.83 + 4) * 0.03 * sh; }
    let vy = yaw + sx, vp = vpitch + sy, vr = roll + sr + (vm.camKick.z || 0) * (1 - ads * 0.6); const c = g.cam;
    if (!alive) { this.dead += dt; const k = sm(0, 0.6, this.dead); y = y - this.eye + this.eye * (1 - k) + 0.30 * k; vr = 0.42 * k; vp = this.dP * (1 - k); vy = this.dY; if (this.killer && e.ok && e.alive) { const dx = e.x - x, dy = e.y + 1.35 - y, dz = e.z - z, ty = Math.atan2(-dx, -dz), tp = Math.atan2(dy, Math.hypot(dx, dz)), q = sm(0.45, 1.25, this.dead); vy = lerpAngle(this.dY, ty, q); vp = vp + (tp - vp) * q; vr *= 1 - q * 0.75; } } this.deadK += ((alive ? 0 : sm(0.1, 0.9, this.dead)) - this.deadK) * (1 - Math.exp(-dt * 6));
    c.position.set(x, y, z); c.rotation.set(vp, vy, vr, 'YXZ'); const scoped = !!w.scope && ads > 0.90 && alive; this.sprF += ((p.sprint || p.slideT > 0 ? 1 : 0) - this.sprF) * (1 - Math.exp(-dt * 7)); const zoom = !alive ? 1 : w.scope ? (scoped ? w.zoom : 1 + 0.35 * az) : 1 + (w.zoom - 1) * az, base = Math.tan((s.fov * Math.PI) / 360) / Math.sqrt(1.7778 * g.aspect), tv = (base / zoom) * (1 + 0.055 * this.sprF); c.fov = (Math.atan(tv) * 360) / Math.PI; g.vmCam.fov = g.aspect < 1.5 ? 46 : 40; inp.zoom = zoom; inp.scoped = scoped; c.updateMatrixWorld(true); c.updateProjectionMatrix(); this.fwd.set(0, 0, -1).applyQuaternion(c.quaternion); this.right.set(1, 0, 0).applyQuaternion(c.quaternion);
    // ---- arma in prima persona
    const st = this.vmState(p, a); st.ads = ads; st.scoped = scoped; st.dyaw = clamp(wrapAngle(inp.yaw - y00) / Math.max(dt, 1e-3), -8, 8); st.dpitch = clamp((inp.pitch - p00) / Math.max(dt, 1e-3), -8, 8); this._ly = inp.yaw; this._lp = inp.pitch; st.landV = this.landV; this.landV = 0; vm.vis = alive; vm.update(dt, c, st); const Lm = this.level.sample(x, y, z, vm.probe), vf = this.level.J.mean * 0.14, vk = clamp(0.40 / Math.max(Lm, 1e-3), 1.28, 2.0); for (const v of vm.probe.uAC.value) { v.multiplyScalar(vk); v.x += vf; v.y += vf; v.z += vf * 1.05; } vm.rimU.value.set(1, 1.02, 1.08).multiplyScalar(0.15 * Math.max(0.35, Math.min(1, Lm * vk))); const sn = Math.floor(b / Math.PI);
    if (sn !== this.stepN) { this.stepN = sn; if (alive && p.ground && st.speed > 1.2 && p.slideT <= 0) this.foot(p.sprint ? 0.46 : p.crouch > 0.5 ? 0.10 : 0.28, p.surf); } vm.toWorld(vm.muzzle, this.muz, c, g.vmCam); if (scoped) this.muz.copy(c.position).addScaledVector(this.fwd, 0.7).y -= 0.12; this.cues(p, w, st);
    for (const q of this.shots) { const m = this.muz; if (alive) { K.fx.muzzle(m, this.fwd, FLASH[q.w.key] * (scoped ? 0.02 : 1 - 0.35 * q.ads), true); if (s.trac !== false) for (const t of q.pts) K.fx.tracer(m, t, true); const kind = SHELL[q.w.key] || 'rifle', ej = () => { if (!vm.vis || scoped) return; vm.toWorld(vm.eject, _w, c, g.vmCam); _v.copy(this.right).multiplyScalar(1.7 + R() * 0.7); _v.y += 1.5 + R() * 0.8; _v.x += p.vx - this.fwd.x * 0.4; _v.z += p.vz - this.fwd.z * 0.4; K.fx.casing(_w, _v, kind, p.y, (o) => this.snd.play(kind === 'shell' ? 'hull' : 'casing', { p: [o.x, o.y, o.z], v: 0.35, ref: 2.5 })); }; if (q.w.bolt) this.later(q.w.bolt * 0.36, ej); else ej(); } } this.shots.length = 0;
    // ---- avversario
    this.enemy(dt, e, c); this.assist(dt, e, x, y, z, yaw, pitch, alive);
    // ---- granate a terra e in volo
    let nw = null, nd = 8.5; for (const q of this.nades) { q.m.position.set(q.x, q.y + 0.01, q.z); q.m.rotation.set(q.r, q.r * 0.6, 1.2); if (q.f < -1.2) q.m.visible = false; const d = Math.hypot(q.x - x, q.z - z); if (d < nd && alive && Math.abs(q.y - y) < 4) { nd = d; nw = q; } } if (this.nades.length) { const q = this.nades[0]; this.level.sample(q.x, q.y + 0.1, q.z, this.nProbe); this.nades = this.nades.filter((q) => { if (q.f > -1.4) return true; q.m.visible = false; return false; }); }
    // ---- effetti, luce, suono
    K.ents.update(dt); K.fx.update(dt, c); const ex = clamp(Math.pow((this.level.J.mean * 0.9) / Math.max(0.02, Lm), 0.36), 0.86, 1.75); this.exp = this.exp ? this.exp + (ex - this.exp) * (1 - Math.exp(-dt * 1.7)) : ex; g.U.uExp.value = this.level.exp * this.exp * s.bright; this.dmg = Math.max(0, this.dmg - dt * 0.75); const low = alive && p.hp < 40 ? (40 - p.hp) / 40 : 0, fx = g.F.uFx.value; fx.x = Math.min(1, this.dmg * 0.8 + low * (0.42 + 0.10 * Math.sin(this.t * 6))); fx.y = this.deadK; if (low > 0) { this.heart -= dt; if (this.heart <= 0) { this.heart = 0.95 - low * 0.25; snd.play('heart', { v: 0.35 + low * 0.5 }); } }
    this.inside = this.level.indoor(x, y, z); this.muff = Math.max(0, this.muff - dt * 0.42); snd.listen(x, y, z, vy); snd.env(this.inside, Math.max(this.muff, alive ? low * 0.25 : 0.55)); this.ui(dt, p, w, ads, scoped, x, y, z, yaw, pitch, e, nw, last, alive);
  }
  /** suoni della meccanica dell'arma, agganciati all'animazione */
  cues(p, w, st) {
    if (this.relC && p.rel > 0 && !w.shells) { const T = p.relN === 2 ? w.reloadE : w.reload, k = 1 - p.rel / T; while (this.relI < this.relC.length && k >= this.relC[this.relI][0]) this.snd.play(this.relC[this.relI++][1], { v: 0.75 }); } else if (p.rel <= 0) this.relC = null;
    if (w.bolt && p.bolt > 0) { const k = 1 - p.bolt / w.bolt, C = w.shells ? [[0.14, 'pumpb'], [0.50, 'pumpf']] : [[0.20, 'boltup'], [0.58, 'boltdn']]; while (this.boltI < 2 && k >= C[this.boltI][0]) this.snd.play(C[this.boltI++][1], { v: 0.8 }); }
    if (st.nadeT > 0.16 && !this.pinned) { this.pinned = 1; this.snd.play('pin', { v: 0.7 }); } else if (st.nadeT <= 0) this.pinned = 0; if (st.ads > 0.4 && !this.adsS) { this.adsS = 1; this.snd.play('adsin', { v: 0.25 }); } else if (st.ads < 0.1) this.adsS = 0;
  }
  enemy(dt, e, c) {
    const s = this.sol, n = this.en, g = this.g; if (!s) return; this.enDead += dt; const show = e.ok && (e.alive || this.enDead < 5.5); s.root.visible = show; if (!show) { if (g.casters[0]) g.casters[0].on = false; return; } const w = this.enW(), f = e.f; n.trig += dt;
    if (n.rel > 0) { if (!(f & F.RELOAD) && n.rel > 0.25) n.rel = 0; else { n.rel += dt; if (n.cues) while (n.ci < n.cues.length && n.rel / n.dur >= n.cues[n.ci][0]) this.enSnd(n.cues[n.ci++][1], 0.8, 3); if (n.rel >= n.dur) { if (n.phase === 1) { n.phase = 2; n.rel = 1e-4; n.dur = w.reload; } else n.rel = f & F.RELOAD ? n.dur : 0; } } }
    if (f & F.BOLT && w.bolt) { n.bolt += dt; const k = n.bolt / w.bolt, C = w.shells ? ['pumpb', 'pumpf'] : ['boltup', 'boltdn']; if ((n.bi === 0 && k > 0.2) || (n.bi === 1 && k > 0.55)) this.enSnd(C[n.bi++], 0.8, 3); } else n.bolt = 0; if (f & F.NADE) n.nade = n.thrown ? Math.max(1, n.nade) + dt / 0.38 : Math.min(1, n.nade + dt / 0.42); else { n.nade = 0; n.thrown = 0; }
    const X = this._x || (this._x = {}); X.rel = n.rel > 0 ? Math.min(0.999, n.rel / n.dur) : 0; X.empty = n.empty; X.shellPhase = n.rel > 0 && w.shells ? n.phase : 0; X.bolt = n.bolt > 0 && w.bolt ? Math.min(1, n.bolt / w.bolt) : 0; X.trig = n.trig < 0.12; X.fire = !w.bolt && n.trig < 0.09 ? n.trig / 0.09 : 0; X.nade = Math.min(2, n.nade); e.gy = f & F.GROUND || f & F.MANTLE ? e.y : Math.max(e.y - 8, this.world.ground(e.x, e.z, e.y + 0.3, e.y - 8, 0.1)); s.update(dt, e, X); s.light(this.level, e.x, e.y + 1.1, e.z);
    const D = Math.hypot(e.x - c.position.x, e.z - c.position.z); g.casters[0] = Object.assign(g.casters[0] || { pos: s.root.position, r: 1.7 }, { on: D < 55, meshes: s.meshes(), k: 1 });
    const sp = Math.hypot(e.vx, e.vz); if (e.alive && f & F.GROUND && sp > 0.8 && !(f & F.SLIDE)) { n.dist += sp * dt; const stride = sp > 5.4 ? 1.75 : sp > 3 ? 1.35 : 0.95; if (n.dist > stride) { n.dist = 0; this.world.ground(e.x, e.z, e.y + 0.4, e.y - 0.4, 0.2); this.enSnd(STEP[this.world.gSurf] || 'st_conc', sp > 5.4 ? 1.15 : e.crouch > 0.5 ? 0.16 : 0.75, 4.5); } }
  }
  /** aiuto alla mira (solo touch/gamepad): rallenta la visuale sul bersaglio e lo segue leggermente */
  assist(dt, e, x, y, z, yaw, pitch, alive) {
    const inp = this.inp, s = this.app.prof.s; this.onE = false; let k = 1; inp.auto = false; if (!alive || !e.ok || !e.alive) { inp.aimK = 1; this.aimB = null; this.seen = Math.max(0, this.seen - dt); return; }
    e.slideT = e.f & F.SLIDE ? 1 : 0; e.sprint = e.f & F.SPRINT ? 1 : 0; const ty = e.y + chestY(e), dx = e.x - x, dy = ty - y, dz = e.z - z, dh = Math.hypot(dx, dz), D = Math.hypot(dh, dy), vis = D < 90 && this.world.clear(x, y, z, e.x, ty, e.z, F_SIGHT); if (vis) { this.seen = 1; this.ping = Math.max(this.ping, 0.9); } else this.seen = Math.max(0, this.seen - dt); const by = Math.atan2(-dx, -dz), bp = Math.atan2(dy, dh);
    dirFromAngles(yaw, pitch, _d); const wall = this.world.ray(x, y, z, _d.x, _d.y, _d.z, 160, F_SHOT); this.wallD = wall; rayPlayer(e, x, y, z, _d.x, _d.y, _d.z, wall < 0 ? 160 : wall, _h); this.onE = _h.t >= 0; const tk = inp.touch || inp.gp;
    if (vis && s.assist && tk) { const ay = wrapAngle(by - yaw), ap = bp - pitch, r = Math.atan(0.42 / Math.max(1, D)), cone = r + 0.050 / Math.max(1, inp.zoom), d = Math.hypot(ay * Math.cos(pitch), ap * 0.55); if (d < cone) { const q = 1 - d / cone; k = 1 - 0.50 * Math.min(1, q * 1.8); if (this.aimB && (inp.t.size > 0 || inp.gp)) { const vy = clamp(wrapAngle(by - this.aimB[0]), -0.06, 0.06), vp = clamp(bp - this.aimB[1], -0.04, 0.04), g = 0.42 * Math.min(1, q * 1.6); inp.yaw = wrapAngle(inp.yaw + vy * g); inp.pitch = clamp(inp.pitch + vp * g * 0.7, -1.5, 1.5); } } this.aimB = [by, bp]; } else this.aimB = null; inp.aimK = k; if (s.autofire && tk && this.onE) { this.afT = (this.afT || 0) + dt; inp.auto = this.afT > 0.09; } else this.afT = 0;
  }
  ui(dt, p, w, ads, scoped, x, y, z, yaw, pitch, e, nw, last, alive) {
    this.ping = Math.max(0, this.ping - dt); const h = this.hud, u = this._u || (this._u = {}), sp = currentSpread(p, w), H = this.app.H, tv = Math.tan((this.g.cam.fov * Math.PI) / 360); u.dt = dt; u.hp = alive ? Math.max(1, p.hp) : 0; u.key = w.key; u.name = w.name; u.mag = curMag(p); u.max = w.mag; u.res = curRes(p); u.rel = p.rel > 0; u.nades = p.nades; u.crouch = this.inp.crOn; u.adsOn = this.inp.adsOn; u.alive = alive; u.scoped = scoped; u.ads = ads; u.sprint = p.sprint; u.hideX = this.over || this.menuOpen; u.gap = Math.max(3 * this.app.u, ((Math.tan(sp) / tv) * H) / 2); u.shotgun = !!w.shells; u.onEnemy = this.onE; u.range = this.wallD > 0 ? Math.round(this.wallD) + ' m' : '—'; u.mapT = true; u.x = x; u.z = z; u.yaw = yaw; u.ping = this.ping; u.ex = e.x; u.ez = e.z; u.nade = nw; h.update(u); h.score(last.k, last.ek, this.mode, last.clock, last.clock, last.sudden); if (!alive && !this.over) h.deadT(last.respawn - (S_age(this.S) || 0));
    this.hud0 -= dt; if (this.hud0 <= 0) { this.hud0 = 0.5; const g = this.g, r = Math.round(this.S.rtt); h.net(`${this.S.tr.kind === 'local' ? 'Allenamento' : r + ' ms'}${this.app.prof.s.fps ? ` · ${Math.round(g.fps || 0)} FPS · ${Math.round(g.rh * g.scale)}p` : ''}`, r > 180); }
  }
  boardData() { const S = this.S, l = S.last || {}, r = S.room, hh = this.app.wins(); const q = (p, k, d, me) => ({ name: p ? p.name : '—', k, d, me, w: me ? hh[0] : hh[1], ping: p && p.bot ? 'bot' : (p ? p.ping : 0) + ' ms' }); const me = r.players.find((p) => p.id === S.id), op = r.players.find((p) => p.id !== S.id); return { title: `${this.level.J.name} · codice ${r.code}`, rows: [q(me, l.k | 0, l.ek | 0, true), q(op, l.ek | 0, l.k | 0, false)] }; }
}
const S_age = (S) => { const t = S.last && S.off != null ? (S.now + S.off - S.last.tick) / 60 : 0; return clamp(t, 0, 0.5); };
