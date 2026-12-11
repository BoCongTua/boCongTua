"""DAY 02 v002 - environment pass around the watermill bakery (Claude, procedural).

Fixes from the v001 review ("chưa được"):
  * stream was a flat teal strip      -> NPR stream shader: bank-to-centre depth ramp, flow streaks, bank foam, sky sheen;
                                         waterline computed from the terrain so foam sits exactly on the bank; water level
                                         raised so the wheel paddles dip in (splash comes from mill_kit.props_v2)
  * heavy grey stone bridge in the FG -> light wooden plank footbridge with posts + rails
  * empty meadow, no world             -> wheat field (GN instancing) + sheaves (the mill grinds this wheat), fence along
                                         the path, hand cart with flour sacks, reeds + lily pads, distant hamlet,
                                         blue mountain layer behind the green hills
"""
import math, random
import bpy
import numpy as np
from mathutils import Vector

L = MK = None


def setup(npr_lib, mill_kit):
    global L, MK
    L, MK = npr_lib, mill_kit


def link(ob, coll):
    for c in ob.users_collection: c.objects.unlink(ob)
    coll.objects.link(ob)


# ------------------------------------------------------------------ water
def mat_stream():
    m = L.mat_new('NPR_StreamWater_v2'); b = L.NB(m.node_tree)
    tc = b.new('ShaderNodeTexCoord', -1500, 0)
    sp = b.new('ShaderNodeSeparateXYZ', -1300, 200); b.link(tc.outputs['UV'], sp.inputs[0])
    # bank distance d: 0 at the waterline, 1 at the centre
    m1 = b.new('ShaderNodeMath', -1120, 260, operation='MULTIPLY_ADD'); m1.inputs[1].default_value = 2.0; m1.inputs[2].default_value = -1.0
    b.link(sp.outputs['X'], m1.inputs[0])
    ab = b.new('ShaderNodeMath', -960, 260, operation='ABSOLUTE'); b.link(m1.outputs[0], ab.inputs[0])
    d = b.new('ShaderNodeMath', -800, 260, operation='SUBTRACT'); d.inputs[0].default_value = 1.0; b.link(ab.outputs[0], d.inputs[1])
    depth = b.new('ShaderNodeValToRGB', -620, 320); e = depth.color_ramp.elements
    e[0].position = 0.0; e[0].color = L.hexlin('#A9DED6'); e[1].position = 0.55; e[1].color = L.hexlin('#3F93B8')
    e.new(0.22).color = L.hexlin('#6CBCC8')
    b.link(d.outputs[0], depth.inputs['Factor'])
    # flow streaks: noise stretched along the flow (Y), thresholded into anime water lines, stronger mid-stream
    mp = b.new('ShaderNodeMapping', -1120, -80); mp.inputs['Scale'].default_value = (2.2, 0.16, 1.0)
    b.link(tc.outputs['Object'], mp.inputs['Vector'])
    nz = b.new('ShaderNodeTexNoise', -940, -80); nz.inputs['Scale'].default_value = 4.0; nz.inputs['Detail'].default_value = 3.0
    b.link(mp.outputs['Vector'], nz.inputs['Vector'])
    st = b.new('ShaderNodeMapRange', -760, -80); st.inputs['From Min'].default_value = 0.6; st.inputs['From Max'].default_value = 0.63
    b.link(nz.outputs['Fac'], st.inputs['Value'])
    stw = b.new('ShaderNodeMath', -600, -80, operation='MULTIPLY'); b.link(st.outputs['Result'], stw.inputs[0])
    dd = b.new('ShaderNodeMath', -760, 60, operation='MULTIPLY'); dd.inputs[1].default_value = 0.75; b.link(d.outputs[0], dd.inputs[0])
    b.link(dd.outputs[0], stw.inputs[1])
    mx1 = b.new('ShaderNodeMix', -420, 200, data_type='RGBA'); b.link(stw.outputs[0], L.sock(mx1.inputs, 'Factor', 'VALUE'))
    b.link(depth.outputs['Color'], L.sock(mx1.inputs, 'A', 'RGBA')); L.sock(mx1.inputs, 'B', 'RGBA').default_value = L.hexlin('#E4F6F7')
    # bank foam: thin broken white band at the waterline
    nz2 = b.new('ShaderNodeTexNoise', -940, -300); nz2.inputs['Scale'].default_value = 3.5
    b.link(tc.outputs['Object'], nz2.inputs['Vector'])
    fm = b.new('ShaderNodeMath', -760, -300, operation='MULTIPLY_ADD'); fm.inputs[1].default_value = 0.09; fm.inputs[2].default_value = 0.015
    b.link(nz2.outputs['Fac'], fm.inputs[0])
    lt = b.new('ShaderNodeMath', -600, -300, operation='LESS_THAN'); b.link(d.outputs[0], lt.inputs[0]); b.link(fm.outputs[0], lt.inputs[1])
    mx2 = b.new('ShaderNodeMix', -260, 120, data_type='RGBA'); b.link(lt.outputs[0], L.sock(mx2.inputs, 'Factor', 'VALUE'))
    b.link(L.sock(mx1.outputs, 'Result', 'RGBA'), L.sock(mx2.inputs, 'A', 'RGBA')); L.sock(mx2.inputs, 'B', 'RGBA').default_value = L.hexlin('#F7FCFB')
    # sky sheen at grazing angles
    lw = b.new('ShaderNodeLayerWeight', -600, -480); lw.inputs['Blend'].default_value = 0.35
    sh = b.new('ShaderNodeMath', -420, -480, operation='MULTIPLY'); sh.inputs[1].default_value = 0.55; b.link(lw.outputs['Facing'], sh.inputs[0])
    mx3 = b.new('ShaderNodeMix', -100, 80, data_type='RGBA'); b.link(sh.outputs[0], L.sock(mx3.inputs, 'Factor', 'VALUE'))
    b.link(L.sock(mx2.outputs, 'Result', 'RGBA'), L.sock(mx3.inputs, 'A', 'RGBA')); L.sock(mx3.inputs, 'B', 'RGBA').default_value = L.hexlin('#CBE8F4')
    g = b.new('ShaderNodeGroup', 120, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    b.link(L.sock(mx3.outputs, 'Result', 'RGBA'), g.inputs['Base Color'])
    g.inputs['Shadow Tint'].default_value = (0.58, 0.68, 0.9, 1); g.inputs['Step'].default_value = 0.2
    g.inputs['AO Strength'].default_value = 0.0; g.inputs['Emission'].default_value = (0.03, 0.06, 0.08, 1)
    o = b.new('ShaderNodeOutputMaterial', 360, 0); b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m


def stream_water(height, stream_x, coll, WL=-0.3, y0=-45, y1=60, n=170, cols=8):
    """water sheet whose edges follow the actual waterline (terrain height == WL) -> foam lands on the bank."""
    vs, fs, uvs = [], [], []
    ys = np.linspace(y0, y1, n)
    for y in ys:
        xc = float(stream_x(np.array([y]))[0])
        xs = xc + np.linspace(-5, 5, 401); h = height(xs, np.full_like(xs, y))
        wet = h < WL; i0 = 200
        lo = i0
        while lo > 0 and wet[lo - 1]: lo -= 1
        hi = i0
        while hi < 400 and wet[hi + 1]: hi += 1
        xl, xr = xs[lo], xs[hi]
        for k in range(cols + 1):
            u = -0.05 + 1.1 * k / cols
            vs.append((xl + (xr - xl) * u, y, WL)); uvs.append((min(max(u, 0), 1), (y - y0) / (y1 - y0)))
    for j in range(n - 1):
        for k in range(cols):
            a = j * (cols + 1) + k; fs.append((a, a + 1, a + cols + 2, a + cols + 1))
    me = bpy.data.meshes.new('SM_StreamWater_v2'); me.from_pydata(vs, [], fs)
    uvl = me.uv_layers.new(name='UVMap')
    for p in me.polygons:
        for li in p.loop_indices: uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    me.materials.append(mat_stream())
    ob = bpy.data.objects.new('SM_StreamWater_v2', me); coll.objects.link(ob)
    return ob


# ------------------------------------------------------------------ footbridge
def footbridge(BR, xc, H, coll, outline=True):
    MK.ROOT = None; MK.COLL = coll
    x0, x1 = xc - 3.4, xc + 3.4; z0 = max(H(x0, BR.y), H(x1, BR.y)) + 0.08
    def zf(u): return z0 + 0.8 * math.sin(math.pi * u)
    def xf(u): return x0 + (x1 - x0) * u
    parts = []; r = random.Random(9); n = 28
    for i in range(n):
        u = (i + 0.5) / n; s = (zf(u + 0.01) - zf(u - 0.01)) / (xf(u + 0.01) - xf(u - 0.01))
        mt = MK.M['wood'] if i % 3 else MK.M['timber']
        ob = MK.box('Bridge_Plank', (xf(u), BR.y + r.uniform(-0.04, 0.04), zf(u)), ((x1 - x0) / n * 0.9, 1.75 + r.uniform(-0.1, 0.06), 0.07),
                    mt, 0.012, rot=(r.uniform(-0.02, 0.02), -math.atan(s), r.uniform(-0.03, 0.03)))
        parts.append(ob)
    for side in (-1, 1):
        for i in range(12):            # stringers under the deck
            ua, ub = i / 12, (i + 1) / 12
            pa, pb = Vector((xf(ua), 0, zf(ua) - 0.12)), Vector((xf(ub), 0, zf(ub) - 0.12)); d = pb - pa
            parts.append(MK.box('Bridge_Stringer', ((pa + pb) / 2).to_tuple()[:1] + (BR.y + side * 0.7, (pa.z + pb.z) / 2),
                                (d.length + 0.04, 0.12, 0.16), MK.M['timber'], 0.01, rot=(0, -math.atan2(d.z, d.x), 0)))
        us = [0.02, 0.18, 0.34, 0.5, 0.66, 0.82, 0.98]
        for u in us:
            parts.append(MK.box('Bridge_Post', (xf(u), BR.y + side * 0.84, zf(u) + 0.42), (0.1, 0.1, 0.9), MK.M['timber'], 0.015))
        for ua, ub in zip(us[:-1], us[1:]):
            for hz, th in ((0.84, 0.08), (0.45, 0.05)):
                pa, pb = Vector((xf(ua), 0, zf(ua) + hz)), Vector((xf(ub), 0, zf(ub) + hz)); d = pb - pa
                parts.append(MK.box('Bridge_Rail', ((pa.x + pb.x) / 2, BR.y + side * 0.84, (pa.z + pb.z) / 2), (d.length + 0.08, th, th),
                                    MK.M['wood'], 0.01, rot=(0, -math.atan2(d.z, d.x), 0)))
    if outline:
        for ob in parts: MK.add_outline(ob, 0.02)
    return parts


# ------------------------------------------------------------------ wheat field (geometry nodes)
def wheat_stalk_src(coll):
    m_stem = L.mat_npr('NPR_WheatStem', '#C2AE5E', shadow_tint=(0.66, 0.66, 0.84, 1), term=0.3)
    m_ear = L.mat_npr('NPR_WheatEar', '#EDC86A', shadow_tint=(0.7, 0.62, 0.8, 1), light_tint=(1.06, 1.0, 0.88, 1), term=0.35)
    vs, fs, mi = [], [], []
    r = random.Random(3)
    for s in range(3):
        ox, oy = r.uniform(-0.06, 0.06), r.uniform(-0.06, 0.06); hgt = r.uniform(0.85, 1.05); lean = r.uniform(-0.08, 0.08)
        b = len(vs)        # stem: 3-sided prism
        for k in range(3):
            a = k * 2.094; vs.append((ox + 0.008 * math.cos(a), oy + 0.008 * math.sin(a), 0))
        for k in range(3):
            a = k * 2.094; vs.append((ox + lean + 0.006 * math.cos(a), oy + 0.006 * math.sin(a), hgt))
        for k in range(3): fs.append((b + k, b + (k + 1) % 3, b + 3 + (k + 1) % 3, b + 3 + k)); mi.append(0)
        b = len(vs); cxy = (ox + lean * 1.08, oy)   # ear: 5-sided spindle, drooping slightly
        vs.append((cxy[0], cxy[1], hgt - 0.02))
        for k in range(5):
            a = k * 1.2566; vs.append((cxy[0] + 0.022 * math.cos(a) + 0.02, cxy[1] + 0.022 * math.sin(a), hgt + 0.08))
        vs.append((cxy[0] + 0.045, cxy[1], hgt + 0.2))
        for k in range(5):
            fs.append((b, b + 1 + (k + 1) % 5, b + 1 + k)); mi.append(1)
            fs.append((b + 1 + k, b + 1 + (k + 1) % 5, b + 6)); mi.append(1)
    me = bpy.data.meshes.new('SRC_WheatClump'); me.from_pydata(vs, [], fs)
    me.materials.append(m_stem); me.materials.append(m_ear)
    for p, i in zip(me.polygons, mi): p.material_index = i
    ob = bpy.data.objects.new('SRC_WheatClump', me); coll.objects.link(ob)
    return ob

def ng_wheat(src):
    ng = bpy.data.node_groups.new('NG_WheatField', 'GeometryNodeTree')
    ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    N = ng.nodes; Lk = ng.links
    gi = N.new('NodeGroupInput'); go = N.new('NodeGroupOutput')
    dp = N.new('GeometryNodeDistributePointsOnFaces'); dp.distribute_method = 'POISSON'
    dp.inputs['Distance Min'].default_value = 0.1; dp.inputs['Density Max'].default_value = 30.0
    na = N.new('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT'; na.inputs['Name'].default_value = 'dens'
    Lk.new(gi.outputs[0], dp.inputs['Mesh']); Lk.new(na.outputs['Attribute'], dp.inputs['Density Factor'])
    oi = N.new('GeometryNodeObjectInfo'); oi.inputs['Object'].default_value = src
    rv = N.new('FunctionNodeRandomValue'); rv.data_type = 'FLOAT_VECTOR'
    L.sock(rv.inputs, 'Min', 'VECTOR').default_value = (-0.1, -0.1, 0.0); L.sock(rv.inputs, 'Max', 'VECTOR').default_value = (0.1, 0.1, 6.28)
    rs = N.new('FunctionNodeRandomValue'); rs.data_type = 'FLOAT'
    L.sock(rs.inputs, 'Min', 'VALUE').default_value = 0.8; L.sock(rs.inputs, 'Max', 'VALUE').default_value = 1.15
    L.sock(rs.inputs, 'Seed', 'INT').default_value = 7
    ip = N.new('GeometryNodeInstanceOnPoints')
    Lk.new(dp.outputs['Points'], ip.inputs['Points']); Lk.new(oi.outputs['Geometry'], ip.inputs['Instance'])
    Lk.new(L.sock(rv.outputs, 'Value', 'VECTOR'), ip.inputs['Rotation']); Lk.new(L.sock(rs.outputs, 'Value', 'VALUE'), ip.inputs['Scale'])
    Lk.new(ip.outputs['Instances'], go.inputs[0])
    return ng

def wheat_field(grid, height, fbm, coll, hidden, x0=-24, x1=-6, y0=3, y1=16):
    src = wheat_stalk_src(hidden)
    def hf(x, y): return height(x, y) + 0.02
    ob, X, Y, Z = grid('GN_WheatField', x0, x1, y0, y1, 0.5, hf, coll, L.mat_npr('NPR_Stubble', '#B49F5A'))
    ex = np.minimum.reduce([X - x0, x1 - X, Y - y0, y1 - Y])
    dens = np.clip((ex - 0.4 - 1.2 * fbm(X * 0.3, Y * 0.3, 2, 33)) / 1.0, 0, 1)
    a = ob.data.attributes.new('dens', 'FLOAT', 'POINT'); a.data.foreach_set('value', dens.astype(np.float32))
    md = ob.modifiers.new('Wheat', 'NODES'); md.node_group = ng_wheat(src)
    # sheaves (stooks) along the harvested edge, toward the mill
    r = random.Random(12); m_sheaf = L.mat_npr('NPR_Sheaf', '#E2BE63', term=0.3)
    for i in range(6):
        x = r.uniform(x0 + 3, x1 - 1); y = y0 - r.uniform(1.0, 3.0)
        bpy.ops.mesh.primitive_cone_add(vertices=10, radius1=0.42, radius2=0.08, depth=1.15, location=(x, y, height(np.array([x]), np.array([y]))[0] + 0.5))
        sh = bpy.context.active_object; sh.name = 'Sheaf'; sh.data.materials.append(m_sheaf); link(sh, coll)
        sh.rotation_euler = (r.uniform(-0.08, 0.08), r.uniform(-0.08, 0.08), r.uniform(0, 3))
        MK.add_outline(sh, 0.02)
    return ob


# ------------------------------------------------------------------ fence, cart, reeds, lily pads
def fence(pts, H, coll):
    MK.ROOT = None; MK.COLL = coll; parts = []
    P = [Vector((x, y, 0)) for x, y in pts]
    posts = []
    for a, b in zip(P[:-1], P[1:]):
        n = max(1, int((b - a).length / 1.6))
        for i in range(n): posts.append(a.lerp(b, i / n))
    posts.append(P[-1])
    r = random.Random(4)
    for p in posts:
        z = H(p.x, p.y)
        parts.append(MK.box('Fence_Post', (p.x, p.y, z + 0.5), (0.1, 0.1, 1.0), MK.M['timber'], 0.015, rot=(r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), 0)))
    for a, b in zip(posts[:-1], posts[1:]):
        for hz in (0.82, 0.45):
            pa = Vector((a.x, a.y, H(a.x, a.y) + hz)); pb = Vector((b.x, b.y, H(b.x, b.y) + hz)); d = pb - pa
            yaw = math.atan2(d.y, d.x); pitch = -math.atan2(d.z, math.hypot(d.x, d.y))
            parts.append(MK.box('Fence_Rail', ((pa + pb) / 2).to_tuple(), (d.length + 0.1, 0.06, 0.07), MK.M['wood'], 0.01, rot=(0, pitch, yaw)))
    for ob in parts: MK.add_outline(ob, 0.02)

def hand_cart(loc, rot_z, H, coll):
    MK.ROOT = None; MK.COLL = coll
    root = bpy.data.objects.new('HandCart_ROOT', None); coll.objects.link(root)
    root.location = (loc[0], loc[1], H(loc[0], loc[1])); root.rotation_euler = (0, 0, rot_z)
    MK.ROOT = root; parts = []
    parts.append(MK.box('Cart_Bed', (0, 0, 0.62), (1.4, 0.9, 0.08), MK.M['wood'], 0.02))
    for sx, sy, sz, ln in ((0, 0.45, 0.78, 1.4), (0, -0.45, 0.78, 1.4)):
        parts.append(MK.box('Cart_Side', (sx, sy, sz), (ln, 0.05, 0.26), MK.M['wood'], 0.01))
    parts.append(MK.box('Cart_Back', (0.7, 0, 0.78), (0.05, 0.9, 0.26), MK.M['wood'], 0.01))
    for sy in (-0.3, 0.3):
        parts.append(MK.box('Cart_Handle', (-1.25, sy, 0.62), (1.3, 0.05, 0.05), MK.M['timber'], 0.01, rot=(0, math.radians(-12), 0)))
    for sy in (-0.53, 0.53):
        t = MK.HP.prim('torus', 'Cart_Wheel', (0.1, sy, 0.42), (1, 1, 1), (math.radians(90), 0, 0), mats=[MK.M['timber']], coll=coll, parent=root,
                       major_radius=0.4, minor_radius=0.04, major_segments=24, minor_segments=5); parts.append(t)
        for k in range(4):
            parts.append(MK.box('Cart_Spoke', (0.1, sy, 0.42), (0.04, 0.04, 0.78), MK.M['wood'], 0.0, rot=(0, k * math.pi / 4, 0)))
    parts.append(MK.box('Cart_Leg', (-0.55, 0, 0.3), (0.06, 0.06, 0.6), MK.M['timber'], 0.0))
    for k, (x, y, z, s) in enumerate([(-0.25, -0.15, 0.66, 0.75), (0.25, 0.12, 0.66, 0.8), (0.0, 0.05, 1.05, 0.7)]):
        ob = MK.lathe('Cart_Sack', MK.SACK, (x, y, z), s, 16, MK.M['sack'], jitter=0.07, seed=30 + k, rot_z=k * 1.7, tilt=(0.3 * (k - 1), 0.15, ))
        ob.scale = (s, s * 0.8, s * 0.85); parts.append(ob)
    for ob in parts:
        if ob.type == 'MESH': MK.add_outline(ob, 0.02)
    MK.ROOT = None
    return root

def reeds_and_pads(stream_x, H, coll, WL):
    r = random.Random(21)
    m_reed = L.mat_npr('NPR_Reed', '#5E8E46', term=0.3); m_head = L.mat_npr('NPR_ReedHead', '#7A4E30')
    m_pad = L.mat_npr('NPR_LilyPad', '#5C9A4A', term=0.25); m_lily = L.mat_npr('NPR_Lily', '#FBE9EF', term=0.2)
    for c in range(14):
        y = r.uniform(-24, -5); side = 1 if r.random() < 0.75 else -1
        xc = float(stream_x(np.array([y]))[0]); x = xc + side * r.uniform(1.4, 2.0)
        for k in range(r.randint(6, 11)):
            px, py = x + r.uniform(-0.35, 0.35), y + r.uniform(-0.35, 0.35); hz = r.uniform(0.7, 1.35)
            z = max(H(px, py), WL)
            bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=0.025, radius2=0.004, depth=hz, location=(px, py, z + hz / 2))
            ob = bpy.context.active_object; ob.name = 'Reed'; ob.data.materials.append(m_reed); link(ob, coll)
            ob.rotation_euler = (r.uniform(-0.15, 0.15), r.uniform(-0.15, 0.15), 0)
            if r.random() < 0.45:
                bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius=0.03, depth=0.16, location=(px, py, z + hz * 0.82))
                hd = bpy.context.active_object; hd.name = 'ReedHead'; hd.data.materials.append(m_head); link(hd, coll)
                hd.rotation_euler = ob.rotation_euler
    for k in range(16):
        y = r.uniform(-22, -13); xc = float(stream_x(np.array([y]))[0]); x = xc + r.uniform(-0.9, 0.9); s = r.uniform(0.18, 0.32)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=s, depth=0.02, location=(x, y, WL + 0.012))
        ob = bpy.context.active_object; ob.name = 'LilyPad'; ob.data.materials.append(m_pad); link(ob, coll)
        if r.random() < 0.3:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=8, ring_count=5, radius=0.07, location=(x, y, WL + 0.05))
            fl = bpy.context.active_object; fl.name = 'Lily'; fl.data.materials.append(m_lily); fl.scale = (1, 1, 0.6); link(fl, coll)


