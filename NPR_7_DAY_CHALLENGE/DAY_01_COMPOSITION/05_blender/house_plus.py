"""DAY 01 v003e - house + yard upgrade (user: 'NHA QUA SO SAI', 'NANG CAP CANH').

Everything here is procedural (made by Claude in code, no Tripo / no paid asset):
  * painterly materials for the Hana cottage (plaster brush strokes, ground-bounce dirt band, timber / stone variation)
  * stone chimney + rising smoke puffs (NPR surface fading to transparent)
  * warm window / lantern light spill (point lights -> they feed the toon light, so the wall gets a lit warm patch)
  * yard storytelling: woodpile, barrel, crates, raised vegetable bed, sunflowers, stepping stones to the door
All yard objects are parented to the house -> coordinates below are the cottage's OBJECT space
(front door side = -Y, door centre x -0.5, ground z ~0.1, main body x -2.26..2.26, right wing x 2.3..5.0).
"""
import math, random
import bpy, bmesh
from mathutils import Vector, Matrix

L = None   # npr_lib, injected by build()


# ------------------------------------------------------------------ materials
def painterly(m, c1, c2, scale=2.2, stretch=(1.0, 1.0, 0.3), mix=0.5, grad=None, top=None, tiles=None, patches=None, **npr):
    """NPR_Surface whose Base Color is two paint tones broken by stretched noise (= brush strokes),
    plus optional bottom gradient (dirt / ground bounce) and top gradient (eave shade), in object space."""
    if m is None: m = L.mat_new('NPR_Paint')
    m.node_tree.nodes.clear(); m['npr_done'] = 1
    b = L.NB(m.node_tree)
    tc = b.new('ShaderNodeTexCoord', -1400, 0)
    st = b.new('ShaderNodeVectorMath', -1220, 0, operation='MULTIPLY'); st.inputs[1].default_value = stretch
    b.link(tc.outputs['Object'], st.inputs[0])
    nz = b.new('ShaderNodeTexNoise', -1040, 0, label='brush strokes'); nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = 4; nz.inputs['Roughness'].default_value = 0.62
    b.link(st.outputs[0], nz.inputs['Vector'])
    cr = b.new('ShaderNodeValToRGB', -860, 0)
    cr.color_ramp.elements[0].position = mix - 0.14; cr.color_ramp.elements[0].color = L.hexlin(c1)
    cr.color_ramp.elements[1].position = mix + 0.14; cr.color_ramp.elements[1].color = L.hexlin(c2)
    b.link(nz.outputs['Factor'], cr.inputs['Factor'])
    col = cr.outputs['Color']
    sz = b.new('ShaderNodeSeparateXYZ', -1040, -300); b.link(tc.outputs['Object'], sz.inputs[0])
    def wall_uv(y0, horiz):
        # 2D 'wall' coordinates: horizontal = y (roof slopes, ridge along Y) or x+y (walls facing X or Y), vertical = z
        if horiz == 'y':
            hz_ = sz.outputs['Y']
        elif horiz == 'x':
            hz_ = sz.outputs['X']
        else:
            ad = b.new('ShaderNodeMath', -1220, y0, operation='ADD'); b.link(sz.outputs['X'], ad.inputs[0]); b.link(sz.outputs['Y'], ad.inputs[1])
            hz_ = ad.outputs[0]
        cb = b.new('ShaderNodeCombineXYZ', -1040, y0); b.link(hz_, cb.inputs[0]); b.link(sz.outputs['Z'], cb.inputs[1])
        return cb.outputs[0]
    if tiles:   # shingle / brick courses over the whole surface: per-tile value jitter + painted mortar line
        br = b.new('ShaderNodeTexBrick', -860, -700, label='courses')
        b.link(wall_uv(-700, tiles.get('horiz', 'y')), br.inputs['Vector'])
        br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = tiles['width']
        br.inputs['Row Height'].default_value = tiles['row']; br.inputs['Mortar Size'].default_value = tiles.get('mortar', 0.02)
        br.inputs['Mortar Smooth'].default_value = 0.3
        br.inputs['Color1'].default_value = (1, 1, 1, 1); br.inputs['Color2'].default_value = (1 - tiles.get('var', 0.25),) * 3 + (1,)
        br.offset = 0.5; br.squash = 1.0
        vm = b.new('ShaderNodeMix', -620, -600, data_type='RGBA', blend_type='MULTIPLY'); L.sock(vm.inputs, 'Factor', 'VALUE').default_value = 1
        b.link(col, L.sock(vm.inputs, 'A', 'RGBA')); b.link(br.outputs['Color'], L.sock(vm.inputs, 'B', 'RGBA'))
        mm = b.new('ShaderNodeMath', -620, -800, operation='MULTIPLY'); mm.inputs[1].default_value = tiles.get('amt', 0.85)
        b.link(br.outputs['Fac'], mm.inputs[0])
        mo = b.new('ShaderNodeMix', -460, -600, data_type='RGBA')
        b.link(mm.outputs[0], L.sock(mo.inputs, 'Factor', 'VALUE'))
        b.link(L.sock(vm.outputs, 'Result', 'RGBA'), L.sock(mo.inputs, 'A', 'RGBA')); L.sock(mo.inputs, 'B', 'RGBA').default_value = L.hexlin(tiles['mortar_hex'])
        col = L.sock(mo.outputs, 'Result', 'RGBA')
    if patches:  # Ghibli-style plaster fallen off -> exposed brick islands with a ragged edge
        br = b.new('ShaderNodeTexBrick', -860, -1100, label='exposed brick')
        b.link(wall_uv(-1100, 'xy'), br.inputs['Vector'])
        br.inputs['Scale'].default_value = 1.0; br.inputs['Brick Width'].default_value = patches.get('width', 0.42)
        br.inputs['Row Height'].default_value = patches.get('row', 0.15); br.inputs['Mortar Size'].default_value = 0.018
        br.inputs['Color1'].default_value = L.hexlin(patches['c1']); br.inputs['Color2'].default_value = L.hexlin(patches['c2'])
        br.inputs['Mortar'].default_value = L.hexlin(patches['mortar_hex']); br.offset = 0.5
        pn = b.new('ShaderNodeTexNoise', -1040, -1300, label='patch mask'); pn.inputs['Scale'].default_value = patches.get('scale', 0.8)
        pn.inputs['Detail'].default_value = 6; pn.inputs['Roughness'].default_value = 0.7
        b.link(tc.outputs['Object'], pn.inputs['Vector'])
        pm = b.new('ShaderNodeMapRange', -860, -1300); t0 = patches.get('thresh', 0.66)
        pm.inputs['From Min'].default_value = t0; pm.inputs['From Max'].default_value = t0 + 0.015
        b.link(pn.outputs['Factor'], pm.inputs['Value'])
        if patches.get('zmin') is not None:   # keep patches on the plaster band, away from the stone base
            zm = b.new('ShaderNodeMapRange', -860, -1500); zm.inputs['From Min'].default_value = patches['zmin']
            zm.inputs['From Max'].default_value = patches['zmin'] + 0.3; b.link(sz.outputs['Z'], zm.inputs['Value'])
            pz = b.new('ShaderNodeMath', -700, -1400, operation='MULTIPLY'); b.link(pm.outputs['Result'], pz.inputs[0]); b.link(zm.outputs['Result'], pz.inputs[1])
            pmask = pz.outputs[0]
        else:
            pmask = pm.outputs['Result']
        px = b.new('ShaderNodeMix', -460, -1100, data_type='RGBA')
        b.link(pmask, L.sock(px.inputs, 'Factor', 'VALUE'))
        b.link(col, L.sock(px.inputs, 'A', 'RGBA')); b.link(br.outputs['Color'], L.sock(px.inputs, 'B', 'RGBA'))
        col = L.sock(px.outputs, 'Result', 'RGBA')
    for k, g in enumerate((grad, top)):
        if not g: continue
        z0, z1, hx, amt = g
        mr = b.new('ShaderNodeMapRange', -860, -300 - 200 * k, interpolation_type='SMOOTHSTEP')
        mr.inputs['From Min'].default_value = z0; mr.inputs['From Max'].default_value = z1
        mr.inputs['To Min'].default_value = amt; mr.inputs['To Max'].default_value = 0.0
        b.link(sz.outputs['Z'], mr.inputs['Value'])
        # break the gradient edge with the same strokes so it reads painted, not airbrushed
        jj = b.new('ShaderNodeMath', -700, -300 - 200 * k, operation='MULTIPLY_ADD')
        jj.inputs[1].default_value = 0.5; b.link(nz.outputs['Factor'], jj.inputs[0]); b.link(mr.outputs['Result'], jj.inputs[2])
        jc = b.new('ShaderNodeClamp', -560, -300 - 200 * k); b.link(jj.outputs[0], jc.inputs['Value'])
        sub = b.new('ShaderNodeMath', -420, -300 - 200 * k, operation='SUBTRACT'); sub.inputs[1].default_value = 0.25
        b.link(jc.outputs[0], sub.inputs[0])
        mx = b.new('ShaderNodeMix', -300, -100 - 200 * k, data_type='RGBA')
        b.link(sub.outputs[0], L.sock(mx.inputs, 'Factor', 'VALUE'))
        b.link(col, L.sock(mx.inputs, 'A', 'RGBA')); L.sock(mx.inputs, 'B', 'RGBA').default_value = L.hexlin(hx)
        col = L.sock(mx.outputs, 'Result', 'RGBA')
    g = b.new('ShaderNodeGroup', 0, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    b.link(col, g.inputs['Base Color'])
    keys = dict(shadow_tint='Shadow Tint', light_tint='Light Tint', step='Step', soft='Softness', term='Terminator',
                ao='AO Strength', emission='Emission', fog='Fog Amount')
    for k, v in npr.items(): g.inputs[keys[k]].default_value = v
    o = b.new('ShaderNodeOutputMaterial', 300, 0); b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m


def mat_smoke():
    m = L.mat_new('NPR_ChimneySmoke'); b = L.NB(m.node_tree)
    g = b.new('ShaderNodeGroup', 0, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
    g.inputs['Base Color'].default_value = L.hexlin('#EDE3E3')
    g.inputs['Shadow Tint'].default_value = (0.80, 0.74, 0.94, 1); g.inputs['Light Tint'].default_value = (1.0, 0.86, 0.72, 1)
    g.inputs['Step'].default_value = 0.1; g.inputs['Softness'].default_value = 0.3
    g.inputs['Terminator'].default_value = 0.0; g.inputs['AO Strength'].default_value = 0.0; g.inputs['Fog Amount'].default_value = 0.6
    oi = b.new('ShaderNodeObjectInfo', -600, -300)           # per-puff opacity lives in object colour alpha
    lw = b.new('ShaderNodeLayerWeight', -600, -500); lw.inputs['Blend'].default_value = 0.5
    ed = b.new('ShaderNodeMapRange', -420, -500, interpolation_type='SMOOTHSTEP')   # soft silhouette
    ed.inputs['From Min'].default_value = 0.45; ed.inputs['From Max'].default_value = 0.95
    ed.inputs['To Min'].default_value = 1.0; ed.inputs['To Max'].default_value = 0.0
    b.link(lw.outputs['Facing'], ed.inputs['Value'])
    a = b.new('ShaderNodeMath', -240, -400, operation='MULTIPLY'); b.link(oi.outputs['Alpha'], a.inputs[0]); b.link(ed.outputs['Result'], a.inputs[1])
    tr = b.new('ShaderNodeBsdfTransparent', 0, -250)
    ms = b.new('ShaderNodeMixShader', 250, 0); b.link(a.outputs[0], ms.inputs[0])
    b.link(tr.outputs[0], ms.inputs[1]); b.link(g.outputs['Shader'], ms.inputs[2])
    o = b.new('ShaderNodeOutputMaterial', 450, 0); b.link(ms.outputs[0], o.inputs['Surface'])
    m.surface_render_method = 'DITHERED'
    return m


# ------------------------------------------------------------------ geometry helpers
def _link(ob, coll, parent):
    for c in list(ob.users_collection): c.objects.unlink(ob)
    coll.objects.link(ob); ob.parent = parent
    return ob

def prim(kind, name, loc, scale=(1, 1, 1), rot=(0, 0, 0), mats=(), coll=None, parent=None, bevel=0.0, smooth=False, **kw):
    getattr(bpy.ops.mesh, 'primitive_%s_add' % kind)(**kw)
    ob = bpy.context.active_object; ob.name = name; me = ob.data
    me.transform(Matrix.Diagonal((*scale, 1.0))); me.update()
    for mt in mats: me.materials.append(mt)
    if smooth:
        for p in me.polygons: p.use_smooth = True
    if bevel:
        md = ob.modifiers.new('Bevel', 'BEVEL'); md.width = bevel; md.segments = 2
    _link(ob, coll, parent); ob.location = loc; ob.rotation_euler = rot
    return ob

def cap_material(ob, axis=Vector((0, 0, 1)), idx=1):
    """faces whose normal is along the cylinder axis -> second material (cut log end / lid)."""
    for p in ob.data.polygons:
        if abs(p.normal.dot(axis)) > 0.9: p.material_index = idx

def jitter_verts(ob, amt, seed):
    r = random.Random(seed)
    for v in ob.data.vertices:
        v.co += Vector((r.uniform(-amt, amt), r.uniform(-amt, amt), r.uniform(-amt, amt)))


# ------------------------------------------------------------------ build
def build(house, npr_lib, coll, prop_holes, ground_z=0.1):
    global L
    L = npr_lib
    rng = random.Random(41)
    R = house.matrix_basis.copy()
    def world_xy(x, y):
        p = R @ Vector((x, y, 0)); return (p.x, p.y)
    GZ = ground_z   # cottage object-space ground level (house is sunk 0.1)

    # ---- 1. painterly cottage materials (replace the flat converted colours)
    mats = {s.material.name: s.material for s in house.material_slots if s.material}
    painterly(mats['M_Hana_Plaster'], '#F1E3C6', '#DCC6A2', scale=2.6, stretch=(1.4, 1.4, 0.32),
              grad=(0.9, 2.1, '#B39A7A', 0.7),
              patches=dict(c1='#B9765A', c2='#9E6049', mortar_hex='#CDBB9C', scale=0.9, thresh=0.6, zmin=1.15),
              shadow_tint=(0.60, 0.58, 0.80, 1), soft=0.12, term=0.25, ao=0.55)
    painterly(mats['M_Hana_Timber'], '#5A3A26', '#7A5236', scale=5.0, stretch=(2.5, 2.5, 0.6), ao=0.5)
    painterly(mats['M_Hana_TimberLight'], '#8E6440', '#A97A4E', scale=6.0, stretch=(1.0, 1.0, 0.25))
    for nm, (a, c) in {'M_Hana_Stone': ('#9C968C', '#B8AFA0'), 'M_Hana_StoneDark': ('#77736E', '#8C857B'),
                       'M_Hana_StoneMoss': ('#7E8A62', '#9AA270')}.items():
        painterly(mats[nm], a, c, scale=3.5, stretch=(1, 1, 1), grad=(0.0, 0.5, '#6F7A4C', 0.5), ao=0.55)
    shingles = dict(horiz='y', width=0.34, row=0.2, mortar=0.035, mortar_hex='#3F4E2A', var=0.22, amt=0.75)
    painterly(mats['M_Hana_MossRoof'], '#8E9A48', '#B3B05A', scale=1.6, stretch=(1, 1, 1), mix=0.55, tiles=shingles)
    painterly(mats['M_Hana_MossRoofDark'], '#5E7038', '#7D8A44', scale=1.8, stretch=(1, 1, 1), tiles=shingles)

    M_STONE = painterly(None, '#9C7864', '#B48C74', scale=3.2, stretch=(1, 1, 2.2), grad=(-1.6, -0.7, '#7E8A52', 0.6),
                      tiles=dict(horiz='xy', width=0.3, row=0.13, mortar=0.05, mortar_hex='#C9B9A2', var=0.28, amt=0.9),
                      shadow_tint=(0.62, 0.58, 0.8, 1), ao=0.5)
    M_STONE.name = 'NPR_ChimneyStone'
    M_CAP = L.mat_npr('NPR_ChimneyCap', '#5C5550', step=0.2)
    M_LOG = painterly(None, '#6B4A33', '#84603F', scale=7.0, stretch=(1, 1, 0.2)); M_LOG.name = 'NPR_LogBark'
    M_LOGEND = L.mat_npr('NPR_LogEnd', '#E2BC82', term=0.2, ao=0.3)
    M_BARREL = painterly(None, '#9A6B44', '#B07E52', scale=8.0, stretch=(1, 1, 0.12)); M_BARREL.name = 'NPR_Barrel'
    M_IRON = L.mat_npr('NPR_Hoop', '#3D3842', step=0.2, ao=0.2)
    M_CRATE = painterly(None, '#B48D60', '#C9A374', scale=6.0, stretch=(0.25, 0.25, 1)); M_CRATE.name = 'NPR_Crate'
    M_SOIL = painterly(None, '#5E4330', '#735239', scale=5.0, ao=0.6); M_SOIL.name = 'NPR_Soil'
    M_CAB = [L.mat_npr('NPR_Cabbage_A', '#7FA54A', term=0.3), L.mat_npr('NPR_Cabbage_B', '#A9C463', term=0.3)]
    M_STEM = L.mat_npr('NPR_SunflowerStem', '#5D8A3A')
    M_PETAL = L.mat_npr('NPR_SunflowerPetal', '#F7C531', light_tint=(1.08, 1.0, 0.85, 1), term=0.4)
    M_DISC = L.mat_npr('NPR_SunflowerDisc', '#6A3F22', ao=0.2)
    M_STEP = painterly(None, '#B5AC9C', '#CFC5B2', scale=4.0, ao=0.5); M_STEP.name = 'NPR_SteppingStone'
    M_SMOKE = mat_smoke()

    # ---- 2. chimney on the left roof slope + smoke drifting with the evening breeze
    cx, cy = -1.35, 0.9
    prim('cube', 'Chimney_Stack', (cx, cy, 5.05), (0.8, 0.8, 3.1), mats=[M_STONE], coll=coll, parent=house, bevel=0.03, size=1)
    prim('cube', 'Chimney_Cap', (cx, cy, 6.65), (0.98, 0.98, 0.16), mats=[M_CAP], coll=coll, parent=house, bevel=0.02, size=1)
    prim('cylinder', 'Chimney_Pot', (cx + 0.12, cy - 0.05, 6.88), (0.16, 0.16, 0.34), mats=[M_CAP], coll=coll, parent=house,
         vertices=10, radius=1, depth=1)
    top = Vector((cx + 0.12, cy - 0.05, 7.1)); wind = Vector((1.0, 0.25, 0.0)).normalized()
    n_puff = 26
    sr = random.Random(77)
    for i in range(n_puff):
        t = i / (n_puff - 1)
        wob = 0.15 + 0.6 * t                       # the column starts tight and loosens as it rises
        p = (top + Vector((0, 0, 0.45 + t * 7.2)) + wind * (t ** 1.5) * 6.0
             + Vector((wob * math.sin(t * 7.0 + 0.4), 0.3 * wob * math.cos(t * 5.0), 0)))
        if t > 0.5:                                # upper part tears into loose wisps (v003g: 'khoi qua deu')
            p += Vector((sr.uniform(-0.7, 0.7), sr.uniform(-0.4, 0.4), sr.uniform(-0.4, 0.4))) * t
        r = (0.26 + 1.1 * t ** 1.15) * sr.uniform(0.72, 1.25)
        ob = prim('ico_sphere', 'Smoke_%02d' % i, p, (r, r * 0.9, r * sr.uniform(0.6, 0.85)), (0, 0, sr.uniform(0, 6)), mats=[M_SMOKE],
                  coll=coll, parent=house, smooth=True, subdivisions=3, radius=1)
        jitter_verts(ob, 0.07 + 0.08 * t, 100 + i)
        a = 0.8 * (1 - t) ** 1.7 + 0.04
        ob.color = (1, 1, 1, a)
        ob.visible_shadow = False

    # ---- 3. warm light spill from windows + door lantern (point lights feed NPR_ToonLight -> warm lit patch)
    for name, loc, power, rad in [('Lantern', (-1.55, -3.25, 2.15), 32, 0.15),
                                  ('WinSpill_L', (1.25, -2.95, 1.85), 13, 0.35),
                                  ('WinSpill_R', (3.65, -2.65, 1.8), 13, 0.35),
                                  ('WinSpill_Up', (0.0, -2.95, 4.0), 9, 0.3),
                                  ('WinSpill_Side', (-2.8, 0.0, 2.2), 12, 0.3)]:
        ld = bpy.data.lights.new('L_' + name, 'POINT'); ld.energy = power; ld.shadow_soft_size = rad
        ld.color = (1.0, 0.72, 0.42); ld.use_custom_distance = True; ld.cutoff_distance = 3.2
        lo = bpy.data.objects.new('L_' + name, ld); coll.objects.link(lo); lo.parent = house; lo.location = loc

    # ---- 4. woodpile under the left eave (logs perpendicular to the wall, cut ends face out)
    rows = [(0, 6), (1, 5), (2, 4), (3, 2)]
    for row, n in rows:
        for k in range(n):
            y = -1.9 + k * 0.30 + row * 0.15 + rng.uniform(-0.03, 0.03)
            z = GZ + 0.14 + row * 0.25
            r = rng.uniform(0.11, 0.14)
            ob = prim('cylinder', 'Log', (-2.72 + rng.uniform(-0.05, 0.05), y, z), (r, r, 0.78), (0, math.radians(90), rng.uniform(0, 0.3)),
                      mats=[M_LOG, M_LOGEND], coll=coll, parent=house, vertices=9, radius=1, depth=1)
            cap_material(ob)
    prop_holes.append((*world_xy(-2.75, -1.2), 1.3))
    # chopping block + axe-less stump story
    ob = prim('cylinder', 'ChopBlock', (-3.55, -2.9, GZ + 0.22), (0.3, 0.3, 0.44), mats=[M_LOG, M_LOGEND], coll=coll, parent=house,
              vertices=12, radius=1, depth=1)
    cap_material(ob)

    # ---- 5. barrel + crates at the front-left corner
    def barrel(name, x, y, s=1.0):
        ob = prim('cylinder', name, (x, y, GZ + 0.45 * s), (0.36 * s, 0.36 * s, 0.9 * s), mats=[M_BARREL, M_CAP], coll=coll, parent=house,
                  vertices=16, radius=1, depth=1, bevel=0.02)
        cap_material(ob)
        for hz in (0.18, 0.72):
            prim('torus', name + '_Hoop', (x, y, GZ + hz * s), (s, s, s), mats=[M_IRON], coll=coll, parent=house,
                 major_radius=0.37, minor_radius=0.025, major_segments=20, minor_segments=5)
    barrel('Barrel_A', -2.95, -2.75)
    prim('cube', 'Crate_A', (-3.75, -1.95, GZ + 0.3), (0.62, 0.62, 0.6), (0, 0, math.radians(12)), mats=[M_CRATE], coll=coll, parent=house, bevel=0.03, size=1)
    prim('cube', 'Crate_B', (-3.7, -1.95, GZ + 0.87), (0.5, 0.5, 0.5), (0, 0, math.radians(-8)), mats=[M_CRATE], coll=coll, parent=house, bevel=0.03, size=1)
    prop_holes.append((*world_xy(-3.4, -2.4), 1.2))

    # ---- 6. raised vegetable bed in front of the right wing
    bx, by, bw, bd = 3.7, -4.9, 2.9, 1.3
    prim('cube', 'Bed_Soil', (bx, by, GZ + 0.14), (bw, bd, 0.26), mats=[M_SOIL], coll=coll, parent=house, bevel=0.06, size=1)
    for sx, sy, ln, rz in [(0, -bd / 2, bw + 0.12, 0), (0, bd / 2, bw + 0.12, 0), (-bw / 2, 0, bd, 90), (bw / 2, 0, bd, 90)]:
        prim('cube', 'Bed_Board', (bx + sx, by + sy, GZ + 0.17), (ln, 0.08, 0.3), (0, 0, math.radians(rz)), mats=[M_LOG],
             coll=coll, parent=house, bevel=0.015, size=1)
    for row in range(3):
        for k in range(5):
            x = bx - bw / 2 + 0.35 + k * (bw - 0.7) / 4 + rng.uniform(-0.06, 0.06)
            y = by - bd / 2 + 0.32 + row * (bd - 0.64) / 2 + rng.uniform(-0.05, 0.05)
            r = rng.uniform(0.17, 0.23)
            ob = prim('ico_sphere', 'Cabbage', (x, y, GZ + 0.3), (r, r, r * 0.7), (0, 0, rng.uniform(0, 6)), mats=[M_CAB[(row + k) % 2]],
                      coll=coll, parent=house, subdivisions=2, radius=1)
            jitter_verts(ob, 0.03, row * 10 + k)
    prop_holes.append((*world_xy(bx, by), 2.0))

    # ---- 7. sunflowers at the right corner (nod to the reference painting); heads turned to the viewer
    sf = [(5.55, -2.75, 1.75), (5.95, -2.35, 2.05), (6.35, -2.85, 1.6), (5.9, -1.75, 2.2), (6.55, -2.1, 1.85), (5.3, -3.25, 1.4)]
    for i, (x, y, h) in enumerate(sf):
        z0 = GZ
        prim('cylinder', 'SF_Stem', (x, y, z0 + h / 2), (0.035, 0.035, h), (rng.uniform(-0.06, 0.06), rng.uniform(-0.06, 0.06), 0),
             mats=[M_STEM], coll=coll, parent=house, vertices=6, radius=1, depth=1)
        for j in range(2):   # two leaves
            prim('ico_sphere', 'SF_Leaf', (x + (0.18 if j else -0.18), y, z0 + h * (0.4 + 0.2 * j)), (0.2, 0.06, 0.1),
                 (0, math.radians(25 if j else -25), 0), mats=[M_STEM], coll=coll, parent=house, subdivisions=1, radius=1)
        hd = Vector((x, y - 0.06, z0 + h))
        face = (math.radians(rng.uniform(-75, -60)), 0, math.radians(rng.uniform(-25, 15)))   # tilt toward -Y (camera side)
        r = rng.uniform(0.22, 0.3)
        pet = prim('cylinder', 'SF_Petals', hd, (r, r, 0.04), face, mats=[M_PETAL], coll=coll, parent=house, vertices=14, radius=1, depth=1).data
        for v in pet.vertices:   # star-shaped petal ring: push every other rim vertex out
            ang = math.atan2(v.co.y, v.co.x); rr = math.hypot(v.co.x, v.co.y)
            if rr > 0.05: s = 1.35 if (round(ang / (2 * math.pi / 14)) % 2) else 0.95; v.co.x *= s; v.co.y *= s
        prim('cylinder', 'SF_Disc', hd + Vector((0, -0.025, 0)), (r * 0.5, r * 0.5, 0.07), face, mats=[M_DISC], coll=coll, parent=house,
             vertices=12, radius=1, depth=1)
    prop_holes.append((*world_xy(5.9, -2.4), 1.3))

    # ---- 8. stepping stones from the end of the path to the door
    for i, (x, y) in enumerate([(-0.55, -3.75), (-0.85, -4.45), (-1.3, -5.1), (-1.8, -5.7), (-2.25, -6.35)]):
        r = rng.uniform(0.3, 0.38)
        ob = prim('cylinder', 'StepStone', (x, y, GZ + 0.01), (r, r * rng.uniform(0.75, 0.95), 0.1), (0, 0, rng.uniform(0, 3)),
                  mats=[M_STEP], coll=coll, parent=house, vertices=9, radius=1, depth=1, bevel=0.03)
        jitter_verts(ob, 0.025, 300 + i)
    prop_holes.append((*world_xy(-1.3, -5.0), 1.0))

    # ---- 9. architectural detail pass (user: 'nha chua du chi tiet')
    M_SHUT = painterly(None, '#4E7E86', '#669A9C', scale=7.0, stretch=(0.3, 0.3, 1.0), shadow_tint=(0.55, 0.6, 0.85, 1)); M_SHUT.name = 'NPR_Shutter'
    M_SHUT_D = L.mat_npr('NPR_ShutterBatten', '#3D6670')
    M_WREATH = L.mat_npr('NPR_Wreath', '#4F7A3A', term=0.3)
    M_BERRY = L.mat_npr('NPR_Berry', '#C8463C', step=0.1)
    M_ROSE = [L.mat_npr('NPR_Rose_A', '#E98B9C', term=0.35), L.mat_npr('NPR_Rose_B', '#F6E2D6', term=0.3), L.mat_npr('NPR_Bloom_Y', '#F4CE5A', term=0.3)]
    M_VINE = painterly(None, '#3F6A34', '#5E8A3E', scale=9.0, stretch=(1, 1, 1)); M_VINE.name = 'NPR_Vine'
    M_STRAW = L.mat_npr('NPR_Straw', '#D9B25E', term=0.3)
    M_TIN = L.mat_npr('NPR_WateringCan', '#7FA2AA', term=0.25, ao=0.3)
    M_BHOUSE = L.mat_npr('NPR_BirdHouse', '#D88A5A', term=0.3)

    def shutter(name, cx, cy, cz, rz, w=0.36, h=0.98):
        """plank shutter: 3 boards + 2 battens, built flat then rotated onto the wall (rz=0 -> wall faces -Y)."""
        rot = Matrix.Rotation(rz, 4, 'Z')
        for k in range(3):
            off = rot @ Vector(((k - 1) * w / 3, 0, 0))
            prim('cube', name + '_Board', (cx + off.x, cy + off.y, cz + rng.uniform(-0.015, 0.015)), (w / 3 - 0.012, 0.04, h), (0, 0, rz),
                 mats=[M_SHUT], coll=coll, parent=house, bevel=0.008, size=1)
        for zz in (-0.3, 0.3):
            off = rot @ Vector((0, -0.035, 0))
            prim('cube', name + '_Batten', (cx + off.x, cy + off.y, cz + zz * h), (w + 0.02, 0.03, 0.07), (0, 0, rz),
                 mats=[M_SHUT_D], coll=coll, parent=house, bevel=0.006, size=1)
    for x in (1.25 - 0.66, 1.25 + 0.66):
        shutter('Shutter_L', x, -2.58, 2.05, 0.0)
    for x in (3.65 - 0.66, 3.65 + 0.66):
        shutter('Shutter_R', x, -2.28, 1.95, 0.0)
    for y in (-0.66, 0.66):
        shutter('Shutter_Side', -2.33, y, 2.15, math.radians(90))

    # door wreath with berries
    prim('torus', 'Door_Wreath', (-0.5, -2.74, 1.62), (1, 1, 1), (math.radians(90), 0, 0), mats=[M_WREATH], coll=coll, parent=house,
         major_radius=0.16, minor_radius=0.05, major_segments=16, minor_segments=6)
    for k in range(7):
        a = k / 7 * 2 * math.pi + 0.3
        prim('ico_sphere', 'Wreath_Berry', (-0.5 + 0.16 * math.cos(a), -2.79, 1.62 + 0.16 * math.sin(a)), (0.032,) * 3,
             mats=[M_BERRY], coll=coll, parent=house, subdivisions=1, radius=1)

    # flower box under the upper round window
    prim('cube', 'UpperFlowerBox', (0.0, -2.74, 3.62), (0.86, 0.22, 0.17), mats=[M_LOG], coll=coll, parent=house, bevel=0.015, size=1)
    for k in range(9):
        x = -0.36 + k * 0.09 + rng.uniform(-0.02, 0.02)
        prim('ico_sphere', 'UpperBox_Leaf', (x, -2.76, 3.74), (0.075, 0.07, 0.06), mats=[M_VINE], coll=coll, parent=house, subdivisions=1, radius=1)
        if k % 2 == 0:
            prim('ico_sphere', 'UpperBox_Flower', (x + 0.02, -2.82, 3.8 + rng.uniform(0, 0.04)), (0.045,) * 3,
                 mats=[M_ROSE[k // 2 % 3]], coll=coll, parent=house, subdivisions=1, radius=1)

    # climbing rose up the front-left corner and along under the eave
    pts = [Vector((-2.2, -2.66, 0.9 + 0.22 * i)) for i in range(9)] + [Vector((-2.05 + 0.2 * i, -2.66, 2.85 + 0.05 * math.sin(i))) for i in range(3)]
    for i, pp in enumerate(pts):
        for j in range(4):
            q = pp + Vector((rng.uniform(-0.16, 0.16), rng.uniform(-0.06, 0.02), rng.uniform(-0.12, 0.12)))
            r = rng.uniform(0.08, 0.13)
            prim('ico_sphere', 'Rose_Leaf', q, (r, r * 0.6, r * 0.85), (0, 0, rng.uniform(0, 6)), mats=[M_VINE], coll=coll, parent=house,
                 subdivisions=1, radius=1)
        if i % 2 == 0 or i > 8:
            q = pp + Vector((rng.uniform(-0.12, 0.12), -0.1, rng.uniform(-0.08, 0.08)))
            prim('ico_sphere', 'Rose_Bloom', q, (0.06,) * 3, mats=[M_ROSE[0]], coll=coll, parent=house, subdivisions=1, radius=1)

    # broom leaning by the door
    lean = math.radians(14)
    prim('cylinder', 'Broom_Stick', (0.12, -2.8, GZ + 0.85), (0.022, 0.022, 1.45), (0, lean, 0), mats=[M_LOG], coll=coll, parent=house,
         vertices=6, radius=1, depth=1)
    prim('cone', 'Broom_Bristle', (-0.02, -2.84, GZ + 0.18), (0.13, 0.06, 0.36), (0, lean, 0), mats=[M_STRAW], coll=coll, parent=house,
         vertices=10, radius1=1, radius2=0.35, depth=1)

    # watering can next to the vegetable bed
    wc = Vector((1.95, -4.2, GZ))
    prim('cylinder', 'Can_Body', wc + Vector((0, 0, 0.17)), (0.14, 0.14, 0.32), mats=[M_TIN], coll=coll, parent=house, vertices=12, radius=1, depth=1)
    prim('cylinder', 'Can_Spout', wc + Vector((0.2, 0, 0.26)), (0.025, 0.025, 0.36), (0, math.radians(55), 0), mats=[M_TIN], coll=coll, parent=house,
         vertices=6, radius=1, depth=1)
    prim('torus', 'Can_Handle', wc + Vector((-0.04, 0, 0.35)), (1, 1, 1), (math.radians(90), 0, 0), mats=[M_TIN], coll=coll, parent=house,
         major_radius=0.1, minor_radius=0.015, major_segments=12, minor_segments=4)

    # bird house on a post at the corner of the vegetable bed
    bp = Vector((5.75, -5.3, GZ))
    prim('cube', 'BirdPost', bp + Vector((0, 0, 1.05)), (0.08, 0.08, 2.1), mats=[M_LOG], coll=coll, parent=house, bevel=0.01, size=1)
    prim('cube', 'BirdHouse', bp + Vector((0, 0, 2.25)), (0.32, 0.3, 0.34), mats=[M_BHOUSE], coll=coll, parent=house, bevel=0.01, size=1)
    for sgn in (-1, 1):
        prim('cube', 'BirdHouse_Roof', bp + Vector((sgn * 0.11, 0, 2.5)), (0.28, 0.4, 0.035), (0, sgn * math.radians(-38), 0),
             mats=[M_CAP], coll=coll, parent=house, bevel=0.005, size=1)
    prim('cylinder', 'BirdHouse_Hole', bp + Vector((0, -0.155, 2.27)), (0.05, 0.05, 0.02), (math.radians(90), 0, 0), mats=[M_DISC],
         coll=coll, parent=house, vertices=10, radius=1, depth=1)
