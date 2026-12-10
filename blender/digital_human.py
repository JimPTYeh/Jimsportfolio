# Low-poly digital human, built from the three-view reference. Runs in any Blender (bpy only).
import bpy, bmesh, math, random
from mathutils import Vector, Matrix

def build(clear=True, name='DigitalHuman'):
    random.seed(7)
    if clear:
        for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    col = bpy.context.scene.collection
    root = bpy.data.objects.new(name, None); col.objects.link(root)

    def mat(n, rgb, rough=0.6, metal=0.0, emit=None, es=1.0):
        m = bpy.data.materials.get(n) or bpy.data.materials.new(n)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = (*rgb, 1)
        b.inputs['Roughness'].default_value = rough
        b.inputs['Metallic'].default_value = metal
        if emit:
            b.inputs['Emission Color'].default_value = (*emit, 1)
            b.inputs['Emission Strength'].default_value = es
        m.diffuse_color = (*rgb, 1)
        return m
    M = dict(
        suit=mat('Suit', (0.045, 0.075, 0.19), 0.7), vest=mat('Vest', (0.03, 0.07, 0.36), 0.5),
        shirt=mat('Shirt', (0.92, 0.92, 0.9), 0.6), skin=mat('Skin', (0.87, 0.72, 0.64), 0.7),
        hairk=mat('HairBlack', (0.015, 0.015, 0.02), 0.5), hairw=mat('HairWhite', (0.86, 0.87, 0.9), 0.5),
        hat=mat('Hat', (0.04, 0.06, 0.16), 0.8), cape=mat('CapeOuter', (0.05, 0.065, 0.13), 0.75),
        lining=mat('CapeLining', (0.05, 0.08, 0.38), 0.6, emit=(0.10, 0.16, 0.75), es=0.9),
        gold=mat('Gold', (0.83, 0.62, 0.25), 0.3, 1.0), glove=mat('Glove', (0.10, 0.11, 0.12), 0.6),
        shoe=mat('Shoe', (0.01, 0.01, 0.012), 0.2), eyeb=mat('EyeBlue', (0.1, 0.5, 0.95), 0.3, emit=(0.1, 0.5, 1.0), es=0.6),
        eyeg=mat('EyeGreen', (0.3, 0.85, 0.3), 0.3, emit=(0.3, 0.9, 0.3), es=0.6),
        star=mat('Star', (1.0, 0.86, 0.5), 0.3, emit=(1.0, 0.82, 0.45), es=2.5),
        orb=mat('Orb', (0.5, 0.6, 1.0), 0.2, emit=(0.45, 0.55, 1.0), es=4.0), wand=mat('Wand', (0.12, 0.12, 0.14), 0.35, 0.8),
    )

    def obj_from_bm(bm, n, m, smooth=False):
        me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(n, me); col.objects.link(o); o.parent = root
        if isinstance(m, (list, tuple)):
            for x in m: me.materials.append(x)
        else: me.materials.append(m)
        for p in me.polygons: p.use_smooth = smooth
        return o
    def cyl(n, p0, p1, r0, r1, m, seg=8, sx=1.0, sy=1.0, cap=True):
        bm = bmesh.new()
        p0, p1 = Vector(p0), Vector(p1); ax = (p1 - p0); L = ax.length
        bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=seg, radius1=r0, radius2=r1, depth=L)
        bmesh.ops.scale(bm, vec=(sx, sy, 1), verts=bm.verts)
        rot = Vector((0, 0, 1)).rotation_difference(ax.normalized()).to_matrix().to_4x4()
        bmesh.ops.transform(bm, matrix=Matrix.Translation((p0 + p1) / 2) @ rot, verts=bm.verts)
        return obj_from_bm(bm, n, m)
    def ball(n, c, r, m, s=(1, 1, 1), sub=2, rot=None):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
        bmesh.ops.scale(bm, vec=s, verts=bm.verts)
        if rot: bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=bm.verts)
        bmesh.ops.translate(bm, vec=c, verts=bm.verts)
        return obj_from_bm(bm, n, m)
    def box(n, c, s, m, rot=None):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        bmesh.ops.scale(bm, vec=s, verts=bm.verts)
        if rot: bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=rot, verts=bm.verts)
        bmesh.ops.translate(bm, vec=c, verts=bm.verts)
        return obj_from_bm(bm, n, m)

    # ---- legs, shoes (character faces -Y, his left is +X) ----
    for sx, nm in ((-1, 'R'), (1, 'L')):
        cyl('Leg' + nm, (sx * 0.095, 0, 0.10), (sx * 0.10, 0, 0.92), 0.068, 0.095, M['suit'], sy=0.95)
        ball('Shoe' + nm, (sx * 0.10, -0.05, 0.055), 0.075, M['shoe'], s=(0.95, 1.9, 0.72), sub=2)
    # ---- torso: jacket, vest, shirt ----
    cyl('Jacket', (0, 0, 0.86), (0, 0, 1.44), 0.185, 0.225, M['suit'], seg=10, sy=0.68)
    cyl('JacketTail', (0, 0.03, 0.62), (0, 0.02, 0.9), 0.15, 0.18, M['suit'], seg=10, sy=0.55)
    box('Vest', (0, -0.118, 1.12), (0.20, 0.06, 0.36), M['vest'])
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((-0.075, -0.150, 1.43), (0.075, -0.150, 1.43), (0, -0.152, 1.24))]
    bm.faces.new(v); obj_from_bm(bm, 'Shirt', M['shirt'])
    for sx in (-1, 1):
        box('Lapel', (sx * 0.085, -0.143, 1.34), (0.05, 0.02, 0.24), M['suit'], rot=Matrix.Rotation(sx * -0.32, 3, 'Y'))
        for k in range(3): ball('Button', (sx * 0.05, -0.152, 1.20 - k * 0.085), 0.013, M['gold'], sub=1)
        for k in range(3): ball('CuffBtn', (sx * 0.155, -0.11, 1.30 - k * 0.09), 0.011, M['gold'], sub=1)
    ball('Brooch', (0.12, -0.15, 1.36), 0.022, M['star'], s=(1, 0.4, 1), sub=1)
    cyl('Neck', (0, 0, 1.42), (0, 0, 1.54), 0.055, 0.05, M['skin'])
    cyl('Collar', (0, 0, 1.43), (0, 0, 1.475), 0.075, 0.066, M['shirt'], seg=10)
    # ---- arms ----
    cyl('ArmR', (-0.235, 0, 1.40), (-0.265, 0.0, 0.92), 0.062, 0.05, M['suit'])
    ball('HandR', (-0.268, 0, 0.865), 0.052, M['glove'], s=(0.8, 1, 1.25))
    sh, el, hd = Vector((0.235, 0, 1.40)), Vector((0.31, -0.03, 1.12)), Vector((0.36, -0.20, 1.36))
    cyl('ArmL_up', sh, el, 0.062, 0.055, M['suit']); cyl('ArmL_fore', el, hd, 0.055, 0.047, M['suit'])
    ball('Elbow', el, 0.056, M['suit'], sub=1)
    ball('HandL', hd + Vector((0.008, -0.03, 0.045)), 0.052, M['glove'], s=(0.9, 0.9, 1.15))
    for sx in (-1, 1): ball('Shoulder', (sx * 0.225, 0, 1.405), 0.072, M['suit'], sub=1)
    # ---- wand + orb ----
    w0 = hd + Vector((0.0, -0.035, -0.03)); w1 = w0 + Vector((0.13, -0.05, 0.40))
    cyl('Wand', w0, w1, 0.012, 0.007, M['wand'], seg=6)
    ball('Orb', w1 + Vector((0.01, 0, 0.03)), 0.05, M['orb'], sub=2)
    for k in range(9):
        a = k / 9 * math.tau; rr = 0.085 + 0.012 * (k % 3)
        ball('OrbStar', w1 + Vector((0.01 + rr * math.cos(a), 0.02 * math.sin(a * 2), 0.03 + rr * math.sin(a))), 0.008 + 0.004 * (k % 2), M['star'], sub=1)
    # ---- head ----
    hc = Vector((0, 0, 1.665))
    ball('Head', hc, 0.150, M['skin'], s=(0.94, 0.96, 1.06), sub=3).data.polygons.foreach_set('use_smooth', [True] * 320)
    for sx in (-1, 1):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=5, radius1=0.032, radius2=0.0, depth=0.12)
        bmesh.ops.scale(bm, vec=(0.45, 1, 1), verts=bm.verts)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(sx * 1.05, 3, 'Y'), verts=bm.verts)
        bmesh.ops.translate(bm, vec=hc + Vector((sx * 0.170, 0.01, 0.02)), verts=bm.verts)
        obj_from_bm(bm, 'Ear', M['skin'])
    ball('EyeR', hc + Vector((-0.055, -0.136, 0.0)), 0.026, M['eyeb'], s=(1.2, 0.3, 0.85), sub=2)
    ball('EyeL', hc + Vector((0.055, -0.136, 0.0)), 0.026, M['eyeg'], s=(1.2, 0.3, 0.85), sub=2)
    # hair: shell around the skull, his left (+X) side white, plus fringe
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=0.166)
    bmesh.ops.scale(bm, vec=(0.97, 1.0, 1.08), verts=bm.verts)
    kill = [f for f in bm.faces if (f.calc_center_median().z < -0.02 and f.calc_center_median().y < 0.03) or f.calc_center_median().z < -0.10
            or (f.calc_center_median().y < -0.10 and f.calc_center_median().z < 0.075)]
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    for f in bm.faces: f.material_index = 1 if f.calc_center_median().x > 0.06 else 0
    bmesh.ops.translate(bm, vec=hc, verts=bm.verts)
    obj_from_bm(bm, 'Hair', [M['hairk'], M['hairw']])
    for k, (x, wht) in enumerate(((-0.09, 0), (-0.035, 0), (0.025, 0), (0.085, 1))):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=4, radius1=0.042, radius2=0.004, depth=0.11)
        bmesh.ops.scale(bm, vec=(1, 0.35, 1), verts=bm.verts)
        bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(math.pi + (x * 2.2), 3, 'Y'), verts=bm.verts)
        bmesh.ops.translate(bm, vec=hc + Vector((x, -0.150, 0.085)), verts=bm.verts)
        obj_from_bm(bm, 'Fringe', M['hairw'] if wht else M['hairk'])
    # newsboy cap
    tilt = Matrix.Rotation(-0.12, 3, 'X')
    ball('Cap', hc + Vector((0, 0.0, 0.150)), 0.190, M['hat'], s=(1.0, 1.06, 0.5), sub=2, rot=tilt)
    cyl('CapBand', hc + Vector((0, 0, 0.095)), hc + Vector((0, -0.004, 0.14)), 0.160, 0.182, M['hat'], seg=10)
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.125, radius2=0.125, depth=0.014)
    bmesh.ops.scale(bm, vec=(1.05, 0.8, 1), verts=bm.verts)
    bmesh.ops.rotate(bm, cent=(0, 0, 0), matrix=Matrix.Rotation(-0.22, 3, 'X'), verts=bm.verts)
    bmesh.ops.translate(bm, vec=hc + Vector((0, -0.155, 0.092)), verts=bm.verts)
    obj_from_bm(bm, 'CapBrim', M['hat'])
    ball('CapButton', hc + Vector((0, 0.01, 0.245)), 0.018, M['hat'], sub=1)
    # ---- cape: open at the front, gold trim on the edges and hem, glowing lining ----
    N, R = 34, 20
    a0, a1 = math.radians(52), math.radians(308)          # 0 deg = front (-Y)
    def cape_pt(i, j, inner=False):
        t = i / R; a = a0 + (a1 - a0) * j / N
        z = 1.47 - t * 1.40
        rad = 0.235 + 0.40 * (t ** 0.85) + 0.022 * math.sin(a * 7 + 1.3) * t
        open_ = 1.0 + 0.10 * t * (1 - abs(math.cos(a / 2)))
        if inner: rad -= 0.012
        x = math.sin(a) * rad * open_; y = -math.cos(a) * rad * (0.80 + 0.12 * t)
        if t < 0.12: y += 0.03
        return Vector((x, y, z))
    for inner in (False, True):
        bm = bmesh.new()
        g = [[bm.verts.new(cape_pt(i, j, inner)) for j in range(N + 1)] for i in range(R + 1)]
        for i in range(R):
            for j in range(N):
                q = [g[i][j], g[i][j + 1], g[i + 1][j + 1], g[i + 1][j]]
                f = bm.faces.new(q if inner else q[::-1])
                trim = (j == 0 or j == N - 1 or i == R - 1)
                f.material_index = 1 if trim else 0
        obj_from_bm(bm, 'CapeLining' if inner else 'Cape', [M['lining'] if inner else M['cape'], M['gold']], smooth=False)
    cyl('CapeCollar', (0, 0.01, 1.455), (0, 0.01, 1.50), 0.245, 0.20, M['gold'], seg=12, sy=0.82, cap=False)
    for k in range(80):
        i = random.uniform(1.5, R - 2.2); j = random.uniform(2.0, N - 2.0)
        p = cape_pt(i, j); nrm = (p - Vector((0, 0, p.z))).normalized()
        ball('CapeStar', p + nrm * 0.004, random.choice((0.005, 0.007, 0.011)), M['star'], sub=1)
    return root

def export(path):
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True)

