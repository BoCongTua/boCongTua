"""NPR_7_DAY_CHALLENGE - shared Technical Art library (Blender 5.3, EEVEE).

Every lesson imports this file, so shaders stay consistent across the 7 days.
Built from the project skills (blender-anime-npr, grass-npr-master-skills,
stylized_scene_course_notes.md) - techniques re-implemented in our own nodes,
no course node groups or textures are copied.

Node groups created here (all prefixed NPR_):
  Shader:  NPR_ToonLight       Diffuse -> Shader to RGB -> BW   (sun only, shadows included)
           NPR_HalfLambert     (Diffuse(N) - Diffuse(-N)) * .5 + .5   (soft foliage light)
           NPR_Surface         toon ramp, cool shadow / warm light, terminator band, AO
           NPR_GroundColor     world-position noise palette shared by ground AND grass
  Geometry: NPR_FoliageCards   camera-facing leaf cards + normal transfer from a blob
           NPR_GrassScatter    upright camera-facing grass cards, ground normal stored
"""
import math, os, random
import bpy
import numpy as np

# ----------------------------------------------------------------- utils
def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

def hexlin(h, a=1.0):
    h = h.lstrip('#')
    return tuple(srgb2lin(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (a,)

def sock(coll, name, stype=None, nth=0):
    """Pick a socket by name (+ optional type) among enabled sockets."""
    hits = [s for s in coll if s.name == name and getattr(s, 'enabled', True)
            and (stype is None or s.type == stype)]
    if not hits:
        hits = [s for s in coll if s.name == name and (stype is None or s.type == stype)]
    return hits[nth]

class NB:
    """Tiny node-builder for readable graph code."""
    def __init__(self, tree):
        self.t = tree; self.n = tree.nodes; self.l = tree.links
    def new(self, kind, x=0, y=0, label=None, **props):
        nd = self.n.new(kind); nd.location = (x, y)
        if label: nd.label = label
        for k, v in props.items():
            setattr(nd, k, v)
        return nd
    def link(self, a, b):
        self.l.new(a, b)
    def frame(self, label, nodes, color=None):
        fr = self.n.new('NodeFrame'); fr.label = label
        if color: fr.use_custom_color = True; fr.color = color
        for nd in nodes: nd.parent = fr
        return fr

def iface(ng, name, io, stype, default=None, mn=None, mx=None):
    s = ng.interface.new_socket(name, in_out=io, socket_type=stype)
    if default is not None and hasattr(s, 'default_value'): s.default_value = default
    if mn is not None and hasattr(s, 'min_value'): s.min_value = mn
    if mx is not None and hasattr(s, 'max_value'): s.max_value = mx
    return s

def fresh_group(name, kind):
    old = bpy.data.node_groups.get(name)
    if old: bpy.data.node_groups.remove(old)
    return bpy.data.node_groups.new(name, kind)

# ------------------------------------------------------------ shader groups
def ng_toon_light():
    ng = fresh_group('NPR_ToonLight', 'ShaderNodeTree')
    iface(ng, 'Normal', 'INPUT', 'NodeSocketVector', (0, 0, 0))
    iface(ng, 'Light', 'OUTPUT', 'NodeSocketFloat')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -900, 0); go = b.new('NodeGroupOutput', 300, 0)
    geo = b.new('ShaderNodeNewGeometry', -900, -200)
    ln = b.new('ShaderNodeVectorMath', -700, 100, operation='LENGTH')
    b.link(gi.outputs['Normal'], ln.inputs[0])
    gt = b.new('ShaderNodeMath', -520, 100, operation='GREATER_THAN'); gt.inputs[1].default_value = 0.5
    b.link(sock(ln.outputs, 'Value'), gt.inputs[0])
    mx = b.new('ShaderNodeMix', -340, 0, data_type='VECTOR', label='Use input normal if given')
    b.link(gt.outputs[0], sock(mx.inputs, 'Factor', 'VALUE'))
    b.link(geo.outputs['Normal'], sock(mx.inputs, 'A', 'VECTOR'))
    b.link(gi.outputs['Normal'], sock(mx.inputs, 'B', 'VECTOR'))
    d = b.new('ShaderNodeBsdfDiffuse', -160, 0); d.inputs['Color'].default_value = (1, 1, 1, 1)
    b.link(sock(mx.outputs, 'Result', 'VECTOR'), d.inputs['Normal'])
    s2r = b.new('ShaderNodeShaderToRGB', 0, 0)
    b.link(d.outputs[0], s2r.inputs[0])
    bw = b.new('ShaderNodeRGBToBW', 150, 0)
    b.link(s2r.outputs['Color'], bw.inputs[0])
    b.link(bw.outputs[0], go.inputs['Light'])
    return ng

def ng_half_lambert():
    """Two diffuse lookups: N and -N. (L(N) - L(-N))*.5+.5 == dot(N,L)*.5+.5 but uses the real sun."""
    ng = fresh_group('NPR_HalfLambert', 'ShaderNodeTree')
    iface(ng, 'Normal', 'INPUT', 'NodeSocketVector', (0, 0, 0))
    iface(ng, 'Light', 'OUTPUT', 'NodeSocketFloat')
    b = NB(ng); tl = bpy.data.node_groups['NPR_ToonLight']
    gi = b.new('NodeGroupInput', -600, 0); go = b.new('NodeGroupOutput', 400, 0)
    geo = b.new('ShaderNodeNewGeometry', -600, -250)
    ln = b.new('ShaderNodeVectorMath', -420, 120, operation='LENGTH'); b.link(gi.outputs[0], ln.inputs[0])
    gt = b.new('ShaderNodeMath', -260, 120, operation='GREATER_THAN'); gt.inputs[1].default_value = 0.5
    b.link(sock(ln.outputs, 'Value'), gt.inputs[0])
    mx = b.new('ShaderNodeMix', -260, -60, data_type='VECTOR')
    b.link(gt.outputs[0], sock(mx.inputs, 'Factor', 'VALUE'))
    b.link(geo.outputs['Normal'], sock(mx.inputs, 'A', 'VECTOR')); b.link(gi.outputs[0], sock(mx.inputs, 'B', 'VECTOR'))
    n = sock(mx.outputs, 'Result', 'VECTOR')
    neg = b.new('ShaderNodeVectorMath', -60, -160, operation='SCALE'); neg.inputs['Scale'].default_value = -1
    b.link(n, neg.inputs[0])
    a = b.new('ShaderNodeGroup', 60, 60); a.node_tree = tl; b.link(n, a.inputs[0])
    c = b.new('ShaderNodeGroup', 60, -160); c.node_tree = tl; b.link(neg.outputs[0], c.inputs[0])
    sub = b.new('ShaderNodeMath', 220, 0, operation='SUBTRACT'); b.link(a.outputs[0], sub.inputs[0]); b.link(c.outputs[0], sub.inputs[1])
    ma = b.new('ShaderNodeMath', 320, 0, operation='MULTIPLY_ADD'); ma.inputs[1].default_value = 0.5; ma.inputs[2].default_value = 0.5
    b.link(sub.outputs[0], ma.inputs[0]); b.link(ma.outputs[0], go.inputs[0])
    return ng

def ng_surface():
    """Main NPR surface. Light = sun only (world lighting is black for non-camera rays).
    Shadow side = base * cool tint (not black), lit side = base * warm tint,
    a saturated band on the terminator (anime 'colour line'), soft AO in creases."""
    ng = fresh_group('NPR_Surface', 'ShaderNodeTree')
    iface(ng, 'Base Color', 'INPUT', 'NodeSocketColor', (0.6, 0.6, 0.6, 1))
    iface(ng, 'Normal', 'INPUT', 'NodeSocketVector', (0, 0, 0))
    iface(ng, 'Light Override', 'INPUT', 'NodeSocketFloat', -1.0)
    iface(ng, 'Step', 'INPUT', 'NodeSocketFloat', 0.16, 0, 1)
    iface(ng, 'Softness', 'INPUT', 'NodeSocketFloat', 0.05, 0, 1)
    iface(ng, 'Shadow Tint', 'INPUT', 'NodeSocketColor', (0.50, 0.56, 0.80, 1))
    iface(ng, 'Light Tint', 'INPUT', 'NodeSocketColor', (1.06, 1.00, 0.88, 1))
    iface(ng, 'Terminator', 'INPUT', 'NodeSocketFloat', 0.35, 0, 1)
    iface(ng, 'AO Strength', 'INPUT', 'NodeSocketFloat', 0.45, 0, 1)
    iface(ng, 'AO Distance', 'INPUT', 'NodeSocketFloat', 0.6, 0, 10)
    iface(ng, 'Emission', 'INPUT', 'NodeSocketColor', (0, 0, 0, 1))
    iface(ng, 'Shader', 'OUTPUT', 'NodeSocketShader')
    iface(ng, 'Color', 'OUTPUT', 'NodeSocketColor')
    iface(ng, 'Lit Mask', 'OUTPUT', 'NodeSocketFloat')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -1400, 0); go = b.new('NodeGroupOutput', 900, 0)
    # light
    tl = b.new('ShaderNodeGroup', -1150, 250, label='Sun light (shadow incl.)'); tl.node_tree = bpy.data.node_groups['NPR_ToonLight']
    b.link(gi.outputs['Normal'], tl.inputs[0])
    # optional override (>=0) - used by foliage that computes its own light
    ov = b.new('ShaderNodeMath', -1150, 80, operation='GREATER_THAN'); ov.inputs[1].default_value = -0.5
    b.link(gi.outputs['Light Override'], ov.inputs[0])
    lsel = b.new('ShaderNodeMix', -980, 200, data_type='FLOAT')
    b.link(ov.outputs[0], sock(lsel.inputs, 'Factor', 'VALUE'))
    b.link(tl.outputs[0], sock(lsel.inputs, 'A', 'VALUE')); b.link(gi.outputs['Light Override'], sock(lsel.inputs, 'B', 'VALUE'))
    L = sock(lsel.outputs, 'Result', 'VALUE')
    lo = b.new('ShaderNodeMath', -980, 20, operation='SUBTRACT'); b.link(gi.outputs['Step'], lo.inputs[0]); b.link(gi.outputs['Softness'], lo.inputs[1])
    hi = b.new('ShaderNodeMath', -980, -120, operation='ADD'); b.link(gi.outputs['Step'], hi.inputs[0]); b.link(gi.outputs['Softness'], hi.inputs[1])
    mr = b.new('ShaderNodeMapRange', -800, 120, interpolation_type='SMOOTHSTEP', label='Toon step')
    b.link(L, mr.inputs['Value']); b.link(lo.outputs[0], mr.inputs['From Min']); b.link(hi.outputs[0], mr.inputs['From Max'])
    t = mr.outputs['Result']
    b.frame('1 LIGHT -> TOON STEP', [tl, ov, lsel, lo, hi, mr], (0.25, 0.3, 0.45))
    # colours
    sh = b.new('ShaderNodeMix', -560, -150, data_type='RGBA', blend_type='MULTIPLY', label='Shadow = base x cool tint')
    sock(sh.inputs, 'Factor', 'VALUE').default_value = 1
    b.link(gi.outputs['Base Color'], sock(sh.inputs, 'A', 'RGBA')); b.link(gi.outputs['Shadow Tint'], sock(sh.inputs, 'B', 'RGBA'))
    shs = b.new('ShaderNodeHueSaturation', -380, -150, label='Shadow saturate'); shs.inputs['Saturation'].default_value = 1.18
    b.link(sock(sh.outputs, 'Result', 'RGBA'), shs.inputs['Color'])
    lt = b.new('ShaderNodeMix', -560, 120, data_type='RGBA', blend_type='MULTIPLY', label='Lit = base x warm tint')
    sock(lt.inputs, 'Factor', 'VALUE').default_value = 1
    b.link(gi.outputs['Base Color'], sock(lt.inputs, 'A', 'RGBA')); b.link(gi.outputs['Light Tint'], sock(lt.inputs, 'B', 'RGBA'))
    mixc = b.new('ShaderNodeMix', -200, 0, data_type='RGBA', label='Toon mix')
    b.link(t, sock(mixc.inputs, 'Factor', 'VALUE'))
    b.link(shs.outputs[0], sock(mixc.inputs, 'A', 'RGBA')); b.link(sock(lt.outputs, 'Result', 'RGBA'), sock(mixc.inputs, 'B', 'RGBA'))
    b.frame('2 SHADOW / LIGHT COLOURS', [sh, shs, lt, mixc], (0.35, 0.3, 0.25))
    # terminator band: 1-|2t-1|
    t2 = b.new('ShaderNodeMath', -380, 380, operation='MULTIPLY_ADD'); t2.inputs[1].default_value = 2; t2.inputs[2].default_value = -1
    b.link(t, t2.inputs[0])
    ab = b.new('ShaderNodeMath', -240, 380, operation='ABSOLUTE'); b.link(t2.outputs[0], ab.inputs[0])
    inv = b.new('ShaderNodeMath', -100, 380, operation='SUBTRACT'); inv.inputs[0].default_value = 1; b.link(ab.outputs[0], inv.inputs[1])
    bm = b.new('ShaderNodeMath', 40, 380, operation='MULTIPLY'); b.link(inv.outputs[0], bm.inputs[0]); b.link(gi.outputs['Terminator'], bm.inputs[1])
    sat = b.new('ShaderNodeHueSaturation', 40, 160, label='Terminator colour'); sat.inputs['Saturation'].default_value = 1.6; sat.inputs['Value'].default_value = 1.05
    sat.inputs['Hue'].default_value = 0.49
    b.link(sock(mixc.outputs, 'Result', 'RGBA'), sat.inputs['Color'])
    tm = b.new('ShaderNodeMix', 200, 60, data_type='RGBA')
    b.link(bm.outputs[0], sock(tm.inputs, 'Factor', 'VALUE'))
    b.link(sock(mixc.outputs, 'Result', 'RGBA'), sock(tm.inputs, 'A', 'RGBA')); b.link(sat.outputs[0], sock(tm.inputs, 'B', 'RGBA'))
    b.frame('3 TERMINATOR BAND', [t2, ab, inv, bm, sat, tm], (0.45, 0.3, 0.3))
    # AO
    ao = b.new('ShaderNodeAmbientOcclusion', 200, -260, samples=8)
    b.link(gi.outputs['AO Distance'], ao.inputs['Distance'])
    aoi = b.new('ShaderNodeMath', 360, -260, operation='SUBTRACT'); aoi.inputs[0].default_value = 1; b.link(ao.outputs['AO'], aoi.inputs[1])
    aom = b.new('ShaderNodeMath', 500, -260, operation='MULTIPLY'); b.link(aoi.outputs[0], aom.inputs[0]); b.link(gi.outputs['AO Strength'], aom.inputs[1])
    aof = b.new('ShaderNodeMath', 640, -260, operation='SUBTRACT'); aof.inputs[0].default_value = 1; b.link(aom.outputs[0], aof.inputs[1])
    aomul = b.new('ShaderNodeMix', 640, -60, data_type='RGBA', blend_type='MULTIPLY'); sock(aomul.inputs, 'Factor', 'VALUE').default_value = 1
    b.link(sock(tm.outputs, 'Result', 'RGBA'), sock(aomul.inputs, 'A', 'RGBA'))
    cmb = b.new('ShaderNodeCombineColor', 500, -420)
    for i in range(3): b.link(aof.outputs[0], cmb.inputs[i])
    b.link(cmb.outputs[0], sock(aomul.inputs, 'B', 'RGBA'))
    b.frame('4 SOFT AO (no black lines)', [ao, aoi, aom, aof, aomul, cmb], (0.3, 0.4, 0.3))
    add = b.new('ShaderNodeMix', 760, 100, data_type='RGBA', blend_type='ADD'); sock(add.inputs, 'Factor', 'VALUE').default_value = 1
    b.link(sock(aomul.outputs, 'Result', 'RGBA'), sock(add.inputs, 'A', 'RGBA')); b.link(gi.outputs['Emission'], sock(add.inputs, 'B', 'RGBA'))
    iface(ng, 'Fog Amount', 'INPUT', 'NodeSocketFloat', 1.0, 0, 2)
    fg = b.new('ShaderNodeGroup', 800, 300, label='Atmos fog'); fg.node_tree = bpy.data.node_groups['NPR_AtmosFog']
    b.link(sock(add.outputs, 'Result', 'RGBA'), fg.inputs['Color']); b.link(gi.outputs['Fog Amount'], fg.inputs['Amount'])
    em = b.new('ShaderNodeEmission', 900, 200)
    b.link(fg.outputs[0], em.inputs['Color'])
    go.location = (1100, 100)
    b.link(em.outputs[0], go.inputs['Shader']); b.link(sock(add.outputs, 'Result', 'RGBA'), go.inputs['Color']); b.link(t, go.inputs['Lit Mask'])
    return ng

