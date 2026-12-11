"""DAY 02 - 'Watermill bakery by the stream' hero building, modeled in code (Claude-modeled kit).

Tripo is blocked (401, see NPR_AI_STUDIO/TRIPO_TASKS.md) -> the hero asset is built here as a modular kit:
stone plinth, plaster ground floor, jettied timber-framed upper floor, sagging tile roof with flared eaves,
front cross gable, brick chimney + bread oven, arched door, shop window + awning, overshot water wheel + flume,
story props (flour sacks, bread sign, wisteria, cat). Object space: ground z=0, front faces -Y, stream on +X side.
Every part gets an inverted-hull outline (add_outline) and painterly materials (house_plus.painterly).
"""
import math, random, os, sys
import bpy, bmesh
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'DAY_01_COMPOSITION', '05_blender'))
import house_plus as HP

L = None; COLL = None; ROOT = None; M = {}
DETAIL = 1          # 2 = v002 (lathe flour sacks, fine wisteria racemes, falling-water ribbon + splash), see props_v2()
OUTLINE_PARTS = []
rng = random.Random(202)


# ------------------------------------------------------------------ helpers
def box(name, c, s, mat, bevel=0.03, rot=(0, 0, 0)):
    ob = HP.prim('cube', name, c, s, rot, mats=[mat], coll=COLL, parent=ROOT, bevel=bevel, size=1)
    OUTLINE_PARTS.append(ob); return ob

def cyl(name, c, r, depth, mat, rot=(0, 0, 0), verts=12, mats2=None, bevel=0.0):
    ob = HP.prim('cylinder', name, c, (r, r, depth), rot, mats=[mat] + (mats2 or []), coll=COLL, parent=ROOT,
                 vertices=verts, radius=1, depth=1, bevel=bevel)
    if mats2: HP.cap_material(ob)
    OUTLINE_PARTS.append(ob); return ob

def mesh_obj(name, verts, faces, mat, smooth=False, outline=True):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    if smooth: me.shade_smooth()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me); COLL.objects.link(ob); ob.parent = ROOT
    if outline: OUTLINE_PARTS.append(ob)
    return ob

def grid_surface(name, nu, nv, fn, mat, thick=0.2):
    """parametric sheet (u,v in 0..1) -> mesh + solidify; fn(u,v) -> (x,y,z)."""
    vs = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    fs = [(j * (nu + 1) + i, j * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i + 1, (j + 1) * (nu + 1) + i) for j in range(nv) for i in range(nu)]
    ob = mesh_obj(name, vs, fs, mat, smooth=True)
    sd = ob.modifiers.new('Thickness', 'SOLIDIFY'); sd.thickness = thick; sd.offset = -1.0; sd.use_even_offset = True
    return ob

def half_ring(ob):
    """keep the upper half of a torus that was rotated 90 deg about X (local +Y = world up) -> stone arch."""
    bm = bmesh.new(); bm.from_mesh(ob.data)
    kill = [v for v in bm.verts if v.co.y < -0.02]
    bmesh.ops.delete(bm, geom=kill, context='VERTS'); bm.to_mesh(ob.data); bm.free()

def add_outline(ob, thick=0.035):
    """inverted hull: solidify outward with flipped normals, outline material with backface culling."""
    if ob.type != 'MESH' or ob.data.users > 1: return
    ob.data.materials.append(M['outline'])
    sd = ob.modifiers.new('Outline', 'SOLIDIFY'); sd.thickness = thick; sd.offset = 1.0
    sd.use_flip_normals = True; sd.use_rim = False; sd.material_offset = len(ob.data.materials) - 1
    sd.use_even_offset = False


# ------------------------------------------------------------------ materials
def mat_glass():
    """painted window: warm interior glow, darker at the bottom (shelf shadow), two diagonal shine streaks (anime glass)."""
    m = L.mat_new('NPR_Mill_Glass'); b = L.NB(m.node_tree)
    tc = b.new('ShaderNodeTexCoord', -1000, 0); sp = b.new('ShaderNodeSeparateXYZ', -820, 0); b.link(tc.outputs['Generated'], sp.inputs[0])
    cr = b.new('ShaderNodeValToRGB', -620, 100); e = cr.color_ramp.elements
    e[0].position = 0.0; e[0].color = L.hexlin('#C9783A'); e[1].position = 0.85; e[1].color = L.hexlin('#FFF0C8')
    b.link(sp.outputs['Z'], cr.inputs['Factor'])
    ad = b.new('ShaderNodeMath', -620, -150, operation='ADD'); b.link(sp.outputs['X'], ad.inputs[0]); b.link(sp.outputs['Z'], ad.inputs[1])
    for sp_ in (sp.outputs['Y'],): pass
    wv = b.new('ShaderNodeMath', -460, -150, operation='MULTIPLY'); wv.inputs[1].default_value = 3.0; b.link(ad.outputs[0], wv.inputs[0])
    fr = b.new('ShaderNodeMath', -320, -150, operation='FRACT'); b.link(wv.outputs[0], fr.inputs[0])
    st = b.new('ShaderNodeMapRange', -180, -150); st.inputs['From Min'].default_value = 0.55; st.inputs['From Max'].default_value = 0.56
    st.inputs['To Min'].default_value = 0.0; st.inputs['To Max'].default_value = 1.0; b.link(fr.outputs[0], st.inputs['Value'])
    st2 = b.new('ShaderNodeMapRange', -180, -350); st2.inputs['From Min'].default_value = 0.7; st2.inputs['From Max'].default_value = 0.71
    st2.inputs['To Min'].default_value = 1.0; st2.inputs['To Max'].default_value = 0.0; b.link(fr.outputs[0], st2.inputs['Value'])
    band = b.new('ShaderNodeMath', -40, -250, operation='MULTIPLY'); b.link(st.outputs['Result'], band.inputs[0]); b.link(st2.outputs['Result'], band.inputs[1])
    mx = b.new('ShaderNodeMix', 100, 0, data_type='RGBA'); b.link(band.outputs[0], L.sock(mx.inputs, 'Factor', 'VALUE'))
    b.link(cr.outputs['Color'], L.sock(mx.inputs, 'A', 'RGBA')); L.sock(mx.inputs, 'B', 'RGBA').default_value = L.hexlin('#FFFDF4')
    em = b.new('ShaderNodeEmission', 300, 0); em.inputs['Strength'].default_value = 1.0
    b.link(L.sock(mx.outputs, 'Result', 'RGBA'), em.inputs['Color'])
    o = b.new('ShaderNodeOutputMaterial', 500, 0); b.link(em.outputs[0], o.inputs['Surface'])
    return m

