"""DAY 01 - Composition & Visual Storytelling: "The last house in the valley".

Run (Blender 5.3, headless):
  python build_day01.py --cam A --res 960 --samples 8 --out ../07_render/wip/A.png [--save file.blend]
Builds the whole scene from scratch (idempotent), renders the chosen camera.
Assets: Dream World Hana library (cottage, well, signpost, mailbox, bench, stones, haystack),
        MeadowLab wildflower cluster (user's own file). Trees, grass, terrain, sky: built here.
"""
import argparse, math, os, sys, random
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'SHADER_LIBRARY'))
import npr_lib as L

ap = argparse.ArgumentParser()
ap.add_argument('--cam', default='A'); ap.add_argument('--res', type=int, default=960)
ap.add_argument('--samples', type=int, default=8); ap.add_argument('--out', default='')
ap.add_argument('--save', default=''); ap.add_argument('--grass', type=float, default=1.0)
ap.add_argument('--norender', action='store_true'); ap.add_argument('--comp', type=int, default=1)
ap.add_argument('--frame', type=int, default=1)
ap.add_argument('--renderpass', default='beauty', help='beauty | wire | base | light  (breakdown passes, see section 8 of the master prompt)')
ap.add_argument('--look', default='noon', help='noon (v001/v002) | sunset (v003, golden-hour beauty pass)')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])

ASSETS = os.path.join(ROOT, 'ASSET_LIBRARY', 'DreamWorld_Hana')
TEX = os.path.join(ROOT, 'SHADER_LIBRARY', 'textures'); os.makedirs(TEX, exist_ok=True)
rng = random.Random(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or scene.collection).children.link(c); return c

C_TERR, C_ARCH, C_PROPS, C_VEG, C_SKY, C_LIGHT, C_HIDDEN = (coll(n) for n in
    ['01_Terrain', '02_Architecture', '03_Props_Story', '04_Vegetation', '05_Sky_Background', '06_Light_Camera', '99_Instance_Sources'])
C_HIDDEN.hide_render = True; C_HIDDEN.hide_viewport = True

# ================================================================ noise
def vnoise(x, y, seed=0):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    def h(i, j):
        n = (i * 374761393 + j * 668265263 + seed * 144665) & 0xFFFFFFFF
        n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
        return (n & 0xFFFF) / 65535.0
    u = xf * xf * (3 - 2 * xf); v = yf * yf * (3 - 2 * yf)
    a, b, c, d = h(xi, yi), h(xi + 1, yi), h(xi, yi + 1), h(xi + 1, yi + 1)
    return (a + (b - a) * u) + ((c + (d - c) * u) - (a + (b - a) * u)) * v

def fbm(x, y, oct=4, seed=0):
    s, a, f, n = 0, 1, 1, 0
    for o in range(oct):
        s += a * vnoise(x * f, y * f, seed + o); n += a; a *= 0.5; f *= 2.03
    return s / n

def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

# ================================================================ layout
HOUSE = np.array([7.0, 34.0]); HOUSE_ROT = math.radians(-18)
PATH = np.array([(-4, -30), (-2.5, -16), (0.5, -6), (3.2, 3), (1.5, 12), (-0.6, 19), (1.0, 25.5), (3.0, 29.0)], float)

