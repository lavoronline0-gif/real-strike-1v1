# Trasferisce le animazioni CC0 (Universal Animation Library 1 e 2) sullo scheletro Biped dei soldati.
import bpy, sys, math, json, base64, numpy as np
from mathutils import Matrix, Quaternion as Q, Vector as V
A = '/opt/assets-src/m/'; U1 = A + 'universal-animation-library/universal_animation_librarystandard/Animation Library[Standard]/Godot/AnimationLibrary_Godot_Standard.glb'; U2 = A + 'universal-animation-library-2/universal_animation_library_2standard/Universal Animation Library 2 [Standard]/Unreal-Godot/UAL2_Standard.glb'
FPS = 30; clips = {}; meta = {}
WANT = {U1: {'Idle_Loop': 'idle', 'Walk_Loop': 'walk', 'Jog_Fwd_Loop': 'jog', 'Sprint_Loop': 'sprint', 'Crouch_Idle_Loop': 'crouch', 'Crouch_Fwd_Loop': 'crouchwalk', 'Jump_Start': 'jump', 'Jump_Loop': 'air', 'Jump_Land': 'land', 'Death01': 'death', 'Hit_Chest': 'hit', 'Hit_Head': 'hithead', 'Pistol_Idle_Loop': 'pistolidle', 'Idle_Talking_Loop': 'talk'},
        U2: {'Slide_Start': 'slidestart', 'Slide_Loop': 'slide', 'Slide_Exit': 'slideexit', 'Hit_Knockback': 'knock', 'OverhandThrow': 'throw', 'Idle_FoldArms_Loop': 'fold', 'Yes': 'yes', 'NinjaJump_Start': 'climb'}}
def mp(ue):
    m = {}
    if ue:
        m.update({'pelvis': 'Pelvis', 'spine_01': 'Spine', 'spine_02': 'Spine1', 'spine_03': 'Spine2', 'neck_01': 'Neck', 'Head': 'Head'})
        for s, S in (('l', 'L'), ('r', 'R')): m.update({f'clavicle_{s}': f'{S} Clavicle', f'upperarm_{s}': f'{S} UpperArm', f'lowerarm_{s}': f'{S} Forearm', f'hand_{s}': f'{S} Hand', f'thigh_{s}': f'{S} Thigh', f'calf_{s}': f'{S} Calf', f'foot_{s}': f'{S} Foot', f'ball_{s}': f'{S} Toe0'})
    else:
        m.update({'DEF-hips': 'Pelvis', 'DEF-spine.001': 'Spine', 'DEF-spine.002': 'Spine1', 'DEF-spine.003': 'Spine2', 'DEF-neck': 'Neck', 'DEF-head': 'Head'})
        for S in 'LR': m.update({f'DEF-shoulder.{S}': f'{S} Clavicle', f'DEF-upper_arm.{S}': f'{S} UpperArm', f'DEF-forearm.{S}': f'{S} Forearm', f'DEF-hand.{S}': f'{S} Hand', f'DEF-thigh.{S}': f'{S} Thigh', f'DEF-shin.{S}': f'{S} Calf', f'DEF-foot.{S}': f'{S} Foot', f'DEF-toe.{S}': f'{S} Toe0'})
    return {a: 'Bip01 ' + b for a, b in m.items()}