def ng_ground_color(palette=None):
    """Large painterly colour patches in WORLD space -> ground and grass share them (no seam)."""
    p = palette or ['#3F7A3A', '#5E9A3E', '#86B648', '#B4C85A']
    ng = fresh_group('NPR_GroundColor', 'ShaderNodeTree')
    iface(ng, 'Scale', 'INPUT', 'NodeSocketFloat', 0.035)
    iface(ng, 'Color', 'OUTPUT', 'NodeSocketColor')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -800, 0); go = b.new('NodeGroupOutput', 400, 0)
    geo = b.new('ShaderNodeNewGeometry', -800, 200)
    nz = b.new('ShaderNodeTexNoise', -560, 150, noise_dimensions='2D'); nz.inputs['Detail'].default_value = 3; nz.inputs['Roughness'].default_value = 0.55
    b.link(geo.outputs['Position'], nz.inputs['Vector']); b.link(gi.outputs['Scale'], nz.inputs['Scale'])
    nz2 = b.new('ShaderNodeTexNoise', -560, -150, noise_dimensions='2D'); nz2.inputs['Scale'].default_value = 0.6; nz2.inputs['Detail'].default_value = 1
    b.link(geo.outputs['Position'], nz2.inputs['Vector'])
    mixn = b.new('ShaderNodeMath', -340, 0, operation='MULTIPLY_ADD'); mixn.inputs[1].default_value = 0.18
    b.link(nz2.outputs['Factor'], mixn.inputs[0]); b.link(nz.outputs['Factor'], mixn.inputs[2])
    ramp = b.new('ShaderNodeValToRGB', -150, 0)
    ramp.color_ramp.interpolation = 'EASE'
    els = ramp.color_ramp.elements
    pos = [0.38, 0.5, 0.6, 0.72]
    els[0].position = pos[0]; els[0].color = hexlin(p[0]); els[1].position = pos[-1]; els[1].color = hexlin(p[-1])
    for q, c in zip(pos[1:-1], p[1:-1]):
        e = els.new(q); e.color = hexlin(c)
    b.link(mixn.outputs[0], ramp.inputs[0]); b.link(ramp.outputs[0], go.inputs[0])
    return ng

def ng_fog(color='#C8DDEA', start=30.0, falloff=260.0, maximum=0.78, height_ref=0.0, height_falloff=60.0):
    """Atmospheric perspective inside every material (camera distance + height), UE5-friendly
    (same maths as Exponential Height Fog). Edit the values inside this ONE group to restyle the scene."""
    ng = fresh_group('NPR_AtmosFog', 'ShaderNodeTree')
    iface(ng, 'Color', 'INPUT', 'NodeSocketColor', (1, 1, 1, 1))
    iface(ng, 'Amount', 'INPUT', 'NodeSocketFloat', 1.0, 0, 2)
    iface(ng, 'Color', 'OUTPUT', 'NodeSocketColor')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -900, 0); go = b.new('NodeGroupOutput', 500, 0)
    cd = b.new('ShaderNodeCameraData', -900, 250)
    d0 = b.new('ShaderNodeMath', -700, 250, operation='SUBTRACT', label='dist - start'); d0.inputs[1].default_value = start
    b.link(cd.outputs['View Distance'], d0.inputs[0])
    d1 = b.new('ShaderNodeMath', -550, 250, operation='MAXIMUM'); d1.inputs[1].default_value = 0; b.link(d0.outputs[0], d1.inputs[0])
    d2 = b.new('ShaderNodeMath', -400, 250, operation='DIVIDE', label='/ falloff'); d2.inputs[1].default_value = falloff; b.link(d1.outputs[0], d2.inputs[0])
    d3 = b.new('ShaderNodeMath', -250, 250, operation='MULTIPLY'); d3.inputs[1].default_value = -1; b.link(d2.outputs[0], d3.inputs[0])
    ex = b.new('ShaderNodeMath', -100, 250, operation='EXPONENT'); b.link(d3.outputs[0], ex.inputs[0])
    inv = b.new('ShaderNodeMath', 40, 250, operation='SUBTRACT'); inv.inputs[0].default_value = 1; b.link(ex.outputs[0], inv.inputs[1])
    # height: lower = denser
    geo = b.new('ShaderNodeNewGeometry', -900, -150)
    sz = b.new('ShaderNodeSeparateXYZ', -700, -150); b.link(geo.outputs['Position'], sz.inputs[0])
    hm = b.new('ShaderNodeMapRange', -500, -150, label='height thinning'); hm.inputs['From Min'].default_value = height_ref
    hm.inputs['From Max'].default_value = height_ref + height_falloff; hm.inputs['To Min'].default_value = 1.0; hm.inputs['To Max'].default_value = 0.55
    b.link(sz.outputs['Z'], hm.inputs['Value'])
    f1 = b.new('ShaderNodeMath', 180, 150, operation='MULTIPLY'); b.link(inv.outputs[0], f1.inputs[0]); b.link(hm.outputs['Result'], f1.inputs[1])
    f2 = b.new('ShaderNodeMath', 300, 150, operation='MULTIPLY', label='max'); f2.inputs[1].default_value = maximum; b.link(f1.outputs[0], f2.inputs[0])
    f3 = b.new('ShaderNodeMath', 300, 0, operation='MULTIPLY'); b.link(f2.outputs[0], f3.inputs[0]); b.link(gi.outputs['Amount'], f3.inputs[1])
    mx = b.new('ShaderNodeMix', 400, -100, data_type='RGBA', label='fog colour')
    b.link(f3.outputs[0], sock(mx.inputs, 'Factor', 'VALUE'))
    b.link(gi.outputs['Color'], sock(mx.inputs, 'A', 'RGBA')); sock(mx.inputs, 'B', 'RGBA').default_value = hexlin(color)
    go.location = (600, -100)
    b.link(sock(mx.outputs, 'Result', 'RGBA'), go.inputs[0])
    return ng

def fog_node(b, col_socket, x, y, amount=1.0):
    f = b.new('ShaderNodeGroup', x, y, label='Atmos fog'); f.node_tree = bpy.data.node_groups['NPR_AtmosFog']
    f.inputs['Amount'].default_value = amount
    b.link(col_socket, f.inputs['Color'])
    return f.outputs[0]

