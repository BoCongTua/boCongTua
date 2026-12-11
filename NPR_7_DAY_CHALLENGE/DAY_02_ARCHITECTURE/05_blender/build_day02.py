"""DAY 02 - Fantasy architecture + hand-painted material: "Watermill bakery by the stream".

Run (Blender 5.3 bpy):
  python build_day02.py --cam HERO|CLOSE|SIDE --res 960 --samples 8 --out ../07_render/wip/x.png [--save f.blend]
                        [--quick] [--renderpass beauty|wire|base|light] [--outline 0|1]
Hero building: mill_kit.py (Claude-modeled; Tripo blocked). Shared NPR shaders: SHADER_LIBRARY (npr_lib, grass_v2),
painterly() from DAY_01 house_plus.py. Morning look: sun low from the front-right, cool sky, warm plaster.
"""
import argparse, math, os, sys, random
import bpy
import numpy as np
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'SHADER_LIBRARY')); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'DAY_01_COMPOSITION', '05_blender'))
import npr_lib as L

ap = argparse.ArgumentParser()
ap.add_argument('--cam', default='HERO'); ap.add_argument('--res', type=int, default=960)
ap.add_argument('--samples', type=int, default=8); ap.add_argument('--out', default='')
ap.add_argument('--save', default=''); ap.add_argument('--quick', action='store_true')
ap.add_argument('--renderpass', default='beauty'); ap.add_argument('--outline', type=int, default=1)
ap.add_argument('--comp', type=int, default=1); ap.add_argument('--grass', type=float, default=1.0)
ap.add_argument('--v', type=int, default=2, help='1 = v001 scene, 2 = v002 environment pass (env_v2.py + mill_kit.DETAIL 2)')
ap.add_argument('--anim', type=float, default=0.0, help='seconds of animation (24 fps): dolly camera, turning wheel, flowing water, rising smoke')
ap.add_argument('--frames', default='', help='optional start:end subset of the animation (for tests)')
ap.add_argument('--baked', default='', help='SM_MillBakery.blend from bake_mill.py: swap the procedural mill for the baked asset')
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
TEX = os.path.join(ROOT, 'SHADER_LIBRARY', 'textures')

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
def coll(name, parent=None):
    c = bpy.data.collections.new(name); (parent or scene.collection).children.link(c); return c
C_TERR, C_ARCH, C_VEG, C_SKY, C_LIGHT, C_HIDDEN = (coll(n) for n in ('Terrain', 'Architecture', 'Vegetation', 'Sky', 'Lights_Cams', 'HIDDEN_src'))
C_HIDDEN.hide_render = True; C_HIDDEN.hide_viewport = True

# ================================================================ look / shared groups
LOOK = L.set_look('noon')
LOOK['sun_tint'] = (1.08, 1.0, 0.9, 1); LOOK['shadow_mul'] = (0.92, 0.95, 1.04, 1)     # morning: slightly warm sun, cool shade
import grass_v2 as GV2
GV2.GRASS_COLOR = [(0.10, '#D9D46A'), (0.34, '#A9C45A'), (0.62, '#6E9C48'), (0.86, '#3F6E3A')]
GV2.ATLAS_STYLE = 'wisp'
COURSE = os.path.join(ROOT, 'COURSE_LOCAL')
if os.path.exists(os.path.join(COURSE, 'c08_grass_2.png')):   # Tawan ch.8 grass (local only, gitignored)
    GV2.COURSE_GRASS = os.path.join(COURSE, 'c08_grass_2.png')
    LOOK['course_leaves'] = os.path.join(COURSE, 'c06_leaves_grid_collage.png'); LOOK['leaf_card_scale'] = 1.2
L.build_all_groups(palette=['#3D7A3C', '#5C993F', '#86B84A', '#BFD06A'])
SUN_FROM = Vector((0.42, -0.72, 0.55)).normalized() if args.v < 2 else Vector((-0.5, -0.74, 0.5)).normalized()   # v2: front-left key -> lit front, shaded wheel side = volume
scene.world = L.world_npr(top='#4F86CC', mid='#93C2E6', horizon='#F1EEDF', sun_dir=SUN_FROM, glow='#FFE6BE', glow_power=10.0, glow_amt=0.5,
                          brush=0.09, mid_pos=0.1, top_pos=0.42)
