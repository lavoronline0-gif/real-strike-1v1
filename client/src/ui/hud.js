// HUD di gioco: mirino dinamico, salute, munizioni, punteggio, radar, cronaca, comandi touch.
import { el, icon, esc, txt, sty, cls, $ } from './dom.js';
import { MODES } from '../../../shared/constants.js';
import { wById } from '../../../shared/weapons.js';
const BT = [['fire', 'fire', 'Spara'], ['ads', 'aim', 'Mira'], ['jump', 'jump', 'Salta'], ['crouch', 'crouch', 'Abbassati'], ['reload', 'reload', 'Ricarica'], ['swap', 'swap', 'Cambia arma'], ['nade', 'nade', 'Granata'], ['fire2', 'fire', 'Spara']];
const EM = ['👋', '😂', '😘', '😱', '🔥', '💪'];
export class Hud {
  constructor(app, root) {
    this.app = app; this.r = root; root.innerHTML = `
<div class="vig"></div><div class="dmgs"></div>
<div class="scope"><svg viewBox="0 0 200 200"><g fill="none" stroke="#000" stroke-width=".55"><path d="M100 4V88M100 112V196M4 100H88M112 100H196"/><path stroke-width="2.2" d="M100 140V198M2 100H60M140 100H198"/><path stroke-width=".45" d="M97 118h6M97.500 124h5M97 130h6M118 97v6M124 97.500v5M130 97v6M82 97v6M76 97.500v5M70 97v6"/></g><circle cx="100" cy="100" r=".8" fill="#ff3b20"/></svg><b class="rng"></b></div>
<div class="xh"><i></i><i></i><i></i><i></i><s></s><em></em></div><div class="hm"><i></i><i></i><i></i><i></i></div>
<div class="top"><div class="sc me"><b class="nm"></b><u class="n">0</u></div><div class="mid"><b class="tm"></b><span class="gl"></span></div><div class="sc en"><u class="n">0</u><b class="nm"></b></div></div>
<div class="map"><div class="mi"><canvas></canvas></div><i class="mp"></i><s class="me"></s></div><div class="net"></div>
<div class="feed"></div><div class="ban"><b></b><span></span></div><div class="cnt"></div><div class="tst"></div>
<div class="bot"><div class="hp"><div class="hb"><s></s><i></i></div><b class="hn">100</b>${icon('plus')}</div><div class="am btn" data-k="swap"><img class="wi" alt=""><div><b class="mg">30</b><span class="rs">/ 150</span></div><em class="wn"></em></div></div>
<div class="dead"><small>Colpo finale di</small><b class="k"></b><span class="w"></span><p class="t"></p></div>
<div class="stick"><i></i><s></s></div><div class="nwarn">${icon('nade')}</div>
${BT.map(([k, i, t]) => `<div class="btn b-${k}" data-k="${k}" role="button" aria-label="${t}">${icon(i)}${k === 'nade' ? '<u>2</u>' : ''}</div>`).join('')}
<div class="btn b-pause" data-k="pause" role="button" aria-label="Pausa">${icon('menu')}</div><div class="btn b-emote" data-k="emote" role="button" aria-label="Reazioni">💬</div><div class="emo off">${EM.map((e, i) => `<span data-e="${i}">${e}</span>`).join('')}</div>
<div class="pop"></div><div class="brd off"></div>`;
    const q = (s) => $(s, root); this.e = { vig: q('.vig'), dm: q('.dmgs'), sc: q('.scope'), xh: q('.xh'), xi: [...root.querySelectorAll('.xh i')], xd: q('.xh s'), xc: q('.xh em'), hm: q('.hm'), me: q('.sc.me .n'), en: q('.sc.en .n'), men: q('.sc.me .nm'), enn: q('.sc.en .nm'), tm: q('.tm'), gl: q('.gl'), mi: q('.mi'), cv: q('.mi canvas'), mp: q('.mp'), net: q('.net'), fd: q('.feed'), bn: q('.ban'), cn: q('.cnt'), ts: q('.tst'), hb: q('.hb i'), hs: q('.hb s'), hn: q('.hn'), hp: q('.hp'), mg: q('.mg'), rs: q('.rs'), wn: q('.wn'), wi: q('.wi'), am: q('.am'), dd: q('.dead'), st: q('.stick'), ki: q('.stick i'), nd: q('.b-nade u'), cr: q('.b-crouch'), ad: q('.b-ads'), rl: q('.b-reload'), nw: q('.nwarn'), rg: q('.rng'), emo: q('.emo'), pop: q('.pop'), brd: q('.brd'), f2: q('.b-fire2'), bt: [...root.querySelectorAll('.btn')] };
    this.e.emo.addEventListener('touchstart', (e) => { const i = e.target.dataset.e; if (i != null) { e.stopPropagation(); this.app.emote(+i); this.e.emo.classList.add('off'); } }, { passive: true }); this.e.emo.addEventListener('mousedown', (e) => { const i = e.target.dataset.e; if (i != null && !this.app.input.touch) { this.app.emote(+i); this.e.emo.classList.add('off'); } });
    this.hpS = 100; this.dg = [];
  }
  show(v) { this.r.classList.toggle('off', !v); if (!v) { this.e.fd.innerHTML = ''; this.e.dm.innerHTML = ''; this.dg = []; } }
  opts(s, touch) { const r = this.r; r.style.setProperty('--bs', s.btn / 100); r.style.setProperty('--bo', s.op / 100); cls(this.e.f2, 'off', !s.left2); r.classList.toggle('kb', !touch); }
  /** radar: pianta della mappa ricavata dai collider */
  setMap(M) {
    const b = M.bounds, k = 7, w = Math.ceil((b[2] - b[0]) * k), h = Math.ceil((b[3] - b[1]) * k), c = this.e.cv; c.width = w; c.height = h; this.mk = k; this.mb = b; const x = c.getContext('2d'); x.fillStyle = 'rgba(150,165,180,.20)'; x.fillRect(0, 0, w, h); const L = M.colliders.filter((o) => (o.f ?? 7) & 1 && o.c[1] - (o.t === 'c' ? o.h : o.h[1]) < 1.4).map((o) => ({ o, top: o.c[1] + (o.t === 'c' ? o.h : o.h[1]) })).filter((q) => q.top > 0.35 && q.top < 40).sort((p, q) => p.top - q.top);
    for (const { o, top } of L) { x.save(); x.translate((o.c[0] - b[0]) * k, (o.c[2] - b[1]) * k); const a = Math.min(0.92, 0.30 + top * 0.13); x.fillStyle = o.ent != null && o.ent >= 0 ? 'rgba(230,90,50,.9)' : `rgba(222,228,235,${a})`; if (o.t === 'c') { x.beginPath(); x.arc(0, 0, o.r * k, 0, 7); x.fill(); } else { x.rotate(-(o.y || 0)); x.fillRect(-o.h[0] * k, -o.h[2] * k, o.h[0] * 2 * k, o.h[2] * 2 * k); } x.restore(); }
  }
  names(me, en) { txt(this.e.men, me); txt(this.e.enn, en); }
  score(k, ek, mode, clock, timer, sudden) { const E = this.e; if (E.me._t !== String(k)) { txt(E.me, String(k)); this.bump(E.me); } if (E.en._t !== String(ek)) { txt(E.en, String(ek)); this.bump(E.en); } const M = MODES[mode] || MODES.ten; const t = M.time ? Math.max(0, Math.ceil(timer)) : Math.floor(clock); txt(E.tm, sudden ? 'MORTE IMPROVVISA' : `${(t / 60) | 0}:${String(t % 60).padStart(2, '0')}`); cls(E.tm, 'hot', !!M.time && t <= 15 && !sudden); txt(E.gl, M.kills ? `Primo a ${M.kills}` : M.name); }
  bump(e) { e.classList.remove('pop1'); void e.offsetWidth; e.classList.add('pop1'); }
  update(o) {
    const E = this.e, u = this.app.u; const hp = Math.max(0, Math.round(o.hp)); if (hp !== this.hp) { sty(E.hb, 'transform', `scaleX(${hp / 100})`); txt(E.hn, String(hp)); cls(E.hp, 'low', hp <= 35 && hp > 0); if (hp < this.hp) { sty(E.hs, 'transform', `scaleX(${hp / 100})`); } else sty(E.hs, 'transform', `scaleX(${hp / 100})`); this.hp = hp; }
    if (o.key !== this.key) { this.key = o.key; txt(E.wn, o.name); E.wi.src = `ui/w_${o.key}.webp`; } txt(E.mg, String(o.mag)); txt(E.rs, '/ ' + o.res); cls(E.am, 'low', o.mag <= o.max * 0.25); cls(E.rl, 'hot', o.mag <= o.max * 0.25 && o.res > 0 && !o.rel); cls(E.rl, 'spin', o.rel); txt(E.nd, String(o.nades)); cls(E.cr, 'act', o.crouch); cls(E.ad, 'act', o.adsOn);
    const vis = o.alive && !o.scoped && o.ads < 0.55 && !o.sprint && !o.hideX; sty(E.xh, 'opacity', vis ? '1' : '0'); if (vis) { const g = Math.round(o.gap * 2) / 2; if (g !== this.gap || this.sg !== o.shotgun) { this.gap = g; this.sg = o.shotgun; const L = E.xi; if (o.shotgun) { sty(E.xc, 'width', g * 2 + 'px'); sty(E.xc, 'height', g * 2 + 'px'); } L[0].style.transform = `translate(-50%,${-g - 9 * u}px)`; L[1].style.transform = `translate(-50%,${g}px)`; L[2].style.transform = `translate(${-g - 9 * u}px,-50%)`; L[3].style.transform = `translate(${g}px,-50%)`; } cls(E.xh, 'sg', o.shotgun); cls(E.xh, 'red', o.onEnemy); }
    cls(E.sc, 'on', o.scoped); if (o.scoped) txt(E.rg, o.range); const mk = this.mk; if (mk && o.mapT) { const z = (1.02 * u) * 0.62, px = (o.x - this.mb[0]) * mk, pz = (o.z - this.mb[1]) * mk; E.mi.style.transform = `rotate(${o.yaw}rad) scale(${z}) translate(${-px}px,${-pz}px)`; if (o.ping > 0) { const dx = o.ex - o.x, dz = o.ez - o.z, c = Math.cos(o.yaw), s = Math.sin(o.yaw); let ax = (dx * c - dz * s) * mk * z, ay = (dx * s + dz * c) * mk * z; const R = 40 * u, l = Math.hypot(ax, ay); if (l > R) { ax *= R / l; ay *= R / l; } sty(E.mp, 'opacity', String(Math.min(1, o.ping).toFixed(2))); E.mp.style.transform = `translate(${ax}px,${ay}px)`; } else sty(E.mp, 'opacity', '0'); }
    for (let i = this.dg.length - 1; i >= 0; i--) { const d = this.dg[i]; d.t -= o.dt; if (d.t <= 0) { d.e.remove(); this.dg.splice(i, 1); continue; } const a = Math.atan2(-(d.x - o.x), -(d.z - o.z)) - o.yaw; d.e.style.transform = `rotate(${-a}rad)`; d.e.style.opacity = Math.min(1, d.t * 1.6); }
    if (o.nade) { const a = Math.atan2(-(o.nade.x - o.x), -(o.nade.z - o.z)) - o.yaw; sty(E.nw, 'opacity', '1'); const R = 84 * u; E.nw.style.transform = `translate(${-Math.sin(a) * R}px,${-Math.cos(a) * R}px)`; } else sty(E.nw, 'opacity', '0');
  }
  net(t, bad) { txt(this.e.net, t); cls(this.e.net, 'bad', bad); }
  hit(head, kill, shield) { const h = this.e.hm; h.className = 'hm'; void h.offsetWidth; h.className = 'hm on' + (kill ? ' kill' : head ? ' head' : '') + (shield ? ' sh' : ''); }
  hurt(x, z, d) { const e = el('<div class="dg"><i></i></div>'); e.firstChild.style.opacity = Math.min(1, 0.45 + d / 60); this.e.dm.appendChild(e); this.dg.push({ e, x, z, t: 1.3 }); if (this.dg.length > 5) this.dg.shift().e.remove(); }
  feed(k, v, key, head, mine) { const e = el(`<div class="${mine ? 'mine' : ''}"><b>${esc(k)}</b>${key ? `<img src="ui/w_${key}.webp" alt="">` : icon('nade')}${head ? icon('head') : ''}<b>${esc(v)}</b></div>`); this.e.fd.prepend(e); setTimeout(() => e.classList.add('out'), 4300); setTimeout(() => e.remove(), 4800); while (this.e.fd.children.length > 4) this.e.fd.lastChild.remove(); }
  points(t, c = '') { const e = el(`<div class="${c}">${esc(t)}</div>`); this.e.pop.appendChild(e); setTimeout(() => e.remove(), 1500); while (this.e.pop.children.length > 4) this.e.pop.firstChild.remove(); }
  banner(a, b = '', c = '', ms = 2400) { const e = this.e.bn; clearTimeout(this.bt); e.className = 'ban'; void e.offsetWidth; e.firstChild.textContent = a; e.lastChild.textContent = b; e.className = 'ban on ' + c; this.bt = setTimeout(() => (e.className = 'ban'), ms); }
  count(n) { const e = this.e.cn; if (n == null) { e.className = 'cnt'; return; } e.className = 'cnt'; void e.offsetWidth; e.textContent = n; e.className = 'cnt on'; }
  toast(t, c = '', ms = 2200) { const e = this.e.ts; clearTimeout(this.tt); e.textContent = t; e.className = 'tst on ' + c; this.tt = setTimeout(() => (e.className = 'tst'), ms); }
  dead(o) { const e = this.e.dd; if (!o) { e.classList.remove('on'); return; } $('.k', e).textContent = o.by; $('.w', e).textContent = o.with; e.classList.add('on'); }
  deadT(t) { const e = $('.t', this.e.dd); txt(e, t > 0 ? `Rientro tra ${Math.ceil(t)}` : 'Rientro…'); }
  stick(o, ax, ay, R, over) { const S = this.e.st; if (!o) { S.classList.remove('on', 'spr'); this.e.ki.style.transform = ''; S.style.left = ''; S.style.top = ''; S.style.bottom = ''; return; } S.classList.add('on'); S.style.left = o.x + 'px'; S.style.top = o.y + 'px'; S.style.bottom = 'auto'; const l = Math.hypot(ax, ay) || 1, m = Math.min(R, l); this.e.ki.style.transform = `translate(${(ax / l) * m}px,${(ay / l) * m}px)`; cls(S, 'spr', over > 1.02 && ay < 0); }
  emotes() { this.e.emo.classList.toggle('off'); }
  emote(i, mine, who) { this.points(`${mine ? '' : who + ': '}${EM[i] || ''}`, mine ? 'em me' : 'em'); }
  board(v) { const b = this.e.brd; b.classList.toggle('off', !v); if (!v) return; const G = this.app.game, r = G.boardData(); b.innerHTML = `<h3>${esc(r.title)}</h3><table><tr><th></th><th>Elim.</th><th>Morti</th><th>Vittorie</th><th>Ping</th></tr>${r.rows.map((q) => `<tr class="${q.me ? 'me' : ''}"><td>${esc(q.name)}</td><td>${q.k}</td><td>${q.d}</td><td>${q.w}</td><td>${q.ping}</td></tr>`).join('')}</table>`; }
}
export { EM, wById };