# ------------------------------------------------------------- materials
def mat_new(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.node_tree.nodes.clear()
    m.surface_render_method = 'DITHERED'
    return m

def mat_npr(name, base_hex=None, base_lin=None, emission=None, shadow_tint=None, light_tint=None,
            step=None, soft=None, term=None, ao=None, mat=None):
    m = mat or mat_new(name)
    if mat: m.node_tree.nodes.clear()
    b = NB(m.node_tree)
    g = b.new('ShaderNodeGroup', 0, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    g.inputs['Base Color'].default_value = base_lin or hexlin(base_hex)
    if emission: g.inputs['Emission'].default_value = emission
    if shadow_tint: g.inputs['Shadow Tint'].default_value = shadow_tint
    if light_tint: g.inputs['Light Tint'].default_value = light_tint
    if step is not None: g.inputs['Step'].default_value = step
    if soft is not None: g.inputs['Softness'].default_value = soft
    if term is not None: g.inputs['Terminator'].default_value = term
    if ao is not None: g.inputs['AO Strength'].default_value = ao
    o = b.new('ShaderNodeOutputMaterial', 300, 0)
    b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m

def convert_principled_to_npr(m, ground_names=('M_Hana_Grass',), overrides=None):
    """Asset library materials are flat Principled colours -> rebuild as NPR_Surface."""
    if not m.node_tree: return
    pr = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None)
    if pr is None or m.get('npr_done'): return
    base = tuple(pr.inputs['Base Color'].default_value)
    es = pr.inputs['Emission Strength'].default_value
    ec = tuple(pr.inputs['Emission Color'].default_value)
    m.node_tree.nodes.clear(); m['npr_done'] = 1
    if m.name in ground_names:
        (mat_ground_v2 if 'Grass Color' in bpy.data.node_groups else mat_ground)(m.name, mat=m); return
    emis = None
    if es > 0.01 and max(ec[:3]) > 0.01:
        emis = (ec[0] * es * 0.55, ec[1] * es * 0.55, ec[2] * es * 0.55, 1)
    kw = (overrides or {}).get(m.name, {})
    mat_npr(m.name, base_lin=base, emission=emis, mat=m, **kw)

def mat_ground(name='NPR_Ground', mat=None, path_attr='path'):
    m = mat or mat_new(name)
    if mat: m.node_tree.nodes.clear()
    b = NB(m.node_tree)
    gc = b.new('ShaderNodeGroup', -600, 100); gc.node_tree = bpy.data.node_groups['NPR_GroundColor']
    at = b.new('ShaderNodeAttribute', -800, -150, attribute_name=path_attr)
    geo = b.new('ShaderNodeNewGeometry', -1000, -350)
    nz = b.new('ShaderNodeTexNoise', -800, -350); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 2
    b.link(geo.outputs['Position'], nz.inputs['Vector'])
    pm = b.new('ShaderNodeMath', -600, -200, operation='MULTIPLY_ADD'); pm.inputs[1].default_value = 0.7
    b.link(nz.outputs['Factor'], pm.inputs[0]); b.link(sock(at.outputs, 'Factor'), pm.inputs[2])
    st = b.new('ShaderNodeMapRange', -420, -200, interpolation_type='SMOOTHSTEP'); st.inputs['From Min'].default_value = 0.72; st.inputs['From Max'].default_value = 0.86
    b.link(pm.outputs[0], st.inputs['Value'])
    dirt = b.new('ShaderNodeMix', -250, -40, data_type='RGBA', label='Path dirt')
    b.link(st.outputs['Result'], sock(dirt.inputs, 'Factor', 'VALUE'))
    b.link(gc.outputs[0], sock(dirt.inputs, 'A', 'RGBA'))
    dn = b.new('ShaderNodeMix', -420, -420, data_type='RGBA')
    b.link(nz.outputs['Factor'], sock(dn.inputs, 'Factor', 'VALUE'))
    sock(dn.inputs, 'A', 'RGBA').default_value = hexlin('#B99467'); sock(dn.inputs, 'B', 'RGBA').default_value = hexlin('#D8BD8C')
    b.link(sock(dn.outputs, 'Result', 'RGBA'), sock(dirt.inputs, 'B', 'RGBA'))
    g = b.new('ShaderNodeGroup', 0, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    g.inputs['AO Strength'].default_value = 0.35; g.inputs['Terminator'].default_value = 0.2
    b.link(sock(dirt.outputs, 'Result', 'RGBA'), g.inputs['Base Color'])
    o = b.new('ShaderNodeOutputMaterial', 300, 0); b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m

def mat_shadow_only(name='NPR_ShadowOnly'):
    """Invisible to camera, casts a soft canopy shadow (course trick 07-3)."""
    m = mat_new(name); m.use_transparent_shadow = True
    b = NB(m.node_tree)
    lp = b.new('ShaderNodeLightPath', -400, 200)
    tr = b.new('ShaderNodeBsdfTransparent', -200, 100)
    df = b.new('ShaderNodeBsdfDiffuse', -200, -50)
    mx = b.new('ShaderNodeMixShader', 0, 0)
    b.link(lp.outputs['Is Shadow Ray'], mx.inputs[0]); b.link(tr.outputs[0], mx.inputs[1]); b.link(df.outputs[0], mx.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 200, 0); b.link(mx.outputs[0], o.inputs['Surface'])
    return m

def _jitter_hsv(b, col_socket, rnd_socket, hue=0.025, val=0.18, x=0, y=0):
    sep = b.new('ShaderNodeSeparateXYZ', x - 300, y - 200); b.link(rnd_socket, sep.inputs[0])
    hh = b.new('ShaderNodeMath', x - 150, y - 120, operation='MULTIPLY_ADD'); hh.inputs[1].default_value = hue * 2; hh.inputs[2].default_value = 0.5 - hue
    b.link(sep.outputs[0], hh.inputs[0])
    vv = b.new('ShaderNodeMath', x - 150, y - 260, operation='MULTIPLY_ADD'); vv.inputs[1].default_value = val * 2; vv.inputs[2].default_value = 1 - val
    b.link(sep.outputs[1], vv.inputs[0])
    hsv = b.new('ShaderNodeHueSaturation', x, y)
    b.link(hh.outputs[0], hsv.inputs['Hue']); b.link(vv.outputs[0], hsv.inputs['Value']); b.link(col_socket, hsv.inputs['Color'])
    return hsv.outputs[0]

def mat_leaves(name, tex_img, ramp_hex=None, hue_shift=0.0):
    """Leaf cards: half-lambert on the BLOB normal (attr 'norm'), texture only nudges the value,
    whole canopy follows one ramp (teal core -> green -> sunny yellow-green)."""
    ramp_hex = ramp_hex or [(0.0, '#123A33'), (0.28, '#1D4A2C'), (0.5, '#3F7A2F'), (0.68, '#6FA23A'), (0.86, '#B5CF5A'), (1.0, '#E3E48A')]
    m = mat_new(name); m.use_transparent_shadow = True
    b = NB(m.node_tree)
    uv = b.new('ShaderNodeUVMap', -1400, 300, uv_map='UVMap')
    tx = b.new('ShaderNodeTexImage', -1200, 300, image=tex_img)
    b.link(uv.outputs['UV'], tx.inputs['Vector'])
    nrm = b.new('ShaderNodeAttribute', -1400, 0, attribute_type='INSTANCER', attribute_name='norm')
    rnd = b.new('ShaderNodeAttribute', -1400, -200, attribute_type='INSTANCER', attribute_name='rnd')
    hl = b.new('ShaderNodeGroup', -1150, 0); hl.node_tree = bpy.data.node_groups['NPR_HalfLambert']
    b.link(sock(nrm.outputs, 'Vector'), hl.inputs[0])
    # texture nudges value: v = mix(L, L*tex, .4)
    tm = b.new('ShaderNodeMath', -950, 120, operation='MULTIPLY'); b.link(hl.outputs[0], tm.inputs[0]); b.link(tx.outputs['Color'], tm.inputs[1])
    mv = b.new('ShaderNodeMix', -800, 40, data_type='FLOAT'); sock(mv.inputs, 'Factor', 'VALUE').default_value = 0.4
    b.link(hl.outputs[0], sock(mv.inputs, 'A', 'VALUE')); b.link(tm.outputs[0], sock(mv.inputs, 'B', 'VALUE'))
    ao = b.new('ShaderNodeAmbientOcclusion', -950, -120, samples=8); ao.inputs['Distance'].default_value = 1.2
    aom = b.new('ShaderNodeMath', -800, -120, operation='MULTIPLY_ADD'); aom.inputs[1].default_value = 0.35; aom.inputs[2].default_value = 0.65
    b.link(ao.outputs['AO'], aom.inputs[0])
    vm = b.new('ShaderNodeMath', -650, 0, operation='MULTIPLY'); b.link(sock(mv.outputs, 'Result', 'VALUE'), vm.inputs[0]); b.link(aom.outputs[0], vm.inputs[1])
    ramp = b.new('ShaderNodeValToRGB', -480, 0); ramp.color_ramp.interpolation = 'EASE'
    els = ramp.color_ramp.elements
    els[0].position = ramp_hex[0][0]; els[0].color = hexlin(ramp_hex[0][1]); els[1].position = ramp_hex[-1][0]; els[1].color = hexlin(ramp_hex[-1][1])
    for q, c in ramp_hex[1:-1]:
        e = els.new(q); e.color = hexlin(c)
    b.link(vm.outputs[0], ramp.inputs[0])
    col = ramp.outputs[0]
    if hue_shift:
        hs = b.new('ShaderNodeHueSaturation', -300, 150); hs.inputs['Hue'].default_value = 0.5 + hue_shift
        b.link(col, hs.inputs['Color']); col = hs.outputs[0]
    jit = _jitter_hsv(b, col, sock(rnd.outputs, 'Vector'), 0.022, 0.16, x=-120, y=0)
    em = b.new('ShaderNodeEmission', 60, 0); b.link(fog_node(b, jit, -60, 150), em.inputs['Color'])
    tr = b.new('ShaderNodeBsdfTransparent', 60, -150)
    lp = b.new('ShaderNodeLightPath', -150, 400)
    # alpha clip at .5 and fully transparent for shadow rays (blob casts shadow instead)
    ac = b.new('ShaderNodeMath', -150, 250, operation='GREATER_THAN'); ac.inputs[1].default_value = 0.5
    b.link(tx.outputs['Alpha'], ac.inputs[0])
    ns = b.new('ShaderNodeMath', 0, 300, operation='SUBTRACT'); ns.inputs[0].default_value = 1; b.link(lp.outputs['Is Shadow Ray'], ns.inputs[1])
    fa = b.new('ShaderNodeMath', 150, 280, operation='MULTIPLY'); b.link(ac.outputs[0], fa.inputs[0]); b.link(ns.outputs[0], fa.inputs[1])
    mx = b.new('ShaderNodeMixShader', 250, 0)
    b.link(fa.outputs[0], mx.inputs[0]); b.link(tr.outputs[0], mx.inputs[1]); b.link(em.outputs[0], mx.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 450, 0); b.link(mx.outputs[0], o.inputs['Surface'])
    return m

def mat_grass(name, tex_img):
    """Grass cards share NPR_GroundColor with the terrain and take the GROUND normal ('norm')."""
    m = mat_new(name); m.use_transparent_shadow = True
    b = NB(m.node_tree)
    uv = b.new('ShaderNodeUVMap', -1200, 300, uv_map='UVMap')
    tx = b.new('ShaderNodeTexImage', -1000, 300, image=tex_img, interpolation='Closest')
    b.link(uv.outputs['UV'], tx.inputs['Vector'])
    gc = b.new('ShaderNodeGroup', -1000, 0); gc.node_tree = bpy.data.node_groups['NPR_GroundColor']
    # height gradient stored in texture red: root darker, tip lighter + warmer
    hm = b.new('ShaderNodeMapRange', -800, 200); hm.inputs['To Min'].default_value = 0.72; hm.inputs['To Max'].default_value = 1.18
    b.link(tx.outputs['Color'], hm.inputs['Value'])
    cb = b.new('ShaderNodeCombineColor', -650, 200)
    for i in range(3): b.link(hm.outputs['Result'], cb.inputs[i])
    mul = b.new('ShaderNodeMix', -500, 50, data_type='RGBA', blend_type='MULTIPLY'); sock(mul.inputs, 'Factor', 'VALUE').default_value = 1
    b.link(gc.outputs[0], sock(mul.inputs, 'A', 'RGBA')); b.link(cb.outputs[0], sock(mul.inputs, 'B', 'RGBA'))
    rnd = b.new('ShaderNodeAttribute', -800, -300, attribute_type='INSTANCER', attribute_name='rnd')
    jit = _jitter_hsv(b, sock(mul.outputs, 'Result', 'RGBA'), sock(rnd.outputs, 'Vector'), 0.017, 0.09, x=-250, y=0)
    nrm = b.new('ShaderNodeAttribute', -500, -350, attribute_type='INSTANCER', attribute_name='norm')
    g = b.new('ShaderNodeGroup', 0, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    g.inputs['AO Strength'].default_value = 0.25; g.inputs['Terminator'].default_value = 0.2
    b.link(jit, g.inputs['Base Color']); b.link(sock(nrm.outputs, 'Vector'), g.inputs['Normal'])
    tr = b.new('ShaderNodeBsdfTransparent', 200, -150)
    ac = b.new('ShaderNodeMath', 0, 250, operation='GREATER_THAN'); ac.inputs[1].default_value = 0.5
    b.link(tx.outputs['Alpha'], ac.inputs[0])
    mx = b.new('ShaderNodeMixShader', 350, 0)
    b.link(ac.outputs[0], mx.inputs[0]); b.link(tr.outputs[0], mx.inputs[1]); b.link(g.outputs['Shader'], mx.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 550, 0); b.link(mx.outputs[0], o.inputs['Surface'])
    return m

def world_npr(top='#3E86D6', mid='#86BCE8', horizon='#DCEBF2', ground_amb=(0, 0, 0, 1), strength=1.0):
    """Light Path trick: camera sees the painted sky, objects receive no world light."""
    w = bpy.data.worlds.get('NPR_World') or bpy.data.worlds.new('NPR_World')
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); b = NB(nt)
    tc = b.new('ShaderNodeTexCoord', -900, 0)
    sep = b.new('ShaderNodeSeparateXYZ', -700, 0); b.link(tc.outputs['Generated'], sep.inputs[0])
    ramp = b.new('ShaderNodeValToRGB', -500, 0); ramp.color_ramp.interpolation = 'EASE'
    e = ramp.color_ramp.elements
    e[0].position = 0.0; e[0].color = hexlin(horizon); e[1].position = 0.55; e[1].color = hexlin(top)
    em = e.new(0.16); em.color = hexlin(mid)
    b.link(sep.outputs['Z'], ramp.inputs[0])
    lp = b.new('ShaderNodeLightPath', -500, 250)
    mx = b.new('ShaderNodeMix', -250, 100, data_type='RGBA')
    b.link(lp.outputs['Is Camera Ray'], sock(mx.inputs, 'Factor', 'VALUE'))
    sock(mx.inputs, 'A', 'RGBA').default_value = ground_amb
    b.link(ramp.outputs[0], sock(mx.inputs, 'B', 'RGBA'))
    bg = b.new('ShaderNodeBackground', 0, 100); bg.inputs['Strength'].default_value = strength
    b.link(sock(mx.outputs, 'Result', 'RGBA'), bg.inputs['Color'])
    o = b.new('ShaderNodeOutputWorld', 200, 100); b.link(bg.outputs[0], o.inputs['Surface'])
    return w

# ------------------------------------------------------- geometry nodes
def ng_foliage_cards():
    ng = fresh_group('NPR_FoliageCards', 'GeometryNodeTree')
    iface(ng, 'Geometry', 'INPUT', 'NodeSocketGeometry')
    iface(ng, 'Density', 'INPUT', 'NodeSocketFloat', 30.0, 0)
    iface(ng, 'Distance Min', 'INPUT', 'NodeSocketFloat', 0.1, 0)
    iface(ng, 'Card Size', 'INPUT', 'NodeSocketFloat', 0.9, 0)
    iface(ng, 'Size Random', 'INPUT', 'NodeSocketFloat', 0.35, 0, 1)
    iface(ng, 'Push Out', 'INPUT', 'NodeSocketFloat', 0.08)
    iface(ng, 'Seed', 'INPUT', 'NodeSocketInt', 0)
    iface(ng, 'Leaf Material', 'INPUT', 'NodeSocketMaterial')
    iface(ng, 'Shadow Material', 'INPUT', 'NodeSocketMaterial')
    iface(ng, 'Shadow Scale', 'INPUT', 'NodeSocketFloat', 0.88)
    iface(ng, 'Geometry', 'OUTPUT', 'NodeSocketGeometry')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -1400, 0); go = b.new('NodeGroupOutput', 900, 0)
    dist = b.new('GeometryNodeDistributePointsOnFaces', -1100, 200, distribute_method='POISSON')
    b.link(gi.outputs['Geometry'], dist.inputs['Mesh']); b.link(gi.outputs['Density'], dist.inputs['Density Max'])
    b.link(gi.outputs['Distance Min'], dist.inputs['Distance Min']); b.link(gi.outputs['Seed'], dist.inputs['Seed'])
    selfo = b.new('GeometryNodeSelfObject', -1100, -150)
    oi = b.new('GeometryNodeObjectInfo', -900, -150, transform_space='ORIGINAL'); b.link(selfo.outputs[0], oi.inputs['Object'])
    rv = b.new('FunctionNodeRotateVector', -700, 0); b.link(dist.outputs['Normal'], rv.inputs['Vector']); b.link(oi.outputs['Rotation'], rv.inputs['Rotation'])
    st = b.new('GeometryNodeStoreNamedAttribute', -500, 200, data_type='FLOAT_VECTOR', domain='POINT')
    st.inputs['Name'].default_value = 'norm'
    b.link(dist.outputs['Points'], st.inputs['Geometry']); b.link(rv.outputs[0], sock(st.inputs, 'Value', 'VECTOR'))
    rnd = b.new('FunctionNodeRandomValue', -700, -250, data_type='FLOAT_VECTOR')
    b.link(gi.outputs['Seed'], sock(rnd.inputs, 'Seed'))
    st2 = b.new('GeometryNodeStoreNamedAttribute', -300, 200, data_type='FLOAT_VECTOR', domain='POINT')
    st2.inputs['Name'].default_value = 'rnd'
    b.link(st.outputs[0], st2.inputs['Geometry']); b.link(sock(rnd.outputs, 'Value', 'VECTOR'), sock(st2.inputs, 'Value', 'VECTOR'))
    # push points outward along normal
    sc = b.new('ShaderNodeVectorMath', -500, -50, operation='SCALE'); b.link(dist.outputs['Normal'], sc.inputs[0]); b.link(gi.outputs['Push Out'], sc.inputs['Scale'])
    sp = b.new('GeometryNodeSetPosition', -120, 200); b.link(st2.outputs[0], sp.inputs['Geometry']); b.link(sc.outputs[0], sp.inputs['Offset'])
    b.frame('1 POINTS + NORMAL TRANSFER (norm, rnd)', [dist, selfo, oi, rv, st, rnd, st2, sc, sp], (0.25, 0.35, 0.25))
    # card
    grid = b.new('GeometryNodeMeshGrid', -500, -450); grid.inputs['Size X'].default_value = 1; grid.inputs['Size Y'].default_value = 1
    grid.inputs['Vertices X'].default_value = 2; grid.inputs['Vertices Y'].default_value = 2
    suv = b.new('GeometryNodeStoreNamedAttribute', -300, -450, data_type='FLOAT2', domain='CORNER'); suv.inputs['Name'].default_value = 'UVMap'
    b.link(grid.outputs['Mesh'], suv.inputs['Geometry']); b.link(grid.outputs['UV Map'], sock(suv.inputs, 'Value', 'VECTOR'))
    sm = b.new('GeometryNodeSetMaterial', -120, -450); b.link(suv.outputs[0], sm.inputs['Geometry']); b.link(gi.outputs['Leaf Material'], sm.inputs['Material'])
    # rotation = active camera (relative)
    cam = b.new('GeometryNodeInputActiveCamera', -500, -700)
    co = b.new('GeometryNodeObjectInfo', -300, -700, transform_space='RELATIVE'); b.link(cam.outputs[0], co.inputs['Object'])
    rs = b.new('FunctionNodeRandomValue', -300, -900, data_type='FLOAT')
    b.link(gi.outputs['Seed'], sock(rs.inputs, 'Seed'))
    s1 = b.new('ShaderNodeMath', -460, -1000, operation='SUBTRACT'); s1.inputs[0].default_value = 1; b.link(gi.outputs['Size Random'], s1.inputs[1])
    s2 = b.new('ShaderNodeMath', -460, -1120, operation='ADD'); s2.inputs[0].default_value = 1; b.link(gi.outputs['Size Random'], s2.inputs[1])
    b.link(s1.outputs[0], sock(rs.inputs, 'Min', 'VALUE')); b.link(s2.outputs[0], sock(rs.inputs, 'Max', 'VALUE'))
    smul = b.new('ShaderNodeMath', -120, -900, operation='MULTIPLY'); b.link(sock(rs.outputs, 'Value', 'VALUE'), smul.inputs[0]); b.link(gi.outputs['Card Size'], smul.inputs[1])
    iop = b.new('GeometryNodeInstanceOnPoints', 100, 100)
    b.link(sp.outputs[0], iop.inputs['Points']); b.link(sm.outputs[0], iop.inputs['Instance'])
    b.link(co.outputs['Rotation'], iop.inputs['Rotation']); b.link(smul.outputs[0], iop.inputs['Scale'])
    # random roll around the card normal (brush variety)
    rr = b.new('FunctionNodeRandomValue', 100, -250, data_type='FLOAT'); sock(rr.inputs, 'Max', 'VALUE').default_value = 6.283
    b.link(gi.outputs['Seed'], sock(rr.inputs, 'Seed'))
    ce = b.new('ShaderNodeCombineXYZ', 250, -250); b.link(sock(rr.outputs, 'Value', 'VALUE'), ce.inputs['Z'])
    e2r = b.new('FunctionNodeEulerToRotation', 400, -250); b.link(ce.outputs[0], e2r.inputs[0])
    ri = b.new('GeometryNodeRotateInstances', 400, 100); b.link(iop.outputs[0], ri.inputs['Instances']); b.link(e2r.outputs[0], ri.inputs['Rotation'])
    ri.inputs['Local Space'].default_value = True
    b.frame('2 CAMERA-FACING CARDS (Active Camera)', [grid, suv, sm, cam, co, rs, s1, s2, smul, iop, rr, ce, e2r, ri], (0.25, 0.3, 0.4))
    # shadow blob
    tf = b.new('GeometryNodeTransform', 400, 400); b.link(gi.outputs['Geometry'], tf.inputs['Geometry'])
    cs = b.new('ShaderNodeCombineXYZ', 250, 500)
    for k in 'XYZ': b.link(gi.outputs['Shadow Scale'], cs.inputs[k])
    b.link(cs.outputs[0], tf.inputs['Scale'])
    ssm = b.new('GeometryNodeSetMaterial', 600, 400); b.link(tf.outputs[0], ssm.inputs['Geometry']); b.link(gi.outputs['Shadow Material'], ssm.inputs['Material'])
    b.frame('3 SHADOW-ONLY BLOB', [tf, cs, ssm], (0.35, 0.3, 0.3))
    j = b.new('GeometryNodeJoinGeometry', 750, 0); b.link(ri.outputs[0], j.inputs[0]); b.link(ssm.outputs[0], j.inputs[0])
    b.link(j.outputs[0], go.inputs[0])
    return ng

def ng_grass_scatter():
    """Grass cards on a ground mesh. Density x point attribute 'grassmask'. Cards upright, yaw to camera.
    Stores 'norm' (ground normal) so grass shades as the ground, 'rnd' for hue jitter."""
    ng = fresh_group('NPR_GrassScatter', 'GeometryNodeTree')
    iface(ng, 'Geometry', 'INPUT', 'NodeSocketGeometry')
    iface(ng, 'Density', 'INPUT', 'NodeSocketFloat', 30.0, 0)
    iface(ng, 'Width', 'INPUT', 'NodeSocketFloat', 0.5, 0)
    iface(ng, 'Height', 'INPUT', 'NodeSocketFloat', 0.4, 0)
    iface(ng, 'Size Random', 'INPUT', 'NodeSocketFloat', 0.35, 0, 1)
    iface(ng, 'Seed', 'INPUT', 'NodeSocketInt', 0)
    iface(ng, 'Material', 'INPUT', 'NodeSocketMaterial')
    iface(ng, 'Mask Name', 'INPUT', 'NodeSocketString', 'grassmask')
    iface(ng, 'Geometry', 'OUTPUT', 'NodeSocketGeometry')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -1200, 0); go = b.new('NodeGroupOutput', 900, 0)
    na = b.new('GeometryNodeInputNamedAttribute', -1000, -200, data_type='FLOAT'); b.link(gi.outputs['Mask Name'], na.inputs['Name'])
    dist = b.new('GeometryNodeDistributePointsOnFaces', -800, 100, distribute_method='RANDOM')
    b.link(gi.outputs['Geometry'], dist.inputs['Mesh']); b.link(gi.outputs['Density'], dist.inputs['Density'])
    b.link(gi.outputs['Seed'], dist.inputs['Seed'])
    msk = b.new('ShaderNodeMath', -800, -200, operation='MULTIPLY'); b.link(sock(na.outputs, 'Attribute'), msk.inputs[0]); b.link(gi.outputs['Density'], msk.inputs[1])
    b.link(msk.outputs[0], dist.inputs['Density'])
    st = b.new('GeometryNodeStoreNamedAttribute', -550, 100, data_type='FLOAT_VECTOR', domain='POINT'); st.inputs['Name'].default_value = 'norm'
    b.link(dist.outputs['Points'], st.inputs['Geometry']); b.link(dist.outputs['Normal'], sock(st.inputs, 'Value', 'VECTOR'))
    rnd = b.new('FunctionNodeRandomValue', -700, -400, data_type='FLOAT_VECTOR'); b.link(gi.outputs['Seed'], sock(rnd.inputs, 'Seed'))
    st2 = b.new('GeometryNodeStoreNamedAttribute', -350, 100, data_type='FLOAT_VECTOR', domain='POINT'); st2.inputs['Name'].default_value = 'rnd'
    b.link(st.outputs[0], st2.inputs['Geometry']); b.link(sock(rnd.outputs, 'Value', 'VECTOR'), sock(st2.inputs, 'Value', 'VECTOR'))
    # card: 1x1 grid, bottom at origin, standing up (normal -Y)
    grid = b.new('GeometryNodeMeshGrid', -700, -650); grid.inputs['Size X'].default_value = 1; grid.inputs['Size Y'].default_value = 1
    grid.inputs['Vertices X'].default_value = 2; grid.inputs['Vertices Y'].default_value = 2
    suv = b.new('GeometryNodeStoreNamedAttribute', -500, -650, data_type='FLOAT2', domain='CORNER'); suv.inputs['Name'].default_value = 'UVMap'
    b.link(grid.outputs['Mesh'], suv.inputs['Geometry']); b.link(grid.outputs['UV Map'], sock(suv.inputs, 'Value', 'VECTOR'))
    tf = b.new('GeometryNodeTransform', -300, -650); tf.inputs['Translation'].default_value = (0, 0.5, -0.04)
    tf2 = b.new('GeometryNodeTransform', -150, -650); tf2.inputs['Rotation'].default_value = (math.pi / 2, 0, 0)
    b.link(suv.outputs[0], tf.inputs['Geometry']); b.link(tf.outputs[0], tf2.inputs['Geometry'])
    sm = b.new('GeometryNodeSetMaterial', 0, -650); b.link(tf2.outputs[0], sm.inputs['Geometry']); b.link(gi.outputs['Material'], sm.inputs['Material'])
    # yaw towards active camera
    cam = b.new('GeometryNodeInputActiveCamera', -700, -900)
    co = b.new('GeometryNodeObjectInfo', -500, -900, transform_space='RELATIVE'); b.link(cam.outputs[0], co.inputs['Object'])
    r2e = b.new('FunctionNodeRotationToEuler', -300, -900); b.link(co.outputs['Rotation'], r2e.inputs[0])
    sx = b.new('ShaderNodeSeparateXYZ', -150, -900); b.link(r2e.outputs[0], sx.inputs[0])
    jit = b.new('FunctionNodeRandomValue', -150, -1050, data_type='FLOAT'); sock(jit.inputs, 'Min', 'VALUE').default_value = -0.35; sock(jit.inputs, 'Max', 'VALUE').default_value = 0.35
    b.link(gi.outputs['Seed'], sock(jit.inputs, 'Seed'))
    az = b.new('ShaderNodeMath', 0, -950, operation='ADD'); b.link(sx.outputs['Z'], az.inputs[0]); b.link(sock(jit.outputs, 'Value', 'VALUE'), az.inputs[1])
    ce = b.new('ShaderNodeCombineXYZ', 150, -900); b.link(az.outputs[0], ce.inputs['Z'])
    e2r = b.new('FunctionNodeEulerToRotation', 300, -900); b.link(ce.outputs[0], e2r.inputs[0])
    # scale (w, w, h) * random
    rs = b.new('FunctionNodeRandomValue', 0, -1250, data_type='FLOAT'); b.link(gi.outputs['Seed'], sock(rs.inputs, 'Seed'))
    s1 = b.new('ShaderNodeMath', -150, -1250, operation='SUBTRACT'); s1.inputs[0].default_value = 1; b.link(gi.outputs['Size Random'], s1.inputs[1])
    s2 = b.new('ShaderNodeMath', -150, -1380, operation='ADD'); s2.inputs[0].default_value = 1; b.link(gi.outputs['Size Random'], s2.inputs[1])
    b.link(s1.outputs[0], sock(rs.inputs, 'Min', 'VALUE')); b.link(s2.outputs[0], sock(rs.inputs, 'Max', 'VALUE'))
    cs = b.new('ShaderNodeCombineXYZ', 150, -1250); b.link(gi.outputs['Width'], cs.inputs['X']); b.link(gi.outputs['Width'], cs.inputs['Y']); b.link(gi.outputs['Height'], cs.inputs['Z'])
    scl = b.new('ShaderNodeVectorMath', 300, -1250, operation='SCALE'); b.link(cs.outputs[0], scl.inputs[0]); b.link(sock(rs.outputs, 'Value', 'VALUE'), scl.inputs['Scale'])
    iop = b.new('GeometryNodeInstanceOnPoints', 500, 0)
    b.link(st2.outputs[0], iop.inputs['Points']); b.link(sm.outputs[0], iop.inputs['Instance'])
    b.link(e2r.outputs[0], iop.inputs['Rotation']); b.link(scl.outputs[0], iop.inputs['Scale'])
    b.link(iop.outputs[0], go.inputs[0])
    b.frame('1 DISTRIBUTE x MASK, STORE norm/rnd', [na, dist, msk, st, rnd, st2], (0.25, 0.35, 0.25))
    b.frame('2 GRASS CARD', [grid, suv, tf, tf2, sm], (0.3, 0.3, 0.4))
    b.frame('3 YAW TO CAMERA + SCALE', [cam, co, r2e, sx, jit, az, ce, e2r, rs, s1, s2, cs, scl], (0.4, 0.3, 0.3))
    return ng

