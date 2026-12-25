"""Low-poly theropod: mesh, rig, four looping clips, GLB export.
Run:  blender -b --factory-startup --python build_dino.py   (writes dinosaur.blend and dinosaur.glb beside this file)
Metres, Z up, facing -Y (becomes +Z, "front", in glTF). Each clip is computed, not hand-keyed."""
import bpy, bmesh, math, os, sys
from mathutils import Vector as V, Matrix as M
OUT = os.path.dirname(os.path.abspath(__file__))
FPS = 30
sin, cos, pi, tau = math.sin, math.cos, math.pi, math.tau
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
scene = bpy.context.scene
scene.render.fps = FPS

# ---------------------------------------------------------------- skeleton
B = {}  # name: (parent, head, tail)
def bone(name, parent, head, tail): B[name] = (parent, V(head), V(tail))
bone('root', None, (0, 0, 0), (0, -.6, 0))
bone('hips', 'root', (0, .3, 2.6), (0, -.4, 2.65))
prev = 'hips'
for n, t in (('spine', (0, -1.25, 2.78)), ('chest', (0, -2.05, 3.0)), ('neck1', (0, -2.5, 3.42)), ('neck2', (0, -2.85, 3.85)), ('head', (0, -4.25, 3.85))):
    bone(n, prev, B[prev][2], t); prev = n
bone('jaw', 'head', (0, -3.0, 3.62), (0, -4.1, 3.5))
prev, p = 'hips', V((0, .3, 2.6))
for i, t in enumerate(((0, 1.15, 2.62), (0, 1.95, 2.6), (0, 2.7, 2.56), (0, 3.4, 2.53), (0, 4.05, 2.52), (0, 4.7, 2.54)), 1):
    bone(f'tail{i}', prev, p, t); prev, p = f'tail{i}', V(t)
HIPX = .47
for s, x in (('L', 1), ('R', -1)):
    bone('thigh.' + s, 'hips', (x * HIPX, .05, 2.5), (x * HIPX, -.55, 1.5))
    bone('shin.' + s, 'thigh.' + s, (x * HIPX, -.55, 1.5), (x * HIPX, .35, .78))
    bone('foot.' + s, 'shin.' + s, (x * HIPX, .35, .78), (x * HIPX, -.05, .16))
    bone('toes.' + s, 'foot.' + s, (x * HIPX, -.05, .16), (x * HIPX, -.7, .1))
    bone('arm.' + s, 'chest', (x * .42, -1.85, 2.62), (x * .52, -1.75, 2.22))
    bone('hand.' + s, 'arm.' + s, (x * .52, -1.75, 2.22), (x * .48, -2.12, 2.05))