def anchor_object_space(root):
    """painterly() reads Object coords; kit parts are centred cubes -> point every TexCoord at the building ROOT
    so gradients (dirt band, moss at the eave), tiles and brick patches are continuous across parts and z=0 is ground."""
    for m in set(v for v in M.values() if not isinstance(v, list)):
        if not m.node_tree: continue
        for n in m.node_tree.nodes:
            if n.bl_idname == 'ShaderNodeTexCoord' and m.name != 'NPR_Mill_Glass': n.object = root

def materials():
    P = HP.painterly
    M['outline'] = L.mat_new('NPR_Outline')
    b = L.NB(M['outline'].node_tree)
    em = b.new('ShaderNodeEmission', 0, 0); em.inputs['Color'].default_value = L.hexlin('#3B2A2A'); em.inputs['Strength'].default_value = 1.0
    # the hull is a closed shell 3 cm outside the mesh: if it casts shadows the whole building sits in its own shadow
    # -> transparent for shadow rays (EEVEE + Cycles), visible only to the camera
    lp = b.new('ShaderNodeLightPath', -200, 200); tr = b.new('ShaderNodeBsdfTransparent', 0, -120)
    mx = b.new('ShaderNodeMixShader', 120, 0); b.link(lp.outputs['Is Shadow Ray'], mx.inputs['Fac'])
    b.link(em.outputs[0], mx.inputs[1]); b.link(tr.outputs[0], mx.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 300, 0); b.link(mx.outputs[0], o.inputs['Surface'])
    M['outline'].use_backface_culling = True; M['outline'].use_backface_culling_shadow = True
    M['plaster'] = P(None, '#F3E8D2', '#E2D1B2', scale=2.4, stretch=(1.4, 1.4, 0.32), grad=(1.1, 2.2, '#C7B394', 0.55),
                     patches=dict(c1='#C07A5C', c2='#A8664E', mortar_hex='#D9C8A8', scale=0.7, thresh=0.64, zmin=1.4),
                     shadow_tint=(0.58, 0.6, 0.84, 1), soft=0.1, term=0.25, ao=0.5); M['plaster'].name = 'NPR_Mill_Plaster'
    M['plaster_up'] = P(None, '#F5EBD8', '#E6D6B8', scale=2.6, stretch=(1.4, 1.4, 0.32), grad=(3.8, 4.4, '#D4C2A2', 0.45),
                        shadow_tint=(0.58, 0.6, 0.84, 1), soft=0.1, term=0.25, ao=0.5); M['plaster_up'].name = 'NPR_Mill_PlasterUp'
    M['timber'] = P(None, '#6E4A30', '#8A603E', scale=6.0, stretch=(2.0, 2.0, 0.5), ao=0.5); M['timber'].name = 'NPR_Mill_Timber'
    M['wood'] = P(None, '#9C7048', '#B88A5C', scale=7.0, stretch=(1, 1, 0.2), ao=0.45); M['wood'].name = 'NPR_Mill_Wood'
    M['woodend'] = L.mat_npr('NPR_Mill_WoodEnd', '#E0BA82', term=0.2, ao=0.3)
    M['stone'] = P(None, '#B3A794', '#C6BBA6', scale=3.0, stretch=(1, 1, 1), grad=(0.0, 0.5, '#7E8C58', 0.6),
                   tiles=dict(horiz='xy', width=0.62, row=0.3, mortar=0.05, mortar_hex='#857C70', var=0.16, amt=0.85),
                   shadow_tint=(0.66, 0.64, 0.82, 1), ao=0.55)
    M['stone'].name = 'NPR_Mill_Stone'
    M['stone_l'] = P(None, '#C9C1B2', '#D8D0C0', scale=3.0, ao=0.4); M['stone_l'].name = 'NPR_Mill_StoneLight'
    M['brick'] = P(None, '#B4664C', '#C98062', scale=3.0, stretch=(1, 1, 2),
                   tiles=dict(horiz='xy', width=0.3, row=0.13, mortar=0.06, mortar_hex='#D8C6AA', var=0.28, amt=0.9), ao=0.5)
    M['brick'].name = 'NPR_Mill_Brick'
    M['roof'] = P(None, '#C8644A', '#DE8460', scale=1.8, stretch=(1, 1, 1), grad=(6.0, 6.9, '#8EA04C', 0.55),
                  tiles=dict(horiz='x', width=0.34, row=0.26, mortar=0.06, mortar_hex='#7A3A2E', var=0.25, amt=0.85),
                  shadow_tint=(0.62, 0.58, 0.82, 1), ao=0.45); M['roof'].name = 'NPR_Mill_RoofTile'
    M['roof_g'] = P(None, '#C8644A', '#DE8460', scale=1.8, stretch=(1, 1, 1), grad=(6.0, 6.9, '#8EA04C', 0.55),
                    tiles=dict(horiz='y', width=0.34, row=0.26, mortar=0.06, mortar_hex='#7A3A2E', var=0.25, amt=0.85),
                    shadow_tint=(0.62, 0.58, 0.82, 1), ao=0.45); M['roof_g'].name = 'NPR_Mill_RoofTileGable'
    M['ridge'] = L.mat_npr('NPR_Mill_Ridge', '#A9503C', term=0.3)
    M['glass'] = mat_glass()
    M['shutter'] = P(None, '#5E8FA0', '#77A6B2', scale=7.0, stretch=(0.3, 0.3, 1.0)); M['shutter'].name = 'NPR_Mill_Shutter'
    M['door'] = P(None, '#4F7C8C', '#689AA6', scale=7.0, stretch=(0.25, 0.25, 1.0), ao=0.5); M['door'].name = 'NPR_Mill_Door'
    M['iron'] = L.mat_npr('NPR_Mill_Iron', '#3E3A44', step=0.2, ao=0.2)
    M['cloth_a'] = L.mat_npr('NPR_Mill_Awning_A', '#E7DCC4', term=0.3)
    M['cloth_b'] = L.mat_npr('NPR_Mill_Awning_B', '#C8584A', term=0.3)
    M['sack'] = P(None, '#E8DCC0', '#D6C6A4', scale=5.0, ao=0.4); M['sack'].name = 'NPR_Mill_Sack'
    M['bread'] = L.mat_npr('NPR_Mill_Bread', '#D7923F', light_tint=(1.08, 0.98, 0.84, 1), term=0.45)
    M['sign'] = L.mat_npr('NPR_Mill_SignBoard', '#7A5236')
    M['wisteria'] = [L.mat_npr('NPR_Wisteria_A', '#A88AD6', term=0.35), L.mat_npr('NPR_Wisteria_B', '#C9B2EA', term=0.3)]
    M['leaf'] = P(None, '#4F7A3A', '#6E9A48', scale=8.0); M['leaf'].name = 'NPR_Mill_Leaf'
    M['flower'] = [L.mat_npr('NPR_Mill_Fl_A', '#F09A8A'), L.mat_npr('NPR_Mill_Fl_B', '#FBF0DA'), L.mat_npr('NPR_Mill_Fl_C', '#F4C94E')]
    M['cat'] = L.mat_npr('NPR_Mill_Cat', '#E39A52', term=0.35)
    M['water'] = L.mat_npr('NPR_Mill_FlumeWater', '#8FD0E0', emission=(0.05, 0.12, 0.16, 1), step=0.1)
    return M