def catmull(pts, n=40):
    P = np.vstack([pts[0], pts, pts[-1]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); return np.array(out)
PATH_S = catmull(PATH)

def path_dist(x, y):
    d = np.full(x.shape, 1e9)
    for p in PATH_S:
        d = np.minimum(d, (x - p[0]) ** 2 + (y - p[1]) ** 2)
    return np.sqrt(d)

def height(x, y):
    # valley floor around x~5, hills both sides (left one closer and steeper = framing)
    xl = np.maximum(0, -(x + 12)); xr = np.maximum(0, x - 24)
    h = 22 * (1 - np.exp(-(xl / 22) ** 1.6)) + 0.06 * xl + 10 * (1 - np.exp(-(xr / 30) ** 1.7)) + 0.03 * xr
    yb = np.maximum(0, y - 45)
    h += 6 * (1 - np.exp(-(yb / 70) ** 1.5))             # land rising gently behind the house (low: keeps the sky open)
    h += 1.3 * np.sin(x * 0.07 + 0.5) * np.cos(y * 0.05)   # broad undulation
    h += 2.2 * (fbm(x * 0.03, y * 0.03, 4, 11) - 0.5) + 0.35 * (fbm(x * 0.2, y * 0.2, 2, 3) - 0.5)
    h += 2.6 * np.exp(-(((x + 13) / 7) ** 2 + ((y - 4) / 9) ** 2))   # foreground knoll (tree + bench)
    # house terrace: flatten
    dh = np.sqrt((x - HOUSE[0]) ** 2 + (y - HOUSE[1]) ** 2)
    w = 1 - smoothstep(7, 15, dh)
    h0 = height_raw_house
    h = h * (1 - w) + h0 * w
    # path carve
    pd = path_dist(x, y)
    h -= 0.12 * (1 - smoothstep(0.6, 1.8, pd))
    return h

height_raw_house = 0.0
def _hr(x, y):
    xl = max(0, -(x + 12)); xr = max(0, x - 24); yb = max(0, y - 45)
    return float(22 * (1 - math.exp(-(xl / 22) ** 1.6)) + 0.06 * xl + 10 * (1 - math.exp(-(xr / 30) ** 1.7)) + 0.03 * xr
                 + 6 * (1 - math.exp(-(yb / 70) ** 1.5)) + 1.3 * math.sin(x * 0.07 + 0.5) * math.cos(y * 0.05)
                 + 2.2 * (fbm(np.array([x * 0.03]), np.array([y * 0.03]), 4, 11)[0] - 0.5))
height_raw_house = _hr(*HOUSE)

def H(x, y):
    return float(height(np.array([x], float), np.array([y], float))[0])

# ================================================================ shaders
LOOK = L.set_look(args.look); SUNSET = args.look == 'sunset'
import grass_v2 as GV2
if SUNSET:
    # golden hour (target look from the user's reference): lit grass = warm gold, shadows = cool olive / blue
    GV2.GRASS_COLOR = [(0.10, '#F2C24A'), (0.31, '#E3A83A'), (0.61, '#BFA046'), (0.83, '#8C8A40')]
    GV2.SHADOW = '#6E88C8'; GV2.SHADOW_FLOWER = '#7A8CC0'; GV2.GUST = '#FFE08A'   # gold x this = olive shadow (not blue-grey)
    GV2.FLOWER_T = 0.985
    GV2.ATLAS_STYLE = 'wisp'
    LOOK['pool2'] = (-17.0, -9.0, 4.0, 2.2)   # v003g: sun patch breaking through onto the foreground slope (x, y, r, stretch x)   # v003b: long painterly flame-like blades (user: 'thay la cay di va co')
# v003c (user: 'co ... bai 7 8'): Tawan course ch.7/8 textures if the user's course files are present LOCALLY.
# COURSE_LOCAL/ is gitignored (Coloso terms: no disclosure) -> without it the build falls back to our own painted atlases.
COURSE = os.path.join(ROOT, 'COURSE_LOCAL')
USE_COURSE = SUNSET and os.path.exists(os.path.join(COURSE, 'c08_grass_2.png'))
if USE_COURSE:
    GV2.COURSE_GRASS = os.path.join(COURSE, 'c08_grass_2.png')
    LOOK['course_leaves'] = os.path.join(COURSE, 'c06_leaves_grid_collage.png'); LOOK['leaf_card_scale'] = 1.2
    L.MAP1_RAMPS.update({
        'MapleBrush': [(0.0, '#24352F'), (0.3, '#34482F'), (0.46, '#4E6038'), (0.58, '#8E8A36'), (0.72, '#D9A23A'), (0.92, '#F6D27A')],
        'MapleClean': [(0.0, '#25372E'), (0.3, '#384C30'), (0.46, '#566A38'), (0.58, '#9A923A'), (0.72, '#E0AE44'), (0.92, '#F8DA86')],
        'Willow':     [(0.0, '#27392F'), (0.3, '#3A5034'), (0.46, '#5A7040'), (0.58, '#9C9A48'), (0.72, '#DDB24E'), (0.92, '#F6DE92')]})
L.build_all_groups(palette=['#3D7A3C', '#5C993F', '#86B84A', '#BFD06A'])
SUN_FROM = Vector((0.45, 0.80, 0.38)).normalized() if SUNSET else Vector((0.62, -0.48, 0.5)).normalized()
if SUNSET:   # painted dusk sky: deep blue-violet top, lavender horizon, warm glow toward the low sun, brush bands
    world = L.world_npr(top='#2A3F70', mid='#5571B4', horizon='#A9AFD6', sun_dir=SUN_FROM, glow='#F6C88A', glow_power=28.0,
                        glow_amt=0.6, brush=0.06, mid_pos=0.07, top_pos=0.32)
else:
    world = L.world_npr(top='#3F86D4', mid='#8DC1EA', horizon='#E4EEF0')
scene.world = world
leaf_img = L.gen_leaf_texture(os.path.join(TEX, 'T_LeafClump_A.png'), seed=3)
leaf_img2 = L.gen_leaf_texture(os.path.join(TEX, 'T_LeafClump_B.png'), seed=17)
# Grass V2 (Co Dai Studio / Tawan 'Anime Grass Part 2' spec, see SHADER_LIBRARY/grass_v2.py)
L.ng_leaf_face_camera()
M_GRASS, M_GROUND = GV2.setup(TEX, scale=0.19)
M_LEAF_A = L.mat_leaves('NPR_Leaves_Summer', leaf_img)
M_LEAF_B = L.mat_leaves('NPR_Leaves_Olive', leaf_img2, ramp_hex=[(0.0, '#173A36'), (0.3, '#24503A'), (0.5, '#4C8040'), (0.7, '#86AE4C'), (0.88, '#C8D46A'), (1.0, '#EDE7A0')])
M_SHADOW = L.mat_shadow_only()
M_BARK = L.mat_npr('NPR_Bark', '#6E4E3A', shadow_tint=(0.45, 0.5, 0.75, 1))
M_WOOD = L.mat_npr('NPR_WoodFence', '#9C7552')
M_CLOTH = [L.mat_npr('NPR_Cloth_%d' % i, h) for i, h in enumerate(['#F3EBDD', '#E58F7A', '#8FB6D9', '#F2D37A'])]
M_CLOUD = (L.mat_npr('NPR_Cloud', '#F6E4DA', shadow_tint=(0.86, 0.72, 0.9, 1), light_tint=(1.0, 0.88, 0.74, 1), step=0.12, soft=0.18, term=0.1, ao=0.0)
           if SUNSET else
           L.mat_npr('NPR_Cloud', '#FBF6EC', shadow_tint=(0.78, 0.8, 0.95, 1), light_tint=(1.0, 0.99, 0.96, 1), step=0.12, soft=0.18, term=0.1, ao=0.0))
M_CLOUD.node_tree.nodes['Group'].inputs['Fog Amount'].default_value = 0.25
if SUNSET:   # v003g: backlit cumulus = rose-lavender body, lighter warm tops, golden 'silver lining' on the rim
    def mat_cloud_sunset(m):
        m.node_tree.nodes.clear(); b = L.NB(m.node_tree)
        tc = b.new('ShaderNodeTexCoord', -1200, 0)
        sz = b.new('ShaderNodeSeparateXYZ', -1000, 0); b.link(tc.outputs['Generated'], sz.inputs[0])
        nz = b.new('ShaderNodeTexNoise', -1000, -250); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 3
        b.link(tc.outputs['Generated'], nz.inputs['Vector'])
        gz = b.new('ShaderNodeMath', -820, 0, operation='MULTIPLY_ADD'); gz.inputs[1].default_value = 0.35; gz.inputs[2].default_value = -0.17
        b.link(nz.outputs['Factor'], gz.inputs[0])
        gz2 = b.new('ShaderNodeMath', -680, 0, operation='ADD'); b.link(sz.outputs['Z'], gz2.inputs[0]); b.link(gz.outputs[0], gz2.inputs[1])
        cr = b.new('ShaderNodeValToRGB', -520, 0); e = cr.color_ramp.elements
        e[0].position = 0.1; e[0].color = L.hexlin('#CDB0C6'); e[1].position = 0.75; e[1].color = L.hexlin('#FBEDE3')
        mid = e.new(0.42); mid.color = L.hexlin('#EACBD0')
        b.link(gz2.outputs[0], cr.inputs['Factor'])
        lw = b.new('ShaderNodeLayerWeight', -820, -450); lw.inputs['Blend'].default_value = 0.45
        rim = b.new('ShaderNodeMapRange', -620, -450, interpolation_type='SMOOTHSTEP')
        rim.inputs['From Min'].default_value = 0.42; rim.inputs['From Max'].default_value = 0.68
        b.link(lw.outputs['Facing'], rim.inputs['Value'])
        rz = b.new('ShaderNodeMath', -460, -450, operation='MULTIPLY'); b.link(rim.outputs['Result'], rz.inputs[0]); b.link(sz.outputs['Z'], rz.inputs[1])
        rc = b.new('ShaderNodeMix', -300, -450, data_type='RGBA', blend_type='MULTIPLY'); L.sock(rc.inputs, 'Factor', 'VALUE').default_value = 1
        L.sock(rc.inputs, 'A', 'RGBA').default_value = (1.6, 1.0, 0.45, 1)
        rf = b.new('ShaderNodeCombineColor', -460, -650); b.link(rz.outputs[0], rf.inputs[0]); b.link(rz.outputs[0], rf.inputs[1]); b.link(rz.outputs[0], rf.inputs[2])
        b.link(rf.outputs[0], L.sock(rc.inputs, 'B', 'RGBA'))
        g = b.new('ShaderNodeGroup', 0, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
        b.link(cr.outputs['Color'], g.inputs['Base Color']); b.link(L.sock(rc.outputs, 'Result', 'RGBA'), g.inputs['Emission'])
        g.inputs['Shadow Tint'].default_value = (0.98, 0.88, 0.96, 1); g.inputs['Light Tint'].default_value = (1.05, 0.9, 0.76, 1)
        g.inputs['Step'].default_value = 0.12; g.inputs['Softness'].default_value = 0.2; g.inputs['Terminator'].default_value = 0.15
        g.inputs['AO Strength'].default_value = 0.25; g.inputs['Fog Amount'].default_value = 0.25
        o = b.new('ShaderNodeOutputMaterial', 300, 0); b.link(g.outputs['Shader'], o.inputs['Surface'])
    mat_cloud_sunset(M_CLOUD)
M_FAR = L.mat_npr('NPR_FarTree', '#4A6A66' if SUNSET else '#4F8A4A', step=0.18, soft=0.12, term=0.15, ao=0.2)
M_MTN = L.mat_npr('NPR_Mountain', '#7286B0' if SUNSET else '#5E8E6A', step=0.2, soft=0.15, term=0.1, ao=0.0)

# ================================================================ terrain
def make_grid_mesh(name, x0, x1, y0, y1, step, hfun, coll_, mat):
    xs = np.arange(x0, x1 + 1e-6, step); ys = np.arange(y0, y1 + 1e-6, step)
    X, Y = np.meshgrid(xs, ys); Z = hfun(X, Y)
    nx, ny = len(xs), len(ys)
    verts = np.dstack([X, Y, Z]).reshape(-1, 3)
    idx = np.arange(nx * ny).reshape(ny, nx)
    faces = np.dstack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]]).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', (np.arange(len(faces)) * 4).astype(np.int32))
    me.update(); me.validate()
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me); coll_.objects.link(ob); me.materials.append(mat)
    return ob, X.ravel(), Y.ravel(), Z.ravel()