# ---------------------------------------------------------------- mesh
def rgb(h): return tuple(((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3295 for c in bytes.fromhex(h)) + (1,)
SKIN, BACK, BELLY, STRIPE = map(rgb, ('5f8f4e', '47743f', 'd9cf9a', '2f5232'))
MOUTH, TOOTH, CLAW, EYE, PUPIL = map(rgb, ('b4515a', 'f4eedb', '3a3530', 'f2b632', '15120f'))
bm = bmesh.new()
deform = bm.verts.layers.deform.new()
paint = bm.loops.layers.float_color.new('Color')
gi = {n: i for i, n in enumerate(B)}

def shell(rings, weights, color, cap=(True, True)):
    """Loft closed rings of points. color(ring, side) gives each face's colour; caps use the nearest ring."""
    n, vs, faces = len(rings[0]), [], []
    for ring, w in zip(rings, weights):
        row = []
        for q in ring:
            v = bm.verts.new(q); row.append(v)
            for name, k in w.items():
                if k > 1e-4: v[deform][gi[name]] = k
        vs.append(row)
    for i in range(len(vs) - 1):
        for k in range(n):
            f = bm.faces.new((vs[i][k], vs[i][(k + 1) % n], vs[i + 1][(k + 1) % n], vs[i + 1][k])); faces.append((f, color(i, k)))
    if cap[0]: faces.append((bm.faces.new(vs[0][::-1]), color(0, 0)))
    if cap[1]: faces.append((bm.faces.new(vs[-1]), color(len(vs) - 2, 0)))
    for f, c in faces:
        for l in f.loops: l[paint] = c
    bmesh.ops.recalc_face_normals(bm, faces=[f for f, _ in faces])

def cone(base, tip, r, bone_name, color, sides=4):
    base, tip = V(base), V(tip); d = (tip - base).normalized()
    a = d.orthogonal().normalized(); b = d.cross(a)
    ring = lambda c, q: [c + (a * cos(tau * k / sides) + b * sin(tau * k / sides)) * q for k in range(sides)]
    shell([ring(base, r), ring(tip, r * .08)], [{bone_name: 1}] * 2, lambda i, k: color)

# Torso, neck and tail: one skin. s counts along the bone chain; .0 is a joint, .5 is mid-bone.
CHAIN = ['tail6', 'tail5', 'tail4', 'tail3', 'tail2', 'tail1', 'hips', 'spine', 'chest', 'neck1', 'neck2']
pts = [B['tail6'][2]] + [B[n][1] for n in CHAIN[:6]] + [B[n][2] for n in CHAIN[6:]]
def chain_w(s):
    i = min(int(s), len(CHAIN) - 1); f = s - i; w = {CHAIN[i]: 1.0}
    j = i - 1 if f < .5 else i + 1
    if 0 <= j < len(CHAIN): w = {CHAIN[i]: .5 + min(f, 1 - f), CHAIN[j]: abs(f - .5)}
    return w
PROFILE = [  # s, half width, up, down
    (0, .03, .04, .04), (1, .09, .11, .1), (2, .15, .18, .17), (3, .23, .25, .26), (4, .33, .33, .37), (5, .45, .42, .52),
    (6, .58, .5, .68), (6.6, .66, .54, .74), (7.2, .72, .56, .84), (7.75, .74, .58, .92), (8.3, .68, .56, .88), (8.8, .54, .5, .68),
    (9.3, .4, .42, .46), (10, .33, .36, .36), (10.6, .32, .34, .32), (11, .3, .3, .3)]
rings, ws = [], []
for s, w, up, dn in PROFILE:
    i = min(int(s), len(CHAIN) - 1); c = pts[i].lerp(pts[i + 1], s - i)
    a, b = pts[max(0, round(s) - 1)], pts[min(len(pts) - 1, round(s) + 1)]
    t = (b - a).normalized(); u = V((1, 0, 0)).cross(t); u = u if u.z > 0 else -u
    rings.append([c + V((sin(tau * k / 8) * w, 0, 0)) + u * cos(tau * k / 8) * (up if cos(tau * k / 8) > 0 else dn) for k in range(8)])
    ws.append(chain_w(s))
def body_color(i, k):
    if k in (0, 7): return STRIPE if i % 2 else BACK
    if k in (1, 6): return BACK if i % 2 else SKIN
    return SKIN if k in (2, 5) else BELLY
shell(rings, ws, body_color)

# Skull and jaw: y, half width, top z, bottom z
def boxy(y, w, top, bot, bevel=.62):
    m = (top + bot) / 2
    return [V(q) for q in ((w * bevel, y, top), (w, y, m + (top - m) * .35), (w * .94, y, bot), (-w * .94, y, bot), (-w, y, m + (top - m) * .35), (-w * bevel, y, top))]
SK = [(-2.62, .3, 4.02, 3.56), (-2.9, .43, 4.27, 3.6), (-3.2, .46, 4.3, 3.62), (-3.5, .36, 4.14, 3.63), (-3.9, .29, 4.04, 3.62), (-4.2, .24, 3.94, 3.62), (-4.36, .15, 3.82, 3.64)]
shell([boxy(*r) for r in SK], [{'head': .5, 'neck2': .5}] + [{'head': 1}] * 6, lambda i, k: MOUTH if k == 2 else BACK if k == 5 else SKIN)
JW = [(-2.8, .33, 3.66, 3.36), (-3.15, .37, 3.63, 3.3), (-3.6, .29, 3.615, 3.36), (-4.0, .23, 3.61, 3.4), (-4.24, .13, 3.61, 3.46)]
shell([boxy(y, w, t, b, .95) for y, w, t, b in JW], [{'jaw': .6, 'head': .4}] + [{'jaw': 1}] * 4, lambda i, k: MOUTH if k == 5 else BELLY if k == 2 else SKIN)
for x in (1, -1):
    for y, w in ((-3.45, .335), (-3.65, .3), (-3.85, .27), (-4.03, .24), (-4.18, .2)):
        cone((x * w, y, 3.65), (x * w * .97, y, 3.49), .042, 'head', TOOTH)
    for y, w in ((-3.55, .25), (-3.75, .22), (-3.95, .19), (-4.1, .15)):
        cone((x * w, y, 3.59), (x * w, y, 3.7), .034, 'jaw', TOOTH)
    e = V((x * .43, -3.26, 4.05))
    cone(e - V((x * .06, 0, 0)), e + V((x * .035, 0, 0)), .1, 'head', EYE, 6)
    cone(e, e + V((x * .05, -.01, 0)), .045, 'head', PUPIL, 4)
    cone((x * .36, -3.04, 4.17), (x * .36, -3.46, 4.1), .08, 'head', STRIPE)  # brow ridge

def tube(path, sides=6):
    """path: (centre, forward radius, side radius, weights). Rings follow the limb."""
    rs = []
    for i, (c, rf, rx, _) in enumerate(path):
        d = (V(path[min(i + 1, len(path) - 1)][0]) - V(path[max(i - 1, 0)][0])).normalized()
        f = V((1, 0, 0)).cross(d).normalized(); x = d.cross(f)
        rs.append([V(c) + f * rf * cos(tau * k / sides) + x * rx * sin(tau * k / sides) for k in range(sides)])
    return rs, [p[3] for p in path]
for s, x in (('L', 1), ('R', -1)):
    th, sh, ft, to = (n + s for n in ('thigh.', 'shin.', 'foot.', 'toes.'))
    H, K, A, F = B[th][1], B[th][2], B[sh][2], B[ft][2]
    out = V((x * .07, 0, 0))
    leg = [(H + V((0, .02, .3)), .3, .16, {th: 1}), (H + out, .5, .27, {th: 1}), (H.lerp(K, .5) + out, .43, .27, {th: 1}), (K.lerp(H, .12), .27, .2, {th: .75, sh: .25}),
           (K.lerp(A, .1), .24, .18, {th: .3, sh: .7}), (K.lerp(A, .45), .22, .16, {sh: 1}), (A.lerp(K, .12), .13, .11, {sh: .75, ft: .25}),
           (A.lerp(F, .15), .13, .11, {sh: .25, ft: .75}), (F.lerp(A, .3), .11, .11, {ft: 1}), (F, .12, .15, {ft: .6, to: .4})]
    r, w = tube(leg); shell(r, w, lambda i, k: BACK if i in (0, 6, 7, 8) else SKIN)
    for a in (-.42, 0, .42):  # three toes, soles at z = 0
        d = V((sin(a), -cos(a), 0)); side = V((cos(a), sin(a), 0)); L = .52 if a == 0 else .43
        slab = lambda c, w, h: [c + side * w + V((0, 0, 0)), c + side * w * .6 + V((0, 0, h)), c - side * w * .6 + V((0, 0, h)), c - side * w]
        o = V((F.x, F.y + .12, 0))
        shell([slab(o, .11, .24), slab(o + d * (L * .6), .1, .19), slab(o + d * (L + .1), .07, .1)], [{to: 1}] * 3, lambda i, k: BACK)
        cone(o + d * (L + .07) + V((0, 0, .055)), o + d * (L + .27) + V((0, 0, .012)), .055, to, CLAW)
    ar, ha = 'arm.' + s, 'hand.' + s; S, E, W = B[ar][1], B[ar][2], B[ha][2]
    r, w = tube([(S + V((-x * .1, 0, .1)), .13, .1, {ar: 1}), (S.lerp(E, .4), .12, .09, {ar: 1}), (E, .08, .07, {ar: .5, ha: .5}), (W, .055, .055, {ha: 1})], 5)
    shell(r, w, lambda i, k: SKIN)
    for q in (-.05, .05): cone(W + V((q, .02, 0)), W + V((q * 1.6, -.13, -.1)), .035, ha, CLAW)

me = bpy.data.meshes.new('Dinosaur'); bm.to_mesh(me); bm.free()
low = min(v.co.z for v in me.vertices)
SOLE = {s: [v.co.copy() for v in me.vertices if any(g.group == gi['toes.' + s] and g.weight == 1 for g in v.groups)] for s in 'LR'}
dino = bpy.data.objects.new('Dinosaur', me); scene.collection.objects.link(dino)
for n in B: dino.vertex_groups.new(name=n)
me.color_attributes.active_color = me.color_attributes['Color']
mat = bpy.data.materials.new('Hide'); mat.use_nodes = True
nt = mat.node_tree; bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Roughness'].default_value = .85
vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = 'Color'
nt.links.new(vc.outputs['Color'], bsdf.inputs['Base Color']); me.materials.append(mat)

arm = bpy.data.armatures.new('Rig'); rig = bpy.data.objects.new('DinosaurRig', arm); scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT')
for n, (p, h, t) in B.items():
    e = arm.edit_bones.new(n); e.head, e.tail = h, t; e.use_deform = n != 'root'
    if p: e.parent = arm.edit_bones[p]
bpy.ops.object.mode_set(mode='OBJECT')
dino.parent = rig; dino.modifiers.new('Rig', 'ARMATURE').object = rig

# ---------------------------------------------------------------- posing
REST = {n: arm.bones[n].matrix_local.to_3x3() for n in B}
RX, RY, RZ = (lambda a, ax=ax: M.Rotation(a, 3, ax) for ax in 'XYZ')
def frame3(d, n): d = d.normalized(); n = (n - d * n.dot(d)).normalized(); return M((d, n, d.cross(n))).transposed()
stretch = [0.0]  # worst IK over-reach, checked at the end

def solve(D, hips_at, feet):
    """D: armature-space rotation per bone (missing = follow parent). feet: side -> (ball position, foot pitch, toe pitch)."""
    pos, rot = {}, {}
    for n, (p, h, t) in B.items():
        if p is None: pos[n], rot[n] = h.copy(), M.Identity(3); continue
        pos[n] = pos[p] + rot[p] @ (h - B[p][1])
        if n == 'hips': pos[n] = pos[n] + hips_at
        rot[n] = D.get(n, rot[p])
        if n.startswith('thigh.'):
            s = n[-1]; ball, pitch, _ = feet[s]; K, A = B['shin.' + s][1], B['foot.' + s][1]
            ankle = ball - RX(pitch) @ (B['foot.' + s][2] - A)
            l1, l2 = (K - h).length, (A - K).length; d = ankle - pos[n]; L = d.length
            stretch[0] = max(stretch[0], L / (l1 + l2)); L = min(L, (l1 + l2) * .999); u = d.normalized()
            a = (l1 * l1 - l2 * l2 + L * L) / (2 * L); fwd = V((0, -1, 0)); fwd = (fwd - u * fwd.dot(u)).normalized()
            knee = pos[n] + u * a + fwd * math.sqrt(max(l1 * l1 - a * a, 0)); end = pos[n] + u * L
            r0, r1 = (K - h).cross(A - K), (knee - pos[n]).cross(end - knee)
            D[n] = rot[n] = frame3(knee - pos[n], r1) @ frame3(K - h, r0).transposed()
            D['shin.' + s] = frame3(end - knee, r1) @ frame3(A - K, r0).transposed()
            D['foot.' + s] = RX(pitch); D['toes.' + s] = RX(feet[s][2])
    return rot

def clip(name, frames, pose):
    act = bpy.data.actions.new(name); rig.animation_data_create(); rig.animation_data.action = act
    last = {}
    for f in range(frames + 1):
        D, at, feet = pose((f % frames) / frames)  # last key repeats the first: seamless loop
        rot = solve(D, at, feet)
        for n, (p, _, _) in B.items():
            pb = rig.pose.bones[n]; pb.rotation_mode = 'QUATERNION'
            local = (rot[p].transposed() @ rot[n]) if p else rot[n]
            q = (REST[n].transposed() @ local @ REST[n]).to_quaternion()
            if n in last and last[n].dot(q) < 0: q.negate()
            last[n] = q; pb.rotation_quaternion = q; pb.keyframe_insert('rotation_quaternion', frame=f, group=n)
            if n == 'hips': pb.location = REST[n].transposed() @ at; pb.keyframe_insert('location', frame=f, group=n)
    tr = rig.animation_data.nla_tracks.new(); tr.name = name
    st = tr.strips.new(name, 0, act); st.name = name; rig.animation_data.action = None; tr.mute = True
    return act

BALL = {s: B['foot.' + s][2] for s in 'LR'}
smooth = lambda x: x * x * (3 - 2 * x)
def lerp_keys(x, keys):
    for (a, p), (b, q) in zip(keys, keys[1:]):
        if x <= b: return p + (q - p) * smooth((x - a) / (b - a))
    return keys[-1][1]
def tail(D, yaw, pitch, lag, phase):
    for i in range(1, 7): D[f'tail{i}'] = RZ(yaw(phase - lag * i) * (.35 + .22 * i)) @ RX(pitch(phase - lag * i) * (.4 + .2 * i))

def gait(duty, front, back, lift, bob, crouch, lean, swing_curl, yaw, tail_yaw, sway):
    def pose(p):
        feet = {}
        for s, off, x in (('L', 0, 1), ('R', .5, -1)):
            q = (p + off) % 1; at = BALL[s].copy(); at.x *= .72  # feet land near the midline
            if q < duty:   # stance: constant backward speed, so the foot does not slide
                k = q / duty; at.y += -front + (front + back) * k
                pitch = lerp_keys(k, ((0, -.12), (.25, 0), (.55, .12), (1, .85))); toe = lerp_keys(k, ((0, -.16), (.14, 0), (1, 0)))
            else:
                k = (q - duty) / (1 - duty); v = (front + back) * (1 - duty) / duty  # leave and land at ground speed
                h = k * k * (3 - 2 * k); m0 = k * (1 - k) ** 2; m1 = k * k * (k - 1)
                at.y += back - (front + back) * h + v * (m0 + m1) * .6
                at.z += lift * sin(pi * k ** .8) ** 1.3 if 0 < k < 1 else 0
                pitch = lerp_keys(k, ((0, .85), (.35, swing_curl), (1, -.12))); toe = lerp_keys(k, ((0, 0), (.3, .75), (.7, .25), (1, -.16)))
            toe = min(toe, .85 * math.asin(min(.95, max(0, (at.z - .02) / .75))))  # curl only as far as the claws clear the ground
            at.z += max(0, -min((at + RX(toe) @ (c - BALL[s])).z for c in SOLE[s]))
            feet[s] = (at, pitch, toe)
        c = tau * (p - duty / 2)              # 0 at left mid-stance
        up = cos(2 * c)                       # two bounces per stride, highest over each planted foot
        yaw_h = -yaw * sin(tau * p + pi / 2 - .3)
        D = {'hips': RZ(yaw_h) @ RY(-.045 * cos(c)) @ RX(lean + .025 * sin(2 * c))}
        D['spine'] = RZ(yaw_h * .2) @ RX(lean + .02 * sin(2 * c - .5))
        D['chest'] = RZ(-yaw_h * .6) @ RY(.03 * cos(c)) @ RX(lean + .03 * sin(2 * c - .9))
        D['neck1'] = RZ(-yaw_h * .35) @ RX(lean * .6 + .05 * sin(2 * c - 1.3))
        D['neck2'] = RZ(-yaw_h * .15) @ RX(lean * .3 + .05 * sin(2 * c - 1.7))
        D['head'] = RX(.035 * sin(2 * c - 2.2))      # head stays level: eyes on target
        D['jaw'] = RX(.07 + .03 * sin(2 * c - 2.6))
        for s, x in (('L', 1), ('R', -1)):
            D['arm.' + s] = D['chest'] @ RX(.12 * sin(2 * c - 1.5) + .06 * x * sin(c)); D['hand.' + s] = D['arm.' + s] @ RX(.1 * sin(2 * c - 2.2))
        # Tail swings toward the leg that is pushing back (+X = left), as in the Coelophysis simulation.
        tail(D, lambda t: tail_yaw * cos(tau * (t - duty / 2)), lambda t: lean * .3 + .05 * sin(2 * tau * (t - duty / 2)), .045, p)
        return D, V((sway * cos(c), 0, bob * up - crouch)), feet
    return pose

def stand(): return {s: (BALL[s].copy(), 0, 0) for s in 'LR'}
def idle(p):
    a = tau * p; br = sin(2 * a); look = .3 * lerp_keys(p, ((0, 0), (.12, 0), (.25, 1), (.42, 1), (.6, -.8), (.75, -.8), (.92, 0), (1, 0)))
    D = {'hips': RY(.02 * sin(a)) @ RX(.01 * br), 'spine': RX(.012 * br), 'chest': RZ(look * .1) @ RX(-.025 * br),
         'neck1': RZ(look * .4) @ RX(-.03 * sin(2 * a - .5)), 'neck2': RZ(look * .7) @ RX(-.03 * sin(2 * a - .8)), 'head': RZ(look) @ RY(look * .25) @ RX(.02 * sin(2 * a - 1.2)), }
    D['jaw'] = D['head'] @ RX(.05 + .03 * br)
    for s in 'LR': D['arm.' + s] = D['chest'] @ RX(.06 * sin(2 * a - .6)); D['hand.' + s] = D['arm.' + s] @ RX(.12 * sin(2 * a - 1.2))
    tail(D, lambda t: .13 * sin(tau * t), lambda t: .02 * sin(2 * tau * t), .05, p)
    return D, V((.05 * sin(a), 0, -.03 + .012 * br)), stand()
def roar(p):
    pull = lerp_keys(p, ((0, 0), (.2, 1), (.34, 0), (1, 0))); push = lerp_keys(p, ((0, 0), (.2, 0), (.36, 1), (.7, 1), (.95, 0), (1, 0)))
    shake = push * sin(tau * 9 * p); x = .16 * pull - .1 * push   # +X rotation lowers the front
    D = {'hips': RX(x), 'spine': RX(x * 1.2), 'chest': RX(x * 1.2 - .05 * push), 'neck1': RX(.3 * pull - .12 * push), 'neck2': RX(.35 * pull + .12 * push),
         'head': RZ(.05 * shake) @ RY(.05 * shake) @ RX(.4 * pull - .2 * push)}
    D['jaw'] = D['head'] @ RX(.05 + .62 * push + .03 * shake)
    for s, k in (('L', 1), ('R', -1)): D['arm.' + s] = D['chest'] @ RZ(k * .25 * push) @ RX(-.5 * push + .3 * pull); D['hand.' + s] = D['arm.' + s] @ RX(-.4 * push)
    tail(D, lambda t: .05 * push * sin(tau * 3 * t), lambda t: .1 * pull - .13 * push, .02, p)
    return D, V((0, .12 * pull - .16 * push, -.03 - .22 * pull - .05 * push)), stand()

clip('Idle', 150, idle)
clip('Walk', 42, gait(.62, .8, .72, .34, .045, .14, .02, 1.0, .1, .2, .09))
clip('Run', 20, gait(.4, .72, .92, .62, .075, .26, .1, 1.35, .13, .16, .04))
clip('Roar', 96, roar)

# ---------------------------------------------------------------- checks and export
me.calc_loop_triangles()
print('CHECK tris', len(me.loop_triangles), 'verts', len(me.vertices), 'bones', len(B), 'lowest z %.3f' % low, 'IK reach %.3f (<1)' % stretch[0])
print('CHECK max influences', max(len(v.groups) for v in me.vertices), 'weight sum error %.4f' % max(abs(1 - sum(g.weight for g in v.groups)) for v in me.vertices))
for tr in rig.animation_data.nla_tracks:
    tr.mute = False; n = int(tr.strips[0].frame_end); zs = []
    first = None
    for f in range(n + 1):
        scene.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); ob = dino.evaluated_get(dg); co = [v.co.copy() for v in ob.data.vertices]
        zs.append(min(c.z for c in co)); first = first or co
    print('CHECK', tr.name, f'{n / FPS:.2f}s ground min {min(zs):.3f} max {max(zs):.3f} loop gap {max((a - b).length for a, b in zip(first, co)):.5f}')
    tr.mute = True
for t in rig.animation_data.nla_tracks: t.mute = False
for pb in rig.pose.bones: pb.matrix_basis = M.Identity(4)
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/dinosaur.blend', compress=True)
bpy.ops.export_scene.gltf(filepath=OUT + '/dinosaur.glb', export_format='GLB', export_animation_mode='NLA_TRACKS', export_yup=True,
    export_force_sampling=True, export_optimize_animation_size=True, export_vertex_color='MATERIAL', export_skins=True, export_apply=False)
print('CHECK glb KB', os.path.getsize(OUT + '/dinosaur.glb') // 1024)