def ng_instance_scatter():
    """Generic scatter of a collection on a mesh (mask attr), random yaw/scale. Used for flowers/far trees."""
    ng = fresh_group('NPR_InstanceScatter', 'GeometryNodeTree')
    iface(ng, 'Geometry', 'INPUT', 'NodeSocketGeometry')
    iface(ng, 'Collection', 'INPUT', 'NodeSocketCollection')
    iface(ng, 'Density', 'INPUT', 'NodeSocketFloat', 0.5, 0)
    iface(ng, 'Distance Min', 'INPUT', 'NodeSocketFloat', 0.5, 0)
    iface(ng, 'Scale Min', 'INPUT', 'NodeSocketFloat', 0.7)
    iface(ng, 'Scale Max', 'INPUT', 'NodeSocketFloat', 1.2)
    iface(ng, 'Seed', 'INPUT', 'NodeSocketInt', 0)
    iface(ng, 'Mask Name', 'INPUT', 'NodeSocketString', 'grassmask')
    iface(ng, 'Sink', 'INPUT', 'NodeSocketFloat', 0.0)
    iface(ng, 'Geometry', 'OUTPUT', 'NodeSocketGeometry')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -1000, 0); go = b.new('NodeGroupOutput', 700, 0)
    na = b.new('GeometryNodeInputNamedAttribute', -800, -200, data_type='FLOAT'); b.link(gi.outputs['Mask Name'], na.inputs['Name'])
    gt = b.new('ShaderNodeMath', -600, -200, operation='GREATER_THAN'); gt.inputs[1].default_value = 0.5
    b.link(sock(na.outputs, 'Attribute'), gt.inputs[0])
    dist = b.new('GeometryNodeDistributePointsOnFaces', -400, 100, distribute_method='POISSON')
    b.link(gi.outputs['Geometry'], dist.inputs['Mesh']); b.link(gi.outputs['Density'], dist.inputs['Density Max'])
    b.link(gi.outputs['Distance Min'], dist.inputs['Distance Min']); b.link(gi.outputs['Seed'], dist.inputs['Seed'])
    b.link(gt.outputs[0], dist.inputs['Selection'])
    ci = b.new('GeometryNodeCollectionInfo', -400, -250, transform_space='ORIGINAL')
    ci.inputs['Separate Children'].default_value = True; ci.inputs['Reset Children'].default_value = True
    b.link(gi.outputs['Collection'], ci.inputs['Collection'])
    rz = b.new('FunctionNodeRandomValue', -200, -400, data_type='FLOAT'); sock(rz.inputs, 'Max', 'VALUE').default_value = 6.283
    b.link(gi.outputs['Seed'], sock(rz.inputs, 'Seed'))
    ce = b.new('ShaderNodeCombineXYZ', 0, -400); b.link(sock(rz.outputs, 'Value', 'VALUE'), ce.inputs['Z'])
    e2r = b.new('FunctionNodeEulerToRotation', 150, -400); b.link(ce.outputs[0], e2r.inputs[0])
    rs = b.new('FunctionNodeRandomValue', -200, -600, data_type='FLOAT'); b.link(gi.outputs['Seed'], sock(rs.inputs, 'Seed'))
    b.link(gi.outputs['Scale Min'], sock(rs.inputs, 'Min', 'VALUE')); b.link(gi.outputs['Scale Max'], sock(rs.inputs, 'Max', 'VALUE'))
    sink = b.new('ShaderNodeCombineXYZ', -200, 300); b.link(gi.outputs['Sink'], sink.inputs['Z'])
    neg = b.new('ShaderNodeVectorMath', -50, 300, operation='SCALE'); neg.inputs['Scale'].default_value = -1; b.link(sink.outputs[0], neg.inputs[0])
    sp = b.new('GeometryNodeSetPosition', -100, 100); b.link(dist.outputs['Points'], sp.inputs['Geometry']); b.link(neg.outputs[0], sp.inputs['Offset'])
    iop = b.new('GeometryNodeInstanceOnPoints', 300, 100)
    b.link(sp.outputs[0], iop.inputs['Points']); b.link(ci.outputs[0], iop.inputs['Instance'])
    iop.inputs['Pick Instance'].default_value = True
    b.link(e2r.outputs[0], iop.inputs['Rotation']); b.link(sock(rs.outputs, 'Value', 'VALUE'), iop.inputs['Scale'])
    b.link(iop.outputs[0], go.inputs[0])
    return ng