L.ng_leaf_face_camera()
M_GRASS, M_GROUND = GV2.setup(TEX, scale=0.19)
M_WATER = L.mat_npr('NPR_StreamWater_D2', '#5FA8BE', shadow_tint=(0.55, 0.66, 0.86, 1), step=0.25, soft=0.2, ao=0.0)   # D4 replaces this
M_BANK = L.mat_npr('NPR_BankStone', '#9E978B', ao=0.5)
M_FAR = L.mat_npr('NPR_FarHill_D2', '#7FA37A', step=0.2, soft=0.15, term=0.1, ao=0.0)
M_CLOUD = L.mat_npr('NPR_Cloud_D2', '#FFFFFF', shadow_tint=(0.80, 0.84, 0.97, 1), light_tint=(1.0, 0.99, 0.95, 1), step=0.12, soft=0.18, term=0.1, ao=0.0)
M_CLOUD.node_tree.nodes['Group'].inputs['Fog Amount'].default_value = 0.2

# ================================================================ terrain: house terrace, stream on +X curving toward camera
def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)
def vnoise(x, y, seed=0):
    xi, yi = np.floor(x), np.floor(y); xf, yf = x - xi, y - yi
    def h(i, j): return (np.sin((xi + i) * 127.1 + (yi + j) * 311.7 + seed * 74.7) * 43758.5453) % 1.0
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    return (h(0, 0) * (1 - u) + h(1, 0) * u) * (1 - v) + (h(0, 1) * (1 - u) + h(1, 1) * u) * v
def fbm(x, y, o=4, seed=0):
    a, f, s, n = 0.5, 1.0, 0.0, 0.0
    for i in range(o): s += a * vnoise(x * f, y * f, seed + i); n += a; a *= 0.5; f *= 2
    return s / n
def stream_x(y): return 5.45 + 0.012 * np.minimum(0, y + 3) ** 2 + 0.6 * np.sin(np.maximum(y, 0) * 0.07)
STREAM_HW = 1.65
def path_pts():
    return np.array([(0.9, -4.4), (1.2, -6.5), (2.2, -9.6), (4.0, -11.0), (6.1, -11.2), (8.6, -11.4), (11.0, -13.0), (13.0, -17.0)], float)
PATH = path_pts()
def path_dist(x, y):
    d = np.full(np.shape(x), 1e9)
    for a, b in zip(PATH[:-1], PATH[1:]):
        ab = b - a; t = np.clip(((x - a[0]) * ab[0] + (y - a[1]) * ab[1]) / (ab @ ab), 0, 1)
        d = np.minimum(d, np.hypot(x - a[0] - t * ab[0], y - a[1] - t * ab[1]))
    return d
def height(x, y):
    h = 0.6 * (fbm(x * 0.05, y * 0.05, 4, 3) - 0.5) + 0.12 * (fbm(x * 0.3, y * 0.3, 2, 7) - 0.5)
    h += 7.0 * smoothstep(14, 60, y) * (0.6 + 0.4 * fbm(x * 0.02, 1.0, 2, 5))          # rising meadow behind
    h += 5.0 * smoothstep(-14, -50, x) + 3.0 * smoothstep(20, 55, x)                     # side hills
    dh = np.hypot(x - 0.0, (y - 0.0) * 1.1); w = 1 - smoothstep(5.5, 11, dh)
    h = h * (1 - w)                                                                      # flat terrace for the mill
    ds = np.abs(x - stream_x(y))
    h -= 1.35 * (1 - smoothstep(STREAM_HW - 0.35, STREAM_HW + 1.0, ds))                 # stream channel
    h -= 0.06 * (1 - smoothstep(0.5, 1.2, path_dist(x, y)))
    return h
def H(x, y): return float(height(np.array([x], float), np.array([y], float))[0])

def grid(name, x0, x1, y0, y1, step, hfun, coll_, mat):
    xs = np.arange(x0, x1 + 1e-6, step); ys = np.arange(y0, y1 + 1e-6, step)
    X, Y = np.meshgrid(xs, ys); Z = hfun(X, Y); nx, ny = len(xs), len(ys)
    verts = np.dstack([X, Y, Z]).reshape(-1, 3); idx = np.arange(nx * ny).reshape(ny, nx)
    faces = np.dstack([idx[:-1, :-1], idx[:-1, 1:], idx[1:, 1:], idx[1:, :-1]]).reshape(-1, 4)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(verts)); me.vertices.foreach_set('co', verts.astype(np.float32).ravel())
    me.loops.add(faces.size); me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(len(faces)); me.polygons.foreach_set('loop_start', (np.arange(len(faces)) * 4).astype(np.int32))
    me.update(); me.validate(); me.shade_smooth()
    ob = bpy.data.objects.new(name, me); coll_.objects.link(ob); me.materials.append(mat)
    return ob, X.ravel(), Y.ravel(), Z.ravel()