# ------------------------------------------------------------------ distance: hamlet + mountains
def hamlet(H, coll):
    m_wall = L.mat_npr('NPR_FarWall', '#EFE3CD', ao=0.0); m_roof = L.mat_npr('NPR_FarRoof', '#BE6A4E', ao=0.0)
    m_tree = L.mat_npr('NPR_FarTree', '#4E8A4C', ao=0.0)
    for m in (m_wall, m_roof, m_tree): m.node_tree.nodes['Group'].inputs['Fog Amount'].default_value = 1.3
    r = random.Random(31)
    for i, (x, y) in enumerate([(-34, 92), (-28, 97), (-21, 90), (-38, 101), (-24, 104), (-15, 99)]):
        z = H(x, y); w, d, h = r.uniform(3, 4.5), r.uniform(2.5, 3.2), r.uniform(2.2, 3.0); yaw = r.uniform(-0.4, 0.4)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x, y, z + h / 2)); ob = bpy.context.active_object
        ob.scale = (w, d, h); ob.rotation_euler = (0, 0, yaw); ob.data.materials.append(m_wall); link(ob, coll); ob.name = 'FarHouse'
        vs = [(-w / 2 - 0.2, -d / 2 - 0.25, 0), (w / 2 + 0.2, -d / 2 - 0.25, 0), (w / 2 + 0.2, d / 2 + 0.25, 0), (-w / 2 - 0.2, d / 2 + 0.25, 0),
              (-w / 2 - 0.2, 0, d * 0.75), (w / 2 + 0.2, 0, d * 0.75)]
        me = bpy.data.meshes.new('FarRoof'); me.from_pydata(vs, [], [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5)])
        me.materials.append(m_roof); rf = bpy.data.objects.new('FarRoof', me); coll.objects.link(rf)
        rf.location = (x, y, z + h); rf.rotation_euler = (0, 0, yaw)
    for i in range(14):
        x, y = r.uniform(-45, -8), r.uniform(86, 112); s = r.uniform(2.0, 3.6)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=s, location=(x, y, H(x, y) + s * 0.9))
        t = bpy.context.active_object; t.name = 'FarTree'; t.scale = (1, 1, 1.25); t.data.materials.append(m_tree); link(t, coll)

def mountains(grid, fbm, coll):
    m = L.mat_npr('NPR_FarMountain_D2', '#86A6CC', shadow_tint=(0.78, 0.82, 0.98, 1), step=0.25, soft=0.25, term=0.1, ao=0.0)
    m.node_tree.nodes['Group'].inputs['Fog Amount'].default_value = 0.8
    def mh(x, y):
        ridge = 1 - np.abs(2 * fbm(x * 0.004, y * 0.004, 4, 51) - 1)
        return -25 + 115 * ridge ** 1.8 * np.clip((y - 430) / 200, 0, 1)
    ob, *_ = grid('SM_FarMountains', -1100, 1100, 430, 820, 14.0, mh, coll, m)
    return ob
