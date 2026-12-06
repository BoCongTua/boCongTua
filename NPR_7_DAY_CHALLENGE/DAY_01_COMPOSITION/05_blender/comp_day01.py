"""Compositor for Day 01 (Blender 5.x node-group compositor).
Showcase-only polish: soft bloom on bright areas, gentle painterly Kuwahara, warm/cool grade, vignette.
None of this is required for the in-game look (UE5 equivalents: Bloom, post-process LUT, vignette)."""
import bpy

def _s(coll, name, nth=0):
    hits = [x for x in coll if x.name == name]
    return hits[nth]

def build(scene, kuwahara=4, bloom=0.35, look='noon'):
    dusk = look == 'sunset'
    t = bpy.data.node_groups.new('COMP_Day01', 'CompositorNodeTree')
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.compositing_node_group = t
    N, Lk = t.nodes, t.links
    rl = N.new('CompositorNodeRLayers'); rl.location = (-900, 0)
    cur = rl.outputs['Image']
    if kuwahara:
        kw = N.new('CompositorNodeKuwahara'); kw.location = (-650, 0)
        kw.inputs['Size'].default_value = max(2, int(round(kuwahara * scene.render.resolution_x / 1920)))   # same look at any res
        try: kw.inputs['Type'].default_value = 'Anisotropic'
        except Exception: pass
        for k, v in (('Uniformity', 4), ('Sharpness', 0.8), ('Eccentricity', 1.0)):
            try: kw.inputs[k].default_value = v
            except Exception: pass
        Lk.new(cur, kw.inputs['Image']); cur = kw.outputs['Image']
    if bloom:
        gl = N.new('CompositorNodeGlare'); gl.location = (-400, 0)
        try: gl.inputs['Type'].default_value = 'Bloom'
        except Exception: pass
        gl.inputs['Threshold'].default_value = 0.85; gl.inputs['Strength'].default_value = bloom
        try: gl.inputs['Size'].default_value = 0.5
        except Exception: pass
        Lk.new(cur, gl.inputs['Image']); cur = gl.outputs['Image']
    cb = N.new('CompositorNodeColorBalance'); cb.location = (-150, 0)
    try: cb.inputs['Type'].default_value = 'Lift/Gamma/Gain'
    except Exception: pass
    lifts = [x for x in cb.inputs if x.name == 'Lift' and x.type == 'RGBA']
    gains = [x for x in cb.inputs if x.name == 'Gain' and x.type == 'RGBA']
    if lifts: lifts[0].default_value = (0.97, 1.0, 1.10, 1) if dusk else (1.0, 1.01, 1.05, 1)   # dusk: cool blue shadows
    if gains: gains[0].default_value = (1.07, 1.0, 0.90, 1) if dusk else (1.03, 1.01, 0.97, 1)  # dusk: warm golden highlights
    Lk.new(cur, cb.inputs['Image']); cur = cb.outputs['Image']
    # vignette: ellipse mask -> blur -> multiply
    em = N.new('CompositorNodeEllipseMask'); em.location = (-150, -300)
    try:
        em.inputs['Size'].default_value = (1.1, 1.1) if dusk else (1.25, 1.25)
    except Exception: pass
    bl = N.new('CompositorNodeBlur'); bl.location = (50, -300)
    try: bl.inputs['Size'].default_value = (220, 220)
    except Exception: pass
    Lk.new(em.outputs['Mask'], bl.inputs['Image'])
    mr = N.new('ShaderNodeMapRange'); mr.location = (250, -300); mr.inputs['To Min'].default_value = 0.6 if dusk else 0.82
    Lk.new(bl.outputs['Image'], mr.inputs['Value'])
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.location = (450, 0)
    [x for x in mx.inputs if x.name == 'Factor' and x.enabled][0].default_value = 1
    Lk.new(cur, [x for x in mx.inputs if x.name == 'A' and x.type == 'RGBA'][0])
    Lk.new(mr.outputs['Result'], [x for x in mx.inputs if x.name == 'B' and x.type == 'RGBA'][0])
    go = N.new('NodeGroupOutput'); go.location = (700, 0)
    Lk.new([x for x in mx.outputs if x.name == 'Result' and x.type == 'RGBA'][0], go.inputs[0])
    return t