terrain, TX, TY, TZ = make_grid_mesh('SM_Terrain_Valley', -110, 120, -40, 170, 1.0, height, C_TERR, M_GROUND)
pd = path_dist(TX, TY)
path_mask = 1 - smoothstep(0.7, 1.6, pd)
# no grass: path, house footprint, props; grass only where camera can see it in detail
dh = np.sqrt((TX - HOUSE[0]) ** 2 + (TY - HOUSE[1]) ** 2)
grass_mask = smoothstep(1.5, 2.5, pd) * smoothstep(5.0, 6.2, dh)
grass_mask *= (1 - smoothstep(80, 95, TY)) * (TY > -36) * (1 - smoothstep(55, 70, np.abs(TX - 5)))
grass_mask *= 0.55 + 0.45 * fbm(TX * 0.08, TY * 0.08, 3, 21)   # clumpy meadow
forest_mask = (smoothstep(5, 10, TZ) * (TY > 28) * (fbm(TX * 0.025, TY * 0.025, 3, 5) > 0.42)).astype(float)
_fl = fbm(TX * 0.09, TY * 0.09, 3, 9) + 0.18 * (1 - smoothstep(6, 20, dh)) + 0.12 * (1 - smoothstep(2.5, 5.0, pd))
flower_mask = ((_fl > 0.6) & (grass_mask > 0.4) & (TY < 50)).astype(float)
# v003d background richness (user: 'phia sau con qua don gian'): hedgerows + lone trees on the bare back slope
hedge_mask = np.zeros_like(TX)
for y0, amp, fr, ph in [(60, 2.5, 0.07, 0.0), (79, 3.5, 0.05, 1.3), (101, 4.0, 0.04, 2.1), (126, 5.0, 0.035, 0.7)]:
    yl = y0 + amp * np.sin(TX * fr + ph)
    hedge_mask = np.maximum(hedge_mask, (1 - smoothstep(0.8, 1.8, np.abs(TY - yl))) * (fbm(TX * 0.06, TY * 0.06 + y0, 3, 31) > 0.38))