# ------------------------------------------------------------------ building
def body():
    box('Plinth', (0, 0, 0.55), (7.4, 5.9, 1.1), M['stone'], 0.12)
    box('GroundFloor', (0, 0, 2.35), (7.0, 5.5, 2.5), M['plaster'], 0.1)
    box('FloorBand', (0, 0, 3.7), (7.85, 6.35, 0.26), M['timber'], 0.04)
    # joist ends under the jetty (rhythm + reads 'timber frame' from far)
    for x in [-3.4 + 0.57 * i for i in range(13)]:
        box('JoistEnd', (x, -3.07, 3.5), (0.17, 0.3, 0.17), M['woodend'], 0.02)
    for y in [-2.6 + 0.65 * i for i in range(9)]:
        box('JoistEnd', (3.82, y, 3.5), (0.3, 0.17, 0.17), M['woodend'], 0.02)
    box('UpperFloor', (0, 0, 4.95), (7.6, 6.1, 2.3), M['plaster_up'], 0.05)
    # timber frame: front (y=-3.07) and stream side (x=3.82)
    fy = -3.09
    for x in (-3.72, -0.8, 2.62, 3.72):
        box('Post', (x, fy, 4.95), (0.24, 0.14, 2.3), M['timber'], 0.02)
    box('TopBeam', (0, fy, 6.02), (7.7, 0.16, 0.22), M['timber'], 0.02)
    box('SillRail', (-2.26, fy, 4.32), (2.9, 0.14, 0.16), M['timber'], 0.02)
    for x0, x1 in ((-3.72, -0.8),):
        for sgn in (1, -1):   # braces either side of the upper-left window
            xa = x0 + 0.12 if sgn > 0 else x1 - 0.12
            box('Brace', (xa + sgn * 0.35, fy, 5.25), (0.14, 0.12, 1.4), M['timber'], 0.02, rot=(0, sgn * math.radians(32), 0))
    fx = 3.84
    for y in (-3.0, -0.3, 2.95):
        box('PostSide', (fx, y, 4.95), (0.14, 0.24, 2.3), M['timber'], 0.02)
    box('TopBeamSide', (fx, 0, 6.02), (0.16, 6.2, 0.22), M['timber'], 0.02)
    for y0, sgn in ((-3.0, 1), (2.95, -1)):
        box('BraceSide', (fx, y0 + sgn * 0.55, 5.0), (0.12, 0.14, 1.5), M['timber'], 0.02, rot=(sgn * math.radians(-35), 0, 0))


def gable_wall(name, x, y0, y1, z0, z1, mat):
    s = 1 if x > 0 else -1
    vs = [(x, y0, z0), (x, y1, z0), (x, (y0 + y1) / 2, z1)]
    ob = mesh_obj(name, vs, [(0, 1, 2) if s > 0 else (2, 1, 0)], mat)
    sd = ob.modifiers.new('Thickness', 'SOLIDIFY'); sd.thickness = 0.2; sd.offset = -1
    return ob


