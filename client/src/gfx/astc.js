// Compressione ASTC 4×4 fatta dalla GPU al caricamento: le texture di colore occupano un quarto della memoria video
// e il telefono le legge più in fretta. Ogni pixel disegnato è un blocco da 16 byte (128 bit) della texture finale.
import * as THREE from 'three';
const VERT = 'void main(){gl_Position=vec4(position.xy,0.,1.);}';
const FRAG = /* glsl */`
precision highp float; precision highp int; precision highp usampler2D;
uniform highp sampler2D uS; uniform int uL; uniform bool uLin; layout(location=0) out highp uvec4 o;
uint W[4];
void put(int p, uint v){ int k = p >> 5, s = p & 31; W[k] |= v << s; if (s > 0 && k < 3) W[k+1] |= v >> (32 - s); }
vec3 enc(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, vec3(1e-6)), vec3(1./2.4)) - .055, step(vec3(.0031308), c)); }
vec4 P[16]; uint T8(int a, int b, int c, int d, int e){ // cinque cifre in base tre in 8 bit
  int C = c == 2 && b == 2 ? 12 | a : c == 2 ? 3 | (b << 4) | (a << 2) : (c << 4) | (b << 2) | a;
  return uint(d == 2 && e == 2 ? ((C >> 2) << 5) | 28 | (C & 3) : e == 2 ? (d << 7) | 96 | C : (e << 7) | (d << 5) | C); }
// valore 0..255 sulla scala a 192 livelli: x = 6 bit, y = cifra in base tre, z = valore ricostruito
ivec3 q192(int v){ int a = v > 127 ? 1 : 0, u = a == 1 ? 255 - v : v, n = u >> 2, r = u & 3; if (r == 3) { if (n < 31) { n++; r = 0; } else r = 2; } int k = 4 * n + r; return ivec3((n << 1) | a, r, a == 1 ? 255 - k : k); }
void fit(vec4 e0, vec4 e1, bool al, out ivec4 i0, out ivec4 i1){
  i0 = ivec4(clamp(e0, 0., 1.) * 255. + .5); i1 = ivec4(clamp(e1, 0., 1.) * 255. + .5); if (!al) { i0.a = i1.a = 255; }
  else for (int c = 0; c < 4; c++) { i0[c] = q192(i0[c]).z; i1[c] = q192(i1[c]).z; }
  if (i1.r + i1.g + i1.b < i0.r + i0.g + i0.b) { ivec4 t = i0; i0 = i1; i1 = t; } }
void main(){
  ivec2 sz = textureSize(uS, uL), b = ivec2(gl_FragCoord.xy) * 4; vec4 m = vec4(0.); float mn = 1.;
  for (int i = 0; i < 16; i++) { vec4 c = texelFetch(uS, min(b + ivec2(i & 3, i >> 2), sz - 1), uL); if (!uLin) c.rgb = enc(c.rgb); P[i] = c; m += c; mn = min(mn, c.a); }
  bool al = mn < .998; m /= 16.; if (!al) m.a = 1.; vec4 A = vec4(0.), B = vec4(0.), C = vec4(0.), D = vec4(0.);
  for (int i = 0; i < 16; i++) { if (!al) P[i].a = 1.; vec4 d = P[i] - m; A += d * d.r; B += d * d.g; C += d * d.b; D += d * d.a; }
  vec4 a = A.r >= B.g && A.r >= C.b && A.r >= D.a ? A : B.g >= C.b && B.g >= D.a ? B : C.b >= D.a ? C : D;
  for (int k = 0; k < 6; k++) { a = vec4(dot(A, a), dot(B, a), dot(C, a), dot(D, a)); float l = length(a); if (l < 1e-9) { a = vec4(.577, .577, .577, 0.); break; } a /= l; }
  float t0 = 9., t1 = -9.; for (int i = 0; i < 16; i++) { float t = dot(P[i] - m, a); t0 = min(t0, t); t1 = max(t1, t); }
  ivec4 i0, i1; int w[16]; fit(m + a * t0, m + a * t1, al, i0, i1);
  for (int k = 0; k < 2; k++) {
    vec4 q = vec4(i0) / 255., d = vec4(i1) / 255. - q; float L = dot(d, d), aa = 0., bb = 0., cc = 0.; vec4 x0 = vec4(0.), x1 = vec4(0.);
    for (int i = 0; i < 16; i++) { float t = L > 1e-9 ? clamp(dot(P[i] - q, d) / L, 0., 1.) : 0.; w[i] = int(t * 7. + .5); t = float(w[i]) / 7.; aa += (1. - t) * (1. - t); bb += t * (1. - t); cc += t * t; x0 += P[i] * (1. - t); x1 += P[i] * t; }
    if (k == 0) { float z = aa * cc - bb * bb; if (z < 1e-4) break; fit((cc * x0 - bb * x1) / z, (aa * x1 - bb * x0) / z, al, i0, i1); } }
  W[0] = al ? 0x18053u : 0x10053u; W[1] = W[2] = W[3] = 0u;
  if (!al) for (int c = 0; c < 3; c++) { put(17 + c * 16, uint(i0[c])); put(25 + c * 16, uint(i1[c])); }
  else { ivec3 v[8]; for (int c = 0; c < 4; c++) { v[c * 2] = q192(i0[c]); v[c * 2 + 1] = q192(i1[c]); }
    uint t = T8(v[0].y, v[1].y, v[2].y, v[3].y, v[4].y), s = T8(v[5].y, v[6].y, v[7].y, 0, 0); int p = 17;
    put(p, uint(v[0].x)); put(p + 6, t & 3u); put(p + 8, uint(v[1].x)); put(p + 14, (t >> 2) & 3u); put(p + 16, uint(v[2].x)); put(p + 22, (t >> 4) & 1u); put(p + 23, uint(v[3].x)); put(p + 29, (t >> 5) & 3u); put(p + 31, uint(v[4].x)); put(p + 37, t >> 7); p += 38;
    put(p, uint(v[5].x)); put(p + 6, s & 3u); put(p + 8, uint(v[6].x)); put(p + 14, (s >> 2) & 3u); put(p + 16, uint(v[7].x)); put(p + 22, (s >> 4) & 1u); }
  for (int i = 0; i < 16; i++) { uint x = uint(w[i]); put(125 - 3 * i, ((x & 1u) << 2) | (x & 2u) | (x >> 2)); }
  o = uvec4(W[0], W[1], W[2], W[3]);
}`;
export class Astc {
  constructor(g) {
    this.g = g; this.ok = !!g.gl.getExtension('WEBGL_compressed_texture_astc');
    if (this.ok) this.m = new THREE.RawShaderMaterial({ glslVersion: THREE.GLSL3, vertexShader: 'in vec3 position;' + VERT, fragmentShader: FRAG, uniforms: { uS: { value: null }, uL: { value: 0 }, uLin: { value: false } }, depthTest: false, depthWrite: false, blending: THREE.NoBlending });
  }
  /** t: texture già in GPU con le sue mipmap. Restituisce la versione compressa e libera l'originale. */
  convert(t) {
    const g = this.g, gl = g.gl, w = t.userData.w, h = t.userData.h; if (!this.ok || w % 4 || h % 4 || (w & (w - 1)) || (h & (h - 1))) return t;
    const W = w >> 2, H = h >> 2, rt = new THREE.WebGLRenderTarget(W, H, { format: THREE.RGBAIntegerFormat, type: THREE.UnsignedIntType, internalFormat: 'RGBA32UI', minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false, generateMipmaps: false }), mips = [], u = this.m.uniforms; u.uS.value = t; u.uLin.value = t.colorSpace !== THREE.SRGBColorSpace; const old = g.r.getRenderTarget();
    try {
      for (let l = 0, a = w, b = h; ; l++) { const x = Math.max(1, a >> 2), y = Math.max(1, b >> 2); u.uL.value = l; rt.viewport.set(0, 0, x, y); g.fs(this.m, rt); const d = new Uint32Array(x * y * 4); gl.readPixels(0, 0, x, y, gl.RGBA_INTEGER, gl.UNSIGNED_INT, d); mips.push({ data: new Uint8Array(d.buffer), width: a, height: b }); if (a === 1 && b === 1) break; a = Math.max(1, a >> 1); b = Math.max(1, b >> 1); }
    } finally { g.r.setRenderTarget(old); rt.dispose(); u.uS.value = null; }
    if (gl.getError()) return t;
    const c = new THREE.CompressedTexture(mips, w, h, THREE.RGBA_ASTC_4x4_Format, THREE.UnsignedByteType); for (const k of ['wrapS', 'wrapT', 'minFilter', 'magFilter', 'anisotropy', 'colorSpace', 'name']) c[k] = t[k]; c.userData = { ...t.userData, astc: 1 }; c.flipY = false; c.generateMipmaps = false; c.needsUpdate = true; g.r.initTexture(c); c.mipmaps = mips.map((q) => ({ data: null, width: q.width, height: q.height })); t.dispose(); return c;
  }
}