hedge_mask *= (TX > -45) * (TX < 100) * (dh > 14)
lone_mask = ((fbm(TX * 0.11, TY * 0.11, 2, 57) > 0.66) * (TY > 52) * (TY < 160) * (TX > -40) * (TX < 100) * (dh > 16)).astype(float)

def set_attr(me, name, arr):
    a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', arr.astype(np.float32))
PROP_HOLES = []   # filled when props are placed
def apply_masks():
    gm = grass_mask.copy(); fm = flower_mask.copy()
    for (px, py, r) in PROP_HOLES:
        d = np.sqrt((TX - px) ** 2 + (TY - py) ** 2); k = smoothstep(r * 0.8, r * 1.25, d); gm *= k; fm *= k
    set_attr(terrain.data, 'path', path_mask); set_attr(terrain.data, 'grassmask', gm)
    set_attr(terrain.data, 'forestmask', forest_mask); set_attr(terrain.data, 'flowermask', fm)
    set_attr(terrain.data, 'hedgemask', hedge_mask.astype(float)); set_attr(terrain.data, 'lonemask', lone_mask)

# far mountains: one heightfield, ridges grow with distance
def far_height(x, y):
    t = np.clip((y - 260) / 700, 0, 1)
    ridge = 1 - np.abs(2 * fbm(x * 0.005, y * 0.0035, 5, 41) - 1)
    h = (10 + 150 * t ** 1.1) * ridge ** 1.8 + 20 * t
    return h + 10 - 30 * (1 - t)
far, *_ = make_grid_mesh('SM_Mountains_Far', -1200, 1200, 300, 1300, 8.0, far_height, C_SKY, M_MTN)
if SUNSET:   # middle range = extra depth layer (darker/bluer than the far range = aerial perspective)
    M_MTN_MID = L.mat_npr('NPR_Mountain_Mid', '#4F6A86', step=0.2, soft=0.15, term=0.1, ao=0.0)
    def mid_height(x, y):
        t = smoothstep(200, 300, y)
        ridge = 1 - np.abs(2 * fbm(x * 0.011, y * 0.011, 4, 77) - 1)
        return t * (5 + 20 * ridge ** 1.6 + 4 * np.sin(x * 0.006 + 1.0)) + 1 - (1 - t) * 6
    mid, *_ = make_grid_mesh('SM_Mountains_Mid', -700, 800, 190, 480, 4.0, mid_height, C_SKY, M_MTN_MID)

# ================================================================ assets
def strip_grass_disc(ob, mat_prefix='M_Hana_Grass'):
    """Library props sit on a grass disc; in this scene the terrain + Grass V2 replace it (avoids a colour seam)."""
    import bmesh
    idx = {i for i, s in enumerate(ob.material_slots) if s.material and s.material.name.startswith(mat_prefix)}
    if not idx or ob.type != 'MESH': return 0
    bm = bmesh.new(); bm.from_mesh(ob.data)
    kill = [f for f in bm.faces if f.material_index in idx]
    bmesh.ops.delete(bm, geom=kill, context='FACES'); bm.to_mesh(ob.data); bm.free(); return len(kill)

def append_obj(blend, name, loc, rot_z=0.0, scale=1.0, sink=0.06, coll_=C_PROPS, hole=None, strip=True):
    with bpy.data.libraries.load(os.path.join(ASSETS, blend)) as (src, dst):
        dst.objects = [name]
    ob = dst.objects[0]; coll_.objects.link(ob)
    if strip: strip_grass_disc(ob)
    ob.location = (loc[0], loc[1], H(loc[0], loc[1]) - sink); ob.rotation_euler = (0, 0, rot_z); ob.scale = (scale,) * 3
    for s in ob.material_slots:
        if s.material: L.convert_principled_to_npr(s.material, overrides={
            'M_Hana_Window': dict(step=0.1, emission=(2.2, 1.1, 0.35, 1) if SUNSET else (0.95, 0.55, 0.18, 1))})
    if hole: PROP_HOLES.append((loc[0], loc[1], hole))
    return ob

house = append_obj('SM_House03_MossCottage_Hana.blend', 'SM_House03_MossCottage_Hana', HOUSE, HOUSE_ROT, 1.0, 0.1, C_ARCH, hole=None, strip=False)
well = append_obj('SM_Well_Hana.blend', 'SM_Well_Hana', (17.5, 31.5), math.radians(-30), 0.85, hole=2.2)
mailbox = append_obj('SM_Mailbox_Hana.blend', 'SM_Mailbox_Hana', (0.2, 27.2), math.radians(-35), 0.85, hole=0.9)
sign = append_obj('SM_Signpost_Hana.blend', 'SM_Signpost_Hana', (5.4, 4.0), math.radians(15), 1.0, hole=1.0)
bench = append_obj('SM_StoneBench_Hana.blend', 'SM_StoneBench_Hana', (-10.5, 8.5), math.radians(-150), 0.9, hole=1.4)
stones = append_obj('SM_MossStones_Hana.blend', 'SM_MossStones_Hana', (-3.4, 13.5), math.radians(40), 0.9, hole=1.6)
stones2 = append_obj('SM_MossStones_Hana.blend', 'SM_MossStones_Hana', (4.8, 20.0), math.radians(200), 0.75, hole=1.4)
if SUNSET:   # v003g: foreground slope accents (catch the second sun patch)
    fgst = append_obj('SM_MossStones_Hana.blend', 'SM_MossStones_Hana', (-14.8, -4.6), math.radians(70), 1.15, hole=1.9)
hay = append_obj('SM_Haystack_Hana.blend', 'SM_Haystack_Hana', (21.5, 41.5), math.radians(-20), 0.9, hole=2.4)

# flower cluster source (user's MeadowLab file)
with bpy.data.libraries.load(os.path.join(ASSETS, 'MeadowLab_Flowers.blend')) as (src, dst):
    dst.objects = ['Original Wildflower Cluster']
