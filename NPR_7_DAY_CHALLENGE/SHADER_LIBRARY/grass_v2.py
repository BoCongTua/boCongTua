"""GRASS V2 — rebuild of Co Dai Studio / Tawan Sunflower "Anime Grass Part 2 (grass v2.1)".

Spec source (user's Drive skills): 01-grass-blend-breakdown.md (read from 'grass Do It With Me.blend')
+ grass-system.md. The original sprite atlases (grass.png / grass_tall.png / flowers.png) were NOT packed
in the .blend and are not on Drive, so the atlases here are painted procedurally by paint_atlas() (own art).

Pipeline (same as the original):
  GN  : Poisson points on ground (density x mask x camera distance) -> capture ground 'normal', 'random'
        (vector 0..1 per card) -> hair-like curve (4 pts after resample) -> wind (noise at ROOT position
        drifting with time, root pinned, tip moves most) -> tilt so the ribbon faces the camera, camera
        direction taken AT THE ROOT (card never 'punches' the camera) -> Curve to Mesh with a flat line
        profile -> 'UVMap' stored before meshing -> Set Material.
  MAT : Grass Color (world noise -> ramp, SHARED with the ground) ; HSV hue <- random.y, value <- random.z ;
        gust tint #D7F55D by 'wind' (map 0.5..0.91) ; Collage Selector: random.x picks the atlas cell,
        random.z > .5 flips X ; ~10% tall grass (random.y > .9), ~6% flowers (random.z > .94, constant ramp
        #F5D04B / #F5EDAB) ; shade = Diffuse(normal=ground 'normal') -> Shader to RGB -> 1-x -> Multiply
        #96A195 (flowers #9FB6BB) ; Emission vs Transparent by sprite alpha ; Is Camera Ray -> no shadows.
"""
import math, os
import bpy
import numpy as np
import npr_lib as L
from npr_lib import NB, sock, iface, fresh_group, hexlin

GRASS_COLOR = [(0.10, '#CBCB1E'), (0.31, '#7AA324'), (0.61, '#386238'), (0.83, '#1F3933')]
SHADOW = '#96A195'; SHADOW_FLOWER = '#9FB6BB'; GUST = '#D7F55D'; PETAL = '#F5EDAB'; CENTER = '#F5D04B'
FLOWER_T = 0.94          # random.z above this -> flower card
COURSE_GRASS = ''        # optional local path to the course grass atlas (Tawan ch.8 grass_2.png, 3x3, alpha only). Never committed.
ATLAS_STYLE = 'tufts'   # 'tufts' (v002 spec look) | 'wisp' (v003b: long painterly flame-like blades, sunset look)

