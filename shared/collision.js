// Mondo di collisione deterministico: box verticali ruotati in yaw, cilindri verticali e rampe.
// Usato identico da server (autorità) e client (predizione).
export const F_MOVE = 1, F_SHOT = 2, F_SIGHT = 4;
const CELL = 4;

export class World {
  constructor(map) {
    this.map = map; this.list = []; this.killY = map.killY ?? -20;
    for (const c of map.colliders) this.add(c);
    this.disabled = new Uint8Array(this.list.length + 1024);
    this.build();
    this._stamp = new Uint32Array(this.list.length + 1024); this._s = 0; this._out = [];
  }
  add(c) {
    // c = {t:'b'|'c'|'r', c:[x,y,z], h:[hx,hy,hz], y:yaw, r:radius, p:pitch, m:surface, f:flags}
    const o = { i: this.list.length, t: c.t, x: c.c[0], y: c.c[1], z: c.c[2], m: c.m | 0, f: c.f ?? 7, ent: c.ent ?? -1 };
    if (c.t === 'c') { o.r = c.r; o.hy = typeof c.h === 'number' ? c.h : c.h[1]; o.minY = o.y - o.hy; o.maxY = o.y + o.hy; o.ax = o.az = o.r; }
    else {
      o.hx = c.h[0]; o.hy = c.h[1]; o.hz = c.h[2]; const yaw = c.y || 0; o.cs = Math.cos(yaw); o.sn = Math.sin(yaw);
      if (c.t === 'r') { // rampa: box ruotato in yaw e poi inclinato di pitch attorno all'asse locale X (sale verso -Z locale con pitch > 0)
        o.p = c.p; o.cp = Math.cos(c.p); o.sp = Math.sin(c.p);
        // assi locali: X=(cs,0,-sn) ; Z ruotato; Y normale
        o.X = [o.cs, 0, -o.sn]; o.Y = [o.sn * o.sp, o.cp, o.cs * o.sp]; o.Z = [o.sn * o.cp, -o.sp, o.cs * o.cp];
        const ex = Math.abs(o.X[0]) * o.hx + Math.abs(o.Y[0]) * o.hy + Math.abs(o.Z[0]) * o.hz;
        const ey = Math.abs(o.Y[1]) * o.hy + Math.abs(o.Z[1]) * o.hz;
        const ez = Math.abs(o.X[2]) * o.hx + Math.abs(o.Y[2]) * o.hy + Math.abs(o.Z[2]) * o.hz;
        o.ax = ex; o.az = ez; o.minY = o.y - ey; o.maxY = o.y + ey;
      } else { o.ax = Math.abs(o.cs) * o.hx + Math.abs(o.sn) * o.hz; o.az = Math.abs(o.sn) * o.hx + Math.abs(o.cs) * o.hz; o.minY = o.y - o.hy; o.maxY = o.y + o.hy; }
    }
    this.list.push(o); return o;
  }
  build() {
    let x0 = 1e9, z0 = 1e9, x1 = -1e9, z1 = -1e9;
    for (const o of this.list) { x0 = Math.min(x0, o.x - o.ax); x1 = Math.max(x1, o.x + o.ax); z0 = Math.min(z0, o.z - o.az); z1 = Math.max(z1, o.z + o.az); }
    const b = this.map.bounds; if (b) { x0 = Math.max(x0, b[0] - 8); z0 = Math.max(z0, b[1] - 8); x1 = Math.min(x1, b[2] + 8); z1 = Math.min(z1, b[3] + 8); }
    this.gx = x0; this.gz = z0; this.nx = Math.max(1, Math.ceil((x1 - x0) / CELL)); this.nz = Math.max(1, Math.ceil((z1 - z0) / CELL));
    this.cells = Array.from({ length: this.nx * this.nz }, () => []);
    for (const o of this.list) {
      const a = this._cx(o.x - o.ax - 0.01), b2 = this._cx(o.x + o.ax + 0.01), c = this._cz(o.z - o.az - 0.01), d = this._cz(o.z + o.az + 0.01);
      for (let j = c; j <= d; j++) for (let i = a; i <= b2; i++) this.cells[j * this.nx + i].push(o);
    }
  }
  _cx(x) { const i = Math.floor((x - this.gx) / CELL); return i < 0 ? 0 : i >= this.nx ? this.nx - 1 : i; }
  _cz(z) { const i = Math.floor((z - this.gz) / CELL); return i < 0 ? 0 : i >= this.nz ? this.nz - 1 : i; }
  /** collider vicini a un cerchio XZ (array riusato: non conservarlo) */
  near(x, z, r) {
    const out = this._out; out.length = 0; const s = ++this._s, a = this._cx(x - r), b = this._cx(x + r), c = this._cz(z - r), d = this._cz(z + r);
    for (let j = c; j <= d; j++) for (let i = a; i <= b; i++) { const l = this.cells[j * this.nx + i]; for (let k = 0; k < l.length; k++) { const o = l[k]; if (this._stamp[o.i] !== s) { this._stamp[o.i] = s; if (!this.disabled[o.i]) out.push(o); } } }
    return out;
  }
  /** Spinge un cilindro verticale (raggio r, da y0 a y1) fuori dai collider. Modifica p.x/p.z e la velocità v. Ritorna true se ha toccato. */
  pushOut(p, v, y0, y1, r) {
    let touched = false;
    for (let it = 0; it < 4; it++) {
      let any = false; const L = this.near(p.x, p.z, r + 0.05);
      for (let k = 0; k < L.length; k++) {
        const o = L[k]; if (!(o.f & F_MOVE) || o.t === 'r' || o.maxY <= y0 + 1e-4 || o.minY >= y1 - 1e-4) continue;
        let nx, nz, pen; const dx = p.x - o.x, dz = p.z - o.z;
        if (o.t === 'c') { const d = Math.sqrt(dx * dx + dz * dz), R = r + o.r; if (d >= R) continue; if (d > 1e-6) { nx = dx / d; nz = dz / d; } else { nx = 1; nz = 0; } pen = R - d; }
        else {
          const lx = dx * o.cs - dz * o.sn, lz = dx * o.sn + dz * o.cs; // mondo -> locale
          const qx = lx < -o.hx ? -o.hx : lx > o.hx ? o.hx : lx, qz = lz < -o.hz ? -o.hz : lz > o.hz ? o.hz : lz;
          let ex = lx - qx, ez = lz - qz; const d2 = ex * ex + ez * ez; if (d2 >= r * r) continue;
          if (d2 > 1e-12) { const d = Math.sqrt(d2); ex /= d; ez /= d; pen = r - d; }
          else { const px = o.hx - Math.abs(lx), pz = o.hz - Math.abs(lz); if (px < pz) { ex = lx < 0 ? -1 : 1; ez = 0; pen = px + r; } else { ex = 0; ez = lz < 0 ? -1 : 1; pen = pz + r; } }
          nx = ex * o.cs + ez * o.sn; nz = -ex * o.sn + ez * o.cs;
        }
        p.x += nx * (pen + 1e-4); p.z += nz * (pen + 1e-4); any = touched = true;
        if (v) { const vn = v.x * nx + v.z * nz; if (vn < 0) { v.x -= nx * vn; v.z -= nz * vn; } }
      }
      if (!any) break;
    }
    return touched;
  }
  /** Quota più alta del terreno sotto l'impronta circolare, cercata in [yLow, yHigh]. NaN se assente. Imposta this.gSurf / gNx.. */
  ground(x, z, yHigh, yLow, r) {
    let best = -1e9; this.gSurf = 0; this.gSlope = 0; const L = this.near(x, z, r);
    for (let k = 0; k < L.length; k++) {
      const o = L[k]; if (!(o.f & F_MOVE) || o.minY > yHigh) continue; let top;
      const dx = x - o.x, dz = z - o.z;
      if (o.t === 'c') { if (dx * dx + dz * dz >= (o.r + r) * (o.r + r)) continue; top = o.maxY; }
      else if (o.t === 'b') {
        const lx = dx * o.cs - dz * o.sn, lz = dx * o.sn + dz * o.cs;
        const ex = Math.max(0, Math.abs(lx) - o.hx), ez = Math.max(0, Math.abs(lz) - o.hz); if (ex * ex + ez * ez >= r * r) continue; top = o.maxY;
      } else {
        // rampa: quota del piano superiore nel punto, con bordo tollerante
        const lx = dx * o.cs - dz * o.sn; let lz = dx * o.sn + dz * o.cs; if (Math.abs(lx) > o.hx + r) continue;
        const run = o.hz * o.cp; if (lz < -run - r || lz > run + r) continue; lz = lz < -run ? -run : lz > run ? run : lz;
        top = o.y + o.hy / o.cp - lz * (o.sp / o.cp);
        if (top <= yHigh && top >= yLow && top > best) { best = top; this.gSurf = o.m; this.gSlope = o.sp; } continue;
      }
      if (top <= yHigh && top >= yLow && top > best) { best = top; this.gSurf = o.m; this.gSlope = 0; }
    }
    return best > -1e8 ? best : NaN;
  }
  /** Quota del soffitto più basso sopra yFrom entro yTo (Infinity se libero) */
  ceiling(x, z, yFrom, yTo, r) {
    let best = Infinity; const L = this.near(x, z, r);
    for (let k = 0; k < L.length; k++) {
      const o = L[k]; if (!(o.f & F_MOVE)) continue; const dx = x - o.x, dz = z - o.z; let bot = o.minY;
      if (o.t === 'c') { if (dx * dx + dz * dz >= (o.r + r) * (o.r + r)) continue; }
      else {
        const lx = dx * o.cs - dz * o.sn, lz = dx * o.sn + dz * o.cs;
        if (o.t === 'b') { const ex = Math.max(0, Math.abs(lx) - o.hx), ez = Math.max(0, Math.abs(lz) - o.hz); if (ex * ex + ez * ez >= r * r) continue; }
        else { if (Math.abs(lx) > o.hx + r || Math.abs(lz) > o.hz * o.cp + r) continue; bot = o.y - o.hy / o.cp - lz * (o.sp / o.cp); }
      }
      if (bot >= yFrom - 1e-3 && bot < yTo && bot < best) best = bot;
    }
    return best;
  }
  /** Raycast. Ritorna distanza (o -1). Compila this.hit = {t, nx,ny,nz, m, o} */
  ray(ox, oy, oz, dx, dy, dz, max, mask = F_SHOT) {
    const H = this.hit || (this.hit = { t: 0, nx: 0, ny: 0, nz: 0, m: 0, o: null }); let best = max; H.o = null;
    const L = this.list, dis = this.disabled;
    for (let k = 0; k < L.length; k++) {
      const o = L[k]; if (!(o.f & mask) || dis[k]) continue;
      // scarto rapido con AABB
      let t0 = 0, t1 = best;
      if (dx > 1e-9 || dx < -1e-9) { const iv = 1 / dx; let a = (o.x - o.ax - ox) * iv, b = (o.x + o.ax - ox) * iv; if (a > b) { const s = a; a = b; b = s; } if (a > t0) t0 = a; if (b < t1) t1 = b; } else if (ox < o.x - o.ax || ox > o.x + o.ax) continue;
      if (t0 > t1) continue;
      if (dz > 1e-9 || dz < -1e-9) { const iv = 1 / dz; let a = (o.z - o.az - oz) * iv, b = (o.z + o.az - oz) * iv; if (a > b) { const s = a; a = b; b = s; } if (a > t0) t0 = a; if (b < t1) t1 = b; } else if (oz < o.z - o.az || oz > o.z + o.az) continue;
      if (t0 > t1) continue;
      if (dy > 1e-9 || dy < -1e-9) { const iv = 1 / dy; let a = (o.minY - oy) * iv, b = (o.maxY - oy) * iv; if (a > b) { const s = a; a = b; b = s; } if (a > t0) t0 = a; if (b < t1) t1 = b; } else if (oy < o.minY || oy > o.maxY) continue;
      if (t0 > t1) continue;
      const px = ox - o.x, py = oy - o.y, pz = oz - o.z;
      if (o.t === 'c') {
        const a = dx * dx + dz * dz, b = px * dx + pz * dz, c = px * px + pz * pz - o.r * o.r; let t = -1, nx = 0, ny = 0, nz = 0;
        if (a > 1e-12) { const D = b * b - a * c; if (D < 0) continue; const s = Math.sqrt(D), tt = (-b - s) / a, y = py + dy * tt; if (tt >= 0 && y >= -o.hy && y <= o.hy) { t = tt; nx = (px + dx * tt) / o.r; nz = (pz + dz * tt) / o.r; } }
        if (t < 0 && Math.abs(dy) > 1e-9) { const tt = ((dy < 0 ? o.hy : -o.hy) - py) / dy; const qx = px + dx * tt, qz = pz + dz * tt; if (tt >= 0 && qx * qx + qz * qz <= o.r * o.r) { t = tt; ny = dy < 0 ? 1 : -1; } }
        if (t >= 0 && t < best) { best = t; H.t = t; H.nx = nx; H.ny = ny; H.nz = nz; H.m = o.m; H.o = o; }
        continue;
      }
      let lx, ly, lz, ex, ey, ez;
      if (o.t === 'b') { lx = px * o.cs - pz * o.sn; lz = px * o.sn + pz * o.cs; ly = py; ex = dx * o.cs - dz * o.sn; ez = dx * o.sn + dz * o.cs; ey = dy; }
      else { const X = o.X, Y = o.Y, Z = o.Z; lx = px * X[0] + py * X[1] + pz * X[2]; ly = px * Y[0] + py * Y[1] + pz * Y[2]; lz = px * Z[0] + py * Z[1] + pz * Z[2]; ex = dx * X[0] + dy * X[1] + dz * X[2]; ey = dx * Y[0] + dy * Y[1] + dz * Y[2]; ez = dx * Z[0] + dy * Z[1] + dz * Z[2]; }
      let tn = -1e9, tf = 1e9, ax = 0, sg = 0;
      const S = (l, e, h, i) => { if (e > 1e-9 || e < -1e-9) { const iv = 1 / e; let a = (-h - l) * iv, b = (h - l) * iv, s = -1; if (a > b) { const q = a; a = b; b = q; s = 1; } if (a > tn) { tn = a; ax = i; sg = s; } if (b < tf) tf = b; return tn <= tf; } return l >= -h && l <= h; };
      if (!S(lx, ex, o.hx, 0) || !S(ly, ey, o.hy, 1) || !S(lz, ez, o.hz, 2)) continue;
      if (tn < 0 || tn >= best) continue; // origine interna: ignora il collider
      best = tn; H.t = tn; H.m = o.m; H.o = o; const nx = ax === 0 ? sg : 0, ny = ax === 1 ? sg : 0, nz = ax === 2 ? sg : 0;
      if (o.t === 'b') { H.nx = nx * o.cs + nz * o.sn; H.ny = ny; H.nz = -nx * o.sn + nz * o.cs; }
      else { H.nx = nx * o.X[0] + ny * o.Y[0] + nz * o.Z[0]; H.ny = nx * o.X[1] + ny * o.Y[1] + nz * o.Z[1]; H.nz = nx * o.X[2] + ny * o.Y[2] + nz * o.Z[2]; }
    }
    return H.o ? best : -1;
  }
  /** true se il segmento A-B non è ostruito */
  clear(ax, ay, az, bx, by, bz, mask = F_SIGHT) { const dx = bx - ax, dy = by - ay, dz = bz - az, d = Math.sqrt(dx * dx + dy * dy + dz * dz); if (d < 1e-6) return true; return this.ray(ax, ay, az, dx / d, dy / d, dz / d, d - 0.02, mask) < 0; }
}