flower = dst.objects[0]; C_HIDDEN.objects.link(flower); flower.location = (0, 0, 0)
FLOWER_TINT = {'Petals | butter yellow': '#F6D55C', 'Petals | warm ivory': '#FBF3DE', 'Petals | soft coral': '#F19A86',
               'Centers | honey': '#E3A33B', 'Stem | deep leaf green': '#3E6E35', 'Leaves | fresh green': '#5E9A3E'}
for s in flower.material_slots:
    m = s.material; m.node_tree.nodes.clear(); m['npr_done'] = 1
    L.mat_npr(m.name, FLOWER_TINT.get(m.name, '#FFFFFF'), mat=m, ao=0.15, term=0.2)
C_FLOW = bpy.data.collections.new('SRC_Flowers'); C_HIDDEN.children.link(C_FLOW)
C_HIDDEN.objects.unlink(flower); C_FLOW.objects.link(flower)

# ---------------------------------------------------------- story props built here
def box(name, size, loc, rot=(0, 0, 0), mat=None, coll_=C_PROPS, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1)
    ob = bpy.context.active_object; ob.name = name
    for c in ob.users_collection: c.objects.unlink(ob)
    coll_.objects.link(ob); ob.scale = size; ob.location = loc; ob.rotation_euler = rot
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        md = ob.modifiers.new('Bevel', 'BEVEL'); md.width = bevel; md.segments = 2
    if mat: ob.data.materials.append(mat)
    return ob

def fence_along(points, side=1.0, offset=1.9, spacing=1.7):
    """Leaning wooden fence that follows the path: rhythm + leading line."""
    pts = catmull(np.array(points, float), 20)
    seg = np.cumsum(np.r_[0, np.linalg.norm(np.diff(pts, axis=0), axis=1)])
    posts = []
    for s in np.arange(0, seg[-1], spacing):
        i = np.searchsorted(seg, s); i = min(max(i, 1), len(pts) - 1)
        p = pts[i]; t = pts[i] - pts[i - 1]; t = t / (np.linalg.norm(t) + 1e-9); n = np.array([-t[1], t[0]]) * side
        q = p + n * offset
        z = H(q[0], q[1]); lean = rng.uniform(-0.07, 0.07)
        posts.append((q, z, math.atan2(t[1], t[0])))
        box('Fence_Post', (0.13, 0.13, 1.15 + rng.uniform(-0.08, 0.08)), (q[0], q[1], z + 0.5), (lean, rng.uniform(-0.05, 0.05), rng.uniform(0, 1)), M_WOOD)
    for (a, za, _), (b, zb, _) in zip(posts[:-1], posts[1:]):
        mid = (a + b) / 2; d = b - a; ln = np.linalg.norm(d); ang = math.atan2(d[1], d[0]); pitch = math.atan2(zb - za, ln)
        for hh in (0.38, 0.78):
            box('Fence_Rail', (ln + 0.25, 0.07, 0.09), (mid[0], mid[1], (za + zb) / 2 + hh + rng.uniform(-0.03, 0.03)), (0, -pitch, ang + rng.uniform(-0.02, 0.02)), M_WOOD)
fence_along([(-0.6, 19.5), (1.0, 25.5), (3.0, 29.0)], side=-1, offset=1.7)
fence_along([(2.2, 2.0), (3.2, 7.0), (1.5, 12.0)], side=1, offset=1.9, spacing=1.9)

# laundry line between two poles - "someone lives here"
def laundry(a, b):
    za, zb = H(*a), H(*b)
    for p, z in ((a, za), (b, zb)):
        box('Laundry_Pole', (0.1, 0.1, 2.3), (p[0], p[1], z + 1.1), (0, 0, 0), M_WOOD)
    A = Vector((a[0], a[1], za + 2.15)); B = Vector((b[0], b[1], zb + 2.15))
    cu = bpy.data.curves.new('LaundryRope', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 0.012
    sp = cu.splines.new('POLY'); n = 12; sp.points.add(n - 1)
    for i in range(n):
        t = i / (n - 1); p = A.lerp(B, t); p.z -= 0.35 * 4 * t * (1 - t); sp.points[i].co = (*p, 1)
    ob = bpy.data.objects.new('LaundryRope', cu); C_PROPS.objects.link(ob); cu.materials.append(M_WOOD)
    for k, t in enumerate((0.2, 0.36, 0.55, 0.74)):
        p = A.lerp(B, t); p.z -= 0.35 * 4 * t * (1 - t)
        w, h = rng.uniform(0.55, 0.85), rng.uniform(0.6, 0.9)
        d = (B - A).normalized(); ang = math.atan2(d.y, d.x)
        box('Laundry_Cloth', (w, 0.02, h), (p.x, p.y, p.z - h / 2), (rng.uniform(-0.05, 0.05), 0, ang), M_CLOTH[k % 4], bevel=0)
laundry((-2.6, 37.0), (2.2, 41.6))
PROP_HOLES += [(-2.6, 37.0, 0.5), (2.2, 41.6, 0.5)]
if SUNSET:   # v003e (user: 'nha qua so sai' / 'nang cap canh'): painterly cottage, chimney smoke, window light, yard props
    import house_plus
    house_plus.build(house, L, C_PROPS, PROP_HOLES)

# ================================================================ trees
def blob(name, center, radius, squash=0.82, seed=0, coll_=C_VEG):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius)
    ob = bpy.context.active_object; ob.name = name
    for c in ob.users_collection: c.objects.unlink(ob)
    coll_.objects.link(ob)
    me = ob.data; co = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
    n = co / np.linalg.norm(co, axis=1, keepdims=True)
    k = 1 + 0.22 * (fbm(n[:, 0] * 2.2 + seed, n[:, 1] * 2.2 + n[:, 2] * 1.7, 3, seed) - 0.5) * 2
    co = co * k[:, None]; co[:, 2] *= squash
    me.vertices.foreach_set('co', co.ravel()); me.update(); me.shade_smooth()
    ob.location = center
    return ob