def add_gn(obj, ng, **inputs):
    md = obj.modifiers.new(ng.name, 'NODES'); md.node_group = ng
    for k, v in inputs.items():
        ident = next(it.identifier for it in ng.interface.items_tree if getattr(it, 'in_out', '') == 'INPUT' and it.name == k)
        try:
            md[ident] = v                                   # Blender <= 4.x
        except TypeError:
            getattr(md.properties.inputs, ident).value = v  # Blender 5.x
    return md

# ------------------------------------------------------------ textures
def _save_rgba(arr, path, name):
    h, w, _ = arr.shape
    img = bpy.data.images.get(name) or bpy.data.images.new(name, w, h, alpha=True)
    if tuple(img.size) != (w, h): img.scale(w, h)
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).astype(np.float32).ravel())
    img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    img.colorspace_settings.name = 'Non-Color'
    return img

def gen_leaf_texture(path, seed=3, size=512, ss=2):
    """Brush-stroke leaf clump: almond leaves fanning from the centre. R = value variation, A = mask."""
    rng = np.random.default_rng(seed)
    S = size * ss
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32) / S - 0.5
    alpha = np.zeros((S, S), np.float32); val = np.zeros((S, S), np.float32)
    n = 11
    for i in range(n):
        ang = rng.uniform(0, 2 * np.pi)
        L = rng.uniform(0.22, 0.34); W = L * rng.uniform(0.26, 0.36)
        r0 = rng.uniform(0.0, 0.1)
        dx, dy = np.cos(ang), np.sin(ang)
        cx, cy = dx * r0, dy * r0
        u = (xx - cx) * dx + (yy - cy) * dy
        v = -(xx - cx) * dy + (yy - cy) * dx
        bend = rng.uniform(-0.25, 0.25)
        v = v - bend * (u / L) ** 2 * L
        t = np.clip(u / L, 0, 1)
        prof = W * np.sin(np.pi * t) ** 0.75
        m = (u > 0) & (u < L) & (np.abs(v) < prof)
        shade = 0.62 + 0.38 * t + rng.uniform(-0.08, 0.08)
        side = (v > 0) * 0.07       # midrib: one half slightly darker
        val = np.where(m, shade - side, val); alpha = np.maximum(alpha, m.astype(np.float32))
    # round inner fill so the clump reads as a mass
    rr = np.sqrt(xx ** 2 + yy ** 2)
    inner = rr < 0.16
    val = np.where(inner & (alpha < 0.5), 0.55, val); alpha = np.maximum(alpha, inner)
    # downsample
    alpha = alpha.reshape(size, ss, size, ss).mean((1, 3)); val = val.reshape(size, ss, size, ss).mean((1, 3))
    val = np.where(alpha > 0.01, val / np.maximum(alpha, 1e-3), 0)
    arr = np.dstack([val, val, val, alpha])
    return _save_rgba(arr, path, os.path.basename(path))

def gen_grass_texture(path, seed=5, w=256, h=256, ss=2):
    """Tapered curved blades. R = height along blade (0 root .. 1 tip) used for tip lightening."""
    rng = np.random.default_rng(seed)
    W, H = w * ss, h * ss
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    yy = 1 - yy / H; xx = xx / W         # yy: 0 bottom .. 1 top
    alpha = np.zeros((H, W), np.float32); hv = np.zeros((H, W), np.float32)
    for i in range(14):
        x0 = rng.uniform(0.12, 0.88); top = rng.uniform(0.45, 0.98); base_w = rng.uniform(0.035, 0.07)
        bend = rng.uniform(-0.28, 0.28)
        t = yy / top
        cx = x0 + bend * t ** 2
        half = base_w * np.clip(1 - t, 0, 1) ** 0.9
        m = (t >= 0) & (t <= 1) & (np.abs(xx - cx) < half)
        hv = np.where(m, np.maximum(hv, yy), hv); alpha = np.maximum(alpha, m.astype(np.float32))
    alpha = alpha.reshape(h, ss, w, ss).mean((1, 3)); hv = hv.reshape(h, ss, w, ss).mean((1, 3))
    hv = np.where(alpha > 0.01, hv / np.maximum(alpha, 1e-3), 0)
    arr = np.dstack([hv, hv, hv, alpha])
    return _save_rgba(arr, path, os.path.basename(path))

def build_all_groups(palette=None):
    ng_fog(); ng_toon_light(); ng_half_lambert(); ng_surface(); ng_ground_color(palette)
    ng_foliage_cards(); ng_grass_scatter(); ng_instance_scatter()


# =====================================================================================
#  GRASS V2 (re-implementation of Co Dai Studio "Anime Grass Part 2 / grass v2.1")
#  Source of the method: skill reference grass-system.md (graph of "grass Do It With Me.blend").
#  The .blend itself (16.7 MB) could not be downloaded through the Drive connector, so the
#  graph is rebuilt from the documented node chain, with our own blade texture.
# =====================================================================================
GRASS_COLOR_V2 = [(0.10, (0.86, 0.72, 0.09)), (0.31, (0.59, 0.67, 0.05)), (0.61, (0.21, 0.26, 0.04)), (0.83, (0.07, 0.12, 0.05))]

def ng_grass_color_v2(scale=0.06, stops=None):
    """'Grass Color' group: Noise(world position) -> shared ramp. Ground AND grass call it -> seamless."""
    ng = fresh_group('Grass Color', 'ShaderNodeTree')
    iface(ng, 'Scale', 'INPUT', 'NodeSocketFloat', scale)
    iface(ng, 'Offset', 'INPUT', 'NodeSocketFloat', 0.0)
    iface(ng, 'Color', 'OUTPUT', 'NodeSocketColor')
    iface(ng, 'Fac', 'OUTPUT', 'NodeSocketFloat')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -700, 0); go = b.new('NodeGroupOutput', 300, 0)
    geo = b.new('ShaderNodeNewGeometry', -700, 200)
    nz = b.new('ShaderNodeTexNoise', -480, 150); nz.inputs['Detail'].default_value = 2
    b.link(geo.outputs['Position'], nz.inputs['Vector']); b.link(gi.outputs['Scale'], nz.inputs['Scale'])
    add = b.new('ShaderNodeMath', -300, 100, operation='ADD'); b.link(nz.outputs['Factor'], add.inputs[0]); b.link(gi.outputs['Offset'], add.inputs[1])
    ramp = b.new('ShaderNodeValToRGB', -120, 0); ramp.color_ramp.interpolation = 'LINEAR'
    st = stops or GRASS_COLOR_V2
    e = ramp.color_ramp.elements
    e[0].position = st[0][0]; e[0].color = (*st[0][1], 1); e[1].position = st[-1][0]; e[1].color = (*st[-1][1], 1)
    for p, c in st[1:-1]:
        x = e.new(p); x.color = (*c, 1)
    b.link(add.outputs[0], ramp.inputs[0]); b.link(ramp.outputs[0], go.inputs['Color']); b.link(add.outputs[0], go.inputs['Fac'])
    return ng