CH = {'Clavicle': 'UpperArm', 'UpperArm': 'Forearm', 'Forearm': 'Hand', 'Thigh': 'Calf', 'Calf': 'Foot', 'Foot': 'Toe0'}
bpy.ops.wm.open_mainfile(filepath='/opt/build/chr/m4.blend', load_ui=False, use_scripts=False); T = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); bones = [b.name for b in T.data.bones]; par = {b.name: b.parent.name if b.parent else None for b in T.data.bones}; rest = {b.name: (T.matrix_world @ b.matrix_local).copy() for b in T.data.bones}
print('pelvis rest', [round(x, 3) for x in rest['Bip01 Pelvis'].translation], 'thigh L', [round(x, 3) for x in rest['Bip01 L Thigh'].translation])
order = []; 
def walk(n): order.append(n); [walk(b) for b in bones if par[b] == n]
[walk(b) for b in bones if par[b] is None]
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))  # Z-up -> Y-up
DROP = {'crouch': .11, 'crouchwalk': .11}  # più bassi dell'originale: la testa deve stare dove il server la colpisce (altezza da accovacciati 1,20 m)
CALM = {'jog': (.42, .035), 'sprint': (.62, .02)}  # rimbalzo del bacino (quota tenuta, rialzo in m): l'originale saltella 23 cm, una corsa vera circa 10
def legs(g, sr, sc, inv):
    """Per ogni gamba due correzioni: coscia e stinco puntano dove serve perché la caviglia finisca nel punto dell'animazione originale."""
    out = {}
    for S in 'LR':
        T_, C_, F_ = (f'Bip01 {S} {k}' for k in ('Thigh', 'Calf', 'Foot')); h, kn, an = (g[inv[k]].translation for k in (T_, C_, F_)); ank = rest[F_].translation + (an - sr[inv[F_]].translation) * sc
        la, lb = (rest[C_].translation - rest[T_].translation).length, (rest[F_].translation - rest[C_].translation).length; ax = (an - h).normalized(); po = (kn - h) - ax * (kn - h).dot(ax); st = {}
        def thigh(loc, rq, T_=T_, C_=C_, ank=ank, la=la, lb=lb, po=po, st=st):
            c = ank - loc; d = min(max(c.length, abs(la - lb) + .01), (la + lb) * .9995); c.normalize(); q = po if po.length > .012 else V((0, -1, 0)); q = (q - c * q.dot(c)).normalized(); x = (la * la - lb * lb + d * d) / (2 * d); st['k'] = loc + c * x + q * math.sqrt(max(0, la * la - x * x)); st['a'] = loc + c * d
            now = (rq @ (rest[T_].to_quaternion().inverted() @ (rest[C_].translation - rest[T_].translation))).normalized(); return now.rotation_difference((st['k'] - loc).normalized()) @ rq
        def calf(loc, rq, C_=C_, F_=F_, st=st):
            now = (rq @ (rest[C_].to_quaternion().inverted() @ (rest[F_].translation - rest[C_].translation))).normalized(); return now.rotation_difference((st['a'] - loc).normalized()) @ rq
        out[T_] = thigh; out[C_] = calf
    return out
