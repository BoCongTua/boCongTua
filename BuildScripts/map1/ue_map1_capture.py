"""Chup anh kiem tra Map1 trong editor that (co GPU), chay theo tick.
Chay: UnrealEditor <uproject> -ExecutePythonScript=<file nay> -unattended -nosplash -nop4
Bien moi truong MAP1_REBUILD=1 -> chay lai ue_map1_stage1.py truoc khi chup.
Editor tu thoat khi xong (log 'MAP1CAP_DONE').
"""
import json, math, os, time, runpy
import unreal

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
STAGE = os.environ.get('MAP1_STAGE', '1')
OUT = os.path.join(PROJ, 'Saved/map1/stage%s' % STAGE)
os.makedirs(OUT, exist_ok=True)
MAP = '/Game/DreamWorld/Maps/L_DW_Map1_WindmillMeadow'
M = 100.0
W, H = 1600, 900
WARMUP_S = 90.0      # cho shader / landscape / texture streaming
TICKS_PER_SHOT = 40

SHOTS = [  # ten, camera (m), diem nhin (m), FOV, ortho_width (m) | None
    ('01_overview_top', (0, 0, 600), None, 90, 520),
    ('02_from_spawn_hill', (0, -146, 15.5), (0, 60, 8), 72, None),
    ('03_stream_gorge', (-86, 50, 13), (-128, 88, 0), 70, None),
    ('04_overview_oblique', (60, -300, 190), (0, 10, 0), 60, None),
]
if STAGE == '5':
    SHOTS = [
        ('01_river_bakery', (6, 2, 5.5), (-10, 22, -1), 64, None, 'day'),
        ('02_river_bridge', (22, -24, 6), (6, -4, -1), 62, None, 'day'),
        ('03_gorge_stream', (-100, 60, 12), (-128, 90, -1), 66, None, 'day'),
        ('04_lake_docks', (110, -80, 14), (140, -112, -1), 64, None, 'day'),
        ('05_meadow_color', (-30, -60, 3.2), (-10, -20, 1.0), 70, None, 'day'),
        ('06_day_overview', (30, -150, 70), (10, 20, 5), 62, None, 'day'),
    ]
elif STAGE == '4':
    SHOTS = [  # ten, camera, nhin, FOV, ortho, 'day'|'night'
        ('01_day_overview', (30, -150, 70), (10, 20, 5), 62, None, 'day'),
        ('02_closeup_meadow_flowers', (-30, -60, 3.2), (-10, -20, 1.0), 70, None, 'day'),
        ('03_closeup_wheat_field', (70, -30, 4.5), (100, -60, 1.0), 68, None, 'day'),
        ('04_closeup_station_bakery', (112, 22, 8), (135, 50, 3), 66, None, 'day'),
        ('05_night_village', (22, -40, 14), (-5, 5, 2), 66, None, 'night'),
    ]
elif STAGE == '3':
    SHOTS = [
        ('01_wheat_field_arena', (62, -18, 16), (95, -58, 0), 65, None),
        ('02_hill_road_up', (-24, 32, 7), (2, 105, 24), 70, None),
        ('03_windmill_platforms', (26, 92, 40), (0, 130, 37), 65, None),
        ('04_station_tunnel', (112, 20, 9), (170, 44, 4), 68, None),
        ('05_east_overview', (30, -125, 95), (95, 10, 5), 60, None),
    ]
elif STAGE == '2':
    SHOTS = [
        ('01_bakery_waterwheel', (14, 4, 4.5), (-8, 18, 2.5), 62, None),
        ('02_plaza_well', (2, -30, 7), (0, -2, 1.5), 60, None),
        ('03_bridge_lanterns', (20, -22, 5), (7, -4, 1), 60, None),
        ('03b_fishing_dock', (40, -32, 4), (27, -44, -1), 60, None),
        ('04_chibi_eye_1m2', (6, -20, 1.2), (-10, 12, 2.5), 75, None),
        ('05_village_overview', (30, -75, 45), (0, 0, 0), 60, None),
    ]

def log(s):
    unreal.log('MAP1CAP ' + s)

def look(c, t):
    dx, dy, dz = t[0] - c[0], t[1] - c[1], t[2] - c[2]
    return unreal.Rotator(roll=0, pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), yaw=math.degrees(math.atan2(dy, dx)))

levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)

