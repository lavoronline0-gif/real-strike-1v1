// Renderer: qualità, ombre, HDR + bloom, risoluzione dinamica. Tutto in una sola passata principale (adatto alle GPU tile-based).
import * as THREE from 'three';
import * as S from './shaders.js';

export const TIERS = {
  low:    { low: 1, name: 'Bassa',  px: 0.55e6, samples: 0, bloom: false, soft: false, shadow: 512,  stat: 1024, half: true,  aniso: 1, sharp: false, parts: 0.5 },
  medium: { name: 'Media',  px: 0.90e6, samples: 2, bloom: true,  soft: false, shadow: 768,  stat: 2048, half: true,  aniso: 2, sharp: true,  parts: 0.75 },
  high:   { name: 'Alta',   px: 1.45e6, samples: 4, bloom: true,  soft: true,  shadow: 1024, stat: 2048, half: false, aniso: 4, sharp: true,  parts: 1 },
  ultra:  { name: 'Ultra',  px: 2.60e6, samples: 4, bloom: true,  soft: true,  shadow: 1536, stat: 4096, half: false, aniso: 8, sharp: true,  parts: 1.3 },
};
const V3 = THREE.Vector3, M4 = THREE.Matrix4;

export class Gfx {
  constructor(canvas) {
    this.canvas = canvas; const r = (this.r = new THREE.WebGLRenderer({ canvas, antialias: false, alpha: false, stencil: false, depth: false, powerPreference: 'high-performance', preserveDrawingBuffer: false }));
    r.outputColorSpace = THREE.LinearSRGBColorSpace; r.toneMapping = THREE.NoToneMapping; r.autoClear = false; r.info.autoReset = false; r.shadowMap.enabled = false; r.setPixelRatio(1); this.gl = r.getContext();
    this.maxAniso = r.capabilities.getMaxAnisotropy(); this.fmt = this.pickFormat(); this.hdr = this.fmt !== 'ldr';
    const one = this.solid(255, 255, 255), nrm = this.solid(128, 128, 60); this.white = one; this.flat = nrm; this.black = this.solid(0, 0, 0);
    this.U = { // uniform globali condivisi per riferimento da tutti i materiali
      uVMProj: { value: new M4() }, uTime: { value: 0 }, uWind: { value: new THREE.Vector4(0.06, 0, 0.04, 0.25) }, uSunDir: { value: new V3(0.4, 0.7, 0.3).normalize() }, uSunCol: { value: new V3(3, 2.8, 2.5) }, uEnv: { value: null }, uEnvP: { value: new THREE.Vector4(1, 5, 1, 1) }, uAmb: { value: new V3(0, 0, 0) },
      uFogC: { value: new V3(0.6, 0.65, 0.7) }, uFogS: { value: new V3(1, 0.9, 0.7) }, uFogP: { value: new THREE.Vector4(0.006, 0, 0.05, 0.85) }, uPLp: { value: [new THREE.Vector4(0, 0, 0, 1), new THREE.Vector4(0, 0, 0, 1)] }, uPLc: { value: [new V3(), new V3()] }, uExp: { value: 1 },
      uDyn: { value: null }, uDynM: { value: [new M4(), new M4()] }, uDynOn: { value: new THREE.Vector2() }, uDynPx: { value: new THREE.Vector2(1 / 2048, 1 / 1024) }, uStat: { value: null }, uStatM: { value: new M4() }, uStatPx: { value: 1 / 2048 }, uLM: { value: this.black }, uSplat: { value: this.black }, uSplatR: { value: new THREE.Vector4(0, 0, 1, 1) }, uMacro: { value: one }, uRooms: { value: this.black },
      uNLp: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, -50, 0, 0)) }, uNLe: { value: Array.from({ length: 6 }, () => new THREE.Vector4(1, 0, 0, 0)) }, uNLc: { value: Array.from({ length: 6 }, () => new V3()) },
    };
    this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false; this.cam = new THREE.PerspectiveCamera(70, 16 / 9, 0.05, 420); this.vmCam = new THREE.PerspectiveCamera(56, 16 / 9, 0.01, 10); this.mats = new Set(); this.casters = [null, null]; this.statCam = new THREE.OrthographicCamera(); this.dynCam = new THREE.OrthographicCamera();
    this.depthMat = new Map(); this.fsScene = new THREE.Scene(); this.fsCam = new THREE.Camera(); const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.fsq = new THREE.Mesh(g); this.fsq.frustumCulled = false; this.fsScene.add(this.fsq);
    const fs = (f, u, d = {}) => new THREE.ShaderMaterial({ vertexShader: S.FS_VERT, fragmentShader: f, uniforms: u, defines: d, depthTest: false, depthWrite: false });
    this.mDown = fs(S.BLOOM_DOWN, { uT: { value: null }, uP: { value: new THREE.Vector4() }, uUV: { value: new THREE.Vector2(1, 1) } }); this.mUp = fs(S.BLOOM_UP, { uT: { value: null }, uP: { value: new THREE.Vector4() } }); this.mUp.blending = THREE.CustomBlending; this.mUp.blendSrc = THREE.OneFactor; this.mUp.blendDst = THREE.OneFactor; this.mUp.blendEquation = THREE.AddEquation; this.mUp.transparent = true;
    this.F = { uT: { value: null }, uB: { value: null }, uUV: { value: new THREE.Vector2(1, 1) }, uPx: { value: new THREE.Vector4(0, 0, 0.12, 0.5) }, uGrade: { value: new THREE.Vector4(0.25, 1.05, 0.34, 0.035) }, uLift: { value: new V3() }, uGain: { value: new V3(1, 1, 1) }, uFx: { value: new THREE.Vector4(0, 0, 0, 0.0035) } }; this.mFinal = fs(S.FINAL, this.F);
    this.scale = 1; this.ft = []; this.fpsT = 0; this.drs = true; this.tier = null; this.resizeT = 0; this.setTier('high');
  }
  solid(r, g, b) { const t = new THREE.DataTexture(new Uint8Array([r, g, b, 255]), 1, 1); t.needsUpdate = true; return t; }
  pickFormat() { // prova i formati HDR davvero renderizzabili su questo dispositivo
    const gl = this.gl; gl.getExtension('EXT_color_buffer_float'); gl.getExtension('EXT_color_buffer_half_float'); gl.getExtension('OES_texture_float_linear');
    const ok = (i, f, t) => { const tx = gl.createTexture(), fb = gl.createFramebuffer(); gl.bindTexture(gl.TEXTURE_2D, tx); gl.texImage2D(gl.TEXTURE_2D, 0, i, 4, 4, 0, f, t, null); gl.bindFramebuffer(gl.FRAMEBUFFER, fb); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, tx, 0); const s = gl.checkFramebufferStatus(gl.FRAMEBUFFER) === gl.FRAMEBUFFER_COMPLETE && gl.getError() === 0; gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindTexture(gl.TEXTURE_2D, null); gl.deleteTexture(tx); gl.deleteFramebuffer(fb); return s; };
    let r = 'ldr'; if (ok(gl.RGBA16F, gl.RGBA, gl.HALF_FLOAT)) r = 'rgba16f'; this.has11 = ok(gl.R11F_G11F_B10F, gl.RGB, gl.UNSIGNED_INT_10F_11F_11F_REV); this.r.state.reset(); return r;
  }
  rt(w, h, o = {}) { const hdr = this.hdr; const t = new THREE.WebGLRenderTarget(w, h, { type: hdr ? THREE.HalfFloatType : THREE.UnsignedByteType, format: THREE.RGBAFormat, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false, generateMipmaps: false, ...o }); return t; }
  setTier(k) {
    const T = TIERS[k] || TIERS.high, old = this.tier; this.tierName = k; this.tier = T; if (this.F) { const d = {}; if (!this.hdr) d.LDR_IN = 1; else { if (T.sharp) d.SHARP = 1; if (T.bloom) d.BLOOM = 1; if (k === 'high' || k === 'ultra') d.ABERR = 1; } this.mFinal.defines = d; this.mFinal.needsUpdate = true; }
    if (this.dynRT) this.dynRT.dispose(); const s = T.shadow; this.dynRT = this.depthRT(s * 2, s); this.U.uDyn.value = this.dynRT.depthTexture; this.U.uDynPx.value.set(1 / (s * 2), 1 / s);
    for (const m of this.mats) this.tuneMat(m); this.onTier && this.onTier(); if (old && old.stat !== T.stat && this.statScene) this.bakeStatic(this.statScene, this.statBox); this.size(true);
  }
  tuneMat(m) { const d = m.defines; let ch = false; const set = (k, on) => { if (!!d[k] !== !!on) { if (on) d[k] = 1; else delete d[k]; ch = true; } }; if ('SHADOWS' in d || 'STATSHADOW' in d) set('SOFT4', this.tier.soft); set('LDR_OUT', !this.hdr); if ('GROUND' in d) set('NEONS', this.neons && this.tier.soft); if (ch) m.needsUpdate = true; }
  depthRT(w, h) { const d = new THREE.DepthTexture(w, h, THREE.UnsignedIntType); d.compareFunction = THREE.LessEqualCompare; d.minFilter = d.magFilter = THREE.LinearFilter; const t = new THREE.WebGLRenderTarget(w, h, { depthTexture: d, depthBuffer: true, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, generateMipmaps: false }); this.r.setRenderTarget(t); this.r.clear(true, true, false); this.r.setRenderTarget(null); return t; }

  size(force) {
    const c = this.canvas, cw = Math.max(1, c.clientWidth || innerWidth), ch = Math.max(1, c.clientHeight || innerHeight), dpr = Math.min(window.devicePixelRatio || 1, 3); let w = cw * dpr, h = ch * dpr; const lim = Math.max(this.tier.px * 1.35, 1.2e6), k = Math.min(1, Math.sqrt(lim / (w * h))); w = Math.round(w * k); h = Math.round(h * k);
    if (!force && w === this.w && h === this.h) return; this.w = w; this.h = h; this.r.setSize(w, h, false); const q = Math.min(1, Math.sqrt(this.tier.px / (w * h))); this.rw = Math.max(2, Math.round(w * q)); this.rh = Math.max(2, Math.round(h * q));
    if (this.main) { this.main.dispose(); this.bl.forEach((b) => b.dispose()); } this.main = this.rt(this.rw, this.rh, { depthBuffer: true, samples: this.tier.samples }); this.bl = []; if (this.tier.bloom && this.hdr) { let x = this.rw >> 1, y = this.rh >> 1; for (let i = 0; i < 5 && x > 8 && y > 8; i++) { this.bl.push(this.rt(x, y)); x >>= 1; y >>= 1; } }
    this.aspect = w / h; this.cam.aspect = this.vmCam.aspect = this.aspect;
  }

  // ---------- materiali ----------
  mat(o) {
    const d = {}; const u = { ...this.U, uC: { value: o.c || this.white }, uN: { value: o.n || this.flat }, uTint: { value: new V3(...(o.tint || [1, 1, 1])) }, uSoft: { value: o.soft || 0 }, uMat: { value: new THREE.Vector4(o.bump ?? 1, o.rough ?? 1, o.metal ?? 0, o.emit ?? 0) } };
    if (o.lm) d.LIGHTMAP = 1; if (o.vl) { d.VLIGHT = 1; d.STATSHADOW = 1; } if (o.probe) { d.PROBE = 1; u.uAC = o.probe.uAC; u.uSunVis = o.probe.uSunVis; if (o.stat !== false) d.STATSHADOW = 1; } if (o.shadows !== false) d.SHADOWS = 1; if (o.atest) d.ATEST = o.atest.toFixed(2); if (o.double) d.DOUBLE = 1; if (o.vm) d.VIEWMODEL = 1; if (o.nofog) d.NOFOG = 1; if (o.wind) d.WIND = 1; if (o.transl) d.TRANSL = o.transl.toFixed(2); if (o.glass != null) d.GLASS = o.glass.toFixed(3); if (o.rim) d.RIM = `vec3(${o.rim.map((x) => x.toFixed(3)).join(',')})`; if (o.rimU) { d.RIMU = 1; u.uRim = o.rimU; } if (o.nonormal) d.NONORMAL = 1; if (o.vt) d.VTINT = 1; if (o.mask) d.TMASK = 1; if (o.rooms) { d.ROOMS = 1; u.uRoom = { value: new THREE.Vector4(...o.rooms) }; } if (o.decal || o.blend) d.DECAL = 1;
    if (o.ground) { d.GROUND = 1; u.uC2 = { value: o.ground.c }; u.uN2 = { value: o.ground.n }; u.uGr = { value: new THREE.Vector4(o.ground.scale ?? 1, o.ground.wet ?? 0, o.ground.contrast ?? 2, 0) }; } if (o.macro) { d.MACRO = 1; u.uMac = { value: new THREE.Vector4(o.macro[0], o.macro[1], 0, 0) }; }
    if (o.camo) { d.CAMO = 1; u.uCamo = o.camo.uCamo; u.uCamoT = o.camo.uCamoT; u.uCamoK = o.camo.uCamoK; }
    const m = new THREE.ShaderMaterial({ vertexShader: S.VERT, fragmentShader: S.FRAG, uniforms: u, defines: d, side: o.double ? THREE.DoubleSide : THREE.FrontSide }); if (o.glass != null || o.decal || o.blend) { m.transparent = true; m.depthWrite = false; } if (o.offset) { m.polygonOffset = true; m.polygonOffsetFactor = -1; m.polygonOffsetUnits = -o.offset; }
    m.name = o.name || ''; this.tuneMat(m); this.mats.add(m); return m;
  }
  freeMat(m) { this.mats.delete(m); m.dispose(); }
  /** sonda di luce per oggetti dinamici: cubo ambientale a 6 colori + visibilità del sole */
  probe() { return { uAC: { value: Array.from({ length: 6 }, () => new V3(0.3, 0.3, 0.3)) }, uSunVis: { value: 1 } }; }
  shadowMat(src) { const at = src && src.defines && src.defines.ATEST, k = at ? src.uniforms.uC.value.uuid : 'std'; let m = this.depthMat.get(k); if (!m) { m = new THREE.ShaderMaterial({ vertexShader: S.DEPTH_VERT, fragmentShader: S.DEPTH_FRAG, side: THREE.DoubleSide, defines: at ? { ATEST: at } : {}, uniforms: at ? { uC: src.uniforms.uC } : {}, polygonOffset: true, polygonOffsetFactor: 1.5, polygonOffsetUnits: 3 }); this.depthMat.set(k, m); } return m; }

  // ---------- ombre ----------
  /** ombra statica del sole: disegnata una volta per mappa. meshes: elenco di mesh che proiettano ombra */
  bakeStatic(meshes, box) {
    this.statScene = meshes; this.statBox = box; const n = Math.min(this.tier.stat, this.r.capabilities.maxTextureSize); if (this.statRT) this.statRT.dispose(); this.statRT = this.depthRT(n, n); this.U.uStat.value = this.statRT.depthTexture; this.U.uStatPx.value = 1 / n;
    const c = this.statCam, d = this.U.uSunDir.value, ctr = box.getCenter(new V3()); c.up.set(0, 1, 0); if (Math.abs(d.y) > 0.99) c.up.set(0, 0, 1); c.position.copy(ctr).addScaledVector(d, 120); c.lookAt(ctr); c.updateMatrixWorld(true); const inv = c.matrixWorldInverse, p = new V3(); let x0 = 1e9, x1 = -1e9, y0 = 1e9, y1 = -1e9, z0 = 1e9, z1 = -1e9;
    for (let i = 0; i < 8; i++) { p.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).applyMatrix4(inv); x0 = Math.min(x0, p.x); x1 = Math.max(x1, p.x); y0 = Math.min(y0, p.y); y1 = Math.max(y1, p.y); z0 = Math.min(z0, p.z); z1 = Math.max(z1, p.z); }
    c.left = x0; c.right = x1; c.bottom = y0; c.top = y1; c.near = -z1 - 1; c.far = -z0 + 1; c.updateProjectionMatrix(); this.depthPass(this.statRT, c, meshes, true); this.biasM(this.U.uStatM.value, c, 0, 0, 1, 1);
  }
  biasM(out, c, x, y, w, h) { out.set(0.5 * w, 0, 0, x + 0.5 * w, 0, 0.5 * h, 0, y + 0.5 * h, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(c.projectionMatrix).multiply(c.matrixWorldInverse); }
  depthPass(rt, cam, meshes, clear, vp) {
    const r = this.r; r.setRenderTarget(rt); if (vp) { rt.viewport.set(vp[0], vp[1], vp[2], vp[3]); rt.scissor.set(vp[0], vp[1], vp[2], vp[3]); rt.scissorTest = true; } else { rt.viewport.set(0, 0, rt.width, rt.height); rt.scissorTest = false; } r.setRenderTarget(rt); if (clear) r.clear(true, true, false);
    const s = (this.dScene ||= Object.assign(new THREE.Scene(), { matrixWorldAutoUpdate: false })); const saved = []; for (const m of meshes) { saved.push(m.material, m.parent, m.frustumCulled, m.visible); m.material = this.shadowMat(Array.isArray(m.material) ? m.material[0] : m.material); m.frustumCulled = false; m.visible = true; } s.children = meshes; r.render(s, cam); let i = 0; for (const m of meshes) { m.material = saved[i++]; i++; m.frustumCulled = saved[i++]; m.visible = saved[i++]; } s.children = []; r.setRenderTarget(null);
  }
  /** ombre dinamiche: due riquadri (avversario, corpo del giocatore). slot = {pos, meshes, r} */
  dynShadows() {
    const sz = this.tier.shadow, on = this.U.uDynOn.value; for (let i = 0; i < 2; i++) {
      const c = this.casters[i]; const k = i ? 'y' : 'x'; if (!c || !c.on || this.U.uSunCol.value.x <= 0) { on[k] = 0; continue; } const d = this.U.uSunDir.value, cam = this.dynCam, R = c.r || 1.5; const ctr = (this._t ||= new V3()).copy(c.pos); ctr.y += 0.95; cam.up.set(0, 1, 0); cam.position.copy(ctr).addScaledVector(d, 6); cam.lookAt(ctr); cam.left = -R; cam.right = R; cam.bottom = -R; cam.top = R; cam.near = 0.1; cam.far = 6 + 14; cam.updateProjectionMatrix(); cam.updateMatrixWorld(true);
      this.depthPass(this.dynRT, cam, c.meshes, true, [i * sz, 0, sz, sz]); this.biasM(this.U.uDynM.value[i], cam, i * 0.5, 0, 0.5, 1); on[k] = c.k ?? 1;
    }
  }

  // ---------- fotogramma ----------
  render(dt) {
    const r = this.r, U = this.U; r.info.reset(); this.size(); this.cam.updateProjectionMatrix(); this.vmCam.updateProjectionMatrix(); U.uVMProj.value.copy(this.vmCam.projectionMatrix); this.scene.updateMatrixWorld(); if (this.lvl) this.lvl.neon(this.cam.position); this.dynShadows();
    const sw = Math.max(2, Math.round(this.rw * this.scale)), sh = Math.max(2, Math.round(this.rh * this.scale)), M = this.main; M.viewport.set(0, 0, sw, sh); M.scissor.set(0, 0, sw, sh); M.scissorTest = this.scale < 1; r.setRenderTarget(M); r.clear(true, true, false); r.render(this.scene, this.cam); this.calls = r.info.render.calls; this.tris = r.info.render.triangles;
    const uvx = sw / this.rw, uvy = sh / this.rh, F = this.F; if (this.bl.length) {
      const D = this.mDown.uniforms; let src = M.texture, w = this.rw, h = this.rh; for (let i = 0; i < this.bl.length; i++) { const b = this.bl[i]; D.uT.value = src; D.uP.value.set(1 / w, 1 / h, this.bloomTh ?? 1.0, i === 0 ? 1 : 0); D.uUV.value.set(i ? 1 : uvx, i ? 1 : uvy); this.fs(this.mDown, b); src = b.texture; w = b.width; h = b.height; }
      const P = this.mUp.uniforms; for (let i = this.bl.length - 1; i > 0; i--) { const b = this.bl[i], t = this.bl[i - 1]; P.uT.value = b.texture; P.uP.value.set(0.5 / b.width, 0.5 / b.height, 0.85, 0); this.fs(this.mUp, t); } F.uB.value = this.bl[0].texture;
    }
    F.uT.value = M.texture; F.uUV.value.set(uvx, uvy); F.uPx.value.x = 1 / this.rw; F.uPx.value.y = 1 / this.rh; F.uFx.value.z = (F.uFx.value.z + dt) % 7; this.fs(this.mFinal, null);
  }
  fs(m, t) { this.fsq.material = m; this.r.setRenderTarget(t); this.r.render(this.fsScene, this.fsCam); }

  /** risoluzione dinamica: tiene stabili gli FPS variando la risoluzione interna */
  adapt(dt, target = 60) {
    if (!this.drs || dt > 0.25) return; this.ft.push(dt); this.fpsT += dt; if (this.fpsT < 0.5) return; const s = [...this.ft].sort((a, b) => a - b), med = s[s.length >> 1], p80 = s[(s.length * 0.8) | 0]; this.fps = this.ft.length / this.fpsT; this.ft.length = 0; this.fpsT = 0; const goal = 1 / target;
    if (med > goal * 1.18 || p80 > goal * 1.6) { this.scale = Math.max(0.55, this.scale - (med > goal * 1.6 ? 0.12 : 0.06)); this.good = 0; } else if (med < goal * 1.06 && p80 < goal * 1.15) { this.good = (this.good || 0) + 1; if (this.good > (this.lastUp ? 10 : 5) && this.scale < 1) { this.scale = Math.min(1, this.scale + 0.05); this.good = 0; this.lastUp = 1; } } else this.good = 0;
  }
}