terrain, TX, TY, TZ = grid('SM_Terrain_Mill', -60, 70, -45, 110, 0.6, height, C_TERR, M_GROUND)
def set_attr(me, name, arr):
    a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', arr.astype(np.float32))
pd = path_dist(TX, TY); ds = np.abs(TX - stream_x(TY))
path_mask = 1 - smoothstep(0.55, 1.3, pd)
house_fp = (np.abs(TX) < 4.6) & (TY > -4.6) & (TY < 3.6)
grass_mask = smoothstep(1.1, 1.8, pd) * smoothstep(STREAM_HW + 0.2, STREAM_HW + 0.9, ds) * (~house_fp)
grass_mask *= (TY < 70) * (np.abs(TX) < 55) * (0.6 + 0.4 * fbm(TX * 0.1, TY * 0.1, 3, 21))
grass_mask *= 1 - ((np.abs(TY + 11.2) < 1.6) & (np.abs(TX - 6.1) < 4.0))                 # bridge
if args.v >= 2:
    grass_mask *= 1 - ((TX > -24.5) & (TX < -5.5) & (TY > 2.5) & (TY < 16.5))             # wheat field
set_attr(terrain.data, 'path', path_mask); set_attr(terrain.data, 'grassmask', grass_mask)
set_attr(terrain.data, 'flowermask', np.zeros_like(TX))

# stream water surface + bank stones
wy = np.linspace(-45, 60, 120)
wv, wf = [], []
for i, y in enumerate(wy):
    xc = float(stream_x(np.array([y]))[0])
    wv += [(xc - STREAM_HW - 0.4, y, -0.62), (xc + STREAM_HW + 0.4, y, -0.62)]
    if i: wf.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
import env_v2 as ENV
if args.v < 2:
    me = bpy.data.meshes.new('SM_StreamWater'); me.from_pydata(wv, [], wf); me.materials.append(M_WATER)
    water = bpy.data.objects.new('SM_StreamWater', me); C_TERR.objects.link(water)
WL = -0.3
rr = random.Random(5)
for i in range(70):
    y = rr.uniform(-30, 40); side = rr.choice((-1, 1)); xc = float(stream_x(np.array([y]))[0])
    if side < 0 and -4 < y < 4: continue                                                  # house plinth is the bank there
    x = xc + side * (STREAM_HW + rr.uniform(-0.1, 0.35)); s = rr.uniform(0.25, 0.6)
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1, location=(x, y, H(x, y) - 0.05))
    st = bpy.context.active_object; st.name = 'BankStone'; st.scale = (s * 1.3, s, s * 0.6)
    for c in st.users_collection: c.objects.unlink(st)
    C_TERR.objects.link(st); st.data.materials.append(M_BANK)

# ================================================================ hero building
import mill_kit as MK
MK.DETAIL = args.v
mill = MK.build(L, C_ARCH, (0, 0, 0.0), 0.0, outline=bool(args.outline))
if args.baked:      # game-asset check: same scene, mill = 1 mesh + 1 baked texture (smoke stays procedural)
    for ob in C_ARCH.objects:
        if ob.type == 'MESH' and not ob.name.startswith('OvenSmoke'): ob.hide_render = True; ob.hide_viewport = True
    with bpy.data.libraries.load(os.path.abspath(args.baked), link=False) as (src, dst): dst.objects = ['SM_MillBakery']
    sm = dst.objects[0]; C_ARCH.objects.link(sm)
    for m in sm.data.materials:      # use this scene's NPR groups (morning tints), not the copies stored in the asset file
        for n in m.node_tree.nodes:
            if n.bl_idname == 'ShaderNodeGroup' and n.node_tree and n.node_tree.name.startswith('NPR_Surface'):
                n.node_tree = bpy.data.node_groups['NPR_Surface']
    sm.data.materials[2] = MK.M['outline']     # scene outline material (shadow-ray transparent)
    sm.modifiers['Outline'].show_render = bool(args.outline)

ENV.setup(L, MK)
if args.v >= 2:
    ENV.stream_water(height, stream_x, C_TERR, WL)