if os.environ.get('MAP1_REBUILD') == '1':
    log('rebuild stage1')
    runpy.run_path(os.path.join(PROJ, 'BuildScripts/map1/ue_map1_stage1.py'), run_name='__main__')
elif not (STAGE == '5' and os.environ.get('MAP1_S5') == '1'):   # chang 5 tu mo map SAU phan asset (mo map roi doi level ngay -> GPU treo)
    levels.load_level(MAP)
if STAGE in ('2', '3') and os.environ.get('MAP1_S2') == '1':
    log('run stage2')
    G2 = runpy.run_path(os.path.join(PROJ, 'BuildScripts/map1/ue_map1_stage2.py'), run_name='__main__')
    if STAGE == '3' and os.environ.get('MAP1_S3') == '1':
        log('run stage3')
        runpy.run_path(os.path.join(PROJ, 'BuildScripts/map1/ue_map1_stage3.py'), init_globals={'G2': G2}, run_name='__main__')

if STAGE == '4' and os.environ.get('MAP1_S4') == '1':
    if os.environ.get('MAP1_REBUILD') != '1':
        levels.load_level(MAP)
    log('run stage4')
    runpy.run_path(os.path.join(PROJ, 'BuildScripts/map1/ue_map1_stage4.py'), run_name='__main__')

if STAGE == '5' and os.environ.get('MAP1_S5') == '1':
    log('run stage5')
    runpy.run_path(os.path.join(PROJ, 'BuildScripts/map1/ue_map1_stage5.py'), run_name='__main__')
if STAGE == '5':                       # anh them do stage5 ghi: bien CAM CAU CA, cot giua song (vi tri ngau nhien theo lan chay)
    try:
        with open(os.path.join(OUT, 'extra_shots.json')) as f:
            SHOTS += [tuple(tuple(v) if isinstance(v, list) else v for v in s) for s in json.load(f)]
    except Exception as ex:
        log('no extra_shots %s' % ex)

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()

def set_time(mode):
    for a in actors.get_all_level_actors():
        dl = a.get_component_by_class(unreal.DirectionalLightComponent)
        if dl:
            dl.set_editor_property('intensity', 7.0 if mode == 'day' else 0.35)
            dl.set_editor_property('light_color', unreal.Color(255, 244, 222, 255) if mode == 'day' else unreal.Color(150, 175, 255, 255))
            a.set_actor_rotation(unreal.Rotator(roll=0, pitch=-42 if mode == 'day' else -30, yaw=-125), False)
        sl = a.get_component_by_class(unreal.SkyLightComponent)
        if sl:
            sl.set_editor_property('intensity', 1.2 if mode == 'day' else 0.45)
            sl.set_editor_property('light_color', unreal.Color(255, 255, 255, 255) if mode == 'day' else unreal.Color(120, 140, 220, 255))
        fg = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if fg:
            fg.set_editor_property('fog_inscattering_luminance' if hasattr(fg, 'fog_inscattering_luminance') else 'fog_inscattering_color',
                                   unreal.LinearColor(.20, .34, .50, 1) if mode == 'day' else unreal.LinearColor(.02, .03, .08, 1))
        if 'Map1Night' in [str(t) for t in a.tags]:
            pc = a.get_component_by_class(unreal.PointLightComponent)
            if pc:
                pc.set_editor_property('intensity', 0.0 if mode == 'day' else 40.0)
                pc.set_light_color(unreal.LinearColor(1.0, 0.55, 0.22, 1.0), True)
                pc.set_editor_property('use_temperature', False)
        if isinstance(a, unreal.PostProcessVolume):
            ps = a.get_editor_property('settings')
            ps.set_editor_property('override_auto_exposure_bias', True)
            ps.set_editor_property('auto_exposure_bias', 0.7 if mode == 'day' else 0.4)
            ps.set_editor_property('override_color_gain', True)
            ps.set_editor_property('color_gain', unreal.Vector4(1, 1, 1, 1) if mode == 'day' else unreal.Vector4(.85, .9, 1.08, 1))
            ps.set_editor_property('override_color_saturation', True)
            ps.set_editor_property('color_saturation', unreal.Vector4(1.0, 1.0, 1.0, 1) if mode == 'day' else unreal.Vector4(.85, .85, .85, 1))
            a.set_editor_property('settings', ps)
    state['mode'] = mode
    log('time ' + mode)

