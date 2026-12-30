# Eseguito da maplib.py: cottura della luce (Cycles + OIDN), atlanti degli oggetti, esportazione binaria.
_oidn = {}
def oidn(img, name=b'RT'):
    if not _oidn:
        L = ctypes.CDLL(sorted(glob.glob(sys.prefix + '/lib/python*/site-packages/bpy/lib/libOpenImageDenoise.so*'))[0]); V = ctypes.c_void_p; Z = ctypes.c_size_t
        L.oidnNewDevice.restype = V; L.oidnNewDevice.argtypes = [ctypes.c_int]; L.oidnCommitDevice.argtypes = [V]; L.oidnNewFilter.restype = V; L.oidnNewFilter.argtypes = [V, ctypes.c_char_p]; L.oidnSetSharedFilterImage.argtypes = [V, ctypes.c_char_p, V, ctypes.c_int, Z, Z, Z, Z, Z]; L.oidnSetFilterBool.argtypes = [V, ctypes.c_char_p, ctypes.c_bool]; L.oidnCommitFilter.argtypes = [V]; L.oidnExecuteFilter.argtypes = [V]; L.oidnGetDeviceError.argtypes = [V, V]; L.oidnGetDeviceError.restype = ctypes.c_int; L.oidnReleaseFilter.argtypes = [V]
        d = L.oidnNewDevice(1); L.oidnCommitDevice(d); _oidn.update(L=L, d=d)
    L, d = _oidn['L'], _oidn['d']; a = np.ascontiguousarray(img, np.float32); o = np.zeros_like(a); h, w = a.shape[:2]
    for nm in (name,):
        F = L.oidnNewFilter(d, nm)
        if not F: L.oidnGetDeviceError(d, None); continue
        L.oidnSetSharedFilterImage(F, b'color', a.ctypes.data, 3, w, h, 0, 0, 0); L.oidnSetSharedFilterImage(F, b'output', o.ctypes.data, 3, w, h, 0, 0, 0)
        if nm == b'RT': L.oidnSetFilterBool(F, b'hdr', True)
        L.oidnCommitFilter(F); L.oidnExecuteFilter(F); msg = ctypes.c_char_p(); e = L.oidnGetDeviceError(d, ctypes.addressof(msg)); L.oidnReleaseFilter(F)
        if e == 0 and np.isfinite(o).all() and o.max() > 0: _oidn['used'] = nm; return o
        log('oidn', nm, e, msg.value)
    return a
def pushpull(a, w):
    """riempie i buchi (w=0) sfumando dai vicini, a piramide; a e' gia' moltiplicato per w"""
    if min(w.shape) <= 2: return a / np.maximum(w, 1e-6)[..., None]
    from scipy.ndimage import zoom
    q = lambda x: x[0::2, 0::2] + x[1::2, 0::2] + x[0::2, 1::2] + x[1::2, 1::2]; a2, w2 = q(a), q(w); k = 1 / np.maximum(w2, 1); c = pushpull(a2 * k[..., None], np.minimum(w2, 1)); return a + np.dstack([zoom(c[..., i], 2, order=1, grid_mode=True, mode='nearest') for i in range(3)]) * (1 - w)[..., None]
def ripulisci(ind, dr):
    """luce indiretta + cielo -> mappa senza rumore. I texel neri (sepolti dentro altri oggetti) si riempiono sfumando, non col vicino: altrimenti il filtro scambia le schegge per dettagli"""
    from scipy.ndimage import distance_transform_edt as edt, gaussian_filter as G, median_filter as MF
    geo = ind[..., 3] > .5; tot = ind[..., :3] + dr[..., :3]; L = tot.max(-1); cov = geo & (L > np.median(L[geo]) * .012); w = cov & (G(cov.astype(np.float32), 2.0) > .35); f = pushpull(tot * w[..., None], w.astype(np.float32)); l = f.mean(-1); md = MF(l, 5); f = f * np.minimum(1, (md * 4 + 1e-5) / np.maximum(l, 1e-6))[..., None]
    loc = (G(f.mean(-1), 12) + 1e-5)[..., None]; r = oidn((f / loc).astype(np.float32)); r = oidn(r); amb = np.maximum(r * loc, 0).astype(np.float32); ix = edt(~geo, return_distances=False, return_indices=True); amb = amb[ix[0], ix[1]]; jx = edt(~cov, return_distances=False, return_indices=True); return amb, cov, lambda a: a[jx[0], jx[1]]