def trunk(name, pts, radii, coll_=C_VEG):
    cu = bpy.data.curves.new(name, 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = 1.0; cu.bevel_resolution = 3; cu.use_fill_caps = True
    for P, R in zip(pts, radii):
        sp = cu.splines.new('POLY'); sp.points.add(len(P) - 1)
        for i, (p, r) in enumerate(zip(P, R)):
            sp.points[i].co = (*p, 1); sp.points[i].radius = r
        sp.use_smooth = True
    ob = bpy.data.objects.new(name, cu); coll_.objects.link(ob); cu.materials.append(M_BARK)
    return ob

def tree(name, x, y, height=7.0, spread=2.6, n_blobs=5, mat=M_LEAF_A, seed=1, density=14, card=1.0, lean=(0, 0)):
    r = random.Random(seed); z0 = H(x, y) - 0.2
    top = Vector((x + lean[0], y + lean[1], z0 + height))
    base = Vector((x, y, z0))
    main = [base.lerp(top, t) + Vector((0.25 * math.sin(t * 5 + seed), 0.2 * math.cos(t * 4 + seed), 0)) for t in np.linspace(0, 1, 7)]
    P, R = [list(map(tuple, main))], [[height * 0.055 * (1 - 0.75 * t) + 0.04 for t in np.linspace(0, 1, 7)]]
    blobs = []
    for i in range(n_blobs):
        a = 2 * math.pi * i / n_blobs + r.uniform(-0.4, 0.4)
        hgt = r.uniform(0.55, 0.85)
        start = base.lerp(top, hgt * 0.8)
        end = start + Vector((math.cos(a) * spread * r.uniform(0.6, 1.0), math.sin(a) * spread * r.uniform(0.6, 1.0), height * r.uniform(0.12, 0.28)))
        P.append([tuple(start), tuple(start.lerp(end, 0.5) + Vector((0, 0, 0.2))), tuple(end)]); R.append([height * 0.03, height * 0.02, 0.05])
        blobs.append((end, spread * r.uniform(0.55, 0.8)))
    blobs.append((top + Vector((0, 0, 0.3)), spread * 0.85))
    trunk(name + '_Trunk', P, R)
    for i, (c, rad) in enumerate(blobs):
        ob = blob('%s_Canopy%02d' % (name, i), c, rad, seed=seed * 10 + i)
        L.add_gn(ob, bpy.data.node_groups['NPR_FoliageCards'], Density=density, **{'Distance Min': 0.12, 'Card Size': card,
                 'Seed': seed * 10 + i, 'Leaf Material': mat, 'Shadow Material': M_SHADOW, 'Push Out': 0.05})
    PROP_HOLES.append((x, y, 0.9))

def bush(name, x, y, r=0.9, mat=M_LEAF_A, seed=0, density=26, card=0.55):
    ob = blob(name, (x, y, H(x, y) + r * 0.45), r, squash=0.7, seed=seed)
    L.add_gn(ob, bpy.data.node_groups['NPR_FoliageCards'], Density=density, **{'Distance Min': 0.08, 'Card Size': card,
             'Seed': seed, 'Leaf Material': mat, 'Shadow Material': M_SHADOW, 'Push Out': 0.04})

# Hero trees = Map1 asset library (Drive, Tawan-method FBX). Leaves turn to the active camera in GN.
def map1_tree(name, kind, x, y, scale, rot_z=0.0, seed=0, card=1.0):
    ob = L.place_map1_tree(kind, name, (x, y, H(x, y) - 0.15), rot_z, scale, coll=C_VEG, src_coll=C_HIDDEN, seed=seed, card_scale=card)
    PROP_HOLES.append((x, y, 0.9 * scale)); return ob
map1_tree('Tree_FG_Frame', 'MapleBrush', -12.5, 3.0, 1.35, 0.4, seed=3, card=1.1)
map1_tree('Tree_House_L', 'MapleClean', -4.0, 45.0, 1.45, 1.2, seed=5)
map1_tree('Tree_House_R', 'MapleBrush', 15.0, 46.5, 1.5, 2.1, seed=8)
map1_tree('Tree_Mid_R', 'MapleClean', 15.0, 17.0, 1.05, 0.7, seed=11)
map1_tree('Tree_Hill_L1', 'Willow', -27.0, 30.0, 1.25, 0.2, seed=13)
map1_tree('Tree_Hill_L2', 'MapleBrush', -33.0, 52.0, 1.3, 2.8, seed=17)
map1_tree('Tree_Well_Willow', 'Willow', 22.5, 33.0, 0.95, 1.6, seed=21)
for i, (bx, by, br) in enumerate([(1.5, 33.0, 0.9), (12.0, 37.5, 1.0), (-1.0, 29.5, 0.7), (9.0, 28.6, 0.6), (-9.0, 6.5, 0.8), (7.8, 5.2, 0.7), (-7.5, 22.0, 1.1)]):
    bush('Bush_%02d' % i, bx, by, br, M_LEAF_A if i % 2 else M_LEAF_B, seed=40 + i)
    PROP_HOLES.append((bx, by, br * 0.9))
if SUNSET:   # v003g: foreground slope bushes next to the mossy stones (second sun patch)
    for i, (bx, by, br) in enumerate([(-13.2, -3.6, 0.7)]):
        bush('Bush_FG_%d' % i, bx, by, br, M_LEAF_B if i else M_LEAF_A, seed=90 + i)
        PROP_HOLES.append((bx, by, br * 0.9))

# far trees: Map1 trees (linked mesh, native leaf orientation) scattered on hill slopes via forestmask
C_FAR = bpy.data.collections.new('SRC_FarTrees'); C_HIDDEN.children.link(C_FAR)
for i, kind in enumerate(['MapleBrush', 'MapleClean', 'Willow', 'MapleBrush']):
    src = L.load_map1_tree(kind, C_HIDDEN)
    ob = bpy.data.objects.new('FarTree_%d_%s' % (i, kind), src.data); C_FAR.objects.link(ob)
    ob.rotation_euler.z = i * 1.7

apply_masks()

# vegetation scatter objects share the terrain mesh data
def scatter_obj(name, ng, **kw):
    ob = bpy.data.objects.new(name, terrain.data); C_VEG.objects.link(ob)
    L.add_gn(ob, ng, **kw); return ob
grass = scatter_obj('GN_GrassV2', bpy.data.node_groups['GrassV2 | Surface Deform'], Material=M_GRASS, Seed=4,
                    **{'Density': (24.0 if SUNSET else 20.0) * args.grass, 'Distance Min': 0.09,
                       'Card Width': (0.62 if USE_COURSE else 0.42) if SUNSET else 0.32,
                       'Length': (0.62 if USE_COURSE else 0.62) if SUNSET else 0.42,
                       'Max Distance': 100.0, 'Frustum Cos': 0.55, 'Far Scale': 0.009, 'Wind Strength': 1.0, 'Wind Speed': 1.5})
grass.visible_shadow = False
flowers = scatter_obj('GN_Wildflowers', bpy.data.node_groups['NPR_InstanceScatter'], Collection=C_FLOW, Density=0.0 if SUNSET else 0.9,
                      **{'Distance Min': 0.6, 'Scale Min': 0.55, 'Scale Max': 1.0, 'Mask Name': 'flowermask', 'Seed': 3, 'Sink': 0.05})
flowers.visible_shadow = False
forest = scatter_obj('GN_FarForest', bpy.data.node_groups['NPR_InstanceScatter'], Collection=C_FAR, Density=0.16,
                     **{'Distance Min': 3.2, 'Scale Min': 1.2, 'Scale Max': 2.1, 'Mask Name': 'forestmask', 'Seed': 8, 'Sink': 2.2})

if SUNSET:
    hedges = scatter_obj('GN_Hedgerows', bpy.data.node_groups['NPR_InstanceScatter'], Collection=C_FAR, Density=0.22,
                         **{'Distance Min': 1.5, 'Scale Min': 0.38, 'Scale Max': 0.7, 'Mask Name': 'hedgemask', 'Seed': 12, 'Sink': 0.6})
    lone = scatter_obj('GN_LoneTrees', bpy.data.node_groups['NPR_InstanceScatter'], Collection=C_FAR, Density=0.012,
                       **{'Distance Min': 9.0, 'Scale Min': 0.7, 'Scale Max': 1.1, 'Mask Name': 'lonemask', 'Seed': 19, 'Sink': 0.4})

# ================================================================ sky
def cloud(name, center, size, seed, n=18, tower=1.0):
    """Ghibli cumulus: many blobs, big round towers on top, FLAT bottom (vertices clamped to the base)."""
    r = random.Random(seed); parts = []
    for i in range(n):
        t = i / (n - 1)
        u = r.uniform(-1, 1)
        rad = size * r.uniform(0.35, 0.75) * (1.15 - 0.6 * abs(u))
        off = Vector((u * size * 1.9, r.uniform(-0.35, 0.35) * size, rad * 0.55 + tower * size * 0.9 * max(0, 1 - abs(u) * 1.3) * r.uniform(0.3, 1.0)))
        ob = blob('%s_%d' % (name, i), Vector(center) + off, rad, squash=0.9, seed=seed + i, coll_=C_SKY)
        ob.data.materials.append(M_CLOUD); ob.visible_shadow = False; parts.append(ob)
    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ob = parts[0]; ob.name = name
    mw = ob.matrix_world; base = center[2] + size * 0.05
    inv = mw.inverted()
    for v in ob.data.vertices:                     # flat cloud base
        w = mw @ v.co
        if w.z < base: v.co = inv @ Vector((w.x, w.y, base))
    return ob
# cumulus bank on the horizon (seen above the far mountains) + a few high puffs
for i, (cx, cy, cz, sz, tw) in enumerate([(-120, 1250, 95, 70, 1.2), (180, 1350, 110, 95, 1.5), (520, 1300, 90, 80, 1.1),
                                          (850, 1200, 80, 60, 0.9), (-480, 1300, 100, 75, 1.0), (330, 900, 260, 40, 0.5),
                                          (-200, 850, 300, 34, 0.4), (700, 950, 240, 38, 0.5)]):
    cloud('Cloud_%d' % i, (cx, cy, cz), sz, 100 + i * 7, n=22 if tw > 0.8 else 10, tower=tw)
if SUNSET:   # rose cloud bank sitting just above the mountains (reads as a painted horizon band)
    for i, (cx, cy, cz, sz, tw) in enumerate([(-380, 1050, 235, 26, 0.6), (-150, 1100, 250, 34, 0.8), (130, 1080, 232, 22, 0.5),
                                              (420, 1120, 255, 30, 0.7), (700, 1050, 235, 24, 0.5), (-620, 1000, 225, 22, 0.4)]):
        cloud('CloudBank_%d' % i, (cx, cy, cz), sz, 300 + i * 11, n=14, tower=tw)

# ================================================================ light
sun = bpy.data.objects.new('Sun_Key', bpy.data.lights.new('Sun_Key', 'SUN')); C_LIGHT.objects.link(sun)
sun.data.energy = math.pi; sun.data.angle = math.radians(1.5); sun.data.color = (1, 1, 1)
sun_from = SUN_FROM   # noon: side-front from the right ~32 deg ; sunset: low (~22 deg) back-right light down the valley axis (left hill would shadow everything) -> rim light + long shadows toward camera
sun.rotation_euler = sun_from.to_track_quat('Z', 'Y').to_euler()

# ================================================================ cameras (3 composition studies)
def look_cam(name, pos, target, lens, shift_y=0.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.shift_y = shift_y; cd.clip_end = 3000
    ob = bpy.data.objects.new(name, cd); C_LIGHT.objects.link(ob)
    ob.location = pos; ob.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    return ob
hz = H(*HOUSE)
CAMS = {
    # A - classic eye level: S-path leads from bottom-left to the house on the right third, FG tree frames left
    'A': look_cam('CAM_A_EyeLevel_Thirds', (-3.0, -16.0, H(-3.0, -16.0) + 1.65), (4.0, 34.0, hz + 6.0), 30, 0.0),
    # B - high overlook: the valley reads as a whole, house small = solitude / scale
    'B': look_cam('CAM_B_Overlook', (-46.0, -22.0, H(-46.0, -22.0) + 6.0), (9.0, 40.0, hz - 1.0), 40, 0.05),
    # C - telephoto frame: compressed depth, house framed between FG tree and right tree, mountains loom
    'D': look_cam('CAM_D_Hero_Sky', (-17.0, -26.0, H(-17.0, -26.0) + 1.9), (6.0, 36.0, hz + 7.5), 42, 0.0),
    # H - house close-up (breakdown / detail check)
    'H': look_cam('CAM_H_House_Detail', (-1.5, 18.5, H(-1.5, 18.5) + 2.2), (7.5, 34.0, hz + 2.8), 38, 0.0),
    'C': look_cam('CAM_C_Tele_Frame', (-20.0, -34.0, H(-20.0, -34.0) + 2.6), (7.0, 36.0, hz + 4.0), 62, 0.08),
}
scene.camera = CAMS[args.cam]
if SUNSET:   # a few birds heading home (storytelling: end of the day); small bent quads, placed relative to the camera
    M_BIRD = L.mat_npr('NPR_Bird', '#3B3448', step=0.5, ao=0.0)
    cam = scene.camera; q = cam.rotation_euler.to_quaternion()     # matrix_world is not evaluated yet at this point
    fwd = q @ Vector((0, 0, -1)); right = q @ Vector((1, 0, 0))
    up = right.cross(fwd).normalized()
    br = random.Random(5)
    for i, (sx, sy, d) in enumerate([(0.12, 0.30, 70), (0.16, 0.33, 74), (0.09, 0.335, 68), (0.2, 0.36, 78), (0.14, 0.38, 72), (-0.05, 0.42, 90)]):
        c = cam.location + fwd * d + right * (sx * d) + up * (sy * d * 0.56)
        w = 0.55 * br.uniform(0.8, 1.2); fl = br.uniform(0.15, 0.35)
        bm_ = bmesh.new()
        vs = [bm_.verts.new(v) for v in [(-w, 0, fl), (-w * 0.45, 0, 0.02), (0, 0, -0.05), (w * 0.45, 0, 0.02), (w, 0, fl),
                                           (w * 0.45, 0, -0.07), (0, 0, -0.14), (-w * 0.45, 0, -0.07)]]
        bm_.faces.new(vs)
        me = bpy.data.meshes.new('Bird_%d' % i); bm_.to_mesh(me); bm_.free(); me.materials.append(M_BIRD)
        ob = bpy.data.objects.new('Bird_%d' % i, me); C_SKY.objects.link(ob); ob.location = c
        ob.rotation_euler = fwd.to_track_quat('Y', 'Z').to_euler(); ob.visible_shadow = False

# ================================================================ render settings
r = scene.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = args.res; r.resolution_y = int(args.res * 9 / 16); r.resolution_percentage = 100
scene.eevee.taa_render_samples = args.samples
scene.eevee.use_shadows = True; scene.eevee.shadow_ray_count = 1; scene.eevee.shadow_step_count = 6
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
scene.view_settings.exposure = 0; scene.view_settings.gamma = 1
r.film_transparent = False; r.filter_size = 1.2
scene.frame_set(args.frame)

if args.renderpass != 'beauty':
    # breakdown passes: no compositor, so each pass shows the raw shader stage
    args.comp = 0
    if args.renderpass == 'wire':
        wm = bpy.data.materials.new('BD_Wireframe'); b = L.NB(wm.node_tree); wm.node_tree.nodes.clear()
        wf = b.new('ShaderNodeWireframe', -400, 0, use_pixel_size=True); wf.inputs['Size'].default_value = 1.0
        mx = b.new('ShaderNodeMix', -200, 0, data_type='RGBA')
        b.link(wf.outputs['Fac'], L.sock(mx.inputs, 'Factor', 'VALUE'))
        L.sock(mx.inputs, 'A', 'RGBA').default_value = L.hexlin('#2E3240'); L.sock(mx.inputs, 'B', 'RGBA').default_value = L.hexlin('#F2E6CF')
        em = b.new('ShaderNodeEmission', 0, 0); b.link(L.sock(mx.outputs, 'Result', 'RGBA'), em.inputs['Color'])
        o = b.new('ShaderNodeOutputMaterial', 200, 0); b.link(em.outputs[0], o.inputs['Surface'])
        bpy.context.view_layer.material_override = wm
    else:
        ng = bpy.data.node_groups['NPR_Surface']
        em = next(n for n in ng.nodes if n.bl_idname == 'ShaderNodeEmission')
        gi = next(n for n in ng.nodes if n.bl_idname == 'NodeGroupInput')
        if args.renderpass == 'base':      # flat albedo of every NPR_Surface material (before light/shadow)
            ng.links.new(gi.outputs['Base Color'], em.inputs['Color'])
        else:                              # 'light': the toon step result (white = lit, black = shadow) incl. pool/cloud cookies + point lights
            st = next(n for n in ng.nodes if n.label == 'Toon step')
            ng.links.new(st.outputs['Result'], em.inputs['Color'])

if args.comp:
    sys.path.insert(0, HERE)
    import comp_day01
    if SUNSET: comp_day01.build(scene, kuwahara=4, bloom=0.5, look='sunset')
    else: comp_day01.build(scene)

if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save), compress=True, relative_remap=True)
    print('SAVED', args.save)
if not args.norender:
    r.filepath = os.path.abspath(args.out or os.path.join(ROOT, 'DAY_01_COMPOSITION', '07_render', 'wip', 'cam_%s.png' % args.cam))
    bpy.ops.render.render(write_still=True)
    print('RENDERED', r.filepath)