def ng_grass_v2():
    """Surface -> hair-like blades (curves) -> bend accumulated toward the tip by wind -> ribbon mesh
    tilted to the active camera. Stores 'normal' (ground), 'random', 'wind', 'UVMap'."""
    ng = fresh_group('GrassV2 | Surface Deform', 'GeometryNodeTree')
    iface(ng, 'Geometry', 'INPUT', 'NodeSocketGeometry')
    iface(ng, 'Material', 'INPUT', 'NodeSocketMaterial')
    iface(ng, 'Density', 'INPUT', 'NodeSocketFloat', 20.0, 0)
    iface(ng, 'Mask Name', 'INPUT', 'NodeSocketString', 'grassmask')
    iface(ng, 'Radius', 'INPUT', 'NodeSocketFloat', 0.045, 0)
    iface(ng, 'Length', 'INPUT', 'NodeSocketFloat', 0.45, 0)
    iface(ng, 'Length Random', 'INPUT', 'NodeSocketFloat', 0.45, 0, 1)
    iface(ng, 'Wind Strength', 'INPUT', 'NodeSocketFloat', 1.0, 0)
    iface(ng, 'Wind Noise Scale', 'INPUT', 'NodeSocketFloat', 0.5, 0)
    iface(ng, 'Wind Speed', 'INPUT', 'NodeSocketFloat', 1.2, 0)
    iface(ng, 'Wind Direction', 'INPUT', 'NodeSocketFloat', 0.6)
    iface(ng, 'Randomness', 'INPUT', 'NodeSocketFloat', 0.5, 0, 1)
    iface(ng, 'Max Distance', 'INPUT', 'NodeSocketFloat', 70.0, 0)
    iface(ng, 'Seed', 'INPUT', 'NodeSocketInt', 0)
    iface(ng, 'Geometry', 'OUTPUT', 'NodeSocketGeometry')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -2200, 0); go = b.new('NodeGroupOutput', 2200, 0)
    # ---- 1 distribute on surface x mask x camera distance (old-computer friendly)
    na = b.new('GeometryNodeInputNamedAttribute', -2000, -250, data_type='FLOAT'); b.link(gi.outputs['Mask Name'], na.inputs['Name'])
    cam = b.new('GeometryNodeInputActiveCamera', -2000, -450)
    co = b.new('GeometryNodeObjectInfo', -1850, -450, transform_space='RELATIVE'); b.link(cam.outputs[0], co.inputs['Object'])
    pos0 = b.new('GeometryNodeInputPosition', -2000, -650)
    dcam = b.new('ShaderNodeVectorMath', -1700, -500, operation='DISTANCE'); b.link(pos0.outputs[0], dcam.inputs[0]); b.link(co.outputs['Location'], dcam.inputs[1])
    dfall = b.new('ShaderNodeMapRange', -1550, -500); b.link(sock(dcam.outputs, 'Value'), dfall.inputs['Value'])
    dfall.inputs['From Min'].default_value = 0; b.link(gi.outputs['Max Distance'], dfall.inputs['From Max'])
    dfall.inputs['To Min'].default_value = 1; dfall.inputs['To Max'].default_value = 0
    dm = b.new('ShaderNodeMath', -1400, -300, operation='MULTIPLY'); b.link(sock(na.outputs, 'Attribute'), dm.inputs[0]); b.link(dfall.outputs['Result'], dm.inputs[1])
    dd = b.new('ShaderNodeMath', -1250, -300, operation='MULTIPLY'); b.link(dm.outputs[0], dd.inputs[0]); b.link(gi.outputs['Density'], dd.inputs[1])
    dist = b.new('GeometryNodeDistributePointsOnFaces', -1100, 0, distribute_method='RANDOM')
    b.link(gi.outputs['Geometry'], dist.inputs['Mesh']); b.link(dd.outputs[0], dist.inputs['Density']); b.link(gi.outputs['Seed'], dist.inputs['Seed'])
    rnd = b.new('FunctionNodeRandomValue', -1100, -300, data_type='FLOAT_VECTOR'); b.link(gi.outputs['Seed'], sock(rnd.inputs, 'Seed'))
    s1 = b.new('GeometryNodeStoreNamedAttribute', -850, 0, data_type='FLOAT_VECTOR', domain='POINT'); s1.inputs['Name'].default_value = 'normal'
    b.link(dist.outputs['Points'], s1.inputs['Geometry']); b.link(dist.outputs['Normal'], sock(s1.inputs, 'Value', 'VECTOR'))
    s2 = b.new('GeometryNodeStoreNamedAttribute', -650, 0, data_type='FLOAT_VECTOR', domain='POINT'); s2.inputs['Name'].default_value = 'random'
    b.link(s1.outputs[0], s2.inputs['Geometry']); b.link(sock(rnd.outputs, 'Value', 'VECTOR'), sock(s2.inputs, 'Value', 'VECTOR'))
    b.frame('1 GRASS GENERATOR: points x mask x camera distance, capture normal/random', [na, cam, co, pos0, dcam, dfall, dm, dd, dist, rnd, s1, s2], (0.25, 0.35, 0.25))
    # ---- 2 blades: 5-point line instanced per point, random yaw + length, realized as curves
    line = b.new('GeometryNodeCurvePrimitiveLine', -650, -350); line.inputs['End'].default_value = (0, 0, 1)
    rs = b.new('GeometryNodeResampleCurve', -480, -350); rs.inputs['Count'].default_value = 5; b.link(line.outputs[0], rs.inputs['Curve'])
    ry = b.new('FunctionNodeRandomValue', -650, -550, data_type='FLOAT'); sock(ry.inputs, 'Max', 'VALUE').default_value = 6.283
    b.link(gi.outputs['Seed'], sock(ry.inputs, 'Seed'))
    tilt0 = b.new('FunctionNodeRandomValue', -650, -700, data_type='FLOAT'); sock(tilt0.inputs, 'Min', 'VALUE').default_value = -0.25; sock(tilt0.inputs, 'Max', 'VALUE').default_value = 0.25
    cx = b.new('ShaderNodeCombineXYZ', -480, -600); b.link(sock(tilt0.outputs, 'Value', 'VALUE'), cx.inputs['X']); b.link(sock(ry.outputs, 'Value', 'VALUE'), cx.inputs['Z'])
    e2r = b.new('FunctionNodeEulerToRotation', -330, -600); b.link(cx.outputs[0], e2r.inputs[0])
    lr = b.new('FunctionNodeRandomValue', -480, -800, data_type='FLOAT'); b.link(gi.outputs['Seed'], sock(lr.inputs, 'Seed'))
    l1 = b.new('ShaderNodeMath', -650, -900, operation='SUBTRACT'); l1.inputs[0].default_value = 1; b.link(gi.outputs['Length Random'], l1.inputs[1])
    b.link(l1.outputs[0], sock(lr.inputs, 'Min', 'VALUE')); sock(lr.inputs, 'Max', 'VALUE').default_value = 1.0
    lm = b.new('ShaderNodeMath', -330, -800, operation='MULTIPLY'); b.link(sock(lr.outputs, 'Value', 'VALUE'), lm.inputs[0]); b.link(gi.outputs['Length'], lm.inputs[1])
    iop = b.new('GeometryNodeInstanceOnPoints', -150, 0)
    b.link(s2.outputs[0], iop.inputs['Points']); b.link(rs.outputs[0], iop.inputs['Instance'])
    b.link(e2r.outputs[0], iop.inputs['Rotation']); b.link(lm.outputs[0], iop.inputs['Scale'])
    real = b.new('GeometryNodeRealizeInstances', 20, 0); b.link(iop.outputs[0], real.inputs[0])
    b.frame('2 BLADES (Generate Hair Curves equivalent)', [line, rs, ry, tilt0, cx, e2r, lr, l1, lm, iop, real], (0.3, 0.3, 0.4))
    # ---- 3 wind generator: noise at ROOT position + time*speed -> clumps move together; root fixed, tip moves most
    sp = b.new('GeometryNodeSplineParameter', 20, -300)
    pidx = b.new('GeometryNodeCurveOfPoint', 200, -450)
    firstp = b.new('GeometryNodePointsOfCurve', 380, -450); b.link(pidx.outputs['Curve Index'], firstp.inputs['Curve Index'])
    pos = b.new('GeometryNodeInputPosition', 200, -650)
    root = b.new('GeometryNodeFieldAtIndex', 560, -550, data_type='FLOAT_VECTOR', domain='POINT')
    b.link(firstp.outputs['Point Index'], root.inputs['Index']); b.link(pos.outputs[0], sock(root.inputs, 'Value', 'VECTOR'))
    tm = b.new('GeometryNodeInputSceneTime', 200, -850)
    ts = b.new('ShaderNodeMath', 380, -850, operation='MULTIPLY'); b.link(tm.outputs['Seconds'], ts.inputs[0]); b.link(gi.outputs['Wind Speed'], ts.inputs[1])
    tv = b.new('ShaderNodeCombineXYZ', 560, -850); b.link(ts.outputs[0], tv.inputs['X']); b.link(ts.outputs[0], tv.inputs['Y'])
    wp = b.new('ShaderNodeVectorMath', 740, -700, operation='ADD'); b.link(sock(root.outputs, 'Value', 'VECTOR'), wp.inputs[0]); b.link(tv.outputs[0], wp.inputs[1])
    wn = b.new('ShaderNodeTexNoise', 900, -700); wn.inputs['Detail'].default_value = 1
    b.link(wp.outputs[0], wn.inputs['Vector']); b.link(gi.outputs['Wind Noise Scale'], wn.inputs['Scale'])
    wf = b.new('ShaderNodeMapRange', 1060, -700); wf.inputs['From Min'].default_value = 0.3; wf.inputs['From Max'].default_value = 0.7
    b.link(wn.outputs['Factor'], wf.inputs['Value'])
    wstr = b.new('ShaderNodeMath', 1220, -700, operation='MULTIPLY'); b.link(wf.outputs['Result'], wstr.inputs[0]); b.link(gi.outputs['Wind Strength'], wstr.inputs[1])
    # direction: wind dir (angle) mixed with per-blade noise direction by Randomness
    dcos = b.new('ShaderNodeMath', 900, -1000, operation='COSINE'); b.link(gi.outputs['Wind Direction'], dcos.inputs[0])
    dsin = b.new('ShaderNodeMath', 900, -1100, operation='SINE'); b.link(gi.outputs['Wind Direction'], dsin.inputs[0])
    wdir = b.new('ShaderNodeCombineXYZ', 1060, -1050); b.link(dcos.outputs[0], wdir.inputs['X']); b.link(dsin.outputs[0], wdir.inputs['Y'])
    rnda = b.new('GeometryNodeInputNamedAttribute', 900, -1250, data_type='FLOAT_VECTOR'); rnda.inputs['Name'].default_value = 'random'
    rsep = b.new('ShaderNodeVectorMath', 1060, -1250, operation='MULTIPLY_ADD'); rsep.inputs[1].default_value = (2, 2, 0); rsep.inputs[2].default_value = (-1, -1, 0)
    b.link(sock(rnda.outputs, 'Attribute'), rsep.inputs[0])
    dmx = b.new('ShaderNodeMix', 1220, -1100, data_type='VECTOR'); b.link(gi.outputs['Randomness'], sock(dmx.inputs, 'Factor', 'VALUE'))
    b.link(wdir.outputs[0], sock(dmx.inputs, 'A', 'VECTOR')); b.link(rsep.outputs[0], sock(dmx.inputs, 'B', 'VECTOR'))
    # bend: accumulated rotation ~ offset = dir * strength * L * t^2 ; plus droop  -z * strength * t^2 * .35
    t2 = b.new('ShaderNodeMath', 380, -300, operation='POWER'); t2.inputs[1].default_value = 2.0; b.link(sp.outputs['Factor'], t2.inputs[0])
    blen = b.new('GeometryNodeInputNamedAttribute', 380, -150, data_type='FLOAT'); blen.inputs['Name'].default_value = 'blen'
    amt = b.new('ShaderNodeMath', 1380, -500, operation='MULTIPLY'); b.link(t2.outputs[0], amt.inputs[0]); b.link(wstr.outputs[0], amt.inputs[1])
    amt2 = b.new('ShaderNodeMath', 1520, -500, operation='MULTIPLY'); b.link(amt.outputs[0], amt2.inputs[0]); b.link(sp.outputs['Length'], amt2.inputs[1])
    amt2b = b.new('ShaderNodeMath', 1520, -600, operation='MULTIPLY'); amt2b.inputs[1].default_value = 0.6; b.link(amt2.outputs[0], amt2b.inputs[0])
    off = b.new('ShaderNodeVectorMath', 1520, -800, operation='SCALE'); b.link(sock(dmx.outputs, 'Result', 'VECTOR'), off.inputs[0]); b.link(amt2b.outputs[0], off.inputs['Scale'])
    droop = b.new('ShaderNodeVectorMath', 1660, -800, operation='MULTIPLY_ADD'); droop.inputs[1].default_value = (0, 0, -0.35)
    b.link(off.outputs[0], droop.inputs[0])
    dz = b.new('ShaderNodeCombineXYZ', 1520, -1000); b.link(amt2.outputs[0], dz.inputs['X']); b.link(amt2.outputs[0], dz.inputs['Y']); b.link(amt2.outputs[0], dz.inputs['Z'])
    b.link(dz.outputs[0], droop.inputs[2])
    droop.operation = 'ADD'
    dz2 = b.new('ShaderNodeVectorMath', 1660, -1000, operation='SCALE'); dz2.inputs['Scale'].default_value = 1.0
    zv = b.new('ShaderNodeCombineXYZ', 1520, -1150); b.link(amt2.outputs[0], zv.inputs['Z'])
    zneg = b.new('ShaderNodeVectorMath', 1660, -1150, operation='SCALE'); zneg.inputs['Scale'].default_value = -0.35; b.link(zv.outputs[0], zneg.inputs[0])
    b.link(off.outputs[0], droop.inputs[0]); b.link(zneg.outputs[0], droop.inputs[1])
    setp = b.new('GeometryNodeSetPosition', 1800, 0); b.link(real.outputs[0], setp.inputs['Geometry']); b.link(droop.outputs[0], setp.inputs['Offset'])
    sw = b.new('GeometryNodeStoreNamedAttribute', 1950, 0, data_type='FLOAT', domain='POINT'); sw.inputs['Name'].default_value = 'wind'
    b.link(setp.outputs[0], sw.inputs['Geometry']); b.link(wstr.outputs[0], sock(sw.inputs, 'Value', 'VALUE'))
    suv = b.new('GeometryNodeStoreNamedAttribute', 2100, 0, data_type='FLOAT', domain='POINT'); suv.inputs['Name'].default_value = 'uvy'
    b.link(sw.outputs[0], suv.inputs['Geometry']); b.link(sp.outputs['Factor'], sock(suv.inputs, 'Value', 'VALUE'))
    b.frame('3 WIND GENERATOR + accumulated bend (root pinned)', [sp, pidx, firstp, pos, root, tm, ts, tv, wp, wn, wf, wstr, dcos, dsin, wdir, rnda, rsep, dmx, t2, blen, amt, amt2, off, droop, dz, dz2, zv, zneg, setp, sw, suv], (0.4, 0.32, 0.25))
    # ---- 4 align tilt to camera + ribbon mesh
    cam2 = b.new('GeometryNodeInputActiveCamera', 2100, -400)
    co2 = b.new('GeometryNodeObjectInfo', 2250, -400, transform_space='RELATIVE'); b.link(cam2.outputs[0], co2.inputs['Object'])
    pos2 = b.new('GeometryNodeInputPosition', 2250, -600)
    tc = b.new('ShaderNodeVectorMath', 2400, -500, operation='SUBTRACT'); b.link(co2.outputs['Location'], tc.inputs[0]); b.link(pos2.outputs[0], tc.inputs[1])
    tcn = b.new('ShaderNodeVectorMath', 2550, -500, operation='NORMALIZE'); b.link(tc.outputs[0], tcn.inputs[0])
    nrm = b.new('GeometryNodeInputNormal', 2400, -750)
    tan = b.new('GeometryNodeInputTangent', 2400, -850)
    crs = b.new('ShaderNodeVectorMath', 2550, -800, operation='CROSS_PRODUCT'); b.link(nrm.outputs[0], crs.inputs[0]); b.link(tan.outputs[0], crs.inputs[1])
    d1 = b.new('ShaderNodeVectorMath', 2700, -600, operation='DOT_PRODUCT'); b.link(nrm.outputs[0], d1.inputs[0]); b.link(tcn.outputs[0], d1.inputs[1])
    d2 = b.new('ShaderNodeVectorMath', 2700, -800, operation='DOT_PRODUCT'); b.link(crs.outputs[0], d2.inputs[0]); b.link(tcn.outputs[0], d2.inputs[1])
    at = b.new('ShaderNodeMath', 2850, -700, operation='ARCTAN2'); b.link(sock(d1.outputs, 'Value'), at.inputs[0]); b.link(sock(d2.outputs, 'Value'), at.inputs[1])
    stilt = b.new('GeometryNodeSetCurveTilt', 2850, 0); b.link(suv.outputs[0], stilt.inputs['Curve']); b.link(at.outputs[0], stilt.inputs['Tilt'])
    srad = b.new('GeometryNodeSetCurveRadius', 3000, 0); b.link(stilt.outputs[0], srad.inputs['Curve']); b.link(gi.outputs['Radius'], srad.inputs['Radius'])
    prof = b.new('GeometryNodeCurvePrimitiveLine', 2850, 300); prof.inputs['Start'].default_value = (-1, 0, 0); prof.inputs['End'].default_value = (1, 0, 0)   # X = width (tilt aligns it facing camera)
    psp = b.new('GeometryNodeSplineParameter', 2850, 450)
    pst = b.new('GeometryNodeStoreNamedAttribute', 3000, 300, data_type='FLOAT', domain='POINT'); pst.inputs['Name'].default_value = 'uvx'
    b.link(prof.outputs[0], pst.inputs['Geometry']); b.link(psp.outputs['Factor'], sock(pst.inputs, 'Value', 'VALUE'))
    c2m = b.new('GeometryNodeCurveToMesh', 3150, 0); b.link(srad.outputs[0], c2m.inputs['Curve']); b.link(pst.outputs[0], c2m.inputs['Profile Curve'])
    rad = b.new('GeometryNodeInputRadius', 3000, -150)
    if 'Scale' in c2m.inputs: b.link(rad.outputs[0], c2m.inputs['Scale'])   # Blender 5.x: radius is an explicit field
    ux = b.new('GeometryNodeInputNamedAttribute', 3150, -250, data_type='FLOAT'); ux.inputs['Name'].default_value = 'uvx'
    uy = b.new('GeometryNodeInputNamedAttribute', 3150, -400, data_type='FLOAT'); uy.inputs['Name'].default_value = 'uvy'
    cuv = b.new('ShaderNodeCombineXYZ', 3300, -300); b.link(sock(ux.outputs, 'Attribute'), cuv.inputs['X']); b.link(sock(uy.outputs, 'Attribute'), cuv.inputs['Y'])
    stuv = b.new('GeometryNodeStoreNamedAttribute', 3450, 0, data_type='FLOAT2', domain='CORNER'); stuv.inputs['Name'].default_value = 'UVMap'
    b.link(c2m.outputs[0], stuv.inputs['Geometry']); b.link(cuv.outputs[0], sock(stuv.inputs, 'Value', 'VECTOR'))
    smat = b.new('GeometryNodeSetMaterial', 3600, 0); b.link(stuv.outputs[0], smat.inputs['Geometry']); b.link(gi.outputs['Material'], smat.inputs['Material'])
    b.frame('4 ALIGN TILT TO CAMERA + RIBBON (Curve Profile, UVMap)', [cam2, co2, pos2, tc, tcn, nrm, tan, crs, d1, d2, at, stilt, srad, prof, psp, pst, c2m, ux, uy, cuv, stuv, smat], (0.3, 0.3, 0.45))
    go.location = (3800, 0); b.link(smat.outputs[0], go.inputs[0])
    return ng