# stone arch bridge over the stream on the path (v1) / wooden footbridge (v2)
BR = Vector((6.1, -11.2, 0))
xc = float(stream_x(np.array([BR.y]))[0])
if args.v >= 2:
    ENV.footbridge(BR, xc, H, C_ARCH, bool(args.outline))
    ENV.fence([(-0.4, -6.0), (0.5, -9.4), (2.4, -12.3)], H, C_ARCH)
    ENV.hand_cart((-5.6, -6.4), math.radians(-25), H, C_ARCH)
    ENV.reeds_and_pads(stream_x, H, C_VEG, WL)
    ENV.hamlet(H, C_TERR)
    ENV.mountains(grid, fbm, C_TERR)
    if not args.quick: ENV.wheat_field(grid, height, fbm, C_VEG, C_HIDDEN)
def bridge_v1():
  global br, arch
  def bridge_fn(u, v):
      x = xc - 3.2 + 6.4 * u; y = BR.y - 1.1 + 2.2 * v
      return (x, y, 0.05 + 0.55 * math.sin(math.pi * u))
  MK.ROOT = None
  br = MK.grid_surface('Bridge_Deck', 24, 4, bridge_fn, MK.M['stone_l'], 0.35)
  br.parent = None
  for side in (-1, 1):
      for i in range(12):
          u = (i + 0.5) / 12; x, y, z = bridge_fn(u, 0.5)
          MK.box('Bridge_Parapet', (x, BR.y + side * 1.0, z + 0.22), (0.58, 0.2, 0.38), MK.M['stone'], 0.04).parent = None
  arch = MK.grid_surface('Bridge_Arch', 20, 2, lambda u, v: (xc - 2.2 + 4.4 * u, BR.y - 1.05 + 2.1 * v, -1.3 + 1.6 * math.sin(math.pi * u)),
                         MK.M['stone'], 0.3)
  arch.parent = None
  if args.outline:
      for ob in (br, arch): MK.add_outline(ob, 0.03)

if args.v < 2: bridge_v1()

# ================================================================ vegetation
def scatter_obj(name, ng, **kw):
    ob = bpy.data.objects.new(name, terrain.data); C_VEG.objects.link(ob); L.add_gn(ob, ng, **kw); return ob
if not args.quick:
    grass = scatter_obj('GN_GrassV2', bpy.data.node_groups['GrassV2 | Surface Deform'], Material=M_GRASS, Seed=4,
                        **{'Density': 22.0 * args.grass, 'Distance Min': 0.09, 'Card Width': 0.5, 'Length': 0.5,
                           'Max Distance': 70.0, 'Frustum Cos': 0.55, 'Far Scale': 0.009, 'Wind Strength': 1.0, 'Wind Speed': 1.5})
    grass.visible_shadow = False
    for i, (kind, x, y, s, rz) in enumerate([('MapleBrush', -9.5, 9.0, 1.35, 0.3), ('MapleClean', 9.5, 12.5, 1.3, 1.1),
                                             ('Willow', 13.5, 8.0, 1.15, 2.0), ('MapleBrush', -14.0, -4.0, 1.1, 0.9),
                                             ('MapleClean', -4.0, 18.0, 1.5, 2.6), ('Willow', 16.0, 22.0, 1.2, 0.4),
                                             ('MapleBrush', 22.0, 4.0, 1.2, 1.7), ('MapleClean', -22.0, 14.0, 1.4, 2.2)]):
        L.place_map1_tree(kind, 'Tree_%d' % i, (x, y, H(x, y) - 0.15), rz, s, coll=C_VEG, src_coll=C_HIDDEN, seed=i, card_scale=1.0)

# far hills ring + a few clouds
def far_h(x, y): return 10 + 26 * fbm(x * 0.012, y * 0.012, 4, 41) * np.clip((y - 120) / 120, 0, 1) ** 0.6
far, *_ = grid('SM_FarHills', -400, 400, 120, 420, 8.0, far_h, C_TERR, M_FAR)
def cloud(name, c, size, seed, n=14):
    r = random.Random(seed)
    for i in range(n):
        u = r.uniform(-1, 1); rad = size * r.uniform(0.35, 0.75) * (1.15 - 0.6 * abs(u))
        p = Vector(c) + Vector((u * size * 1.9, r.uniform(-0.3, 0.3) * size, rad * 0.5 + size * 0.7 * max(0, 1 - abs(u) * 1.3) * r.uniform(0.3, 1)))
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=rad, location=p)
        ob = bpy.context.active_object; ob.name = name
        for cc in ob.users_collection: cc.objects.unlink(ob)
        C_SKY.objects.link(ob); ob.data.materials.append(M_CLOUD); ob.visible_shadow = False
        for poly in ob.data.polygons: poly.use_smooth = True