for file, names in WANT.items():
    before = set(bpy.data.objects); ba = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=file); new = [o for o in bpy.data.objects if o not in before]; S = next(o for o in new if o.type == 'ARMATURE'); acts = {a.name.split('|')[-1].split('.')[0]: a for a in bpy.data.actions if a not in ba}
    for o in new:
        if o.type == 'MESH': bpy.data.objects.remove(o)
    for t in list(S.animation_data.nla_tracks): S.animation_data.nla_tracks.remove(t)
    M = mp(file == U2); inv = {b: a for a, b in M.items()}; SW = S.matrix_world.copy()
    def setact(n):
        a = acts[n]; S.animation_data.action = a
        if hasattr(S.animation_data, 'action_slot') and a.slots: S.animation_data.action_slot = a.slots[0]
        return a
    setact('A_TPose'); bpy.context.scene.frame_set(0); bpy.context.view_layer.update(); sr = {a: (SW @ S.pose.bones[a].matrix).copy() for a in M}
    # riferimenti: orientamento target portato nella posa T della sorgente
    match = {}
    for a, b in M.items():
        r = rest[b].to_quaternion(); part = b.split(' ')[-1]; side = b.split(' ')[1]
        if part in CH and f'Bip01 {side} {CH[part]}' in inv:
            cb = f'Bip01 {side} {CH[part]}'; ds = (sr[inv[cb]].translation - sr[a].translation).normalized(); dt = (rest[cb].translation - rest[b].translation).normalized()
            if part == 'Foot': ds, dt = V((ds.x, ds.y, 0)).normalized(), V((dt.x, dt.y, 0)).normalized()
            r = dt.rotation_difference(ds) @ r
        elif part == 'Hand': # mano: eredita la correzione dell'avambraccio
            pf = f'Bip01 {side} Forearm'; ds = (sr[a].translation - sr[inv[pf]].translation).normalized(); dt = (rest[b].translation - rest[pf].translation).normalized(); r = dt.rotation_difference(ds) @ r
        match[b] = r
    leg = lambda g, h, k, f: (g[h].translation - g[k].translation).length + (g[k].translation - g[f].translation).length
    sc = leg(rest, 'Bip01 L Thigh', 'Bip01 L Calf', 'Bip01 L Foot') / leg(sr, inv['Bip01 L Thigh'], inv['Bip01 L Calf'], inv['Bip01 L Foot']); print('scala gambe', round(sc, 3)); hp = inv['Bip01 Pelvis']
    for n, out in names.items():
        if n not in acts: print('MANCA', n); continue
        a = setact(n); f0, f1 = a.frame_range; dur = (f1 - f0) / bpy.context.scene.render.fps; cnt = max(2, int(round(dur * FPS)) + 1); q = {b: [] for b in M.values()}; pos = []; feet = []; low = []
        if out in CALM: # quota media del bacino
            mz = 0
            for i in range(cnt): fr = f0 + (f1 - f0) * i / (cnt - 1); bpy.context.scene.frame_set(int(math.floor(fr)), subframe=fr - math.floor(fr)); mz += (rest['Bip01 Pelvis'].translation.z + ((SW @ S.pose.bones[hp].matrix).translation.z - sr[hp].translation.z) * sc) / cnt
        for i in range(cnt):
            fr = f0 + (f1 - f0) * i / (cnt - 1); bpy.context.scene.frame_set(int(math.floor(fr)), subframe=fr - math.floor(fr)); g = {x: SW @ S.pose.bones[x].matrix for x in M}; pose = {}; knee = legs(g, sr, sc, inv)
            for b in order:
                p = par[b]; rel = rest[p].inverted() @ rest[b] if p else rest[b]; base = (pose[p] @ rel) if p else rel.copy()
                if b in inv:
                    s = inv[b]; rq = (g[s].to_quaternion() @ sr[s].to_quaternion().inverted()) @ match[b]; loc = base.translation.copy()
                    if b == 'Bip01 Pelvis': loc = rest[b].translation + (g[hp].translation - sr[hp].translation) * sc - V((0, 0, DROP.get(out, 0)))
                    if b == 'Bip01 Pelvis' and out in CALM: k, up = CALM[out]; loc.z = mz + (loc.z - mz) * k + up
                    if b in knee: rq = knee[b](loc, rq)
                    m = Matrix.LocRotScale(loc, rq, None)
                else: m = base
                pose[b] = m
                if b in inv: l = (C @ m) if not p else pose[p].inverted() @ m; q[b].append(l.to_quaternion()); 
                if b == 'Bip01 Pelvis': pos.append((C @ m).translation.copy())
            feet.append([pose['Bip01 L Toe0'].translation.copy(), pose['Bip01 R Toe0'].translation.copy()])
            low.append(min(pose[f'Bip01 {S} {k}'].translation.z - rest[f'Bip01 {S} {k}'].translation.z for S in 'LR' for k in ('Foot', 'Toe0')))
        for b, l in q.items():
            for i in range(1, len(l)):
                if l[i].dot(l[i - 1]) < 0: l[i].negate()
        v = []  # velocità del piede in appoggio (avanti = -Y in Blender per Rocketbox)
        lo = min(min(f[0].z, f[1].z) for f in feet)
        for k in (0, 1):
            for i in range(1, cnt):
                if feet[i][k].z < lo + 0.045 and feet[i - 1][k].z < lo + 0.045: v.append((feet[i][k].y - feet[i - 1][k].y) * FPS)
        print('SUOLO %-11s min %+.3f  max %+.3f' % (out, min(low), max(low)))
        clips[out] = {'n': cnt, 'd': round(dur, 4), 'p': base64.b64encode(np.array([[p.x, p.y, p.z] for p in pos], dtype='<f4').tobytes()).decode(), 'b': {b: base64.b64encode((np.clip(np.array([[k.x, k.y, k.z, k.w] for k in l]), -1, 1) * 32767).round().astype('<i2').tobytes()).decode() for b, l in q.items()}}
        meta[out] = (round(dur, 2), round(float(np.median(v)) if v else 0, 2)); clips[out]['v'] = abs(meta[out][1])
    S.animation_data.action = None; bpy.data.objects.remove(S)
json.dump({'fps': FPS, 'clips': clips}, open('/opt/build/chr/anims.json', 'w'), separators=(',', ':')); import os; print('CLIPS', meta, os.path.getsize('/opt/build/chr/anims.json') // 1024, 'KB')