def mat_grass_v2(name, blade_img):
    """Grass v2.1 material: base = Grass Color (shared with ground), light from stored ground 'normal'
    through Diffuse -> Shader to RGB toon step; HSV value by blade height, hue by random.y,
    lighter tint on wind gusts; alpha from blade texture; only camera rays see it."""
    m = mat_new(name); m.use_transparent_shadow = True
    b = NB(m.node_tree)
    gc = b.new('ShaderNodeGroup', -1300, 200); gc.node_tree = bpy.data.node_groups['Grass Color']
    uv = b.new('ShaderNodeUVMap', -1900, 500, uv_map='UVMap')
    nrm = b.new('ShaderNodeAttribute', -1500, -100, attribute_name='normal')
    rnd = b.new('ShaderNodeAttribute', -1500, -300, attribute_name='random')
    # Collage Selector: random.x picks one of 4 atlas cells
    rs = b.new('ShaderNodeSeparateXYZ', -1900, 300); b.link(sock(rnd.outputs, 'Vector'), rs.inputs[0])
    cell = b.new('ShaderNodeMath', -1750, 300, operation='FLOOR'); b.link(rs.outputs['X'], cell.inputs[0])
    cm = b.new('ShaderNodeMath', -1750, 200, operation='MULTIPLY'); cm.inputs[1].default_value = 3.999; b.link(rs.outputs['X'], cm.inputs[0])
    cf = b.new('ShaderNodeMath', -1620, 200, operation='FLOOR'); b.link(cm.outputs[0], cf.inputs[0])
    cx_ = b.new('ShaderNodeMath', -1500, 250, operation='MODULO'); cx_.inputs[1].default_value = 2; b.link(cf.outputs[0], cx_.inputs[0])
    cy_ = b.new('ShaderNodeMath', -1500, 150, operation='DIVIDE'); cy_.inputs[1].default_value = 2; b.link(cf.outputs[0], cy_.inputs[0])
    cy2 = b.new('ShaderNodeMath', -1400, 150, operation='FLOOR'); b.link(cy_.outputs[0], cy2.inputs[0])
    co_ = b.new('ShaderNodeCombineXYZ', -1300, 200); b.link(cx_.outputs[0], co_.inputs['X']); b.link(cy2.outputs[0], co_.inputs['Y'])
    uvs = b.new('ShaderNodeVectorMath', -1300, 400, operation='ADD'); b.link(uv.outputs['UV'], uvs.inputs[0]); b.link(co_.outputs[0], uvs.inputs[1])
    uvh = b.new('ShaderNodeVectorMath', -1150, 400, operation='SCALE'); uvh.inputs['Scale'].default_value = 0.5; b.link(uvs.outputs[0], uvh.inputs[0])
    tx = b.new('ShaderNodeTexImage', -1000, 600, image=blade_img, extension='EXTEND'); b.link(uvh.outputs[0], tx.inputs['Vector'])
    wnd = b.new('ShaderNodeAttribute', -1500, -500, attribute_name='wind')
    # toon light on ground normal
    tl = b.new('ShaderNodeGroup', -1300, -100); tl.node_tree = bpy.data.node_groups['NPR_ToonLight']; b.link(sock(nrm.outputs, 'Vector'), tl.inputs[0])
    step = b.new('ShaderNodeMapRange', -1100, -100, interpolation_type='SMOOTHSTEP'); step.inputs['From Min'].default_value = 0.1; step.inputs['From Max'].default_value = 0.22
    step.inputs['To Min'].default_value = 0.55; step.inputs['To Max'].default_value = 1.0
    b.link(tl.outputs[0], step.inputs['Value'])
    # HSV: value by height (texture R = height in blade), hue by random.y
    sep = b.new('ShaderNodeSeparateXYZ', -1300, -300); b.link(sock(rnd.outputs, 'Vector'), sep.inputs[0])
    hue = b.new('ShaderNodeMath', -1100, -300, operation='MULTIPLY_ADD'); hue.inputs[1].default_value = 0.04; hue.inputs[2].default_value = 0.48
    b.link(sep.outputs['Y'], hue.inputs[0])
    hv = b.new('ShaderNodeMapRange', -1100, 450); hv.inputs['To Min'].default_value = 0.6; hv.inputs['To Max'].default_value = 1.25
    b.link(tx.outputs['Color'], hv.inputs['Value'])
    val = b.new('ShaderNodeMath', -900, 250, operation='MULTIPLY'); b.link(hv.outputs['Result'], val.inputs[0]); b.link(step.outputs['Result'], val.inputs[1])
    hsv = b.new('ShaderNodeHueSaturation', -700, 200); b.link(gc.outputs['Color'], hsv.inputs['Color'])
    b.link(hue.outputs[0], hsv.inputs['Hue']); b.link(val.outputs[0], hsv.inputs['Value'])
    # shadow side tint (cool) like NPR_Surface
    shm = b.new('ShaderNodeMix', -500, 100, data_type='RGBA', blend_type='MULTIPLY', label='cool shadow')
    b.link(step.outputs['Result'], sock(shm.inputs, 'Factor', 'VALUE'))
    sock(shm.inputs, 'Factor', 'VALUE').default_value = 0
    inv = b.new('ShaderNodeMapRange', -700, -100); inv.inputs['From Min'].default_value = 0.55; inv.inputs['From Max'].default_value = 1.0
    inv.inputs['To Min'].default_value = 1.0; inv.inputs['To Max'].default_value = 0.0; b.link(step.outputs['Result'], inv.inputs['Value'])
    b.link(inv.outputs['Result'], sock(shm.inputs, 'Factor', 'VALUE'))
    b.link(hsv.outputs[0], sock(shm.inputs, 'A', 'RGBA')); sock(shm.inputs, 'B', 'RGBA').default_value = (0.62, 0.72, 1.0, 1)
    # wind gust: lighter yellow tint
    wg = b.new('ShaderNodeMapRange', -700, -500); wg.inputs['From Min'].default_value = 0.6; wg.inputs['From Max'].default_value = 1.0; wg.inputs['To Max'].default_value = 0.35
    b.link(sock(wnd.outputs, 'Factor'), wg.inputs['Value'])
    wm = b.new('ShaderNodeMix', -300, 0, data_type='RGBA', blend_type='SCREEN'); b.link(wg.outputs['Result'], sock(wm.inputs, 'Factor', 'VALUE'))
    b.link(sock(shm.outputs, 'Result', 'RGBA'), sock(wm.inputs, 'A', 'RGBA')); sock(wm.inputs, 'B', 'RGBA').default_value = (0.9, 0.85, 0.35, 1)
    col = fog_node(b, sock(wm.outputs, 'Result', 'RGBA'), -120, 0)
    em = b.new('ShaderNodeEmission', 50, 0); b.link(col, em.inputs['Color'])
    tr = b.new('ShaderNodeBsdfTransparent', 50, -150)
    ac = b.new('ShaderNodeMath', 50, 300, operation='GREATER_THAN'); ac.inputs[1].default_value = 0.5; b.link(tx.outputs['Alpha'], ac.inputs[0])
    lp = b.new('ShaderNodeLightPath', 50, 500)
    fm = b.new('ShaderNodeMath', 200, 350, operation='MULTIPLY'); b.link(ac.outputs[0], fm.inputs[0]); b.link(lp.outputs['Is Camera Ray'], fm.inputs[1])
    mx = b.new('ShaderNodeMixShader', 300, 0); b.link(fm.outputs[0], mx.inputs[0]); b.link(tr.outputs[0], mx.inputs[1]); b.link(em.outputs[0], mx.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 500, 0); b.link(mx.outputs[0], o.inputs['Surface'])
    return m