tob = lambda P: np.column_stack([P[:, 0], -P[:, 2], P[:, 1]])
def _avg(mt):
    if not mt['c']: return np.array(mt['col'])
    a = np.asarray(Image.open(mt['c']).convert('RGBA').resize((64, 64)), np.float32) / 255; w = a[..., 3:] * (a[..., :3].max(-1, keepdims=True) > .02); return ((a[..., :3] ** 2.2) * w).sum((0, 1)) / max(w.sum(), 1)
def bmat(s, name):
    if name in s._bm: return s._bm[name]
    m = bpy.data.materials.new('b' + str(len(s._bm))); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); d = nt.nodes.new('ShaderNodeBsdfDiffuse'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'tint'; mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; tr = 0
    if name[0] == '@': mt = s.tiles[name][0]; av = _avg(mt); tr = .45 if name[1] == 'A' else 0
    else: q = s.mats[name]; av = np.array(q['avg']); tr = q['o'].get('trans', 0)
    mx.inputs[1].default_value = [float(x) for x in np.clip(av, .015, .85)]; nt.links.new(at.outputs['Color'], mx.inputs[0]); nt.links.new(mx.outputs[0], d.inputs[0]); out = d
    if tr: t = nt.nodes.new('ShaderNodeBsdfTransparent'); k = nt.nodes.new('ShaderNodeMixShader'); k.inputs[0].default_value = tr; nt.links.new(d.outputs[0], k.inputs[1]); nt.links.new(t.outputs[0], k.inputs[2]); out = k
    nt.links.new(out.outputs[0], o.inputs[0])
    if name[0] != '@' and s.mats[name]['o'].get('emit') or name == 'panes': e = nt.nodes.new('ShaderNodeEmission'); ad = nt.nodes.new('ShaderNodeAddShader'); nt.links.new(mx.outputs[0], e.inputs[0]); nt.links.new(out.outputs[0], ad.inputs[0]); nt.links.new(e.outputs[0], ad.inputs[1]); e.inputs[1].default_value = 0; s._emn = getattr(s, '_emn', []) + [(e, s.mats[name]['o'].get('emit', 0) if name != 'panes' else 0)]; out = ad
    if s._img: im = nt.nodes.new('ShaderNodeTexImage'); im.image = s._img; nt.nodes.active = im; im.select = True
    s._bm[name] = m; return m
def bobj(s, name, parts, uv=False):
    P = np.concatenate([g['P'] for _, g in parts]); off = np.cumsum([0] + [len(g['P']) for _, g in parts]); I = np.concatenate([g['I'] + o for (_, g), o in zip(parts, off)]); T = np.concatenate([g['T'] for _, g in parts]); N = np.concatenate([g['N'] for _, g in parts]); me = bpy.data.meshes.new(name); me.from_pydata(tob(P), [], I); nm = []; ix = {}
    mi = np.concatenate([np.full(len(g['I']), ix.setdefault(m, len(ix)), np.int32) for m, g in parts])
    for m in ix: me.materials.append(bmat(s, m))
    me.polygons.foreach_set('material_index', mi); at = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', np.column_stack([T[:, :3] * T[:, 3:], np.ones(len(T))]).astype(np.float32).ravel())
    if uv: U = s.uv1(np.concatenate([g['C'] for _, g in parts]), np.concatenate([g['L'] for _, g in parts])); l = me.uv_layers.new(name='lm'); l.uv.foreach_set('vector', U[I.ravel()].astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(I)); me.update(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o, off
def setup(s, sun, sunc, hdri, sky=1.0, clamp=20, skytint=(1, 1, 1), ground=(.12, .11, .10)):
    """sun = (azimut, elevazione) in gradi: azimut 0 = verso -z, 90 = verso +x"""
    bpy.ops.wm.read_factory_settings(use_empty=True); s._bm = {}; s._img = None; sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.view_settings.view_transform = 'Raw'; az, el = sun[0] * D, sun[1] * D; d = A([math.sin(az) * math.cos(el), math.sin(el), -math.cos(az) * math.cos(el)]); s.sund = d; s.sunc = A(sunc, float)
    L = bpy.data.lights.new('sun', 'SUN'); L.energy = math.pi * max(sunc); L.color = [c / max(sunc) for c in sunc]; L.angle = .85 * D; s._sun = bpy.data.objects.new('sun', L); s._sun.rotation_mode = 'QUATERNION'; s._sun.rotation_quaternion = BV((-d[0], d[2], -d[1])).to_track_quat('-Z', 'Y'); sc.collection.objects.link(s._sun)
    im = np.load(f'/opt/assets-src/hdri/{hdri}.npy'); H, W = im.shape[:2]; l = im @ A([.2126, .7152, .0722]); u0 = (np.unravel_index(l.argmax(), l.shape)[1] + .5) / W; rot = u0 - .5 + math.atan2(-d[2], d[0]) / (2 * math.pi); s.skyrot = rot; im = np.minimum(im, clamp) * sky * A(skytint); s.sky = im; w = np.roll(im, -int(round(rot * W)), 1).copy(); w[H // 2 + 6:] = A(ground) * w[H // 4:H // 2].mean((0, 1)); s.wimg = w
    e = EC.resize(w, 1024, 512); wi = bpy.data.images.new('sky', e.shape[1], e.shape[0], float_buffer=True, alpha=False); wi.colorspace_settings.name = 'Non-Color'; wi.pixels.foreach_set(np.dstack([e[::-1], np.ones(e.shape[:2])]).astype(np.float32).ravel()); wi.pack(); wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; nt = wd.node_tree; nt.nodes.clear(); t = nt.nodes.new('ShaderNodeTexEnvironment'); t.image = wi; b = nt.nodes.new('ShaderNodeBackground'); o = nt.nodes.new('ShaderNodeOutputWorld'); nt.links.new(t.outputs[0], b.inputs[0]); nt.links.new(b.outputs[0], o.inputs[0]); s._bg = b; s._lamps = []; wd.cycles.sampling_method = 'MANUAL'; wd.cycles.sample_map_resolution = 512
    for p, pw, c, size, spot in s.lamps:
        L = bpy.data.lights.new('l', 'SPOT' if spot else 'AREA'); L.energy = pw; L.color = c
        if spot: L.spot_size = spot[0] * D; L.spot_blend = .6; L.shadow_soft_size = size / 2
        else: L.shape = 'DISK'; L.size = size
        o = bpy.data.objects.new('l', L); o.location = (p[0], -p[2], p[1]); q = spot[1] if spot else (0, -1, 0); o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = BV((q[0], -q[2], q[1])).to_track_quat('-Z', 'Y'); sc.collection.objects.link(o); s._lamps.append(o)
def _bake(s, obs, flt, spp, vert):
    sc = bpy.context.scene; sc.cycles.samples = spp; sc.cycles.use_adaptive_sampling = False; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 5; sc.cycles.sample_clamp_indirect = 8; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False; sc.render.bake.margin = 0; sc.render.bake.target = 'VERTEX_COLORS' if vert else 'IMAGE_TEXTURES'; sc.render.bake.use_clear = True
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; bpy.ops.object.bake(type='DIFFUSE', pass_filter=flt, margin=0, use_clear=True, target='VERTEX_COLORS' if vert else 'IMAGE_TEXTURES')
def light(s, sun, amb): s._sun.hide_render = not sun; s._bg.inputs[1].default_value = 1.0 if amb else 0.0; [setattr(o, 'hide_render', not amb) for o in s._lamps]
def bake(s, res=2048, spp=(96, 64, 48), vspp=(128, 96), probes=(2.0, (.9, 2.5, 4.3)), envs=((0, 1.7, 0),)):
    s.pack(res); s._img = bpy.data.images.new('lm', res, res, float_buffer=True, alpha=True); s._img.colorspace_settings.name = 'Non-Color'; s._bm = {}; lm, _ = bobj(s, 'LM', s.bk['lm'], True); vl, voff = bobj(s, 'VL', s.bk['vl']); vl.data.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT'); log('scena', len(lm.data.polygons), '+', len(vl.data.polygons), 'triangoli')
    x0, z0, x1, z1 = s.bounds; st, hs = probes; nx, nz = int((x1 - x0) / st), int((z1 - z0) / st); ox, oz = x0 + (x1 - x0 - (nx - 1) * st) / 2, z0 + (z1 - z0 - (nz - 1) * st) / 2; G = A([(ox + i * st, y, oz + k * st) for y in hs for k in range(nz) for i in range(nx)]); P, N = [], []; e = .04
    for f in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)): n = A(f, float); u = np.roll(np.abs(n), 1); v = np.cross(n, u); P.append(np.stack([n * e + (a * u + b * v) * e * .5 for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])); N.append(np.tile(n, (4, 1)))
    P, N = np.concatenate(P), np.concatenate(N); PP = (G[:, None] + P[None]).reshape(-1, 3); I = (np.arange(len(G) * 6)[:, None] * 4 + A([[0, 1, 2, 0, 2, 3]])).reshape(-1, 3); me = bpy.data.meshes.new('pb'); me.from_pydata(tob(PP), [], I); me.update(); me.materials.append(bpy.data.materials.new('pb')); me.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT'); pb = bpy.data.objects.new('pb', me); bpy.context.scene.collection.objects.link(pb)
    for a in ('camera', 'diffuse', 'glossy', 'transmission', 'volume_scatter', 'shadow'): setattr(pb, 'visible_' + a, False)
    fn = A([BV(q.normal)[:] for q in me.polygons]); flip = (np.column_stack([fn[:, 0], fn[:, 2], -fn[:, 1]]) * np.repeat(np.tile(np.eye(3).repeat(2, 0) * A([1, -1, 1, -1, 1, -1])[:, None], (len(G), 1)), 2, 0)).sum(1) < 0
    if flip.any(): I[flip] = I[flip][:, ::-1]; me.clear_geometry(); me.from_pydata(tob(PP), [], I); me.update(); me.color_attributes.new('bake', 'FLOAT_COLOR', 'POINT')
    def rimg(): a = np.empty(res * res * 4, np.float32); s._img.pixels.foreach_get(a); return a.reshape(res, res, 4)
    def rv(o): c = o.data.color_attributes['bake']; a = np.empty(len(o.data.vertices) * 4, np.float32); c.data.foreach_get('color', a); return a.reshape(-1, 4)[:, :3].copy()
    for o in (vl, pb): o.data.color_attributes.active_color = o.data.color_attributes['bake']
    # salvataggi intermedi: se la cottura si interrompe riparte dall'ultimo passaggio finito (chiave = geometria + luci + campioni)
    import hashlib, os; hh = hashlib.md5(repr((res, spp, vspp, probes, s.lamps, A(s.sund).round(5).tolist(), A(s.sunc).tolist())).encode()); hh.update(s.wimg.tobytes())
    for k in ('lm', 'vl'):
        for _, g in s.bk[k]: [hh.update(np.ascontiguousarray(g[q]).tobytes()) for q in sorted(g) if isinstance(g[q], np.ndarray)]
    CKD = '/opt/build/ck/'; os.makedirs(CKD, exist_ok=True); sig = hh.hexdigest()[:12]
    def ck(name, sun, amb, ob, flt, n, vert, get):
        f = f'{CKD}{sig}_{name}.npy'
        if os.path.exists(f): log(name, '(ripreso)'); return np.load(f)
        light(s, sun, amb); _bake(s, [ob], {flt}, n, vert); r = get(); np.save(f + '.tmp.npy', r); os.replace(f + '.tmp.npy', f); log(name); return r
    ind = ck('indiretta', True, True, lm, 'INDIRECT', spp[0], False, rimg); dr = ck('cielo', False, True, lm, 'DIRECT', spp[1], False, rimg); sn = ck('sole', True, False, lm, 'DIRECT', spp[2], False, rimg)
    from scipy.ndimage import distance_transform_edt as edt
    amb, cov, fill = ripulisci(ind, dr); sl = oidn(fill(np.repeat(sn[..., :1], 3, -1))); vis = np.zeros((res, res), np.float32); mx = float(s.sunc[0])
    for c in s.charts:
        nl = float(c.n @ s.sund); x, y, w, h = c.r[:4]
        if nl > .03: vis[y:y + h, x:x + w] = np.clip(sl[y:y + h, x:x + w, 0] / (mx * nl), 0, 1)
    s.LM, s.VIS = amb, vis; log('denoise', _oidn.get('used'))
    a = ck('vert_ind', True, True, vl, 'INDIRECT', vspp[0], True, lambda: rv(vl)); a = a + ck('vert_dir', False, True, vl, 'DIRECT', vspp[1], True, lambda: rv(vl)); log('vertici', len(a)); bad = a.max(-1) < np.median(a.max(-1)) * .02; s.vbad = float(bad.mean()); E = np.concatenate([np.concatenate([g['I'][:, [0, 1]], g['I'][:, [1, 2]], g['I'][:, [2, 0]]]) + o for (_, g), o in zip(s.bk['vl'], voff)]); E = np.concatenate([E, E[:, ::-1]]); ok = ~bad  # i vertici sepolti prendono la luce dai vicini
    for _ in range(6):
        k = ~ok[E[:, 0]] & ok[E[:, 1]]; e = E[k]
        if not len(e): break
        n = np.bincount(e[:, 0], minlength=len(a)); w = np.column_stack([np.bincount(e[:, 0], a[e[:, 1], c], len(a)) for c in range(3)]); z = n > 0; a[z] = w[z] / n[z][:, None] * .8; ok = ok | z
    a[~ok] = np.median(a, 0) * .12
    for (m, g), o in zip(s.bk['vl'], voff): g['A'] = a[o:o + len(g['P'])]
    p = ck('sonde_ind', True, True, pb, 'INDIRECT', vspp[0], True, lambda: rv(pb)); p = p + ck('sonde_dir', False, True, pb, 'DIRECT', vspp[1], True, lambda: rv(pb)); p = p.reshape(len(hs), nz, nx, 6, 4, 3).mean(4); ins = p.max((-1, -2)) < np.median(p) * .05
    if ins.any(): q = edt(ins, return_distances=False, return_indices=True, sampling=(1.2, 1, 1)); p = p[q[0], q[1], q[2]]
    s.PB = dict(o=[ox, oz], st=st, n=[nx, nz, len(hs)], h=list(hs), a=p); log('sonde', p.shape, 'interne', round(float(ins.mean()), 2)); s.scale = float(np.percentile(amb.max(-1)[cov], 99.7)); s.ENV = []; sc = bpy.context.scene; light(s, True, True); neonpano(s)
    for o in envs: s.ENV.append(pano(s, o))
    log('ambiente')
def codifica(a, scale):
    """radice quadrata con spalla morbida sul canale più alto: vicino alle lampade la luce resta sfumata e non cambia tinta"""
    v = np.maximum(a / scale, 0); m = v.max(-1, keepdims=True); k = np.where(m > .75, .75 + .25 * (1 - np.exp(-(m - .75) / .25)), m); return np.sqrt(v * (k / np.maximum(m, 1e-6)))
def neonpano(s):
    """solo per i riflessi: insegne e superfici luminose emettono"""
    [e.inputs[1].__setattr__('default_value', float(k)) for e, k in getattr(s, '_emn', [])]
    for i, (P, n, c) in enumerate(getattr(s, 'glowq', [])):
        me = bpy.data.meshes.new('ng'); me.from_pydata(tob(P + n * .03), [], [(0, 1, 2, 3)]); mt = bpy.data.materials.new('ng'); mt.use_nodes = True; nt = mt.node_tree; nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); e = nt.nodes.new('ShaderNodeEmission'); e.inputs[0].default_value = (*[float(x) for x in c], 1); e.inputs[1].default_value = 3.0; nt.links.new(e.outputs[0], o.inputs[0]); me.materials.append(mt); ob = bpy.data.objects.new('ng', me); bpy.context.scene.collection.objects.link(ob)