for a in actors.get_all_level_actors():
    if isinstance(a, unreal.Landscape) or a.get_class().get_name() == 'Landscape':
        o, e = a.get_actor_bounds(False)
        log('landscape bounds origin=%s extent=%s' % (o, e))

rt = unreal.RenderingLibrary.create_render_target2d(world, W, H, unreal.TextureRenderTargetFormat.RTF_RGBA8)
rt_sq = unreal.RenderingLibrary.create_render_target2d(world, 1400, 1400, unreal.TextureRenderTargetFormat.RTF_RGBA8)
cap = actors.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 0))
cap.set_actor_label('TMP_Map1_Capture')
cc = cap.capture_component2d
cc.set_editor_property('texture_target', rt)
cc.set_editor_property('capture_source', unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
cc.set_editor_property('capture_every_frame', True)
cc.set_editor_property('capture_on_movement', True)
cc.set_editor_property('always_persist_rendering_state', True)
flags = []
for n in ('MotionBlur', 'DepthOfField', 'TemporalAA', 'LensFlares'):
    f = unreal.EngineShowFlagsSetting(); f.set_editor_property('show_flag_name', n); f.set_editor_property('enabled', False); flags.append(f)
cc.set_editor_property('show_flag_settings', flags)

state = dict(t0=time.time(), shot=-1, ticks=0, handle=None)

def place(i):
    name, c, t, fov, ortho = SHOTS[i][:5]
    if len(SHOTS[i]) > 5 and state.get('mode') != SHOTS[i][5]:
        set_time(SHOTS[i][5])
    if ortho:
        rot = unreal.Rotator(roll=0, pitch=-90, yaw=90)  # Bac (+Y) o tren anh; Dong (+X) ben trai (he toa do UE)
        cc.set_editor_property('texture_target', rt_sq); state['rt'] = rt_sq
        cc.set_editor_property('projection_type', unreal.CameraProjectionMode.ORTHOGRAPHIC)
        cc.set_editor_property('ortho_width', ortho * M)
    else:
        rot = look(c, t)
        cc.set_editor_property('texture_target', rt); state['rt'] = rt
        cc.set_editor_property('projection_type', unreal.CameraProjectionMode.PERSPECTIVE)
        cc.set_editor_property('fov_angle', fov)
    cap.set_actor_location_and_rotation(unreal.Vector(c[0] * M, c[1] * M, c[2] * M), rot, False, True)

def finish():
    unreal.unregister_slate_post_tick_callback(state['handle'])
    actors.destroy_actor(cap)
    log('DONE ' + OUT)
    unreal.log('MAP1CAP_DONE')
    if KEEP:
        KEEP.set_keep_python_script_alive(False)  # plugin tu QUIT_EDITOR o tick sau
    else:
        unreal.SystemLibrary.quit_editor()

def tick(dt):
    try:
        if state['shot'] < 0:
            el = time.time() - state['t0']
            if el > WARMUP_S - 20:
                state.setdefault('fps', []).append(dt)
            if el < WARMUP_S:
                return
            f = state.get('fps') or [1.0]
            f = sorted(f)[len(f) // 10:] or f
            log('editor_fps avg=%.1f p10=%.1f frames=%d' % (len(f) / max(sum(f), 1e-6), 1.0 / max(f[-1], 1e-6), len(f)))
            state['shot'] = 0; state['ticks'] = 0; place(0)
            return
        state['ticks'] += 1
        if state['ticks'] < TICKS_PER_SHOT:
            return
        name = SHOTS[state['shot']][0]
        cc.capture_scene()
        unreal.RenderingLibrary.export_render_target(world, state['rt'], OUT, name + '.png')
        log('saved ' + name)
        state['shot'] += 1; state['ticks'] = 0
        if state['shot'] >= len(SHOTS):
            finish()
        else:
            place(state['shot'])
    except Exception as ex:
        unreal.log_error('MAP1CAP error %s' % ex)
        finish()

state['handle'] = unreal.register_slate_post_tick_callback(tick)
# -ExecutePythonScript dong editor ngay sau khi script tra ve, tru khi bat co nay
KEEP = getattr(unreal, 'EditorPythonScripting', None)
if KEEP:
    KEEP.set_keep_python_script_alive(True)
log('waiting %.0fs warmup (keep_alive=%s)' % (WARMUP_S, bool(KEEP)))