def roof():
    # main roof: ridge along X, sag in the middle, flared eaves, slightly irregular (hand-made look)
    HX, EY, ZE, RISE, SAG = 4.45, 3.8, 6.0, 4.1, 0.32
    for side, nm in ((-1, 'Front'), (1, 'Back')):
        def fn(u, v, side=side):
            x = -HX + 2 * HX * u
            y = side * EY * (1 - v)
            z = ZE + RISE * v - SAG * math.sin(math.pi * u) * v ** 1.2 + 0.28 * (1 - v) ** 4
            z += 0.05 * math.sin(u * 23 + v * 5) * (1 - v)
            return (x, y, z)
        ob = grid_surface('Roof_' + nm, 28, 12, fn, M['roof'], 0.24)
        if side > 0:   # flip winding so normals face up/out on both slopes
            for p in ob.data.polygons: p.flip()
    ridge_pts = [(-HX + 2 * HX * i / 24, 0, ZE + RISE - SAG * math.sin(math.pi * i / 24) + 0.12) for i in range(25)]
    cu = bpy.data.curves.new('RidgeCap', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.16; cu.bevel_resolution = 2
    sp = cu.splines.new('POLY'); sp.points.add(len(ridge_pts) - 1)
    for i, p in enumerate(ridge_pts): sp.points[i].co = (*p, 1)
    ob = bpy.data.objects.new('RidgeCap', cu); COLL.objects.link(ob); ob.parent = ROOT; cu.materials.append(M['ridge'])
    for x in (-3.8, 3.8):
        gable_wall('GableWall', x, -3.05, 3.05, 6.1, ZE + RISE - 0.2, M['plaster_up'])
        box('GableKingPost', (x + (0.11 if x > 0 else -0.11), 0, 7.9), (0.12, 0.22, 3.4), M['timber'], 0.02)
        box('GableCollar', (x + (0.11 if x > 0 else -0.11), 0, 7.6), (0.12, 3.6, 0.2), M['timber'], 0.02)
    # bargeboards along the gable edges (thick wavy timber = strong silhouette lines)
    for x in (-HX + 0.05, HX - 0.05):
        for side in (-1, 1):
            a = Vector((x, side * EY, ZE + 0.28)); bb = Vector((x, 0, ZE + RISE))
            mid = (a + bb) / 2; d = bb - a
            box('Bargeboard', mid, (0.14, d.length + 0.3, 0.3), M['timber'], 0.03, rot=(math.atan2(d.z, d.y), 0, 0))
    # front cross gable over the door: ridge along Y
    CX, CW, CZE, CR = 0.9, 2.15, 6.05, 2.75
    for side in (-1, 1):
        def fn(u, v, side=side):
            y = -3.85 + 4.3 * u
            x = CX + side * CW * (1 - v)
            z = CZE + CR * v - 0.12 * math.sin(math.pi * u) * v + 0.2 * (1 - v) ** 4
            return (x, y, z)
        ob = grid_surface('CrossRoof_%d' % side, 14, 8, fn, M['roof_g'], 0.22)
        if side < 0:
            for p in ob.data.polygons: p.flip()
    vs = [(CX - 1.7, -3.08, 6.1), (CX + 1.7, -3.08, 6.1), (CX, -3.08, CZE + CR - 0.25)]
    ob = mesh_obj('CrossGableWall', vs, [(0, 1, 2)], M['plaster_up'])
    sd = ob.modifiers.new('Thickness', 'SOLIDIFY'); sd.thickness = 0.2; sd.offset = -1
    for side in (-1, 1):
        a = Vector((CX + side * CW, -3.85, CZE + 0.2)); bb = Vector((CX, -3.85, CZE + CR)); mid = (a + bb) / 2; d = bb - a
        box('CrossBarge', mid, (d.length + 0.3, 0.14, 0.28), M['timber'], 0.03, rot=(0, -math.atan2(d.z, d.x), 0))
    # round window in the cross gable
    HP.prim('torus', 'GableRoundWin', (CX, -3.17, 7.15), (1, 1, 1), (math.radians(90), 0, 0), mats=[M['timber']], coll=COLL, parent=ROOT,
            major_radius=0.48, minor_radius=0.09, major_segments=20, minor_segments=6)
    cyl('GableRoundGlass', (CX, -3.12, 7.15), 0.44, 0.04, M['glass'], rot=(math.radians(90), 0, 0), verts=20)
    box('GableWinBarV', (CX, -3.19, 7.15), (0.07, 0.05, 0.9), M['timber'], 0.0)
    box('GableWinBarH', (CX, -3.19, 7.15), (0.9, 0.05, 0.07), M['timber'], 0.0)


def chimney_and_oven(smoke=True):
    cx, cy = -2.55, 1.6
    box('Chimney', (cx, cy, 8.7), (0.95, 0.95, 5.4), M['brick'], 0.04)
    box('ChimneyCap', (cx, cy, 11.45), (1.15, 1.15, 0.18), M['stone_l'], 0.03)
    for dx in (-0.18, 0.2):
        cyl('ChimneyPot', (cx + dx, cy, 11.75), 0.13, 0.42, M['ridge'], verts=10)
    # bread oven: stone half dome against the left wall with a small tiled hood
    ov = HP.prim('uv_sphere', 'Oven', (-3.75, 0.7, 1.1), (1.25, 1.35, 1.25), mats=[M['stone']], coll=COLL, parent=ROOT,
                 smooth=True, segments=20, ring_count=10, radius=1)
    OUTLINE_PARTS.append(ov)
    box('OvenHood', (-4.25, 0.7, 2.45), (1.2, 2.9, 0.14), M['roof_g'], 0.03, rot=(0, math.radians(-22), 0))
    if smoke:
        m = HP.mat_smoke()
        top = Vector((cx, cy, 12.0)); wind = Vector((1.0, 0.35, 0)).normalized(); sr = random.Random(9)
        for i in range(22):
            t = i / 21
            p = top + Vector((0, 0, 0.4 + t * 6.5)) + wind * (t ** 1.4) * 5.5 + Vector((0.5 * t * math.sin(t * 6), 0.2 * t, 0))
            r = (0.25 + 1.0 * t) * sr.uniform(0.75, 1.2)
            ob = HP.prim('ico_sphere', 'OvenSmoke', p, (r, r * 0.9, r * 0.75), (0, 0, sr.uniform(0, 6)), mats=[m], coll=COLL, parent=ROOT,
                         smooth=True, subdivisions=3, radius=1)
            HP.jitter_verts(ob, 0.06 + 0.06 * t, 40 + i); ob.color = (1, 1, 1, 0.75 * (1 - t) ** 1.6 + 0.05); ob.visible_shadow = False


def window(name, cx, y, cz, w, h, shutters=True, box_flowers=True, face='front'):
    """rect window: frame, mullion cross, glowing glass, sill, optional shutters + flower box. face front (-Y) or side (+X)."""
    if face == 'front':
        P = lambda dx, dy, dz: (cx + dx, y + dy, cz + dz); S = lambda sx, sy, sz: (sx, sy, sz); rz = 0
    else:
        P = lambda dx, dy, dz: (y - dy, cx + dx, cz + dz); S = lambda sx, sy, sz: (sy, sx, sz); rz = 0
    box(name + '_Glass', P(0, 0.03, 0), S(w, 0.04, h), M['glass'], 0.0)
    for sx, dx in ((0.12, -w / 2), (0.12, w / 2)):
        box(name + '_FrameV', P(dx, -0.04, 0), S(sx, 0.12, h + 0.12), M['timber'], 0.015)
    for dz in (-h / 2, h / 2):
        box(name + '_FrameH', P(0, -0.04, dz), S(w + 0.2, 0.12, 0.12), M['timber'], 0.015)
    box(name + '_MullV', P(0, -0.02, 0), S(0.06, 0.06, h), M['timber'], 0.0)
    box(name + '_MullH', P(0, -0.02, 0.05), S(w, 0.06, 0.06), M['timber'], 0.0)
    box(name + '_Sill', P(0, -0.12, -h / 2 - 0.1), S(w + 0.35, 0.3, 0.09), M['wood'], 0.015)
    if shutters:
        for sgn in (-1, 1):
            for k in range(3):
                box(name + '_Shut', P(sgn * (w / 2 + 0.3) + (k - 1) * 0.15, -0.06, 0), S(0.14, 0.05, h), M['shutter'], 0.008)
            box(name + '_ShutBat', P(sgn * (w / 2 + 0.3), -0.1, h * 0.28), S(0.46, 0.03, 0.07), M['shutter'], 0.005)
            box(name + '_ShutBat', P(sgn * (w / 2 + 0.3), -0.1, -h * 0.28), S(0.46, 0.03, 0.07), M['shutter'], 0.005)
    if box_flowers:
        box(name + '_FlowerBox', P(0, -0.25, -h / 2 - 0.28), S(w + 0.1, 0.26, 0.22), M['wood'], 0.015)
        for k in range(int(w / 0.14)):
            q = P(-w / 2 + 0.08 + k * 0.14 + rng.uniform(-0.02, 0.02), -0.28 + rng.uniform(-0.05, 0.05), -h / 2 - 0.12)
            HP.prim('ico_sphere', name + '_Leaf', q, (0.09, 0.08, 0.07), mats=[M['leaf']], coll=COLL, parent=ROOT, subdivisions=1, radius=1)
            if k % 2 == 0:
                q2 = (q[0], q[1] - 0.06 if face == 'front' else q[1], q[2] + 0.07)
                HP.prim('ico_sphere', name + '_Fl', q2, (0.05,) * 3, mats=[M['flower'][k // 2 % 3]], coll=COLL, parent=ROOT, subdivisions=1, radius=1)


def openings():
    # arched door under the cross gable (+ stone frame, steps down to the ground)
    dx, dy = 0.9, -2.76
    box('Door', (dx, dy - 0.02, 2.0), (1.2, 0.1, 1.8), M['door'], 0.01)
    cyl('DoorArch', (dx, dy - 0.02, 2.9), 0.6, 0.1, M['door'], rot=(math.radians(90), 0, 0), verts=20)
    for k in range(5):
        box('DoorPlank', (dx - 0.48 + k * 0.24, dy - 0.08, 2.15), (0.03, 0.02, 2.0), M['timber'], 0.0)
    arch = HP.prim('torus', 'DoorFrameArch', (dx, dy - 0.07, 2.9), (1, 1, 1), (math.radians(90), 0, 0), mats=[M['stone_l']], coll=COLL, parent=ROOT,
                   major_radius=0.72, minor_radius=0.13, major_segments=24, minor_segments=6)
    half_ring(arch); OUTLINE_PARTS.append(arch)
    for sx in (-0.72, 0.72):
        box('DoorJamb', (dx + sx, dy - 0.07, 2.0), (0.24, 0.24, 1.8), M['stone_l'], 0.03)
    cyl('DoorKnob', (dx + 0.38, dy - 0.15, 2.0), 0.05, 0.1, M['iron'], rot=(math.radians(90), 0, 0), verts=8)
    for k, (w, d, z) in enumerate([(1.9, 0.5, 0.9), (2.2, 0.55, 0.55), (2.5, 0.6, 0.2)]):
        box('Step', (dx, dy - 0.35 - k * 0.45, z), (w, 0.55 + k * 0.2, 0.36), M['stone_l'], 0.05)
    # shop window with display bread and a striped awning
    sx, sw, sh = -2.0, 2.0, 1.3
    window('ShopWin', sx, -2.78, 2.35, sw, sh, shutters=False, box_flowers=False)
    for k in range(5):
        HP.prim('uv_sphere', 'Loaf', (sx - 0.8 + k * 0.2, -2.97, 1.66), (0.17, 0.1, 0.09), (0, 0, rng.uniform(-0.3, 0.3)),
                mats=[M['bread']], coll=COLL, parent=ROOT, smooth=True, segments=12, ring_count=6, radius=1)
    for k in range(8):   # awning stripes, sloping out
        c = M['cloth_a'] if k % 2 else M['cloth_b']
        box('Awning', (sx - sw / 2 - 0.15 + (k + 0.5) * (sw + 0.3) / 8, -3.25, 3.25), ((sw + 0.3) / 8 + 0.005, 0.95, 0.04), c, 0.0,
            rot=(math.radians(-28), 0, 0))
    for k in range(8):   # scalloped valance
        HP.prim('uv_sphere', 'AwningScallop', (sx - sw / 2 - 0.15 + (k + 0.5) * (sw + 0.3) / 8, -3.68, 2.98), (0.16, 0.03, 0.13),
                mats=[M['cloth_b'] if k % 2 == 0 else M['cloth_a']], coll=COLL, parent=ROOT, segments=10, ring_count=5, radius=1)
    # upper floor windows
    window('UpWin_L', -2.26, -3.1, 5.0, 1.1, 1.15)
    window('UpWin_R', 3.2, -3.1, 5.0, 0.6, 0.85, shutters=False)
    window('UpWin_C', 0.9, -3.1, 4.95, 0.9, 1.0, shutters=True, box_flowers=True)
    window('SideWin_U', -1.4, 3.86, 5.3, 1.0, 0.9, face='side')
    window('SideWin_U2', 1.9, 3.86, 5.3, 0.7, 0.85, face='side', shutters=False)


def water_wheel():
    cx, cy, cz, R, W = 4.6, 0.35, 1.75, 2.05, 0.78
    for x in (cx - W / 2, cx + W / 2):
        for r, mr in ((R, 0.075), (R * 0.72, 0.05)):
            t = HP.prim('torus', 'WheelRim', (x, cy, cz), (1, 1, 1), (0, math.radians(90), 0), mats=[M['wood']], coll=COLL, parent=ROOT,
                        major_radius=r, minor_radius=mr, major_segments=40, minor_segments=6)
            OUTLINE_PARTS.append(t)
        for k in range(8):
            a = k * math.pi / 8
            box('WheelSpoke', (x, cy, cz), (0.09, 2 * R * 0.98, 0.12), M['wood'], 0.01, rot=(a, 0, 0))
    for k in range(18):
        a = k * 2 * math.pi / 18
        y = cy + math.cos(a) * R * 0.86; z = cz + math.sin(a) * R * 0.86
        box('WheelPaddle', (cx, y, z), (W, 0.07, 0.5), M['wood'], 0.01, rot=(a, 0, 0))
    cyl('WheelHub', (cx, cy, cz), 0.32, W + 0.2, M['timber'], rot=(0, math.radians(90), 0), verts=12, mats2=[M['woodend']])
    cyl('WheelAxle', (cx - 0.7, cy, cz), 0.11, 1.6, M['iron'], rot=(0, math.radians(90), 0), verts=8)
    # flume (trough) bringing water over the top of the wheel from upstream (+Y)
    ft = cz + R + 0.25
    box('FlumeBottom', (cx, cy + 3.6, ft), (0.85, 7.0, 0.08), M['wood'], 0.01, rot=(math.radians(-2.0), 0, 0))
    for sx in (-0.42, 0.42):
        box('FlumeSide', (cx + sx, cy + 3.6, ft + 0.2), (0.07, 7.0, 0.42), M['wood'], 0.01, rot=(math.radians(-2.0), 0, 0))
    box('FlumeWater', (cx, cy + 3.9, ft + 0.12), (0.72, 6.4, 0.05), M['water'], 0.0, rot=(math.radians(-2.0), 0, 0))
    for y in (cy + 2.5, cy + 5.2):
        box('FlumePost', (cx, y, (ft - 0.1 - 1.3) / 2), (0.2, 0.2, ft - 0.1 + 1.3), M['timber'], 0.02)
        box('FlumeCross', (cx, y, ft - 0.15), (1.1, 0.16, 0.16), M['timber'], 0.02)
    # falling water sheet from the flume lip onto the paddles
    for k in range(4 if DETAIL < 2 else 0):
        t = k / 3
        box('FlumeFall', (cx, cy + 0.05 - 0.25 * t, ft - 0.25 - 0.35 * t), (0.66, 0.05, 0.4), M['water'], 0.0, rot=(math.radians(40 + 25 * t), 0, 0))


def props():
    # flour sacks beside the door
    for k, (x, y, z, s) in enumerate([] if DETAIL >= 2 else [(2.35, -3.35, 1.3, 1.0), (2.85, -3.2, 1.3, 0.9), (2.55, -3.3, 1.78, 0.85), (2.2, -3.9, 0.45, 0.95)]):
        ob = HP.prim('uv_sphere', 'Sack', (x, y, z), (0.32 * s, 0.26 * s, 0.4 * s), (0, 0, rng.uniform(-0.4, 0.4)), mats=[M['sack']],
                     coll=COLL, parent=ROOT, smooth=True, segments=14, ring_count=8, radius=1)
        HP.jitter_verts(ob, 0.025, 60 + k); OUTLINE_PARTS.append(ob)
        cyl('SackTie', (x, y, z + 0.38 * s), 0.07 * s, 0.1, M['iron'], verts=8)
    # hanging bread sign on an iron bracket
    box('SignArm', (-0.45, -3.65, 4.25), (0.06, 1.1, 0.06), M['iron'], 0.0)
    box('SignBoard', (-0.45, -4.0, 3.75), (0.08, 0.75, 0.6), M['sign'], 0.03)
    for k in range(2):
        box('SignChain', (-0.45, -3.75 - k * 0.5, 4.13), (0.02, 0.02, 0.25), M['iron'], 0.0)
    ob = HP.prim('uv_sphere', 'SignLoaf', (-0.52, -4.0, 3.75), (0.05, 0.3, 0.18), mats=[M['bread']], coll=COLL, parent=ROOT,
                 smooth=True, segments=14, ring_count=7, radius=1); OUTLINE_PARTS.append(ob)
    # barrels + crate of wheat at the left corner
    for k, (x, y) in enumerate([(-3.55, -3.55), (-4.15, -3.0)]):
        cyl('Barrel', (x, y, 0.45), 0.36, 0.9, M['wood'], verts=16, mats2=[M['timber']], bevel=0.02)
        for hz in (0.18, 0.72):
            HP.prim('torus', 'BarrelHoop', (x, y, hz), (1, 1, 1), mats=[M['iron']], coll=COLL, parent=ROOT,
                    major_radius=0.37, minor_radius=0.022, major_segments=20, minor_segments=4)
    box('WheatCrate', (-2.9, -3.75, 0.3), (0.7, 0.55, 0.55), M['wood'], 0.03)
    for k in range(14):
        HP.prim('cone', 'WheatEar', (-3.15 + (k % 7) * 0.08, -3.75 + (k // 7) * 0.15 - 0.07, 0.75), (0.03, 0.03, 0.3),
                (rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), 0), mats=[M['bread']], coll=COLL, parent=ROOT, vertices=5, radius1=1, radius2=0.2, depth=1)
    # wisteria hanging from the jetty on the left half (clusters = cones of small balls)
    for k in range(11 if DETAIL < 2 else 0):
        x = 1.7 + k * 0.19 + rng.uniform(-0.05, 0.05); y = -3.25 + rng.uniform(-0.08, 0.08)
        ln = rng.uniform(0.45, 0.85)
        for j in range(7):
            t = j / 6; r = 0.11 * (1 - 0.6 * t)
            HP.prim('ico_sphere', 'Wisteria', (x + rng.uniform(-0.04, 0.04), y, 3.45 - t * ln), (r, r, r * 1.2),
                    mats=[M['wisteria'][j % 2]], coll=COLL, parent=ROOT, subdivisions=1, radius=1)
        for j in range(2):
            HP.prim('ico_sphere', 'WisteriaLeaf', (x + rng.uniform(-0.15, 0.15), y + 0.05, 3.5), (0.16, 0.1, 0.08), mats=[M['leaf']],
                    coll=COLL, parent=ROOT, subdivisions=1, radius=1)
    # cat asleep on the shop window sill (silhouette read: body, head, ears, tail)
    c = Vector((-1.35, -3.05, 1.72))
    for nm, off, sc in [('CatBody', (0, 0, 0.0), (0.24, 0.14, 0.12)), ('CatHead', (0.24, -0.02, 0.07), (0.1, 0.1, 0.09))]:
        ob = HP.prim('uv_sphere', nm, c + Vector(off), sc, mats=[M['cat']], coll=COLL, parent=ROOT, smooth=True, segments=14, ring_count=8, radius=1)
        OUTLINE_PARTS.append(ob)
    for sx in (-0.04, 0.04):
        HP.prim('cone', 'CatEar', c + Vector((0.27 + sx, -0.02, 0.16)), (0.035, 0.03, 0.06), mats=[M['cat']], coll=COLL, parent=ROOT,
                vertices=4, radius1=1, radius2=0, depth=1)
    HP.prim('torus', 'CatTail', c + Vector((-0.24, -0.05, -0.02)), (0.6, 0.6, 1), (0, 0, 0), mats=[M['cat']], coll=COLL, parent=ROOT,
            major_radius=0.16, minor_radius=0.035, major_segments=12, minor_segments=5)


# ------------------------------------------------------------------ v002 detail pass
def lathe(name, prof, loc, scale=1.0, segs=16, mat=None, jitter=0.0, seed=0, rot_z=0.0, tilt=(0.0, 0.0)):
    """revolve a (radius, z) profile around Z -> closed mesh (poles at both ends)."""
    r_ = random.Random(seed); vs = []; fs = []
    ring = [(r, z) for r, z in prof if r > 1e-4]
    vs.append((0, 0, prof[0][1]))
    for (r, z) in ring:
        for k in range(segs):
            a = 2 * math.pi * k / segs; j = 1 + r_.uniform(-jitter, jitter)
            vs.append((r * j * math.cos(a), r * j * math.sin(a), z))
    vs.append((0, 0, prof[-1][1])); top = len(vs) - 1
    for k in range(segs): fs.append((0, 1 + (k + 1) % segs, 1 + k))
    for i in range(len(ring) - 1):
        a0, a1 = 1 + i * segs, 1 + (i + 1) * segs
        for k in range(segs): fs.append((a0 + k, a0 + (k + 1) % segs, a1 + (k + 1) % segs, a1 + k))
    b0 = 1 + (len(ring) - 1) * segs
    for k in range(segs): fs.append((b0 + k, b0 + (k + 1) % segs, top))
    ob = mesh_obj(name, vs, fs, mat, smooth=True)
    ob.location = loc; ob.scale = (scale, scale, scale); ob.rotation_euler = (tilt[0], tilt[1], rot_z)
    return ob

SACK = [(0.0, 0.0), (0.24, 0.0), (0.33, 0.07), (0.36, 0.2), (0.35, 0.38), (0.3, 0.52), (0.18, 0.62), (0.075, 0.68),
        (0.07, 0.72), (0.12, 0.76), (0.15, 0.8), (0.1, 0.84), (0.0, 0.85)]

def mat_fall():
    """falling water: pale cyan with white streaks running down (stretched noise on Object Z), foam toward the bottom."""
    m = L.mat_new('NPR_Mill_FallingWater'); b = L.NB(m.node_tree)
    tc = b.new('ShaderNodeTexCoord', -1100, 0); mp = b.new('ShaderNodeMapping', -920, 0)
    mp.inputs['Scale'].default_value = (14.0, 14.0, 1.2); b.link(tc.outputs['Object'], mp.inputs['Vector'])
    nz = b.new('ShaderNodeTexNoise', -740, 0); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 2.0
    b.link(mp.outputs['Vector'], nz.inputs['Vector'])
    cr = b.new('ShaderNodeValToRGB', -560, 0); e = cr.color_ramp.elements; cr.color_ramp.interpolation = 'CONSTANT'
    e[0].position = 0.0; e[0].color = L.hexlin('#8FD3E6'); e[1].position = 0.56; e[1].color = L.hexlin('#F2FBFF')
    b.link(nz.outputs['Fac'], cr.inputs['Factor'])
    g = b.new('ShaderNodeGroup', -300, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    b.link(cr.outputs['Color'], g.inputs['Base Color']); g.inputs['Emission'].default_value = (0.08, 0.14, 0.17, 1)
    g.inputs['Step'].default_value = 0.1; g.inputs['AO Strength'].default_value = 0.0
    o = b.new('ShaderNodeOutputMaterial', 0, 0); b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m

def props_v2():
    M['foam'] = L.mat_npr('NPR_Mill_Foam', '#F4FAFB', shadow_tint=(0.78, 0.86, 0.98, 1), step=0.15, soft=0.2, ao=0.0)
    M['fall'] = mat_fall()
    M['wis3'] = [L.mat_npr('NPR_Wisteria_Top', '#DCCFF4', term=0.3), L.mat_npr('NPR_Wisteria_Mid', '#B597E8', term=0.3),
                 L.mat_npr('NPR_Wisteria_Tip', '#8461CC', term=0.35)]
    r_ = random.Random(77)
    # flour sacks: revolved profile with a tied neck and a ruffled top, slumped (non-uniform scale + tilt)
    for k, (x, y, z, s, sq) in enumerate([(2.35, -3.4, 1.1, 0.95, 0.9), (2.95, -3.25, 1.1, 0.85, 0.95), (2.62, -3.35, 1.62, 0.8, 0.85),
                                           (2.15, -3.95, 0.0, 0.9, 0.92), (1.75, -4.15, 0.0, 0.75, 1.0)]):
        ob = lathe('SackV2', SACK, (x, y, z), s, 18, M['sack'], jitter=0.06, seed=k, rot_z=r_.uniform(0, 6),
                   tilt=(r_.uniform(-0.12, 0.12), r_.uniform(-0.12, 0.12)))
        ob.scale = (s, s * sq, s * 0.92)
        lathe('SackTieV2', [(0.0, 0.0), (0.085, 0.0), (0.085, 0.045), (0.0, 0.045)], (0, 0, 0.665), 1.0, 10, M['iron'], seed=k).parent = ob
    # wisteria racemes: many small florets, light at the top -> deep violet at the tip, drooping and swaying
    for k in range(17):
        x = 1.62 + k * 0.135 + r_.uniform(-0.04, 0.04); y = -3.22 + r_.uniform(-0.1, 0.06)
        ln = r_.uniform(0.5, 1.05) * (1.0 - 0.35 * abs(k - 8) / 8); sway = r_.uniform(-0.08, 0.08)
        n = int(10 + ln * 10)
        for j in range(n):
            t = j / (n - 1); r = 0.075 * (1 - 0.62 * t) * r_.uniform(0.85, 1.1)
            a = r_.uniform(0, 6.28); rad = 0.05 * (1 - 0.7 * t)
            p = (x + math.cos(a) * rad + sway * t * t, y + math.sin(a) * rad * 0.7, 3.48 - t * ln)
            mt = M['wis3'][0 if t < 0.33 else (1 if t < 0.7 else 2)]
            HP.prim('ico_sphere', 'WisteriaV2', p, (r, r, r * 1.15), mats=[mt], coll=COLL, parent=ROOT, subdivisions=1, radius=1)
        for j in range(3):
            HP.prim('uv_sphere', 'WisteriaLeafV2', (x + r_.uniform(-0.18, 0.18), y + 0.04, 3.52 + r_.uniform(-0.04, 0.04)),
                    (0.17, 0.07, 0.035), (0, r_.uniform(-0.5, 0.5), r_.uniform(-0.6, 0.6)), mats=[M['leaf']], coll=COLL, parent=ROOT,
                    smooth=True, segments=8, ring_count=5, radius=1)
    # falling water: ribbon from the flume lip, hugging the wheel on the downstream (-Y) side, into the stream
    cx, cy, cz, R, W = 4.6, 0.35, 1.75, 2.05, 0.78
    def fall(u, v):
        a = math.radians(94 + 60 * u); rr = R * 0.97
        if u > 1: a = math.radians(154); rr = R * 0.97 + 0.4 * (u - 1)          # leaves the wheel, drops straight down
        w = 0.42 * (1 - 0.25 * u)
        return (cx - w / 2 + w * v, cy + rr * math.cos(a), cz + rr * math.sin(a) - (2.2 * (u - 1) if u > 1 else 0))
    ob = grid_surface('FallingWater', 16, 2, lambda u, v: fall(u * 1.55, v), M['fall'], 0.03); OUTLINE_PARTS.remove(ob)
    # splash: foam puffs where water and paddles hit the stream + a flat foam ring
    for j in range(16):
        a = r_.uniform(0, 6.28); d = r_.uniform(0.0, 0.9); r = r_.uniform(0.12, 0.3) * (1.1 - 0.5 * d)
        p = (cx + math.cos(a) * d * 0.7, cy - 1.15 + math.sin(a) * d * 1.3, -0.3 + r * 0.25)
        HP.prim('ico_sphere', 'Splash', p, (r, r, r * 0.6), mats=[M['foam']], coll=COLL, parent=ROOT, subdivisions=2, radius=1)
    for j in range(10):
        a = r_.uniform(0, 6.28); d = r_.uniform(1.0, 2.0)
        HP.prim('uv_sphere', 'FoamFleck', (cx + math.cos(a) * d * 0.8, cy - 1.0 + math.sin(a) * d * 1.4, -0.29), (r_.uniform(0.12, 0.3), r_.uniform(0.05, 0.1), 0.012),
                (0, 0, r_.uniform(0, 3)), mats=[M['foam']], coll=COLL, parent=ROOT, segments=10, ring_count=4, radius=1)


def build(npr_lib, coll, loc=(0, 0, 0), rot_z=0.0, outline=True, smoke=True):
    global L, COLL, ROOT
    L = npr_lib; HP.L = npr_lib; COLL = coll
    ROOT = bpy.data.objects.new('MillBakery_ROOT', None); coll.objects.link(ROOT)
    ROOT.location = loc; ROOT.rotation_euler = (0, 0, rot_z)
    materials(); anchor_object_space(ROOT); body(); roof(); chimney_and_oven(smoke); openings(); water_wheel(); props()
    if DETAIL >= 2: props_v2()
    if outline:
        for ob in OUTLINE_PARTS: add_outline(ob, 0.03)
    return ROOT