# =====================================================================================  atlas painting
def _blade(img, val, w, h, x0, base_w, height, bend, power, value, ss_h):
    """Rasterise one tapered, bent blade into (val, alpha) arrays (cell coords 0..1, v up)."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    v = 1.0 - (yy + 0.5) / h; u = (xx + 0.5) / w
    t = np.clip(v / height, 0, 1)
    cx = x0 + bend * t * t
    hw = base_w * (1 - t) ** power * (1 + 0.35 * np.sin(np.pi * t))
    inside = (np.abs(u - cx) < hw) & (v < height) & (v >= 0)
    # painted value: darker root, lighter tip, darker mid-rib edge on the shadow side
    side = (u - cx) / np.maximum(hw, 1e-4)
    shade = value * (0.55 + 0.45 * t) * (1 - 0.18 * np.clip(side, 0, 1))
    val[inside] = shade[inside]; img[inside] = 1.0

def paint_atlas(path, kind='grass', cols=3, rows=3, cell=(320, 560), seed=1, ss=2):
    """kind: grass (tufts) | tall (long thin blades) | flower (stem + 5-petal head).
    R = painted value, G = flower class (0 stem/leaf, .5 centre, 1 petal), A = alpha."""
    rng = np.random.default_rng(seed)
    cw, ch = cell[0] * ss, cell[1] * ss
    R = np.zeros((rows * ch, cols * cw), np.float32); G = np.zeros_like(R); A = np.zeros_like(R)
    for k in range(cols * rows):
        r, c = divmod(k, cols)
        val = np.zeros((ch, cw), np.float32); al = np.zeros_like(val); cls = np.zeros_like(val)
        if kind == 'grass':
            n = rng.integers(6, 11)
            for i in range(n):                       # back blades first (darker), front last
                _blade(al, val, cw, ch, rng.uniform(0.3, 0.7), rng.uniform(0.035, 0.07), rng.uniform(0.45, 0.97),
                       rng.uniform(-0.3, 0.3), rng.uniform(0.8, 1.3), 0.7 + 0.3 * i / n, ss)
        elif kind in ('wisp', 'wisp_tall'):
            # painterly 'flame' tuft: dark mass at the root + many thin sharp blades fanning out, sharing one lean
            tall = kind == 'wisp_tall'
            _blade(al, val, cw, ch, 0.5, rng.uniform(0.16, 0.22), rng.uniform(0.22, 0.32), 0.0, 0.7, 0.45, ss)   # root mass
            lean = rng.uniform(-0.22, 0.22)
            n = rng.integers(10, 15) if tall else rng.integers(16, 25)
            for i in range(n):
                hgt = rng.uniform(0.75, 0.99) if tall else rng.uniform(0.4, 0.97) ** 0.8
                x0 = 0.5 + rng.normal(0, 0.09)
                bend = lean + (x0 - 0.5) * 1.4 + rng.normal(0, 0.12)   # fan out from the centre
                bend = float(np.clip(bend, 0.1 - x0, 0.9 - x0))          # tip stays inside the atlas cell
                _blade(al, val, cw, ch, x0, rng.uniform(0.012, 0.03), hgt, bend, rng.uniform(1.1, 1.7),
                       0.55 + 0.45 * i / n, ss)
        elif kind == 'tall':
            n = rng.integers(2, 5)
            for i in range(n):
                _blade(al, val, cw, ch, rng.uniform(0.4, 0.6), rng.uniform(0.03, 0.05), rng.uniform(0.85, 0.99),
                       rng.uniform(-0.4, 0.4), rng.uniform(0.9, 1.4), 0.75 + 0.25 * i / n, ss)
        else:                                        # flower
            for i in range(2):                       # two leaves
                _blade(al, val, cw, ch, rng.uniform(0.4, 0.6), 0.05, rng.uniform(0.3, 0.45), rng.uniform(-0.3, 0.3), 1.0, 0.8, ss)
            hx, hy = rng.uniform(0.42, 0.58), rng.uniform(0.66, 0.8)
            _blade(al, val, cw, ch, 0.5, 0.012, hy, hx - 0.5, 1.0, 0.75, ss)   # stem
            yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
            v = 1.0 - (yy + 0.5) / ch; u = (xx + 0.5) / cw
            asp = ch / cw; pr = rng.uniform(0.07, 0.1); rot = rng.uniform(0, 1.2)
            for p in range(5):
                a = rot + p * 2 * np.pi / 5
                px, py = hx + 0.6 * pr * np.cos(a), hy + 0.6 * pr * np.sin(a) / asp
                m = ((u - px) ** 2 + ((v - py) * asp) ** 2) < (0.55 * pr) ** 2
                al[m] = 1; cls[m] = 1.0; val[m] = 0.85 + 0.15 * np.sin(a)
            m = ((u - hx) ** 2 + ((v - hy) * asp) ** 2) < (0.38 * pr) ** 2
            al[m] = 1; cls[m] = 0.5; val[m] = 0.9
        R[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = val
        A[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = al
        G[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = cls
    H, W = R.shape
    def down(x): return x.reshape(H // ss, ss, W // ss, ss).mean((1, 3))
    a = down(A); rr = np.where(a > 0.01, down(R * A) / np.maximum(a, 1e-3), 0)
    gg = np.where(a > 0.01, down(G * A) / np.maximum(a, 1e-3), 0)
    return L._save_rgba(np.dstack([rr, gg, np.zeros_like(rr), a]), path, os.path.basename(path))

# =====================================================================================  shared colour
def ng_grass_color(scale=0.19):
    """'Grass Color': Noise(world Position, Detail 2) -> 4-stop linear ramp. Ground + grass both call it."""
    ng = fresh_group('Grass Color', 'ShaderNodeTree')
    iface(ng, 'Scale', 'INPUT', 'NodeSocketFloat', scale)
    iface(ng, 'Color', 'OUTPUT', 'NodeSocketColor'); iface(ng, 'Fac', 'OUTPUT', 'NodeSocketFloat')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -700, 0); go = b.new('NodeGroupOutput', 250, 0)
    geo = b.new('ShaderNodeNewGeometry', -700, 200)
    nz = b.new('ShaderNodeTexNoise', -480, 150); nz.inputs['Detail'].default_value = 2
    b.link(geo.outputs['Position'], nz.inputs['Vector']); b.link(gi.outputs['Scale'], nz.inputs['Scale'])
    # large colour fields (whole slopes lighter / darker) so far land is not one flat green
    nl = b.new('ShaderNodeTexNoise', -480, -100, label='large fields'); nl.inputs['Scale'].default_value = 0.018; nl.inputs['Detail'].default_value = 1
    b.link(geo.outputs['Position'], nl.inputs['Vector'])
    mxf = b.new('ShaderNodeMix', -330, 50); sock(mxf.inputs, 'Factor', 'VALUE').default_value = 0.5
    b.link(nz.outputs['Factor'], sock(mxf.inputs, 'A', 'VALUE')); b.link(nl.outputs['Factor'], sock(mxf.inputs, 'B', 'VALUE'))
    con = b.new('ShaderNodeMapRange', -250, -50); con.inputs['From Min'].default_value = 0.3; con.inputs['From Max'].default_value = 0.7
    con.inputs['To Min'].default_value = 0.12; con.inputs['To Max'].default_value = 0.8
    b.link(sock(mxf.outputs, 'Result', 'VALUE'), con.inputs['Value'])
    ramp = b.new('ShaderNodeValToRGB', -200, 0); ramp.color_ramp.interpolation = 'LINEAR'
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = GRASS_COLOR[0][0], hexlin(GRASS_COLOR[0][1])
    e[1].position, e[1].color = GRASS_COLOR[-1][0], hexlin(GRASS_COLOR[-1][1])
    for p, h in GRASS_COLOR[1:-1]:
        x = e.new(p); x.color = hexlin(h)
    b.link(con.outputs['Result'], ramp.inputs[0]); b.link(ramp.outputs[0], go.inputs['Color']); b.link(con.outputs['Result'], go.inputs['Fac'])
    return ng

# =====================================================================================  geometry nodes
def ng_surface_deform():
    ng = fresh_group('GrassV2 | Surface Deform', 'GeometryNodeTree')
    for n, t, d, mn, mx in [('Geometry', 'NodeSocketGeometry', None, None, None), ('Material', 'NodeSocketMaterial', None, None, None),
                            ('Mask Name', 'NodeSocketString', 'grassmask', None, None),
                            ('Density', 'NodeSocketFloat', 20.0, 0, None), ('Distance Min', 'NodeSocketFloat', 0.09, 0, None),
                            ('Card Width', 'NodeSocketFloat', 0.32, 0, None), ('Length', 'NodeSocketFloat', 0.42, 0, None),
                            ('Length Random', 'NodeSocketFloat', 0.4, 0, 1),
                            ('Wind Strength', 'NodeSocketFloat', 1.0, 0, None), ('Wind Noise Scale', 'NodeSocketFloat', 0.5, 0, None),
                            ('Wind Speed', 'NodeSocketFloat', 1.5, None, None), ('Wind Direction', 'NodeSocketFloat', 0.0, None, None),
                            ('Randomness', 'NodeSocketFloat', 0.5, 0, 1), ('Max Distance', 'NodeSocketFloat', 45.0, 0, None),
                            ('Frustum Cos', 'NodeSocketFloat', 0.6, -1, 1), ('Far Scale', 'NodeSocketFloat', 0.012, 0, None),
                            ('Seed', 'NodeSocketInt', 0, None, None)]:
        iface(ng, n, 'INPUT', t, d, mn, mx)
    iface(ng, 'Geometry', 'OUTPUT', 'NodeSocketGeometry')
    b = NB(ng); gi = b.new('NodeGroupInput', -2400, 0); go = b.new('NodeGroupOutput', 3800, 0)

    # ---------------- 1 GRASS GENERATOR (Poisson, density mask, camera distance = 'old computer' trick)
    na = b.new('GeometryNodeInputNamedAttribute', -2200, -250, data_type='FLOAT'); b.link(gi.outputs['Mask Name'], na.inputs['Name'])
    cam = b.new('GeometryNodeInputActiveCamera', -2200, -450)
    co = b.new('GeometryNodeObjectInfo', -2050, -450, transform_space='RELATIVE'); b.link(cam.outputs[0], co.inputs['Object'])
    p0 = b.new('GeometryNodeInputPosition', -2200, -650)
    dc = b.new('ShaderNodeVectorMath', -1900, -500, operation='DISTANCE'); b.link(p0.outputs[0], dc.inputs[0]); b.link(co.outputs['Location'], dc.inputs[1])
    fmn = b.new('ShaderNodeMath', -1900, -350, operation='MULTIPLY'); fmn.inputs[1].default_value = 0.75; b.link(gi.outputs['Max Distance'], fmn.inputs[0])
    fo = b.new('ShaderNodeMapRange', -1750, -500); b.link(fmn.outputs[0], fo.inputs['From Min']); b.link(gi.outputs['Max Distance'], fo.inputs['From Max'])
    fo.inputs['To Min'].default_value = 1; fo.inputs['To Max'].default_value = 0; b.link(sock(dc.outputs, 'Value'), fo.inputs['Value'])
    # frustum: only in front of the active camera (cos of angle to camera forward)
    fwd = b.new('FunctionNodeRotateVector', -1900, -800); fwd.inputs['Vector'].default_value = (0, 0, -1); b.link(co.outputs['Rotation'], fwd.inputs['Rotation'])
    dv = b.new('ShaderNodeVectorMath', -1900, -950, operation='SUBTRACT'); b.link(p0.outputs[0], dv.inputs[0]); b.link(co.outputs['Location'], dv.inputs[1])
    dvn = b.new('ShaderNodeVectorMath', -1750, -950, operation='NORMALIZE'); b.link(dv.outputs[0], dvn.inputs[0])
    fd = b.new('ShaderNodeVectorMath', -1600, -850, operation='DOT_PRODUCT'); b.link(fwd.outputs[0], fd.inputs[0]); b.link(dvn.outputs[0], fd.inputs[1])
    fc2 = b.new('ShaderNodeMath', -1600, -1000, operation='ADD'); fc2.inputs[1].default_value = 0.08; b.link(gi.outputs['Frustum Cos'], fc2.inputs[0])
    fr = b.new('ShaderNodeMapRange', -1450, -850); b.link(sock(fd.outputs, 'Value'), fr.inputs['Value']); b.link(gi.outputs['Frustum Cos'], fr.inputs['From Min']); b.link(fc2.outputs[0], fr.inputs['From Max'])
    fm0 = b.new('ShaderNodeMath', -1600, -300, operation='MULTIPLY'); b.link(sock(na.outputs, 'Attribute'), fm0.inputs[0]); b.link(fo.outputs['Result'], fm0.inputs[1])
    fm = b.new('ShaderNodeMath', -1450, -300, operation='MULTIPLY'); b.link(fm0.outputs[0], fm.inputs[0]); b.link(fr.outputs['Result'], fm.inputs[1])
    dist = b.new('GeometryNodeDistributePointsOnFaces', -1400, 0, distribute_method='POISSON')
    b.link(gi.outputs['Geometry'], dist.inputs['Mesh']); b.link(gi.outputs['Distance Min'], dist.inputs['Distance Min'])
    b.link(gi.outputs['Density'], dist.inputs['Density Max']); b.link(fm.outputs[0], dist.inputs['Density Factor']); b.link(gi.outputs['Seed'], dist.inputs['Seed'])
    rv = b.new('FunctionNodeRandomValue', -1400, -300, data_type='FLOAT_VECTOR'); b.link(gi.outputs['Seed'], sock(rv.inputs, 'Seed'))
    s_n = b.new('GeometryNodeStoreNamedAttribute', -1150, 0, data_type='FLOAT_VECTOR', domain='POINT'); s_n.inputs['Name'].default_value = 'normal'
    b.link(dist.outputs['Points'], s_n.inputs['Geometry']); b.link(dist.outputs['Normal'], sock(s_n.inputs, 'Value', 'VECTOR'))
    s_r = b.new('GeometryNodeStoreNamedAttribute', -950, 0, data_type='FLOAT_VECTOR', domain='POINT'); s_r.inputs['Name'].default_value = 'random'
    b.link(s_n.outputs[0], s_r.inputs['Geometry']); b.link(sock(rv.outputs, 'Value', 'VECTOR'), sock(s_r.inputs, 'Value', 'VECTOR'))
    # far cards grow a little so the distant field still reads as grass, not bare ground
    dsc = b.new('ShaderNodeMath', -1100, -150, operation='MULTIPLY_ADD'); b.link(sock(dc.outputs, 'Value'), dsc.inputs[0]); b.link(gi.outputs['Far Scale'], dsc.inputs[1]); dsc.inputs[2].default_value = 1.0
    s_d = b.new('GeometryNodeStoreNamedAttribute', -800, 0, data_type='FLOAT', domain='POINT'); s_d.inputs['Name'].default_value = 'dscale'
    b.link(s_r.outputs[0], s_d.inputs['Geometry']); b.link(dsc.outputs[0], sock(s_d.inputs, 'Value', 'VALUE'))
    b.frame('1 GRASS GENERATOR — Poisson x mask x camera distance; capture ground normal + random per card',
            [na, cam, co, p0, dc, fo, fm, dist, rv, s_n, s_r], (0.25, 0.35, 0.25))

    # ---------------- 2 HAIR CURVE per point (6 control pts in the original, resampled to 4 before meshing)
    line = b.new('GeometryNodeCurvePrimitiveLine', -950, -350); line.inputs['End'].default_value = (0, 0, 1)
    rs = b.new('GeometryNodeResampleCurve', -780, -350); rs.inputs['Count'].default_value = 4; b.link(line.outputs[0], rs.inputs['Curve'])
    lean = b.new('FunctionNodeRandomValue', -950, -550, data_type='FLOAT_VECTOR'); b.link(gi.outputs['Seed'], sock(lean.inputs, 'Seed'))
    sock(lean.inputs, 'Min', 'VECTOR').default_value = (-0.18, -0.18, 0); sock(lean.inputs, 'Max', 'VECTOR').default_value = (0.18, 0.18, 6.283)
    e2r = b.new('FunctionNodeEulerToRotation', -780, -550); b.link(sock(lean.outputs, 'Value', 'VECTOR'), e2r.inputs[0])
    lr = b.new('FunctionNodeRandomValue', -950, -750, data_type='FLOAT'); b.link(gi.outputs['Seed'], sock(lr.inputs, 'Seed'))
    l1 = b.new('ShaderNodeMath', -1100, -800, operation='SUBTRACT'); l1.inputs[0].default_value = 1; b.link(gi.outputs['Length Random'], l1.inputs[1])
    b.link(l1.outputs[0], sock(lr.inputs, 'Min', 'VALUE'))
    lm = b.new('ShaderNodeMath', -780, -750, operation='MULTIPLY'); b.link(sock(lr.outputs, 'Value', 'VALUE'), lm.inputs[0]); b.link(gi.outputs['Length'], lm.inputs[1])
    iop = b.new('GeometryNodeInstanceOnPoints', -600, 0)
    b.link(s_d.outputs[0], iop.inputs['Points']); b.link(rs.outputs[0], iop.inputs['Instance']); b.link(e2r.outputs[0], iop.inputs['Rotation'])
    dsa = b.new('GeometryNodeInputNamedAttribute', -950, -900, data_type='FLOAT'); dsa.inputs['Name'].default_value = 'dscale'
    lm2 = b.new('ShaderNodeMath', -700, -800, operation='MULTIPLY'); b.link(lm.outputs[0], lm2.inputs[0]); b.link(sock(dsa.outputs, 'Attribute'), lm2.inputs[1])
    b.link(lm2.outputs[0], iop.inputs['Scale'])
    real = b.new('GeometryNodeRealizeInstances', -420, 0); b.link(iop.outputs[0], real.inputs[0])
    b.frame('2 HAIR CURVES (4 control points, random lean + length)', [line, rs, lean, e2r, lr, l1, lm, iop, real], (0.3, 0.3, 0.4))

    # ---------------- 3 CURVE ROOT helper + WIND GENERATOR
    cop = b.new('GeometryNodeCurveOfPoint', -420, -300)
    poc = b.new('GeometryNodePointsOfCurve', -250, -300); b.link(cop.outputs['Curve Index'], poc.inputs['Curve Index'])
    pos = b.new('GeometryNodeInputPosition', -420, -450)
    root = b.new('GeometryNodeFieldAtIndex', -80, -350, data_type='FLOAT_VECTOR', domain='POINT')
    b.link(poc.outputs['Point Index'], root.inputs['Index']); b.link(pos.outputs[0], sock(root.inputs, 'Value', 'VECTOR'))
    ROOT = sock(root.outputs, 'Value', 'VECTOR')
    sp = b.new('GeometryNodeSplineParameter', -80, -150)
    tm = b.new('GeometryNodeInputSceneTime', -250, -650)
    ts = b.new('ShaderNodeMath', -80, -650, operation='MULTIPLY'); b.link(tm.outputs['Seconds'], ts.inputs[0]); b.link(gi.outputs['Wind Speed'], ts.inputs[1])
    tsn = b.new('ShaderNodeMath', 60, -650, operation='MULTIPLY'); tsn.inputs[1].default_value = -1; b.link(ts.outputs[0], tsn.inputs[0])
    tv = b.new('ShaderNodeCombineXYZ', 200, -650); b.link(tsn.outputs[0], tv.inputs['X'])
    wp = b.new('ShaderNodeVectorMath', 350, -500, operation='ADD'); b.link(ROOT, wp.inputs[0]); b.link(tv.outputs[0], wp.inputs[1])
    wn = b.new('ShaderNodeTexNoise', 500, -500); wn.inputs['Detail'].default_value = 1
    b.link(wp.outputs[0], wn.inputs['Vector']); b.link(gi.outputs['Wind Noise Scale'], wn.inputs['Scale'])
    wf = b.new('ShaderNodeMapRange', 650, -500); wf.inputs['From Min'].default_value = 0.3; wf.inputs['From Max'].default_value = 0.7
    b.link(wn.outputs['Factor'], wf.inputs['Value'])
    WIND = wf.outputs['Result']                                                       # Wind Factor 0..1
    ws = b.new('ShaderNodeMath', 800, -500, operation='MULTIPLY'); b.link(WIND, ws.inputs[0]); b.link(gi.outputs['Wind Strength'], ws.inputs[1])
    # direction = wind dir (XY, rotated by Wind Direction) mixed with per-clump noise colour by Randomness
    dcos = b.new('ShaderNodeMath', 500, -800, operation='COSINE'); b.link(gi.outputs['Wind Direction'], dcos.inputs[0])
    dsin = b.new('ShaderNodeMath', 500, -900, operation='SINE'); b.link(gi.outputs['Wind Direction'], dsin.inputs[0])
    wdir = b.new('ShaderNodeCombineXYZ', 650, -850); b.link(dcos.outputs[0], wdir.inputs['X']); b.link(dsin.outputs[0], wdir.inputs['Y'])
    nc = b.new('ShaderNodeVectorMath', 650, -1050, operation='MULTIPLY_ADD'); nc.inputs[1].default_value = (2, 2, 0); nc.inputs[2].default_value = (-1, -1, 0)
    b.link(wn.outputs['Color'], nc.inputs[0])
    dmx = b.new('ShaderNodeMix', 800, -900, data_type='VECTOR'); b.link(gi.outputs['Randomness'], sock(dmx.inputs, 'Factor', 'VALUE'))
    b.link(wdir.outputs[0], sock(dmx.inputs, 'A', 'VECTOR')); b.link(nc.outputs[0], sock(dmx.inputs, 'B', 'VECTOR'))
    # bend: tip offset ~ t^2 * strength * blade length (root pinned, compounding toward the tip) + droop
    t2 = b.new('ShaderNodeMath', 100, -150, operation='POWER'); t2.inputs[1].default_value = 2.0; b.link(sp.outputs['Factor'], t2.inputs[0])
    ln = b.new('GeometryNodeSplineLength', 100, -250)
    a1 = b.new('ShaderNodeMath', 950, -300, operation='MULTIPLY'); b.link(t2.outputs[0], a1.inputs[0]); b.link(ws.outputs[0], a1.inputs[1])
    a2 = b.new('ShaderNodeMath', 1100, -300, operation='MULTIPLY'); b.link(a1.outputs[0], a2.inputs[0]); b.link(ln.outputs['Length'], a2.inputs[1])
    a3 = b.new('ShaderNodeMath', 1250, -300, operation='MULTIPLY'); a3.inputs[1].default_value = 0.55; b.link(a2.outputs[0], a3.inputs[0])
    off = b.new('ShaderNodeVectorMath', 1250, -600, operation='SCALE'); b.link(sock(dmx.outputs, 'Result', 'VECTOR'), off.inputs[0]); b.link(a3.outputs[0], off.inputs['Scale'])
    dz = b.new('ShaderNodeCombineXYZ', 1250, -800); b.link(a3.outputs[0], dz.inputs['Z'])
    dzs = b.new('ShaderNodeVectorMath', 1400, -800, operation='SCALE'); dzs.inputs['Scale'].default_value = -0.4; b.link(dz.outputs[0], dzs.inputs[0])
    tot = b.new('ShaderNodeVectorMath', 1550, -600, operation='ADD'); b.link(off.outputs[0], tot.inputs[0]); b.link(dzs.outputs[0], tot.inputs[1])
    setp = b.new('GeometryNodeSetPosition', 1700, 0); b.link(real.outputs[0], setp.inputs['Geometry']); b.link(tot.outputs[0], setp.inputs['Offset'])
    s_w = b.new('GeometryNodeStoreNamedAttribute', 1850, 0, data_type='FLOAT', domain='POINT'); s_w.inputs['Name'].default_value = 'wind'
    b.link(setp.outputs[0], s_w.inputs['Geometry']); b.link(WIND, sock(s_w.inputs, 'Value', 'VALUE'))
    b.frame('3 WIND GENERATOR — noise at ROOT drifting with time, root pinned, tip bends most',
            [cop, poc, pos, root, sp, tm, ts, tsn, tv, wp, wn, wf, ws, dcos, dsin, wdir, nc, dmx, t2, ln, a1, a2, a3, off, dz, dzs, tot, setp, s_w], (0.4, 0.32, 0.25))

    # ---------------- 4 ALIGN TILT TO CAMERA (direction from the ROOT) + ribbon + UVMap
    cam2 = b.new('GeometryNodeInputActiveCamera', 1850, -400)
    co2 = b.new('GeometryNodeObjectInfo', 2000, -400, transform_space='RELATIVE'); b.link(cam2.outputs[0], co2.inputs['Object'])
    root2 = b.new('GeometryNodeFieldAtIndex', 2000, -600, data_type='FLOAT_VECTOR', domain='POINT')
    pos2 = b.new('GeometryNodeInputPosition', 1850, -650)
    b.link(poc.outputs['Point Index'], root2.inputs['Index']); b.link(pos2.outputs[0], sock(root2.inputs, 'Value', 'VECTOR'))
    tc = b.new('ShaderNodeVectorMath', 2150, -500, operation='SUBTRACT'); b.link(co2.outputs['Location'], tc.inputs[0]); b.link(sock(root2.outputs, 'Value', 'VECTOR'), tc.inputs[1])
    tcn = b.new('ShaderNodeVectorMath', 2300, -500, operation='NORMALIZE'); b.link(tc.outputs[0], tcn.inputs[0])
    nrm = b.new('GeometryNodeInputNormal', 2150, -750); tan = b.new('GeometryNodeInputTangent', 2150, -850)
    crs = b.new('ShaderNodeVectorMath', 2300, -800, operation='CROSS_PRODUCT'); b.link(nrm.outputs[0], crs.inputs[0]); b.link(tan.outputs[0], crs.inputs[1])
    d1 = b.new('ShaderNodeVectorMath', 2450, -600, operation='DOT_PRODUCT'); b.link(nrm.outputs[0], d1.inputs[0]); b.link(tcn.outputs[0], d1.inputs[1])
    d2 = b.new('ShaderNodeVectorMath', 2450, -800, operation='DOT_PRODUCT'); b.link(crs.outputs[0], d2.inputs[0]); b.link(tcn.outputs[0], d2.inputs[1])
    at = b.new('ShaderNodeMath', 2600, -700, operation='ARCTAN2'); b.link(sock(d1.outputs, 'Value'), at.inputs[0]); b.link(sock(d2.outputs, 'Value'), at.inputs[1])
    stilt = b.new('GeometryNodeSetCurveTilt', 2600, 0); b.link(s_w.outputs[0], stilt.inputs['Curve']); b.link(at.outputs[0], stilt.inputs['Tilt'])
    srad = b.new('GeometryNodeSetCurveRadius', 2750, 0); b.link(stilt.outputs[0], srad.inputs['Curve'])
    dsa2 = b.new('GeometryNodeInputNamedAttribute', 2600, 150, data_type='FLOAT'); dsa2.inputs['Name'].default_value = 'dscale'
    cw = b.new('ShaderNodeMath', 2750, 150, operation='MULTIPLY'); b.link(gi.outputs['Card Width'], cw.inputs[0]); b.link(sock(dsa2.outputs, 'Attribute'), cw.inputs[1])
    b.link(cw.outputs[0], srad.inputs['Radius'])
    # UV: spline factor (along) on the curve, profile factor (across) on the profile -> both survive Curve to Mesh
    s_v = b.new('GeometryNodeStoreNamedAttribute', 2900, 0, data_type='FLOAT', domain='POINT'); s_v.inputs['Name'].default_value = 'uvy'
    b.link(srad.outputs[0], s_v.inputs['Geometry']); b.link(sp.outputs['Factor'], sock(s_v.inputs, 'Value', 'VALUE'))
    prof = b.new('GeometryNodeCurvePrimitiveLine', 2750, 300)
    prof.inputs['Start'].default_value = (-0.5, 0, 0); prof.inputs['End'].default_value = (0.5, 0, 0)
    psp = b.new('GeometryNodeSplineParameter', 2750, 450)
    s_u = b.new('GeometryNodeStoreNamedAttribute', 2900, 300, data_type='FLOAT', domain='POINT'); s_u.inputs['Name'].default_value = 'uvx'
    b.link(prof.outputs[0], s_u.inputs['Geometry']); b.link(psp.outputs['Factor'], sock(s_u.inputs, 'Value', 'VALUE'))
    c2m = b.new('GeometryNodeCurveToMesh', 3050, 0); b.link(s_v.outputs[0], c2m.inputs['Curve']); b.link(s_u.outputs[0], c2m.inputs['Profile Curve'])
    rad = b.new('GeometryNodeInputRadius', 2900, -150)
    if 'Scale' in c2m.inputs: b.link(rad.outputs[0], c2m.inputs['Scale'])       # Blender 5.x: radius is an explicit field
    ux = b.new('GeometryNodeInputNamedAttribute', 3050, -250, data_type='FLOAT'); ux.inputs['Name'].default_value = 'uvx'
    uy = b.new('GeometryNodeInputNamedAttribute', 3050, -400, data_type='FLOAT'); uy.inputs['Name'].default_value = 'uvy'
    cuv = b.new('ShaderNodeCombineXYZ', 3200, -300); b.link(sock(ux.outputs, 'Attribute'), cuv.inputs['X']); b.link(sock(uy.outputs, 'Attribute'), cuv.inputs['Y'])
    s_uv = b.new('GeometryNodeStoreNamedAttribute', 3350, 0, data_type='FLOAT2', domain='CORNER'); s_uv.inputs['Name'].default_value = 'UVMap'
    b.link(c2m.outputs[0], s_uv.inputs['Geometry']); b.link(cuv.outputs[0], sock(s_uv.inputs, 'Value', 'VECTOR'))
    smat = b.new('GeometryNodeSetMaterial', 3550, 0); b.link(s_uv.outputs[0], smat.inputs['Geometry']); b.link(gi.outputs['Material'], smat.inputs['Material'])
    b.frame('4 ALIGN TILT TO CAMERA (camera dir at ROOT) + flat profile -0.5..0.5 + UVMap',
            [cam2, co2, root2, pos2, tc, tcn, nrm, tan, crs, d1, d2, at, stilt, srad, s_v, prof, psp, s_u, c2m, rad, ux, uy, cuv, s_uv, smat], (0.3, 0.3, 0.45))
    b.link(smat.outputs[0], go.inputs[0])
    return ng

# =====================================================================================  materials
def _toon_shade(b, col, normal_socket, shadow_col_socket, x, y):
    """Diffuse(normal) -> Shader to RGB -> 1-x -> Mix MULTIPLY with the shadow colour (never black)."""
    tl = b.new('ShaderNodeGroup', x, y - 200); tl.node_tree = bpy.data.node_groups['NPR_ToonLight']
    if normal_socket is not None: b.link(normal_socket, tl.inputs[0])
    st = b.new('ShaderNodeMapRange', x + 160, y - 200, interpolation_type='SMOOTHSTEP')
    st.inputs['From Min'].default_value = 0.06; st.inputs['From Max'].default_value = 0.2
    st.inputs['To Min'].default_value = 1.0; st.inputs['To Max'].default_value = 0.0          # = 1 - lit
    b.link(tl.outputs[0], st.inputs['Value'])
    mm = b.new('ShaderNodeMix', x + 330, y, data_type='RGBA', blend_type='MULTIPLY', label='shadow = multiply #96A195')
    b.link(st.outputs['Result'], sock(mm.inputs, 'Factor', 'VALUE'))
    b.link(col, sock(mm.inputs, 'A', 'RGBA')); b.link(shadow_col_socket, sock(mm.inputs, 'B', 'RGBA'))
    return sock(mm.outputs, 'Result', 'RGBA')

def _math(b, op, a, c=None, x=0, y=0, v1=None):
    n = b.new('ShaderNodeMath', x, y, operation=op)
    (b.link(a, n.inputs[0]) if not isinstance(a, (int, float)) else setattr(n.inputs[0], 'default_value', a))
    if c is not None:
        (b.link(c, n.inputs[1]) if not isinstance(c, (int, float)) else setattr(n.inputs[1], 'default_value', c))
    return n.outputs[0]

def _cell_uv(b, u, v, rx, cols, rows, x, y):
    """Collage Selector: random.x -> cell index -> atlas UV."""
    idx = _math(b, 'FLOOR', _math(b, 'MULTIPLY', rx, cols * rows - 0.001, x=x, y=y), x=x + 140, y=y)
    col = _math(b, 'MODULO', idx, cols, x=x + 280, y=y + 40)
    row = _math(b, 'FLOOR', _math(b, 'DIVIDE', idx, cols, x=x + 280, y=y - 60), x=x + 420, y=y - 60)
    uu = _math(b, 'DIVIDE', _math(b, 'ADD', u, col, x=x + 560, y=y + 40), cols, x=x + 700, y=y + 40)
    vv = _math(b, 'DIVIDE', _math(b, 'ADD', v, row, x=x + 560, y=y - 60), rows, x=x + 700, y=y - 60)
    c = b.new('ShaderNodeCombineXYZ', x + 840, y); b.link(uu, c.inputs['X']); b.link(vv, c.inputs['Y'])
    return c.outputs[0]

def mat_grass(name, atlas_grass, atlas_tall, atlas_flower, grids=None, v_remap=(0.0, 1.0), soft_alpha=False):
    m = L.mat_new(name); m.use_transparent_shadow = True
    b = NB(m.node_tree)
    uv = b.new('ShaderNodeUVMap', -2600, 600, uv_map='UVMap'); su = b.new('ShaderNodeSeparateXYZ', -2450, 600); b.link(uv.outputs['UV'], su.inputs[0])
    ra = b.new('ShaderNodeAttribute', -2600, 200, attribute_name='random'); sr = b.new('ShaderNodeSeparateXYZ', -2450, 200)
    b.link(sock(ra.outputs, 'Vector'), sr.inputs[0]); RX, RY, RZ = sr.outputs['X'], sr.outputs['Y'], sr.outputs['Z']
    na = b.new('ShaderNodeAttribute', -2600, -300, attribute_name='normal')
    wa = b.new('ShaderNodeAttribute', -2600, -500, attribute_name='wind')
    # flip X when random.z > .5
    flip = _math(b, 'GREATER_THAN', RZ, 0.5, x=-2300, y=500)
    inv = _math(b, 'SUBTRACT', 1.0, su.outputs['X'], x=-2300, y=650)
    fu = b.new('ShaderNodeMix', -2150, 600); b.link(flip, sock(fu.inputs, 'Factor', 'VALUE'))
    b.link(su.outputs['X'], sock(fu.inputs, 'A', 'VALUE')); b.link(inv, sock(fu.inputs, 'B', 'VALUE'))
    U, V = sock(fu.outputs, 'Result', 'VALUE'), su.outputs['Y']
    grids = grids or {'grass': (3, 3), 'tall': (4, 4), 'flower': (3, 3)}
    if v_remap != (0.0, 1.0):    # crop the empty strip under painted tufts (course atlas): v' = v0 + v*(v1-v0)
        V = _math(b, 'MULTIPLY_ADD', V, v_remap[1] - v_remap[0], x=-2300, y=800); V.node.inputs[2].default_value = v_remap[0]
    VG = V
    tex = {}
    for k, (img, yy) in {'grass': (atlas_grass, 900), 'tall': (atlas_tall, 500), 'flower': (atlas_flower, 100)}.items():
        cr = grids[k]; V = VG if k != 'flower' else su.outputs['Y']
        cuv = _cell_uv(b, U, V, RX, cr[0], cr[1], -2000, yy)
        t = b.new('ShaderNodeTexImage', -1050, yy, image=img, extension='EXTEND'); b.link(cuv, t.inputs['Vector'])
        sp = b.new('ShaderNodeSeparateColor', -800, yy); b.link(t.outputs['Color'], sp.inputs[0])
        tex[k] = (sp.outputs['Red'], sp.outputs['Green'], t.outputs['Alpha'])
    is_fl = _math(b, 'GREATER_THAN', RZ, FLOWER_T, x=-800, y=-100)
    is_tall = _math(b, 'MULTIPLY', _math(b, 'GREATER_THAN', RY, 0.9, x=-950, y=-200), _math(b, 'SUBTRACT', 1.0, is_fl, x=-950, y=-300), x=-800, y=-250)
    def pick(i, x, y):
        a = b.new('ShaderNodeMix', x, y); b.link(is_tall, sock(a.inputs, 'Factor', 'VALUE'))
        b.link(tex['grass'][i], sock(a.inputs, 'A', 'VALUE')); b.link(tex['tall'][i], sock(a.inputs, 'B', 'VALUE'))
        c = b.new('ShaderNodeMix', x + 160, y); b.link(is_fl, sock(c.inputs, 'Factor', 'VALUE'))
        b.link(sock(a.outputs, 'Result', 'VALUE'), sock(c.inputs, 'A', 'VALUE')); b.link(tex['flower'][i], sock(c.inputs, 'B', 'VALUE'))
        return sock(c.outputs, 'Result', 'VALUE')
    TR, TG, TA = pick(0, -620, 700), pick(1, -620, 450), pick(2, -620, 200)
    # base colour: shared Grass Color ; HSV hue <- random.y, value <- random.z x painted value
    gc = b.new('ShaderNodeGroup', -620, -100); gc.node_tree = bpy.data.node_groups['Grass Color']
    hue = _math(b, 'MULTIPLY_ADD', RY, 0.05, x=-450, y=-300); hue.node.inputs[2].default_value = 0.475
    vz = _math(b, 'MULTIPLY_ADD', RZ, 0.3, x=-450, y=-420); vz.node.inputs[2].default_value = 0.82      # value <- random.z
    vt = _math(b, 'MULTIPLY_ADD', TR, 0.55, x=-450, y=-540); vt.node.inputs[2].default_value = 0.62      # painted strokes
    val = _math(b, 'MULTIPLY', vz, vt, x=-300, y=-450)
    hsv = b.new('ShaderNodeHueSaturation', -150, -150); b.link(gc.outputs['Color'], hsv.inputs['Color'])
    b.link(hue, hsv.inputs['Hue']); b.link(val, hsv.inputs['Value'])
    # gust tint
    gf = b.new('ShaderNodeMapRange', -300, -650); gf.inputs['From Min'].default_value = 0.5; gf.inputs['From Max'].default_value = 0.91
    gf.inputs['To Max'].default_value = 0.75; b.link(sock(wa.outputs, 'Factor'), gf.inputs['Value'])
    gm = b.new('ShaderNodeMix', 0, -150, data_type='RGBA'); b.link(gf.outputs['Result'], sock(gm.inputs, 'Factor', 'VALUE'))
    b.link(hsv.outputs[0], sock(gm.inputs, 'A', 'RGBA')); sock(gm.inputs, 'B', 'RGBA').default_value = hexlin(GUST)
    GRASS = sock(gm.outputs, 'Result', 'RGBA')
    # flower colours: constant ramp on class (stem = grass colour, centre, petal)
    c1 = b.new('ShaderNodeMix', 150, 100, data_type='RGBA'); b.link(_math(b, 'GREATER_THAN', TG, 0.25, x=0, y=250), sock(c1.inputs, 'Factor', 'VALUE'))
    b.link(GRASS, sock(c1.inputs, 'A', 'RGBA')); sock(c1.inputs, 'B', 'RGBA').default_value = hexlin(CENTER)
    c2 = b.new('ShaderNodeMix', 300, 100, data_type='RGBA'); b.link(_math(b, 'GREATER_THAN', TG, 0.75, x=150, y=300), sock(c2.inputs, 'Factor', 'VALUE'))
    b.link(sock(c1.outputs, 'Result', 'RGBA'), sock(c2.inputs, 'A', 'RGBA')); sock(c2.inputs, 'B', 'RGBA').default_value = hexlin(PETAL)
    sc = b.new('ShaderNodeMix', 300, -300, data_type='RGBA'); b.link(_math(b, 'GREATER_THAN', TG, 0.25, x=150, y=-450), sock(sc.inputs, 'Factor', 'VALUE'))
    sock(sc.inputs, 'A', 'RGBA').default_value = hexlin(SHADOW); sock(sc.inputs, 'B', 'RGBA').default_value = hexlin(SHADOW_FLOWER)
    lit = _toon_shade(b, sock(c2.outputs, 'Result', 'RGBA'), sock(na.outputs, 'Vector'), sock(sc.outputs, 'Result', 'RGBA'), 450, 0)
    col = L.fog_node(b, lit, 900, 0)
    em = b.new('ShaderNodeEmission', 1050, 0); b.link(col, em.inputs['Color'])
    tr = b.new('ShaderNodeBsdfTransparent', 1050, -150)
    lp = b.new('ShaderNodeLightPath', 900, 400)
    if soft_alpha:   # course method: painted alpha drives the mix (soft brush edges), lightly crushed
        am = b.new('ShaderNodeMapRange', 750, 200); am.inputs['From Min'].default_value = 0.2; am.inputs['From Max'].default_value = 0.6
        b.link(TA, am.inputs['Value']); ain = am.outputs['Result']
    else:
        ain = _math(b, 'GREATER_THAN', TA, 0.5, x=900, y=200)
    fac = _math(b, 'MULTIPLY', ain, lp.outputs['Is Camera Ray'], x=1050, y=250)
    mx = b.new('ShaderNodeMixShader', 1200, 0); b.link(fac, mx.inputs[0]); b.link(tr.outputs[0], mx.inputs[1]); b.link(em.outputs[0], mx.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 1400, 0); b.link(mx.outputs[0], o.inputs['Surface'])
    return m

def mat_ground(name='NPR_Ground_V2', mat=None, path_attr='path'):
    """Ground = same Grass Color + same shadow multiply -> grass and ground read as one surface."""
    m = mat or L.mat_new(name)
    if mat: m.node_tree.nodes.clear()
    b = NB(m.node_tree)
    gc = b.new('ShaderNodeGroup', -800, 200); gc.node_tree = bpy.data.node_groups['Grass Color']
    at = b.new('ShaderNodeAttribute', -1000, -150, attribute_name=path_attr)
    geo = b.new('ShaderNodeNewGeometry', -1200, -350)
    nz = b.new('ShaderNodeTexNoise', -1000, -350); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 2
    b.link(geo.outputs['Position'], nz.inputs['Vector'])
    pm = b.new('ShaderNodeMath', -800, -200, operation='MULTIPLY_ADD'); pm.inputs[1].default_value = 0.7
    b.link(nz.outputs['Factor'], pm.inputs[0]); b.link(sock(at.outputs, 'Factor'), pm.inputs[2])
    st = b.new('ShaderNodeMapRange', -620, -200, interpolation_type='SMOOTHSTEP'); st.inputs['From Min'].default_value = 0.72; st.inputs['From Max'].default_value = 0.86
    b.link(pm.outputs[0], st.inputs['Value'])
    dn = b.new('ShaderNodeMix', -620, -420, data_type='RGBA'); b.link(nz.outputs['Factor'], sock(dn.inputs, 'Factor', 'VALUE'))
    sock(dn.inputs, 'A', 'RGBA').default_value = hexlin('#B08A5E'); sock(dn.inputs, 'B', 'RGBA').default_value = hexlin('#D9BE8C')
    dirt = b.new('ShaderNodeMix', -450, 0, data_type='RGBA'); b.link(st.outputs['Result'], sock(dirt.inputs, 'Factor', 'VALUE'))
    b.link(gc.outputs['Color'], sock(dirt.inputs, 'A', 'RGBA')); b.link(sock(dn.outputs, 'Result', 'RGBA'), sock(dirt.inputs, 'B', 'RGBA'))
    shc = b.new('ShaderNodeRGB', -450, -300); shc.outputs[0].default_value = hexlin(SHADOW)
    lit = _toon_shade(b, sock(dirt.outputs, 'Result', 'RGBA'), None, shc.outputs[0], -300, 0)
    col = L.fog_node(b, lit, 150, 0)
    em = b.new('ShaderNodeEmission', 300, 0); b.link(col, em.inputs['Color'])
    o = b.new('ShaderNodeOutputMaterial', 480, 0); b.link(em.outputs[0], o.inputs['Surface'])
    return m

def setup(tex_dir, scale=0.19):
    """Create groups + painted atlases + materials. Needs npr_lib.build_all_groups() first (ToonLight, Fog)."""
    ng_grass_color(scale); ng_surface_deform()
    f = paint_atlas(os.path.join(tex_dir, 'T_GrassV2_Atlas_Flowers.png'), 'flower', 3, 3, (320, 560), seed=13)
    if COURSE_GRASS and os.path.exists(COURSE_GRASS):
        # Tawan ch.8 method: one painted 3x3 grass collage, random cell per card, alpha as factor
        img = bpy.data.images.load(COURSE_GRASS, check_existing=True); img.colorspace_settings.name = 'Non-Color'
        return (mat_grass('NPR_GrassV2', img, img, f, grids={'grass': (3, 3), 'tall': (3, 3), 'flower': (3, 3)},
                          v_remap=(0.1, 1.0), soft_alpha=True), mat_ground('NPR_Ground_V2'))
    if ATLAS_STYLE == 'wisp':
        g = paint_atlas(os.path.join(tex_dir, 'T_GrassV2_Atlas_Wisp.png'), 'wisp', 3, 3, (320, 560), seed=21)
        t = paint_atlas(os.path.join(tex_dir, 'T_GrassV2_Atlas_WispTall.png'), 'wisp_tall', 4, 4, (200, 560), seed=22)
    else:
        g = paint_atlas(os.path.join(tex_dir, 'T_GrassV2_Atlas_Tufts.png'), 'grass', 3, 3, (320, 560), seed=11)
        t = paint_atlas(os.path.join(tex_dir, 'T_GrassV2_Atlas_Tall.png'), 'tall', 4, 4, (200, 560), seed=12)
    return mat_grass('NPR_GrassV2', g, t, f), mat_ground('NPR_Ground_V2')