def mat_ground_v2(name='NPR_Ground_V2', mat=None, path_attr='path'):
    """Ground (Co Dai v2): Grass Color(noise) ; Diffuse->ShaderToRGB-0.5 darkens the shadow side; path dirt mask."""
    m = mat or mat_new(name)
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
    g = b.new('ShaderNodeGroup', -200, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    g.inputs['AO Strength'].default_value = 0.3; g.inputs['Terminator'].default_value = 0.15
    b.link(sock(dirt.outputs, 'Result', 'RGBA'), g.inputs['Base Color'])
    o = b.new('ShaderNodeOutputMaterial', 100, 0); b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m

# ------------------------------------------------------------ Map1 trees (Tawan method FBX)
def mat_leaves_map1(name, tex_path, ramp_hex, hue_shift=0.0):
    """Map1 leaf cards: grey painted texture (value) + ball custom normals + vertex shade 'Col'.
    Value -> our toon ramp (the Map1 LUT idea), half-lambert on the ball normal, cool shadow side."""
    m = mat_new(name); m.use_transparent_shadow = True
    b = NB(m.node_tree)
    img = bpy.data.images.load(tex_path, check_existing=True); img.colorspace_settings.name = 'Non-Color'
    uv = b.new('ShaderNodeUVMap', -1400, 300, uv_map='UVMap')
    tx = b.new('ShaderNodeTexImage', -1200, 300, image=img); b.link(uv.outputs['UV'], tx.inputs['Vector'])
    hl = b.new('ShaderNodeGroup', -1200, 0); hl.node_tree = bpy.data.node_groups['NPR_HalfLambert']
    bn = b.new('ShaderNodeAttribute', -1400, 0, attribute_name='norm')   # baked ball normal (cards face camera)
    b.link(sock(bn.outputs, 'Vector'), hl.inputs[0])
    vc = b.new('ShaderNodeVertexColor', -1200, -200, layer_name='Col')
    rnd = b.new('ShaderNodeUVMap', -1400, -400, uv_map='Rand')
    # value = HL * mix(1, tex, .55) * mix(1, shade, .45)
    tmix = b.new('ShaderNodeMapRange', -1000, 300); tmix.inputs['To Min'].default_value = 0.45; tmix.inputs['To Max'].default_value = 1.1
    b.link(tx.outputs['Color'], tmix.inputs['Value'])
    smix = b.new('ShaderNodeMapRange', -1000, -200); smix.inputs['To Min'].default_value = 0.6; smix.inputs['To Max'].default_value = 1.05
    b.link(vc.outputs['Color'], smix.inputs['Value'])
    v1 = b.new('ShaderNodeMath', -800, 100, operation='MULTIPLY'); b.link(hl.outputs[0], v1.inputs[0]); b.link(tmix.outputs['Result'], v1.inputs[1])
    v2 = b.new('ShaderNodeMath', -650, 50, operation='MULTIPLY'); b.link(v1.outputs[0], v2.inputs[0]); b.link(smix.outputs['Result'], v2.inputs[1])
    ramp = b.new('ShaderNodeValToRGB', -480, 0); ramp.color_ramp.interpolation = 'EASE'
    els = ramp.color_ramp.elements
    els[0].position = ramp_hex[0][0]; els[0].color = hexlin(ramp_hex[0][1]); els[1].position = ramp_hex[-1][0]; els[1].color = hexlin(ramp_hex[-1][1])
    for q, c in ramp_hex[1:-1]:
        e = els.new(q); e.color = hexlin(c)
    b.link(v2.outputs[0], ramp.inputs[0])
    col = ramp.outputs[0]
    if hue_shift:
        hs = b.new('ShaderNodeHueSaturation', -300, 150); hs.inputs['Hue'].default_value = 0.5 + hue_shift; b.link(col, hs.inputs['Color']); col = hs.outputs[0]
    jit = _jitter_hsv(b, col, rnd.outputs['UV'], 0.02, 0.12, x=-120, y=0)
    em = b.new('ShaderNodeEmission', 60, 0); b.link(fog_node(b, jit, -40, 150), em.inputs['Color'])
    tr = b.new('ShaderNodeBsdfTransparent', 60, -150)
    ac = b.new('ShaderNodeMath', -150, 250, operation='GREATER_THAN'); ac.inputs[1].default_value = 0.5; b.link(tx.outputs['Alpha'], ac.inputs[0])
    mx = b.new('ShaderNodeMixShader', 250, 0); b.link(ac.outputs[0], mx.inputs[0]); b.link(tr.outputs[0], mx.inputs[1]); b.link(em.outputs[0], mx.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 450, 0); b.link(mx.outputs[0], o.inputs['Surface'])
    return m

def mat_bark_map1(name, tex_path):
    m = mat_new(name)
    b = NB(m.node_tree)
    img = bpy.data.images.load(tex_path, check_existing=True)
    uv = b.new('ShaderNodeUVMap', -700, 0, uv_map='UVMap')
    tx = b.new('ShaderNodeTexImage', -500, 0, image=img); b.link(uv.outputs['UV'], tx.inputs['Vector'])
    g = b.new('ShaderNodeGroup', -200, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    g.inputs['Shadow Tint'].default_value = (0.45, 0.5, 0.78, 1); g.inputs['AO Strength'].default_value = 0.5
    b.link(tx.outputs['Color'], g.inputs['Base Color'])
    o = b.new('ShaderNodeOutputMaterial', 100, 0); b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m


# ------------------------------------------------------------ leaves turn to camera (Map1 quads)
def ng_leaf_face_camera():
    """Every leaf quad (1 face = 1 mesh island) is rebuilt around its own centre in the camera plane.
    corner sign from UV (keeps the atlas cell), size from original corner distance, random roll per card.
    Lighting is NOT from the card normal: shader reads the baked ball normal 'norm'."""
    ng = fresh_group('NPR_LeafFaceCamera', 'GeometryNodeTree')
    iface(ng, 'Geometry', 'INPUT', 'NodeSocketGeometry')
    iface(ng, 'Leaf Material', 'INPUT', 'NodeSocketMaterial')
    iface(ng, 'Face Camera', 'INPUT', 'NodeSocketFloat', 1.0, 0, 1)
    iface(ng, 'Card Scale', 'INPUT', 'NodeSocketFloat', 1.0, 0)
    iface(ng, 'Roll Random', 'INPUT', 'NodeSocketFloat', 0.6, 0, 3.1416)
    iface(ng, 'Seed', 'INPUT', 'NodeSocketInt', 0)
    iface(ng, 'Geometry', 'OUTPUT', 'NodeSocketGeometry')
    b = NB(ng)
    gi = b.new('NodeGroupInput', -1600, 0); go = b.new('NodeGroupOutput', 900, 0)
    sel = b.new('GeometryNodeMaterialSelection', -1400, 300); b.link(gi.outputs['Leaf Material'], sel.inputs['Material'])
    isl = b.new('GeometryNodeInputMeshIsland', -1400, -100)
    pos = b.new('GeometryNodeInputPosition', -1400, -250)
    uv = b.new('GeometryNodeInputNamedAttribute', -1400, -400, data_type='FLOAT_VECTOR'); uv.inputs['Name'].default_value = 'UVMap'
    def acc(src, dtype, x, y):
        a = b.new('GeometryNodeAccumulateField', x, y, data_type=dtype, domain='POINT')
        b.link(src, sock(a.inputs, 'Value')); b.link(isl.outputs['Island Index'], sock(a.inputs, 'Group ID') if any(i.name == 'Group ID' for i in a.inputs) else sock(a.inputs, 'Group Index'))
        return sock(a.outputs, 'Total')
    cnt = b.new('ShaderNodeValue', -1400, -550); cnt.outputs[0].default_value = 1.0
    n = acc(cnt.outputs[0], 'FLOAT', -1200, -550)
    ps = acc(pos.outputs[0], 'FLOAT_VECTOR', -1200, -250)
    us = acc(sock(uv.outputs, 'Attribute'), 'FLOAT_VECTOR', -1200, -400)
    inv = b.new('ShaderNodeMath', -1000, -550, operation='DIVIDE'); inv.inputs[0].default_value = 1.0; b.link(n, inv.inputs[1])
    c = b.new('ShaderNodeVectorMath', -850, -250, operation='SCALE'); b.link(ps, c.inputs[0]); b.link(inv.outputs[0], c.inputs['Scale'])
    uc = b.new('ShaderNodeVectorMath', -850, -400, operation='SCALE'); b.link(us, uc.inputs[0]); b.link(inv.outputs[0], uc.inputs['Scale'])
    du = b.new('ShaderNodeVectorMath', -700, -400, operation='SUBTRACT'); b.link(sock(uv.outputs, 'Attribute'), du.inputs[0]); b.link(uc.outputs[0], du.inputs[1])
    sx = b.new('ShaderNodeSeparateXYZ', -550, -400); b.link(du.outputs[0], sx.inputs[0])
    sgx = b.new('ShaderNodeMath', -400, -350, operation='SIGN'); b.link(sx.outputs['X'], sgx.inputs[0])
    sgy = b.new('ShaderNodeMath', -400, -450, operation='SIGN'); b.link(sx.outputs['Y'], sgy.inputs[0])
    # half size: corner distance / sqrt2 * scale
    off = b.new('ShaderNodeVectorMath', -700, -150, operation='DISTANCE'); b.link(pos.outputs[0], off.inputs[0]); b.link(c.outputs[0], off.inputs[1])
    hs = b.new('ShaderNodeMath', -550, -150, operation='MULTIPLY'); hs.inputs[1].default_value = 0.7071; b.link(sock(off.outputs, 'Value'), hs.inputs[0])
    hs2 = b.new('ShaderNodeMath', -400, -150, operation='MULTIPLY'); b.link(hs.outputs[0], hs2.inputs[0]); b.link(gi.outputs['Card Scale'], hs2.inputs[1])
    # random roll per card
    rr = b.new('FunctionNodeRandomValue', -550, -650, data_type='FLOAT'); b.link(isl.outputs['Island Index'], sock(rr.inputs, 'ID')); b.link(gi.outputs['Seed'], sock(rr.inputs, 'Seed'))
    sock(rr.inputs, 'Min', 'VALUE').default_value = -1.0; sock(rr.inputs, 'Max', 'VALUE').default_value = 1.0
    ang = b.new('ShaderNodeMath', -400, -650, operation='MULTIPLY'); b.link(sock(rr.outputs, 'Value', 'VALUE'), ang.inputs[0]); b.link(gi.outputs['Roll Random'], ang.inputs[1])
    cxy = b.new('ShaderNodeCombineXYZ', -250, -400); b.link(sgx.outputs[0], cxy.inputs['X']); b.link(sgy.outputs[0], cxy.inputs['Y'])
    rot = b.new('ShaderNodeVectorRotate', -100, -400, rotation_type='Z_AXIS'); b.link(cxy.outputs[0], rot.inputs['Vector']); b.link(ang.outputs[0], rot.inputs['Angle'])
    # camera basis in object space
    cam = b.new('GeometryNodeInputActiveCamera', -700, 250)
    co = b.new('GeometryNodeObjectInfo', -550, 250, transform_space='RELATIVE'); b.link(cam.outputs[0], co.inputs['Object'])
    rv = b.new('FunctionNodeRotateVector', -250, 150); b.link(rot.outputs[0], rv.inputs['Vector']); b.link(co.outputs['Rotation'], rv.inputs['Rotation'])
    # rv = card-local corner (in camera XY plane) expressed in object space
    sc = b.new('ShaderNodeVectorMath', 50, 100, operation='SCALE'); b.link(rv.outputs[0], sc.inputs[0]); b.link(hs2.outputs[0], sc.inputs['Scale'])
    np_ = b.new('ShaderNodeVectorMath', 200, 100, operation='ADD'); b.link(c.outputs[0], np_.inputs[0]); b.link(sc.outputs[0], np_.inputs[1])
    mx = b.new('ShaderNodeMix', 350, 100, data_type='VECTOR'); b.link(gi.outputs['Face Camera'], sock(mx.inputs, 'Factor', 'VALUE'))
    b.link(pos.outputs[0], sock(mx.inputs, 'A', 'VECTOR')); b.link(np_.outputs[0], sock(mx.inputs, 'B', 'VECTOR'))
    sp = b.new('GeometryNodeSetPosition', 600, 0)
    b.link(gi.outputs['Geometry'], sp.inputs['Geometry']); b.link(sel.outputs[0], sp.inputs['Selection']); b.link(sock(mx.outputs, 'Result', 'VECTOR'), sp.inputs['Position'])
    b.link(sp.outputs[0], go.inputs[0])
    b.frame('LEAVES TURN TO CAMERA: island centre + UV corner sign -> camera plane, random roll', [sel, isl, pos, uv, cnt, inv, c, uc, du, sx, sgx, sgy, off, hs, hs2, rr, ang, cxy, rot, cam, co, rv, sc, np_, mx], (0.25, 0.4, 0.3))
    return ng

MAP1_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'ASSET_LIBRARY', 'Map1_Trees')
MAP1_RAMPS = {
    'MapleBrush': [(0.0, '#123A33'), (0.3, '#1F4E2E'), (0.52, '#3F7C30'), (0.7, '#74A63B'), (0.86, '#B8D25C'), (1.0, '#E6E68C')],
    'MapleClean': [(0.0, '#14392F'), (0.3, '#24532F'), (0.52, '#4A8636'), (0.7, '#80AE42'), (0.86, '#C2D766'), (1.0, '#ECEA96')],
    'Willow':     [(0.0, '#173C36'), (0.3, '#2A5A3A'), (0.52, '#508C45'), (0.7, '#88B556'), (0.86, '#C6DC7C'), (1.0, '#EEEDA6')],
}

def load_map1_tree(kind, src_coll):
    """Import a Map1 tree FBX once (source in hidden collection), bake ball normals -> 'norm', NPR materials."""
    name = f'SRC_Map1_{kind}'
    if name in bpy.data.objects: return bpy.data.objects[name]
    before = set(bpy.data.objects)
    bpy.ops.wm.fbx_import(filepath=os.path.join(MAP1_DIR, f'SM_N3_Tree_{kind}.fbx'))
    new = [o for o in bpy.data.objects if o not in before]
    ob = [o for o in new if o.type == 'MESH'][0]
    for o in new:
        if o is not ob: bpy.data.objects.remove(o)
    ob.name = name; ob.data.name = name
    for cl in list(ob.users_collection): cl.objects.unlink(ob)
    src_coll.objects.link(ob)
    me = ob.data
    cn = [v.vector[:] for v in me.corner_normals]
    a = me.attributes.new('norm', 'FLOAT_VECTOR', 'CORNER'); a.data.foreach_set('vector', [x for v in cn for x in v])
    tex = os.path.join(MAP1_DIR, 'textures')
    leaf = mat_leaves_map1(f'NPR_Leaf_{kind}', os.path.join(tex, f'T_N3_Leaf_{kind}.png'), MAP1_RAMPS[kind])
    bark = mat_bark_map1(f'NPR_Bark_{kind}', os.path.join(tex, f'T_N3_Bark_{kind}.png'))
    for i, m in enumerate(me.materials):
        me.materials[i] = leaf if 'Leaf' in m.name else bark
    ob['ai_made'] = 'Map1 asset (user Drive, Tawan method) - imported unchanged, materials rebuilt NPR'
    return ob

def place_map1_tree(kind, name, loc, rot_z=0.0, scale=1.0, coll=None, src_coll=None, roll=0.6, seed=0, card_scale=1.0):
    src = load_map1_tree(kind, src_coll)
    ob = bpy.data.objects.new(name, src.data)        # linked mesh data: memory friendly
    (coll or bpy.context.scene.collection).objects.link(ob)
    ob.location = loc; ob.rotation_euler = (0, 0, rot_z); ob.scale = (scale,) * 3
    if 'NPR_LeafFaceCamera' not in bpy.data.node_groups: ng_leaf_face_camera()
    leaf = [m for m in src.data.materials if 'Leaf' in m.name][0]
    add_gn(ob, bpy.data.node_groups['NPR_LeafFaceCamera'], **{'Leaf Material': leaf, 'Roll Random': roll, 'Seed': seed, 'Card Scale': card_scale})
    return ob

def gen_blade_v2_texture(path, size=256, ss=2):
    """Grass v2 blade atlas 2x2 (4 blade silhouettes, 'Collage' idea). R = height along blade (0 root -> 1 tip)."""
    n = size * ss
    yy, xx = np.mgrid[0:n, 0:n].astype(np.float32) / n
    out = np.zeros((n, n, 4), np.float32)
    shapes = [(1.0, 0.0, 1.3), (0.8, 0.12, 1.0), (0.9, -0.1, 1.6), (0.65, 0.05, 0.9)]   # width, lean, taper power
    for k, (w, lean, pw) in enumerate(shapes):
        cx, cy = (k % 2) * 0.5, (k // 2) * 0.5
        u = (xx - cx) * 2; v = 1 - (yy - cy) * 2      # v: 0 bottom .. 1 top of the cell
        inside = (u >= 0) & (u < 1) & (v >= 0) & (v < 1)
        half = 0.42 * w * np.clip(1 - v, 0, 1) ** (1 / pw)
        centre = 0.5 + lean * v * v
        a = (np.abs(u - centre) < half) & inside
        out[..., 0] = np.where(a, v, out[..., 0]); out[..., 3] = np.where(a, 1.0, out[..., 3])
    out = out.reshape(size, ss, size, ss, 4).mean((1, 3))
    hv = np.where(out[..., 3] > 0.01, out[..., 0] / np.maximum(out[..., 3], 1e-3), 0)
    return _save_rgba(np.dstack([hv, hv, hv, out[..., 3]]), path, os.path.basename(path))