def pano(s, o, w=512, spp=48, fn='/tmp/claude-0/s/940347607660/scratchpad/pano.hdr'):
    sc = bpy.context.scene; c = bpy.data.cameras.new('c'); c.type = 'PANO'; c.panorama_type = 'EQUIRECTANGULAR'; ob = bpy.data.objects.new('c', c); sc.collection.objects.link(ob); ob.location = (o[0], -o[2], o[1]); ob.rotation_euler = (math.pi / 2, 0, -math.pi / 2); sc.camera = ob; sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, w // 2, 100; sc.cycles.samples = spp; sc.cycles.use_denoising = False; sc.render.image_settings.file_format = 'HDR'; sc.render.filepath = fn; bpy.ops.render.render(write_still=True); im = bpy.data.images.load(fn, check_existing=False); a = np.empty(w * (w // 2) * 4, np.float32); im.pixels.foreach_get(a); a = a.reshape(w // 2, w, 4)[::-1, :, :3].copy(); bpy.data.images.remove(im); return oidn(a, b'RT')
def pages(s, out, size=2048):
    """atlanti 2048² per gli oggetti: @O opachi, @A con alfa; UV fuori da 0..1 -> texture singola"""
    use = {}; s.where = {}
    for (m, k), gs in s.groups.items():
        if m[0] == '@':
            for g in gs: t = g['UV'][g['I']]; fl = np.floor(t.min(1) + .035); ok = (t.max(1) - fl).max() < 1.035; use[m] = use.get(m, True) and ok
    for m, ok in use.items():
        for (mm, k), gs in s.groups.items():
            if mm == m and ok:
                for g in gs:
                    t = g['UV'][g['I']]; fl = np.floor(t.min(1) + .035).astype(int)
                    if fl.any(): key = np.column_stack([g['I'].ravel(), np.repeat(fl, 3, 0)]); q, inv = np.unique(key, axis=0, return_inverse=True); v = q[:, 0]; g['UV'] = g['UV'][v] - q[:, 1:]; g['I'] = inv.reshape(-1, 3).astype(np.int32); [g.__setitem__(z, g[z][v]) for z in ('P', 'N', 'T', 'A') if z in g]
    pg = {'O': [], 'A': [], 'T': []}
    for m in sorted((m for m, ok in use.items() if ok), key=lambda m: -s.tiles[m][1]):
        c = s.tiles[m][1] // 256; n = size // 256; done = False
        for occ, items in pg[m[1]] + [(np.zeros((n, n), bool), [])]:
            for y in range(0, n, c):
                for x in range(0, n, c):
                    if not done and not occ[y:y + c, x:x + c].any(): occ[y:y + c, x:x + c] = True; items.append((m, x * 256, y * 256, c * 256)); done = True
            if done: (occ is not None and not any(o is occ for o, _ in pg[m[1]])) and pg[m[1]].append((occ, items)); break
    def load(mt, n):
        c = np.asarray(Image.open(mt['c']).convert('RGBA').resize((n, n), Image.LANCZOS), np.float32) / 255 if mt['c'] else np.ones((n, n, 4), np.float32) * A([*[x ** (1 / 2.2) for x in mt['col']], 1]); nr = TP.f(TP.rd(mt['n'], n)) if mt['n'] else np.ones((n, n, 3), np.float32) * A([.5, .5, 1]); rm = TP.f(TP.rd(mt['rm'], n)) if mt['rm'] else np.ones((n, n, 3), np.float32) * A([1, mt['rough'], mt['metal']]); 
        if mt['rm'] and not mt.get('metaltex'): rm = rm.copy(); rm[..., 2] = mt['metal']
        if mt['rm'] and '_rough' in os.path.basename(mt['rm']) and '_ao' not in mt['rm']: rm = np.dstack([np.ones((n, n)), rm[..., 1], np.full((n, n), mt['metal'])])
        c = c.copy(); c[..., :3] *= (.45 + .55 * rm[..., :1]); return c, np.dstack([nr[..., :2], TP.pack(rm[..., 1], rm[..., 2])])
    s.pm = {}; h = 0
    for kind in 'OAT':
        for i, (occ, items) in enumerate(pg[kind]):
            H = size if occ[size // 512:].any() else size // 2; C, Nn = np.zeros((H, size, 4), np.float32), np.ones((H, size, 3), np.float32) * .5; nm = f"{'a' if kind == 'A' else 't' if kind == 'T' else 'p'}{i}"
            for m, x, y, w in items: g = 4; c, nr = load(s.tiles[m][0], w - 2 * g); pd = lambda a: np.pad(a, ((g, g), (g, g), (0, 0)), 'edge'); C[y:y + w, x:x + w], Nn[y:y + w, x:x + w] = pd(c), pd(nr); s.where[m] = (nm, (x + g) / size, (y + g) / H, (w - 2 * g) / size, (w - 2 * g) / H)
            im = Image.fromarray((np.clip(C, 0, 1) * 255 + .5).astype(np.uint8), 'RGBA'); (im.convert('RGB') if kind == 'O' else im).save(f'{out}{nm}_c.webp', quality=82, method=5, exact=True); Image.fromarray((np.clip(Nn, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{out}{nm}_n.jpg', quality=84, subsampling=0, optimize=True); s.pm[nm] = kind; log('atlante', nm, len(items), f'{size}x{H}')
    for j, m in enumerate(sorted(m for m, ok in use.items() if not ok)): n = min(1024, s.tiles[m][1]); c, nr = load(s.tiles[m][0], n); nm = f's{j}'; Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8), 'RGBA').convert('RGB' if m[1] == 'O' else 'RGBA').save(f'{out}{nm}_c.webp', quality=82, method=5, exact=True); Image.fromarray((np.clip(nr, 0, 1) * 255).astype(np.uint8)).save(f'{out}{nm}_n.jpg', quality=84, subsampling=0); s.where[m] = (nm, 0, 0, 1, 1); s.pm[nm] = m[1]
def export(s, cell=26):
    export_(s, cell); import subprocess; subprocess.run(['node', f'{ROOT}tools/packgeo.mjs', s.id], env={**os.environ, 'RAW': '/opt/build/raw'}, check=False)
def export_(s, cell=26):
    out = f'{ROOT}client/static/maps/{s.id}/'; os.makedirs(out, exist_ok=True); [os.remove(f) for f in glob.glob(out + '[past][0-9]*_[cn].*')]; pages(s, out); sg = lambda a: codifica(a, s.scale); fin = {}
    for (m, k), gs in s.groups.items():
        for g in gs:
            n = m; uv = g['UV']
            if m[0] == '@': n, u, v, w, h = s.where[m]; uv = (uv if n[0] == 's' else np.clip(uv, 0, 1)) * A([w, h]) + A([u, v])
            q = dict(P=g['P'], N=g['N'], UV=uv, T=g['T'], I=g['I']); q['E'] = s.uv1(g['C'], g['L']) if k == 'lm' else sg(g.get('A', np.full((len(g['P']), 3), s.scale * .3))); fin.setdefault((n, k), []).append(q)
    bin = bytearray(); ms = []; tt = vv = 0
    def put(a): o = len(bin); bin.extend(a.tobytes()); bin.extend(b'\0' * (-len(bin) % 4)); return o
    for (n, k), gs in sorted(fin.items()):
        off = np.cumsum([0] + [len(g['P']) for g in gs]); G = {z: np.concatenate([g[z] for g in gs]) for z in ('P', 'N', 'UV', 'T', 'E')}; I = np.concatenate([g['I'] + o for g, o in zip(gs, off)]); c = G['P'][I].mean(1); big = len(I) > 2500 and n not in ('decals',); key = (np.floor((c[:, 0] - s.bounds[0]) / cell).astype(int).clip(-1, 9) * 100 + np.floor((c[:, 2] - s.bounds[1]) / cell).astype(int).clip(-1, 9)) if big else np.zeros(len(I), int)
        for kk in np.unique(key):
            J = I[key == kk]
            for J in np.array_split(J, max(1, int(math.ceil(len(J) / 40000)))):
                u, inv = np.unique(J, return_inverse=True); P = G['P'][u].astype('<f4'); b = [*P.min(0), *P.max(0)]; d = dict(m=n, k=k, n=len(u), c=len(J) * 3, b=[round(float(x), 2) for x in b], p=put(P), nr=put(np.column_stack([np.clip(np.round(G['N'][u] * 127), -127, 127), np.zeros(len(u))]).astype(np.int8)), uv=put(G['UV'][u].astype('<f4')), t=put((np.clip(G['T'][u], 0, 1) * 255 + .5).astype(np.uint8)))
                E = G['E'][u]; d['e'] = put((np.clip(E, 0, 1) * 65535 + .5).astype('<u2')) if k == 'lm' else put(np.column_stack([np.clip(E, 0, 1) * 255 + .5, np.full(len(u), 255)]).astype(np.uint8)); w32 = len(u) > 65535; d['i'] = put(inv.astype('<u4' if w32 else '<u2')); d['w'] = int(w32); ms.append(d); tt += len(J); vv += len(u)
    pb = put((sg(s.PB['a']) * 255 + .5).astype(np.uint8)); open(out + 'geo.bin', 'wb').write(bin)
    fl = lambda a: a[::-1] if False else a; Image.fromarray((sg(s.LM) * 255 + np.random.default_rng(1).random(s.LM.shape)).clip(0, 255).astype(np.uint8)).save(out + 'lm_c.webp', quality=90, method=5); Image.fromarray((np.sqrt(s.VIS) * 255 + .5).clip(0, 255).astype(np.uint8)).save(out + 'lm_s.webp', quality=88, method=5)
    for i, e in enumerate(s.ENV): F = EC.samp_eq(EC.resize(e, 512, 256), EC.dirs(128)); EC.write(f'{out}env{i}.bin', EC.prefilter(np.minimum(F, 24), 128))
    H, W = s.sky.shape[:2]; hz = .035; r = s.sky[:int(H * (.5 + hz))]; sk = min(float(np.percentile(r, 99.5)), 6.0); Image.fromarray((np.sqrt(np.clip(r / sk, 0, 1)) * 255 + np.random.default_rng(2).random(r.shape)).clip(0, 255).astype(np.uint8)).resize((2048, 560), Image.LANCZOS).save(out + 'sky.webp', quality=88, method=5)
    el = float(np.mean([lum for lum in (s.LM @ A([.2126, .7152, .0722])).ravel()[::997]])); mats = {}
    for n in {q['m'] for q in ms}:
        if n in s.mats: q = s.mats[n]; mats[n] = dict(tex=q['tex'] or '', **{k: v for k, v in q['o'].items() if k not in ('rnd', 'trans')})
        else: mats[n] = dict(tex=f'maps/{s.id}/{n}', **({'atest': .45, 'double': 1, 'transl': .35} if s.pm[n] == 'A' else {'mask': 1} if s.pm[n] == 'T' else {}))
    if getattr(s, 'splat', None) is not None: Image.fromarray(s.splat).save(out + 'splat.webp', quality=88, method=5)
    js = dict(id=s.id, name=s.name, bounds=s.bounds, sun=dict(d=[round(float(x), 5) for x in s.sund], c=[float(x) for x in s.sunc]), scale=round(s.scale, 4), mean=round(el, 4), sky=dict(k=round(sk, 3), hz=-hz, rot=round(s.skyrot, 5)), env=len(s.ENV), envpos=getattr(s, 'envpos', []), splat=getattr(s, 'splatr', None), probes=dict(o=s.PB['o'], st=s.PB['st'], n=s.PB['n'], h=s.PB['h'], at=pb), mats=mats, meshes=ms, glows=s.glows, shafts=s.shafts, lm=s.res, **s.meta); json.dump(js, open(out + 'map.json', 'w'), separators=(',', ':'), default=float)
    json.dump(dict(id=s.id, name=s.name, bounds=s.bounds, killY=s.killY, navMax=s.meta.get('navMax', 5), navTop=s.meta.get('navTop', 9), spawns=s.spawns, ents=s.ents, colliders=s.cols), open(f'{ROOT}client/static/maps/{s.id}.col.json', 'w'), separators=(',', ':'), default=float); import shutil; s.id != 'lobby' and shutil.copy(f'{ROOT}client/static/maps/{s.id}.col.json', f'{ROOT}shared/maps/{s.id}.json'); log('ESPORTATA', s.id, 'tri', tt, 'vert', vv, 'mesh', len(ms), 'collisori', len(s.cols), 'scala', round(s.scale, 2), 'media', round(el, 3), 'vbad', round(s.vbad, 3), 'KB', {f: os.path.getsize(out + f) // 1024 for f in sorted(os.listdir(out))})
Map.setup, Map.bake, Map.export = setup, bake, export