for i, (cx, cy, cz, sz) in enumerate([(-160, 620, 150, 48), (120, 700, 190, 60), (380, 650, 140, 42), (-420, 600, 120, 38)]):
    cloud('Cloud_%d' % i, (cx, cy, cz), sz, 10 + i, n=16)

# ================================================================ light + cameras
sun = bpy.data.objects.new('Sun_Key', bpy.data.lights.new('Sun_Key', 'SUN')); C_LIGHT.objects.link(sun)
sun.data.energy = math.pi; sun.data.angle = math.radians(1.5)
sun.rotation_euler = SUN_FROM.to_track_quat('Z', 'Y').to_euler()
def look_cam(name, pos, target, lens, shift_y=0.0):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.shift_y = shift_y; cd.clip_end = 3000
    ob = bpy.data.objects.new(name, cd); C_LIGHT.objects.link(ob)
    ob.location = pos; ob.rotation_euler = (Vector(target) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler(); return ob
CAMS = {
    'HERO': look_cam('CAM_HERO_Stream34', (15.5, -19.5, H(15.5, -19.5) + 3.4), (1.4, 0.5, 4.2), 30, 0.05),
    'CLOSE': look_cam('CAM_CLOSE_Shopfront', (-0.2, -11.0, 2.5), (-0.5, -3.0, 3.1), 38),
    'SIDE': look_cam('CAM_SIDE_Wheel', (17.0, -7.5, H(17.0, -7.5) + 3.0), (3.6, 1.0, 4.3), 28),
}
scene.camera = CAMS[args.cam]

# ================================================================ animation (MP4 turntable-free 'establishing shot')
if args.anim > 0:
    FPS = 24; NF = int(round(args.anim * FPS))
    scene.render.fps = FPS; scene.frame_start = 1; scene.frame_end = NF
    if args.frames:
        a_, b_ = (int(v) for v in args.frames.split(':')); scene.frame_start, scene.frame_end = a_, b_
    def lin(fc_owner):
        ad = fc_owner.animation_data
        if not ad or not ad.action: return
        for fc in L_fcurves(ad.action):
            for k in fc.keyframe_points: k.interpolation = 'LINEAR'
    def L_fcurves(action):          # Blender 5.x layered actions: fcurves live in channelbags
        try: return list(action.fcurves)
        except AttributeError: pass
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags: out += list(cb.fcurves)
        return out
    # camera: slow dolly in + slight drift right, target eases down toward the door
    cd = bpy.data.cameras.new('CAM_ANIM'); cd.lens = 30; cd.sensor_width = 36; cd.clip_end = 3000; cd.shift_y = 0.05
    cam = bpy.data.objects.new('CAM_ANIM', cd); C_LIGHT.objects.link(cam)
    tgt = bpy.data.objects.new('CAM_ANIM_Target', None); C_LIGHT.objects.link(tgt)
    tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
    p0 = Vector((18.5, -23.0, H(18.5, -23.0) + 3.8)); p1 = Vector((13.2, -16.8, H(13.2, -16.8) + 3.0))
    t0 = Vector((1.0, 0.8, 4.4)); t1 = Vector((2.0, 0.0, 4.3))
    for f, pc, tt in ((1, p0, t0), (NF, p1, t1)):
        cam.location = pc; cam.keyframe_insert('location', frame=f); tgt.location = tt; tgt.keyframe_insert('location', frame=f)
    scene.camera = cam
    # water wheel: parent rim/spokes/paddles/hub to an axle empty, one turn per 9 s (overshot: downstream -Y side goes down)
    axle = bpy.data.objects.new('Wheel_Axle_ANIM', None); C_ARCH.objects.link(axle); axle.location = (4.6, 0.35, 1.75)
    bpy.context.view_layer.update()
    for ob in list(C_ARCH.objects):
        if ob.type == 'MESH' and ob.name.split('.')[0] in ('WheelRim', 'WheelSpoke', 'WheelPaddle', 'WheelHub'):
            mw = ob.matrix_world.copy(); ob.parent = axle; ob.matrix_world = mw
    axle.rotation_euler = (0, 0, 0); axle.keyframe_insert('rotation_euler', index=0, frame=1)
    axle.rotation_euler = (2 * math.pi * args.anim / 9.0, 0, 0); axle.keyframe_insert('rotation_euler', index=0, frame=NF)
    lin(axle)
    # flowing water: slide the noise mapping of the stream (toward the camera) and of the falling sheet (downward)
    for mname, sock_i, speed in (('NPR_StreamWater_v2', 1, 0.6 * 0.16), ('NPR_Mill_FallingWater', 2, -2.0 * 1.2)):
        m = bpy.data.materials.get(mname)
        if not m: continue
        mp = next(n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeMapping')
        loc = mp.inputs['Location']
        loc.default_value[sock_i] = 0.0; loc.keyframe_insert('default_value', frame=1)
        loc.default_value[sock_i] = speed * args.anim; loc.keyframe_insert('default_value', frame=NF)
        lin(m.node_tree)
    # smoke drifts up and sideways with the breeze, clouds drift
    for ob in scene.objects:
        if ob.name.startswith('OvenSmoke'):
            ob.keyframe_insert('location', frame=1); z = ob.location.z
            ob.location = ob.location + Vector((0.25 * (z - 6) * 0.15 + 0.15, 0, 0.35)); ob.keyframe_insert('location', frame=NF); lin(ob)
        elif ob.name.startswith('Cloud_'):
            ob.keyframe_insert('location', frame=1); ob.location.x += 2.0 * args.anim; ob.keyframe_insert('location', frame=NF); lin(ob)

# ================================================================ render
r = scene.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = args.res; r.resolution_y = int(args.res * 9 / 16); r.resolution_percentage = 100
scene.eevee.taa_render_samples = args.samples
scene.eevee.use_shadows = True; scene.eevee.shadow_ray_count = 1; scene.eevee.shadow_step_count = 6
scene.view_settings.view_transform = 'Standard'; scene.view_settings.look = 'None'
r.film_transparent = False; r.filter_size = 1.2
if args.renderpass != 'beauty':
    args.comp = 0
    if args.renderpass == 'wire':
        wm = bpy.data.materials.new('BD_Wireframe'); b = L.NB(wm.node_tree); wm.node_tree.nodes.clear()
        wf = b.new('ShaderNodeWireframe', -400, 0, use_pixel_size=True); wf.inputs['Size'].default_value = 1.0
        mx = b.new('ShaderNodeMix', -200, 0, data_type='RGBA'); b.link(wf.outputs['Fac'], L.sock(mx.inputs, 'Factor', 'VALUE'))
        L.sock(mx.inputs, 'A', 'RGBA').default_value = L.hexlin('#2E3240'); L.sock(mx.inputs, 'B', 'RGBA').default_value = L.hexlin('#F2E6CF')
        em = b.new('ShaderNodeEmission', 0, 0); b.link(L.sock(mx.outputs, 'Result', 'RGBA'), em.inputs['Color'])
        o = b.new('ShaderNodeOutputMaterial', 200, 0); b.link(em.outputs[0], o.inputs['Surface'])
        for ob in scene.objects:          # outline hulls would hide the wireframe
            for md in getattr(ob, 'modifiers', []):
                if md.name == 'Outline': md.show_render = False
        bpy.context.view_layer.material_override = wm
    else:
        ng = bpy.data.node_groups['NPR_Surface']
        em = next(n for n in ng.nodes if n.bl_idname == 'ShaderNodeEmission'); gi = next(n for n in ng.nodes if n.bl_idname == 'NodeGroupInput')
        if args.renderpass == 'base': ng.links.new(gi.outputs['Base Color'], em.inputs['Color'])
        else: ng.links.new(next(n for n in ng.nodes if n.label == 'Toon step').outputs['Result'], em.inputs['Color'])
if args.comp:
    import comp_day01
    comp_day01.build(scene, kuwahara=3, bloom=0.3, look='noon')
if args.save:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.save), compress=True, relative_remap=True); print('SAVED', args.save)
r.filepath = os.path.abspath(args.out or os.path.join(HERE, '..', '07_render', 'wip', 'cam_%s.png' % args.cam))
if args.anim > 0:      # frames -> PNG sequence (out = folder/prefix_), encoded to MP4 with ffmpeg afterwards
    r.image_settings.file_format = 'PNG'
    import time
    def _pre(sc, *_): _pre.t = time.time()
    def _post(sc, *_): print('FRAME %d %.1fs' % (sc.frame_current, time.time() - _pre.t), flush=True)
    bpy.app.handlers.render_pre.append(_pre); bpy.app.handlers.render_post.append(_post)
    bpy.ops.render.render(animation=True); print('RENDERED_ANIM', r.filepath)
else:
    bpy.ops.render.render(write_still=True); print('RENDERED', r.filepath)
