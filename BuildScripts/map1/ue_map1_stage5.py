"""Map1 WindmillMeadow - Chang 5: lam lai song / ho kieu anime (theo ASSET NPR BLENDER/03_Nuoc_AnimeWater/Water.blend)
va sua mau bi bac (suong mu sang, lop sang nen landscape, skylight).
Chay qua ue_map1_capture.py (MAP1_STAGE=5 MAP1_S5=1). Idempotent: xoa actor tag Map1S5 roi lam lai.
Vao: Assets/Generated/Map1/ (T_Map1_WaterDepth/Foam/Noise, T_Map1_Ring, T_Map1_Leaf, SM_Map1_Quad.fbx, map1_water.json)
     tu gen_map1_water.py;  BlenderSource/Nature2/export/HN_Rock1..3.fbx (da song).
"""
import json, math, os, random
import unreal

PROJ = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
GEN = os.path.join(PROJ, 'Assets/Generated/Map1')
DST = '/Game/DreamWorld/Assets/Map1_NPR'
WD = DST + '/Water'
ART = DST + '/Terrain'
ND = DST + '/Nature3'
TAG = 'Map1S5'
M = 100.0
WZ = -1.5
EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
TOOLS = unreal.AssetToolsHelpers.get_asset_tools()
LIB = unreal.HanaLandscapeLib
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
random.seed(55)
REPORT = {}

def log(*a):
    unreal.log('MAP1S5 ' + ' '.join(str(x) for x in a))

def step(name):
    def deco(fn):
        try:
            fn(); REPORT.setdefault(name, 'ok')
        except Exception as ex:
            import traceback
            REPORT[name] = 'FAIL %s' % ex
            unreal.log_error('MAP1S5 %s FAIL %s\n%s' % (name, ex, traceback.format_exc()))
        return fn
    return deco

def hexcol(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return unreal.LinearColor(c[0], c[1], c[2], 1.0)

# ------------------------------------------------------------------ import
def import_file(path, dest, name, opts=None):
    t = unreal.AssetImportTask()
    t.filename = path; t.destination_path = dest; t.destination_name = name
    t.automated = True; t.replace_existing = True; t.save = True
    if opts: t.options = opts
    TOOLS.import_asset_tasks([t])
    a = unreal.load_asset(dest + '/' + name)
    if not a:
        raise RuntimeError('import failed ' + path)
    return a

def import_tex(fn, name, clamp=False):
    tx = import_file(os.path.join(GEN, fn), WD + '/Tex', name)
    tx.set_editor_property('srgb', False)
    if clamp:
        tx.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP)
        tx.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    EAL.save_loaded_asset(tx)
    return tx

def import_mesh(path, name, collide):
    o = unreal.FbxImportUI()
    o.import_mesh = True; o.import_materials = False; o.import_textures = False; o.import_as_skeletal = False
    o.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
    sd = o.static_mesh_import_data
    sd.combine_meshes = True; sd.auto_generate_collision = False; sd.generate_lightmap_u_vs = False
    try: sd.set_editor_property('vertex_color_import_option', unreal.VertexColorImportOption.REPLACE)   # ca / vat troi / tho / lon to bang vertex color
    except Exception: pass
    sm = import_file(path, WD + '/Mesh', name, o)
    bs = sm.get_editor_property('body_setup')
    if bs:
        bs.set_editor_property('collision_trace_flag',
            unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE if collide else unreal.CollisionTraceFlag.CTF_USE_DEFAULT)
    EAL.save_loaded_asset(sm)
    return sm

# ------------------------------------------------------------------ material helpers
def new_material(name, folder=WD):
    p = folder + '/' + name
    if EAL.does_asset_exist(p):
        m = unreal.load_asset(p); MEL.delete_all_material_expressions(m); return m
    return TOOLS.create_asset(name, folder, unreal.Material, unreal.MaterialFactoryNew())
X = [0]
def node(m, cls):
    X[0] += 1
    return MEL.create_material_expression(m, cls, -1800 + (X[0] % 12) * 140, (X[0] // 12) * 130)
def con(a, ap, b, bp):
    if not MEL.connect_material_expressions(a, ap, b, bp):
        raise RuntimeError('connect %s.%s -> %s.%s' % (a.get_name(), ap, b.get_name(), bp))
def k1(m, v):
    n = node(m, unreal.MaterialExpressionConstant); n.set_editor_property('r', v); return n
def k2(m, a, b):
    n = node(m, unreal.MaterialExpressionConstant2Vector); n.set_editor_property('r', a); n.set_editor_property('g', b); return n
def k3(m, col):
    n = node(m, unreal.MaterialExpressionConstant3Vector); n.set_editor_property('constant', hexcol(col) if isinstance(col, str) else col); return n
def op(m, cls, a, b, ap='', bp=''):
    n = node(m, cls); con(a, ap, n, 'A'); con(b, bp, n, 'B'); return n
def mul(m, a, b, ap='', bp=''): return op(m, unreal.MaterialExpressionMultiply, a, b, ap, bp)
def add(m, a, b, ap='', bp=''): return op(m, unreal.MaterialExpressionAdd, a, b, ap, bp)
def mx(m, a, b, ap='', bp=''): return op(m, unreal.MaterialExpressionMax, a, b, ap, bp)
def one(m, cls, a, ap=''):
    if cls is unreal.MaterialExpressionOneMinus:          # OneMinus mat input khi luu -> dung 1 - x
        n = node(m, unreal.MaterialExpressionSubtract); con(k1(m, 1.0), '', n, 'A'); con(a, ap, n, 'B'); return n
    if cls is unreal.MaterialExpressionSaturate:          # Saturate cung mat input khi luu (lo do landscape den) -> min(max(x,0),1)
        lo = node(m, unreal.MaterialExpressionMax); con(a, ap, lo, 'A'); con(k1(m, 0.0), '', lo, 'B')
        hi = node(m, unreal.MaterialExpressionMin); con(lo, '', hi, 'A'); con(k1(m, 1.0), '', hi, 'B'); return hi
    n = node(m, cls); con(a, ap, n, ''); return n
def app2(m, a, b):
    n = node(m, unreal.MaterialExpressionAppendVector); con(a, '', n, 'A'); con(b, '', n, 'B'); return n
def sat5(m, x):
    return one(m, unreal.MaterialExpressionSaturate, x)
def lerp(m, a, b, al, alp=''):
    n = node(m, unreal.MaterialExpressionLinearInterpolate); con(a, '', n, 'A'); con(b, '', n, 'B'); con(al, alp, n, 'Alpha'); return n
def mask(m, src, r, g, b=False, a=False):
    n = node(m, unreal.MaterialExpressionComponentMask)
    for kk, on in (('r', r), ('g', g), ('b', b), ('a', a)): n.set_editor_property(kk, on)
    con(src, '', n, ''); return n
def tex(m, t, uv=None):
    n = node(m, unreal.MaterialExpressionTextureSample)
    n.set_editor_property('texture', t)
    n.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR)
    if uv is not None: con(uv, '', n, 'UVs')
    return n
def panner(m, coord, sx, sy):
    n = node(m, unreal.MaterialExpressionPanner)
    n.set_editor_property('speed_x', sx); n.set_editor_property('speed_y', sy)
    con(coord, '', n, 'Coordinate'); return n
def out(m, n, prop, pin=''):
    MEL.connect_material_property(n, pin, prop)
P = unreal.MaterialProperty

# ---- bai 16 khoa NPR A-Z (giong CAUSTICS cua MeadowTest v18): Voronoi F1 3D dong (x, y, t) mu 5 ----
CAUSTIC_HLSL = """
float acc = 0;
[unroll] for (int ly = 0; ly < 2; ly++) {
  float sc = ly == 0 ? 0.9 : 1.7;
  float3 cq = float3(W.xy / 100.0 * sc, T * (ly == 0 ? 0.343 : 0.47));
  float3 ci = floor(cq); float3 cf = frac(cq); float cmd = 8;
  [unroll] for (int cz = -1; cz <= 1; cz++) [unroll] for (int cy = -1; cy <= 1; cy++) [unroll] for (int cx = -1; cx <= 1; cx++) {
    float3 g = float3(cx, cy, cz); float3 h = ci + g;
    float3 o = frac(sin(float3(dot(h, float3(127.1, 311.7, 74.7)), dot(h, float3(269.5, 183.3, 246.1)), dot(h, float3(113.5, 271.9, 124.6)))) * 43758.5453);
    cmd = min(cmd, length(g + o - cf));
  }
  acc += pow(cmd, 5.0) * (ly == 0 ? 1.0 : 0.5);
}
return acc;
"""

# ------------------------------------------------------------------ don cu
# PHAN 1 - ASSET trong world TRONG: sua material/MPC/MI khi Map1 (680k khom co) dang mo -> UE dung lai render state
# toan canh trong 1 frame -> GPU treo (run13-16). PHAN 2 mo lai Map1 va chi dung actor.
MAP_PATH = '/Game/DreamWorld/Maps/L_DW_Map1_WindmillMeadow'
levels.new_level('/Temp/Map1S5_Assets')
log('asset_pass_empty_world')
# UE 5.8 nhap FBX qua Interchange -> bo qua FbxImportUI (vertex color, material). Dung trinh nhap FBX cu.
unreal.SystemLibrary.execute_console_command(None, 'Interchange.FeatureFlags.Import.FBX 0')

T = {}
@step('textures')
def _():
    T['depth'] = import_tex('T_Map1_WaterDepth.png', 'T_Map1_WaterDepth', clamp=True)
    T['foam'] = import_tex('T_Map1_WaterFoam.png', 'T_Map1_WaterFoam')
    T['noise'] = import_tex('T_Map1_WaterNoise.png', 'T_Map1_WaterNoise')
    T['ring'] = import_tex('T_Map1_Ring.png', 'T_Map1_Ring', clamp=True)
    T['leaf'] = import_tex('T_Map1_Leaf.png', 'T_Map1_Leaf', clamp=True)
    T['wa'] = import_tex('T_Map1_WaterAnime.png', 'T_Map1_WaterAnime')  # gen_map1_wateranime.py: R Voronoi F1, G noise, B vach song
    T['caus'] = import_tex('T_Map1_Caustics.png', 'T_Map1_Caustics')    # gen_map1_caustics.py: Voronoi -> Power (bai 16)
    T['deb'] = import_tex('T_Map1_Debris.png', 'T_Map1_Debris')          # gen_map1_debris.py: la / que / nap chai / canh hoa troi
    T['deb'].set_editor_property('srgb', True); EAL.save_loaded_asset(T['deb'])

# ------------------------------------------------------------------ MPC gon song dong (C++ UHanaWaterRipples ghi vao)
MPC = {}
TEST_RIPPLES = [(1470, -1600, 1.0, -0.8), (1470, -1600, .6, -1.7), (13800, -11000, 1.0, -1.0), (13800, -11000, .7, -1.9)]   # chi de anh chup thay vong (Now = 0)
@step('ripple_mpc')
def _():
    # CHI DOC: tao/sua MPC bang ue_map1_mpc_setup.py (world trong). Sua MPC khi map dang mo -> GPU treo.
    p = WD + '/MPC_Map1Water'
    mpc = unreal.load_asset(p) if EAL.does_asset_exist(p) else None
    have = [str(v.get_editor_property('parameter_name')) for v in mpc.get_editor_property('vector_parameters')] if mpc else []
    if have[:9] != ['Ripple%d' % i for i in range(8)] + ['Player']:
        raise RuntimeError('MPC_Map1Water chua cau hinh - chay ue_map1_mpc_setup.py truoc')
    MPC['m'] = mpc

# ------------------------------------------------------------------ nuoc anime
MAT = {}
@step('water_material')
def _():
    # Nuoc anime - hoc tu Water.blend (03_Nuoc_AnimeWater) + khoa NPR A-Z bai 16:
    #   mau chia mang (Color Ramp cat gat), dom bot Voronoi keo dai theo dong (3 lop cong), vach song manh
    #   (Wave -> Ramp hep), mat na noise 'tung mang', gon song lan ra tu bo (sin theo khoang cach + thoi gian).
    m = new_material('M_Map1_WaterAnime')
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)          # nuoc trong: thay day + ca ben duoi
    try: m.set_editor_property('translucency_lighting_mode', unreal.TranslucencyLightingMode.TLM_SURFACE)
    except Exception: pass
    SAT = unreal.MaterialExpressionSaturate
    def sat(x, p=''): return one(m, SAT, x, p)
    def above(x, t, k, p=''): return sat(mul(m, add(m, x, k1(m, -t), p), k1(m, k)))                     # ramp: den < t < trang
    def below(x, t, k, p=''): return sat(mul(m, add(m, k1(m, t), mul(m, x, k1(m, -1.0), p)), k1(m, k)))  # ramp dao
    def app(a, b):
        n = node(m, unreal.MaterialExpressionAppendVector); con(a, '', n, 'A'); con(b, '', n, 'B'); return n
    def mn(a, b): return op(m, unreal.MaterialExpressionMin, a, b)
    WA = T['wa']
    wp = node(m, unreal.MaterialExpressionWorldPosition); wxy = mask(m, wp, True, True)
    duv = add(m, mul(m, wxy, k2(m, 1.0 / 50400, -1.0 / 50400)), k2(m, .5, .5))
    dt = tex(m, T['depth'], duv)
    d = mask(m, dt, True, False)                                                   # 0 = sat bo
    deep = sat(mul(m, d, k1(m, 1.4)))
    col = lerp(m, lerp(m, k3(m, '#9ADBD0'), k3(m, '#4FB3C4'), above(deep, .12, 3.5)),
               k3(m, '#2C7FA8'), above(deep, .42, 2.5))   # chuyen mau mem (truoc cat gat x14 / x9)                            # 3 mang: nong bac ha -> ngoc -> xanh bien
    nt = tex(m, T['noise'], panner(m, mul(m, wxy, k2(m, 1 / 2600., 1 / 2600.)), .02, .012))
    col = mul(m, col, add(m, mul(m, nt, k1(m, .16), 'R'), k1(m, .92)))            # loang mau rat nhe, co troi
    col = lerp(m, col, k3(m, '#C2D9B2'), mul(m, below(d, .06, 14.0), k1(m, .55)))   # sat bo thay cat duoi lop nuoc trong -> mep mem
    tc = node(m, unreal.MaterialExpressionTextureCoordinate)
    u = mask(m, tc, True, False); v = mask(m, tc, False, True)
    river = above(v, 1.05, 20.0)                                                   # song: v = quang duong/10 m > 1; ho: UV 0..1
    lake = one(m, unreal.MaterialExpressionOneMinus, river)
    # --- song: dom bot chay theo dong ~0.9 m/s (2 lop lech nhau), mat na tung mang, vach song ngang dong
    fa = tex(m, WA, panner(m, mul(m, tc, k2(m, 7.0, 4.4)), 0.0, -.40))
    fb = tex(m, WA, panner(m, add(m, mul(m, tc, k2(m, 5.6, 3.5)), k2(m, .37, .11)), 0.0, -.32))
    blob_r = mx(m, below(fa, .17, 34.0, 'R'), below(fb, .13, 34.0, 'R'))
    m_r = above(tex(m, WA, panner(m, mul(m, tc, k2(m, 0.9, 0.35)), 0.0, -.03)), .55, 7.0, 'G')
    ln = tex(m, WA, panner(m, app(mul(m, v, k1(m, 1.5)), u), -.13, 0.0))
    m_l = above(tex(m, WA, panner(m, mul(m, tc, k2(m, 2.2, 1.6)), 0.0, -.09)), .50, 4.0, 'G')
    edge = sat(mul(m, mn(u, one(m, unreal.MaterialExpressionOneMinus, u)), k1(m, 10.0)))   # tat sat 2 bo (Gradient ramp)
    foam_r = mul(m, mul(m, mx(m, mul(m, blob_r, m_r), mul(m, mul(m, ln, m_l, 'B'), k1(m, .7))), edge), river)
    # --- ho: dom bot troi cham 2 huong + mat na
    la = tex(m, WA, panner(m, mul(m, wxy, k2(m, 1 / 320., 1 / 320.)), .048, .026))
    lb = tex(m, WA, panner(m, add(m, mul(m, wxy, k2(m, 1 / 400., 1 / 400.)), k2(m, .4, .2)), -.034, .038))
    blob_l = mx(m, below(la, .12, 34.0, 'R'), below(lb, .10, 34.0, 'R'))
    m_k = above(tex(m, WA, panner(m, mul(m, wxy, k2(m, 1 / 3500., 1 / 3500.)), .004, -.003)), .60, 7.0, 'G')
    foam_l = mul(m, mul(m, blob_l, m_k), lake)
    # --- bo: vach bot trang sat bo + gon song lan ra (bai 16: sin(khoang cach - thoi gian), mo dan theo khoang cach)
    rp = tex(m, WA, panner(m, app(mul(m, d, k1(m, 8.5)), k1(m, .3)), -.10, 0.0))
    zone = mul(m, below(d, .05, 40.0), above(d, .004, 200.0))                      # chi sat mep
    brk = above(tex(m, WA, panner(m, mul(m, wxy, k2(m, 1 / 900., 1 / 900.)), .006, -.004)), .48, 4.0, 'G')   # vach bo dut quang tu nhien
    ripple = mul(m, mul(m, mul(m, rp, zone, 'B'), brk), k1(m, .3))                 # nhat, mong, dut quang
    wob = mul(m, add(m, tex(m, WA, panner(m, mul(m, wxy, k2(m, 1 / 300., 1 / 300.)), .01, .008)), k1(m, -.5), 'G'), k1(m, .012))
    shore = mul(m, below(add(m, d, wob), .010, 120.0), add(m, mul(m, brk, k1(m, .6)), k1(m, .4)))   # mep bot luon song, khong thang
    # --- caustics nhe (bai 16: Voronoi -> Power), chi vung nong, tung mang, khong thanh luoi
    # caustics DUNG BAI 16 khoa NPR A-Z: Voronoi 3D (x, y, THOI GIAN) -> khoang cach F1 -> Power 5: o sang tu bien hinh
    # lien tuc nhu anh sang qua mat nuoc (truoc: texture troi -> cung). Hai lop (1x, 1.9x) cho mem, chi vung nong.
    cvn = node(m, unreal.MaterialExpressionCustom)
    cvn.set_editor_property('code', CAUSTIC_HLSL)
    cvn.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT1)
    cins = []
    for nm in ('W', 'T'):
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', nm); cins.append(ci)
    cvn.set_editor_property('inputs', cins)
    con(wp, '', cvn, 'W'); con(node(m, unreal.MaterialExpressionTime), '', cvn, 'T')
    czone = mul(m, below(d, .30, 4.0), above(d, .006, 120.0))
    caus = mul(m, mul(m, cvn, czone), k3(m, '#DFFFF6'))
    # --- gon dong: vat cham nuoc (C++ UHanaWaterRipples -> MPC_Map1Water Ripple0..7 = x, y, luc, thoi diem)
    def cparam(nm):
        n = node(m, unreal.MaterialExpressionCollectionParameter)
        n.set_editor_property('collection', MPC['m']); n.set_editor_property('parameter_name', nm); return n
    nowp = cparam('Now')
    dyn = k1(m, 0.0)
    for i in range(8):
        rpi = cparam('Ripple%d' % i)
        age = op(m, unreal.MaterialExpressionSubtract, nowp, mask(m, rpi, False, False, False, True))
        dd = op(m, unreal.MaterialExpressionSubtract, wxy, mask(m, rpi, True, True))
        d2 = op(m, unreal.MaterialExpressionDotProduct, dd, dd)
        rings = k1(m, 0.0)
        for lag, w in ((0.0, 1.0), (22.0, .6)):
            r = add(m, mul(m, age, k1(m, 60.0)), k1(m, -lag))                                # ban kinh vong (cm), 60 cm/s
            e = op(m, unreal.MaterialExpressionDivide, add(m, d2, mul(m, mul(m, r, r), k1(m, -1.0))),
                   add(m, mul(m, r, k1(m, 2.0)), k1(m, 10.0)))                             # ~ |khoang cach - r|
            e = mx(m, e, mul(m, e, k1(m, -1.0)))
            far = sat(add(m, k1(m, 1.0), mul(m, r, k1(m, -1 / 130.))))                       # lan xa -> mo dan, het o ~1.3 m
            rings = mx(m, rings, mul(m, mul(m, mul(m, below(e, 4.0, .5), above(r, 1.0, 1.0)), far), k1(m, w)))
        fade = mul(m, mul(m, sat(add(m, k1(m, 1.0), mul(m, age, k1(m, -1 / 2.0)))), above(age, 0.0, 30.0)),
                   mask(m, rpi, False, False, True))
        dyn = mx(m, dyn, mul(m, rings, fade))
    dyn = sat(dyn)
    # --- dom lap lanh nho (giu tu ban truoc), nay co troi
    st0 = tex(m, T['foam'], panner(m, mul(m, wxy, k2(m, 1 / 520., 1 / 520.)), .03, .018))
    gate = above(tex(m, T['noise'], panner(m, mul(m, wxy, k2(m, 1 / 1500., 1 / 1500.)), -.01, .006)), .55, 5.0, 'R')
    st = mul(m, mul(m, st0, gate, 'R'), k1(m, .3))
    # bo dom bot + hat lap lanh (nguoi dung: khong dep); giu vach song troi theo dong, bot mep bo, gon dong
    flow_ln = mul(m, mul(m, mul(m, mul(m, ln, m_l, 'B'), edge), river), k1(m, .5))
    foam = mx(m, mx(m, flow_ln, mx(m, ripple, shore)), dyn)
    farf = sat(one(m, unreal.MaterialExpressionOneMinus, mul(m, node(m, unreal.MaterialExpressionPixelDepth), k1(m, 1 / 9000.))))
    foam = mul(m, foam, add(m, k1(m, .35), mul(m, farf, k1(m, .65))))           # xa: bot diu lai, khong nhieu hat
    white = k3(m, '#F4FFFC')
    foamc = mul(m, foam, white)
    REPORT['water_style'] = 'anime_v3 (Water.blend + bai16, caustics, gon dong)'
    out(m, add(m, mul(m, col, k1(m, .5)), mul(m, foamc, k1(m, .35))), P.MP_BASE_COLOR)
    fres = node(m, unreal.MaterialExpressionFresnel)                                 # nhin xien -> phan chieu troi
    sky = mul(m, mul(m, fres, k3(m, '#CFEFFF')), k1(m, .22))
    out(m, add(m, add(m, add(m, mul(m, col, k1(m, .62)), mul(m, foamc, k1(m, .95))), mul(m, caus, k1(m, .55))), sky), P.MP_EMISSIVE_COLOR)
    out(m, k1(m, .3), P.MP_SPECULAR); out(m, k1(m, .12), P.MP_ROUGHNESS)
    # do trong theo do sau: nong ~70% trong (thay cat, ca), sau duc dan; bot / gon thi dac
    out(m, mx(m, lerp(m, k1(m, .40), k1(m, 1.0), sat(mul(m, deep, k1(m, 1.7)))), foam), P.MP_OPACITY)   # sau: dac han (che lo landscape), nong: trong
    MEL.recompile_material(m); EAL.save_loaded_asset(m); MAT['water'] = m

@step('fx_materials')
def _():
    m = new_material('M_Map1_WaterRing')                                         # vong gon quanh da: trong suot, khong chieu sang
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property('shading_model', unreal.MaterialShadingModel.MSM_UNLIT)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    # vong lan dan ra ngoai roi mo (bai 16: sin(khoang cach - thoi gian), mo theo khoang cach) - truoc chi xoay cham
    tcr = node(m, unreal.MaterialExpressionTextureCoordinate)
    cc = add(m, tcr, k2(m, -.5, -.5))
    r2 = mul(m, op(m, unreal.MaterialExpressionDotProduct, cc, cc), k1(m, 4.0))      # 0 tam -> 1 mep quad
    rb = tex(m, T['wa'], panner(m, app2(m, mul(m, r2, k1(m, .9)), k1(m, .3)), -.16, 0.0))   # vach B troi ra ngoai
    fade = mul(m, sat5(m, add(m, k1(m, 1.0), mul(m, r2, k1(m, -1.0)))), sat5(m, mul(m, add(m, r2, k1(m, -.10)), k1(m, 8.0))))
    a = mul(m, mul(m, mul(m, rb, fade, 'B'), fade), k1(m, .65))                    # ngoai xa -> mo + mong
    out(m, mul(m, k3(m, '#EAF7F3'), mul(m, a, k1(m, 1.3))), P.MP_EMISSIVE_COLOR)
    out(m, a, P.MP_OPACITY)
    MEL.recompile_material(m); EAL.save_loaded_asset(m); MAT['ring'] = m
    m = new_material('M_Map1_FloatLeaf')                                         # la troi
    m.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED); m.set_editor_property('two_sided', True)
    m.set_editor_property('used_with_instanced_static_meshes', True)
    t = tex(m, T['leaf'])
    c = lerp(m, k3(m, '#3E8E55'), k3(m, '#7BC67E'), t, 'G')
    out(m, c, P.MP_BASE_COLOR); out(m, mul(m, c, k1(m, .3)), P.MP_EMISSIVE_COLOR)
    out(m, t, P.MP_OPACITY_MASK, 'R'); out(m, k1(m, .6), P.MP_ROUGHNESS)
    MEL.recompile_material(m); EAL.save_loaded_asset(m); MAT['leaf'] = m
    m = new_material('M_Map1_RiverRock')                                         # da kem sang nhu mau Blender
    c = k3(m, '#D9D1BD')
    out(m, c, P.MP_BASE_COLOR); out(m, mul(m, c, k1(m, .22)), P.MP_EMISSIVE_COLOR); out(m, k1(m, .85), P.MP_ROUGHNESS)
    MEL.recompile_material(m); EAL.save_loaded_asset(m); MAT['rock'] = m

# ------------------------------------------------------------------ da, vong gon, la, co bo
W = json.load(open(os.path.join(GEN, 'map1_water.json')))
MESH = {}
CATT = []
@step('meshes')
def _():
    q = os.path.join(GEN, 'SM_Map1_Quad.fbx')
    MESH['ring'] = import_mesh(q, 'SM_Map1_RingQuad', False); MESH['ring'].set_material(0, MAT['ring']); EAL.save_loaded_asset(MESH['ring'])
    MESH['leaf'] = import_mesh(q, 'SM_Map1_LeafQuad', False); MESH['leaf'].set_material(0, MAT['leaf']); EAL.save_loaded_asset(MESH['leaf'])
    # ca koi chibi (gen_map1_fish.py) - C++ UHanaCritters cho boi duoi nuoc, mau tung con qua MID 'FishCol'
    fm = new_material('M_Map1_Fish')
    vc = node(fm, unreal.MaterialExpressionVertexColor)
    fcp = node(fm, unreal.MaterialExpressionVectorParameter); fcp.set_editor_property('parameter_name', 'FishCol')
    fcp.set_editor_property('default_value', hexcol('#F2763A'))
    fin = lerp(fm, fcp, k3(fm, '#FFF4E6'), k1(fm, .55))                           # vay: nhat, gan trang
    fc = lerp(fm, fin, fcp, vc, 'R')
    out(fm, fc, P.MP_BASE_COLOR); out(fm, mul(fm, fc, k1(fm, .35)), P.MP_EMISSIVE_COLOR); out(fm, k1(fm, .45), P.MP_ROUGHNESS)
    MEL.recompile_material(fm); EAL.save_loaded_asset(fm)
    sm = import_mesh(os.path.join(GEN, 'SM_Map1_Fish.fbx'), 'SM_Map1_Fish', False); sm.set_material(0, fm); EAL.save_loaded_asset(sm)
    # vat troi 3D + tho / lon (gen_map1_props_live.py): mau = vertex color, toon nhe
    vm = new_material('M_Map1_VColor')
    vc2 = node(vm, unreal.MaterialExpressionVertexColor)
    out(vm, vc2, P.MP_BASE_COLOR); out(vm, mul(vm, vc2, k1(vm, .32)), P.MP_EMISSIVE_COLOR); out(vm, k1(vm, .55), P.MP_ROUGHNESS)
    MEL.recompile_material(vm); EAL.save_loaded_asset(vm)
    for nm in ('SM_Map1_FloatBottle', 'SM_Map1_FloatLog', 'SM_Map1_FloatLeaf3D', 'SM_Map1_Rabbit', 'SM_Map1_Pig'):
        sm = import_mesh(os.path.join(GEN, nm + '.fbx'), nm, False); sm.set_material(0, vm); EAL.save_loaded_asset(sm)
    REPORT['live_props'] = 5
    # doi song mat nuoc (gen_map1_pond_life.py): la sen, hoa sen, cot go, chim boi ca, vit troi duc / cai
    for nm in ('SM_Map1_LilyPad', 'SM_Map1_Lotus', 'SM_Map1_WaterPost', 'SM_Map1_Kingfisher', 'SM_Map1_MallardM', 'SM_Map1_MallardF',
               'SM_Map1_ButterflyA', 'SM_Map1_ButterflyB', 'SM_Map1_ButterflyC', 'SM_Map1_ButterflyD', 'SM_Map1_ButterflyE', 'SM_Map1_ButterflyF'):
        fp = os.path.join(GEN, nm + '.fbx')
        if not os.path.exists(fp):
            continue
        sm = import_mesh(fp, nm, nm == 'SM_Map1_WaterPost'); sm.set_material(0, vm); EAL.save_loaded_asset(sm); MESH[nm] = sm
    # co nen = ANH CUA NGUOI DUNG (Drive anh texxture/18_cattail_brush_3x3) tren M_N3_Card (quay ve camera nhu co)
    card = unreal.load_asset(ND + '/M_N3_Card')
    MESH['cattail'] = import_mesh(os.path.join(GEN, 'SM_Map1_CattailCard.fbx'), 'SM_Map1_CattailCard', False)
    lutc = import_file(os.path.join(GEN, 'T_Map1_LUT_Cattail.png'), WD + '/Tex', 'T_Map1_LUT_Cattail')
    lutc.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
    lutc.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
    lutc.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); lutc.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
    lutc.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI); EAL.save_loaded_asset(lutc)
    CATT.clear()
    for k in range(1, 10):
        fp = os.path.join(GEN, 'T_Map1_Cattail_%02d.png' % k)
        if not (card and os.path.exists(fp)):
            continue
        mk = import_tex('T_Map1_Cattail_%02d.png' % k, 'T_Map1_Cattail_%02d' % k)
        mip = WD + '/MI_Map1_Cattail_%02d' % k
        mi = unreal.load_asset(mip) if EAL.does_asset_exist(mip) else \
            TOOLS.create_asset('MI_Map1_Cattail_%02d' % k, WD, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, card)
        MEL.set_material_instance_texture_parameter_value(mi, 'Mask', mk)
        MEL.set_material_instance_texture_parameter_value(mi, 'LUT', lutc)
        for pn, pv in (('Mode', 1.0), ('WindAmp', 7.0), ('Ambient', 0.26), ('VarLo', 0.85), ('VarHi', 1.05), ('PatchLo', 0.9)):
            MEL.set_material_instance_scalar_parameter_value(mi, pn, pv)
        EAL.save_loaded_asset(mi); CATT.append(mi)
    REPORT['cattail_variants'] = len(CATT)
    # bien CAM CAU CA (gen_map1_nofish_sign.py): slot M_Map1_VColor = go (vertex color), M_Map1_NoFishBoard = mat bang (2 mat co chu)
    sfp, stp = os.path.join(GEN, 'SM_Map1_NoFishSign.fbx'), os.path.join(GEN, 'T_Map1_NoFishSign.png')
    if os.path.exists(sfp) and os.path.exists(stp):
        stx = import_file(stp, WD + '/Tex', 'T_Map1_NoFishSign')
        stx.set_editor_property('srgb', True)                                   # anh mau (khac cac mask khac la linear)
        stx.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); stx.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
        EAL.save_loaded_asset(stx)
        bm = new_material('M_Map1_NoFishBoard')
        bt = node(bm, unreal.MaterialExpressionTextureSample)
        bt.set_editor_property('texture', stx)
        bt.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)   # sRGB -> COLOR (LINEAR_COLOR loi bien dich)
        out(bm, bt, P.MP_BASE_COLOR); out(bm, mul(bm, bt, k1(bm, .3)), P.MP_EMISSIVE_COLOR); out(bm, k1(bm, .8), P.MP_ROUGHNESS)
        MEL.recompile_material(bm); EAL.save_loaded_asset(bm)
        sm = import_mesh(sfp, 'SM_Map1_NoFishSign', True)
        slots = []
        for i, sl in enumerate(sm.get_editor_property('static_materials')):
            sn = str(sl.get_editor_property('material_slot_name'))
            sm.set_material(i, bm if 'Board' in sn else vm); slots.append(sn)
        if len(slots) < 2:
            log('NOFISH_SLOTS', slots)                                            # FBX gop slot -> mat bang se mang mau go
        EAL.save_loaded_asset(sm); MESH['nofish'] = sm
        REPORT['nofish_slots'] = slots
    # bien chi duong: dia de phang (tam be tong) -> go dat nho len co co (gen_map1_signpost_mound.py)
    mm = new_material('M_Map1_Mound')
    mwp = node(mm, unreal.MaterialExpressionWorldPosition); mxy = mask(mm, mwp, True, True)
    mn = tex(mm, T['noise'], mul(mm, mxy, k2(mm, 1 / 300., 1 / 300.)))
    mc = lerp(mm, k3(mm, '#3F7A34'), k3(mm, '#5E9440'), mn, 'R')
    out(mm, mc, P.MP_BASE_COLOR); out(mm, mul(mm, mc, k1(mm, .14)), P.MP_EMISSIVE_COLOR); out(mm, k1(mm, .95), P.MP_ROUGHNESS)
    MEL.recompile_material(mm); EAL.save_loaded_asset(mm)
    # NEN 'BE TONG' (dia co / da / gach phang sat day) da xoa o 30 mesh (gen_map1_strip_all.py) -> nhap de len asset cu
    sdir = os.path.join(GEN, 'stripped'); nstrip = 0
    for fn in sorted(os.listdir(sdir)) if os.path.isdir(sdir) else []:
        nm = os.path.splitext(fn)[0]
        if not EAL.does_asset_exist(DST + '/Hana/' + nm):
            continue
        o = unreal.FbxImportUI()
        o.import_mesh = True; o.import_materials = True; o.import_textures = False; o.import_as_skeletal = False
        o.mesh_type_to_import = unreal.FBXImportType.FBXIT_STATIC_MESH
        o.static_mesh_import_data.combine_meshes = True; o.static_mesh_import_data.auto_generate_collision = False
        sg = import_file(os.path.join(sdir, fn), DST + '/Hana', nm, o)
        bs = sg.get_editor_property('body_setup')
        if bs: bs.set_editor_property('collision_trace_flag', unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
        EAL.save_loaded_asset(sg); nstrip += 1
    REPORT['bases_removed_meshes'] = nstrip
    for k in (1, 2, 3):
        sm = import_mesh(os.path.join(PROJ, 'BlenderSource/Nature2/export/HN_Rock%d.fbx' % k), 'SM_Map1_RiverRock%d' % k, True)
        for i in range(len(sm.get_editor_property('static_materials'))):
            sm.set_material(i, MAT['rock'])
        EAL.save_loaded_asset(sm); MESH['rock%d' % k] = sm

def tf(x, y, z, yaw, s, sz=None):
    return unreal.Transform(location=unreal.Vector(x * M, y * M, z * M), rotation=unreal.Rotator(roll=0, pitch=0, yaw=yaw),
                            scale=unreal.Vector(s, s, s if sz is None else sz))

# ---- HLSL nen dat lay tu MeadowTest v18 (mat_ground_grass + GRASS_COLOR + DIRT ramp); SUN = mat troi Map1 ----
_GS = 'normalize(float3(0.426,0.609,0.669))'
_GF = 'normalize(float3(0.4415,-0.7647,0.4690))'
GROUND_HLSL = """
float3 N = normalize(VN);
float dS = dot(N, %(sun)s); float dF = dot(N, %(fill)s);
float LN = 3.6 * max(dS, 0) + 0.85 * max(dF, 0);
float LM = 3.6 * max(-dS, 0) + 0.85 * max(-dF, 0);
float hl = saturate((LN - LM) * 0.5 + 0.5);
float2 np = W.xy / 100.0 * 0.5;
float nz = 0; float amp = 0.5; float tot = 0;
[unroll] for (int o = 0; o < 3; o++) {
  float2 i0 = floor(np); float2 f0 = frac(np); f0 = f0 * f0 * (3 - 2 * f0);
  float a = frac(sin(dot(i0, float2(127.1, 311.7))) * 43758.5453);
  float b = frac(sin(dot(i0 + float2(1, 0), float2(127.1, 311.7))) * 43758.5453);
  float c = frac(sin(dot(i0 + float2(0, 1), float2(127.1, 311.7))) * 43758.5453);
  float d = frac(sin(dot(i0 + float2(1, 1), float2(127.1, 311.7))) * 43758.5453);
  nz += amp * lerp(lerp(a, b, f0.x), lerp(c, d, f0.x), f0.y); tot += amp; amp *= 0.5; np *= 2.0;
}
nz /= tot;
float gnr = saturate(nz / 0.614);
float gl = hl * lerp(1.0, gnr, 0.34);
float3 gcol;
{
  float RP[5] = {0.000,0.350,0.600,0.800,1.000};
  float3 RC[5] = {float3(0.013,0.091,0.021),float3(0.038,0.205,0.026),float3(0.141,0.429,0.038),float3(0.305,0.611,0.061),float3(0.486,0.753,0.115)};
  gcol = RC[0];
  [unroll] for (int k = 0; k < 4; k++) { float tt = saturate((gl - RP[k]) / max(RP[k+1] - RP[k], 1e-4)); tt = tt * tt * (3 - 2 * tt); gcol = (gl > RP[k]) ? lerp(RC[k], RC[k+1], tt) : gcol; }
}
gcol = gcol * 1.04 + float3(0.016, 0.020, 0.010);
float pt = sin(W.x * 0.0011 + sin(W.y * 0.0009) * 2.0) * sin(W.y * 0.0013 - sin(W.x * 0.0007) * 1.6);
float pt2 = sin((W.x + W.y) * 0.0023 + 1.3) * 0.5 + 0.5;
float patch = saturate(pt * 0.5 + 0.5) * 0.75 + pt2 * 0.25;
gcol *= float3(0.56, 0.62, 0.40);
gcol = lerp(gcol * float3(0.50, 0.66, 0.50), gcol * float3(1.06, 1.0, 0.86), smoothstep(0.30, 0.70, patch));
float3 g = gcol * 0.72;
float l = saturate(saturate(dot(N, %(sun)s)) + 0.236 * saturate(dot(N, %(fill)s)));
float3 dc;
{
  float RP[3] = {0.0, 0.5, 1.0};
  float3 RC[3] = {float3(0.10,0.07,0.07), float3(0.42,0.27,0.13), float3(0.80,0.62,0.36)};
  dc = RC[0];
  [unroll] for (int k = 0; k < 2; k++) { float tt = saturate((l - RP[k]) / max(RP[k+1] - RP[k], 1e-4)); tt = tt * tt * (3 - 2 * tt); dc = (l > RP[k]) ? lerp(RC[k], RC[k+1], tt) : dc; }
}
float edge = (sin(W.x*0.016) * sin(W.y*0.019) + sin(W.x*0.041 + W.y*0.033) * 0.5) * 0.15;
float fine = (sin(W.x*0.17 + sin(W.y*0.13)*2.0) * sin(W.y*0.19 - sin(W.x*0.11)*2.0)) * 0.12
           + (sin(W.x*0.47 + W.y*0.31) * sin(W.y*0.53 - W.x*0.29)) * 0.06;
float pm = SR + edge + fine;
float tdirt = smoothstep(0.34, 0.74, pm);
float tuft = smoothstep(0.55, 0.95, sin(W.x*0.23 + sin(W.y*0.21)*3.0) * sin(W.y*0.27 + sin(W.x*0.17)*3.0) * 0.5 + 0.5) * (1 - smoothstep(0.55, 0.95, pm))
           + smoothstep(0.7, 0.95, sin(W.x*0.31 + sin(W.y*0.29)*2.0) * 0.5 + 0.5) * smoothstep(0.80, 0.86, SR) * (1 - smoothstep(0.93, 0.99, SR)) * 0.6;   // co lam tam dai giua 2 vet
float3 gEdge = g * lerp(1.0, 0.78, smoothstep(0.18, 0.40, pm) * (1 - tdirt));
float gr1 = frac(sin(dot(floor(W.xy / 3.0), float2(12.99, 78.23))) * 43758.5);
float gr2 = sin(W.x * 0.9 + sin(W.y * 0.7) * 2.0) * sin(W.y * 1.1 - sin(W.x * 0.8) * 2.0);
float blot = sin(W.x * 0.021 + sin(W.y * 0.017) * 2.0) * sin(W.y * 0.025 + sin(W.x * 0.019) * 2.0);
// LOI MON (nguoi dung): 2 vet mon doc duong (dai dong muc cua mat na duong) + giua duong nen chat, min hon
float rut = (smoothstep(0.58, 0.66, SR) * (1 - smoothstep(0.72, 0.80, SR))) * (0.75 + 0.25 * sin(W.x * 0.05 + W.y * 0.043));
float packed = smoothstep(0.80, 0.97, SR);
float3 dirt = dc * float3(1.06, 0.92, 0.78);
dirt *= 1 + blot * 0.10 + gr2 * 0.05 + (gr1 - 0.5) * 0.08;
dirt *= 1 - rut * 0.38;                                   // vet mon sam, lun
dirt = lerp(dirt, dirt * float3(0.86, 0.84, 0.82) + 0.02, packed * 0.6);   // dat nen chat giua duong
dirt = lerp(dirt, dirt * 1.12, smoothstep(0.66, 0.72, SR) * (1 - smoothstep(0.74, 0.80, SR)) * 0.5); // mep vet mon sang (dat bi day len)
dirt = lerp(dirt, float3(0.62, 0.55, 0.46), smoothstep(0.93, 0.99, gr1) * 0.5);
float3 outc = lerp(gEdge, dirt, saturate(tdirt - tuft * 0.55));
float md = saturate((length(W - CP) - 5000.0) / 20000.0);   // xa bot trang (nguoi dung)
return lerp(outc, float3(0.58, 0.72, 0.84), md * md * 0.22);
""" % dict(sun=_GS, fill=_GF)

# ------------------------------------------------------------------ cay Nature3 (nguoi dung them): material la + vo
TREE_HLSL = """
// tan cay kieu anime: phap tuyen hinh cau quanh tam tan -> sang toi mem tren ca khoi la
float3 N = normalize(W - (OP + float3(0, 0, H)));
float dS = dot(N, normalize(float3(0.426,0.609,0.669)));
float hl = saturate(dS * 0.5 + 0.5);
float3 c = C * lerp(0.50, 1.10, hl * hl);
float rv = frac(PR * 5.3) * 2 - 1;
c *= 1 + rv * 0.08;
float md = saturate((length(W - CP) - 6000.0) / 20000.0);
return lerp(c, float3(0.58, 0.72, 0.84), md * md * 0.25);
"""
TREE_WIND = """
float h = saturate((W.z - OP.z) / max(H * 1.6, 100.0));
float s = sin(T * 1.1 + OP.x * 0.003 + OP.y * 0.002) * 0.6 + sin(T * 2.3 + W.x * 0.01) * 0.4;
return float3(0.7, 0.5, 0) * s * h * h * 9.0;
"""
TREES = {}
@step('tree_materials')
def _():
    # BAN CHINH tren Drive (asset drameworld/HanaNature3_Assets_2026-11-27/01_Cay_Trees, than moi) - KHONG dung _DuPhong / ban cu
    N3T = os.path.join(PROJ, 'Assets/Nature3_Drive/01_Cay_Trees')
    rep = json.load(open(os.path.join(PROJ, 'Assets/Nature3/91_BaoCao_Reports/nature3_report.json')))['assets']
    def cust(m, code, ins, outt=unreal.CustomMaterialOutputType.CMOT_FLOAT3):
        n = node(m, unreal.MaterialExpressionCustom); n.set_editor_property('code', code); n.set_editor_property('output_type', outt)
        arr = []
        for nm in ins:
            ci = unreal.CustomInput(); ci.set_editor_property('input_name', nm); arr.append(ci)
        n.set_editor_property('inputs', arr)
        for nm, (src, pin) in ins.items(): con(src, pin, n, nm)
        return n
    def lutimp(fp, name):
        tx = import_file(fp, WD + '/Trees', name)
        tx.set_editor_property('compression_settings', unreal.TextureCompressionSettings.TC_EDITOR_ICON)
        tx.set_editor_property('mip_gen_settings', unreal.TextureMipGenSettings.TMGS_NO_MIPMAPS)
        tx.set_editor_property('address_x', unreal.TextureAddress.TA_CLAMP); tx.set_editor_property('address_y', unreal.TextureAddress.TA_CLAMP)
        tx.set_editor_property('lod_group', unreal.TextureGroup.TEXTUREGROUP_UI); EAL.save_loaded_asset(tx); return tx
    # la: masked, 2 mat, LUT theo do sang net co, tan cau, gio
    ml = new_material('M_Map1_TreeLeaf', WD)
    ml.set_editor_property('blend_mode', unreal.BlendMode.BLEND_MASKED); ml.set_editor_property('two_sided', True)
    ml.set_editor_property('opacity_mask_clip_value', 0.4); ml.set_editor_property('used_with_instanced_static_meshes', True)
    try: ml.set_editor_property('dither_opacity_mask', True)
    except Exception: pass
    lt = node(ml, unreal.MaterialExpressionTextureSampleParameter2D); lt.set_editor_property('parameter_name', 'LeafTex')
    leaf0 = import_file(os.path.join(N3T, 'ForestCanopy/Textures/T_N3_Leaf_ForestCanopy.png'), WD + '/Trees', 'T_N3_Leaf_ForestCanopy')
    leaf0.set_editor_property('srgb', True); EAL.save_loaded_asset(leaf0)
    lt.set_editor_property('texture', leaf0)
    lt.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)   # sRGB ca 2 phia (Linear + DefaultTexture -> loi)
    ll = node(ml, unreal.MaterialExpressionTextureSampleParameter2D); ll.set_editor_property('parameter_name', 'LeafLUT')
    con(app2(ml, mask(ml, lt, True, False), k1(ml, .5)), '', ll, 'UVs')
    hp = node(ml, unreal.MaterialExpressionScalarParameter); hp.set_editor_property('parameter_name', 'CanopyZ'); hp.set_editor_property('default_value', 400.0)
    wpl = node(ml, unreal.MaterialExpressionWorldPosition); opl = node(ml, unreal.MaterialExpressionObjectPositionWS)
    # (node Custom lam rot dau vao vi tri goc cay khi luu -> loi bien dich; dung node thuong)
    vnl = node(ml, unreal.MaterialExpressionVertexNormalWS)
    sund = k3(ml, unreal.LinearColor(0.426, 0.609, 0.669, 1))
    hl = sat5(ml, add(ml, mul(ml, op(ml, unreal.MaterialExpressionDotProduct, vnl, sund), k1(ml, .5)), k1(ml, .5)))
    lc = mul(ml, mask(ml, ll, True, True, True), lerp(ml, k1(ml, .55), k1(ml, 1.1), hl))
    lc = mul(ml, lc, add(ml, k1(ml, .92), mul(ml, node(ml, unreal.MaterialExpressionPerInstanceRandom), k1(ml, .16))))
    out(ml, lc, P.MP_BASE_COLOR); out(ml, mul(ml, lc, k1(ml, .30)), P.MP_EMISSIVE_COLOR)
    out(ml, lt, P.MP_OPACITY_MASK, 'A'); out(ml, k1(ml, 1.0), P.MP_ROUGHNESS); out(ml, k1(ml, 0.0), P.MP_SPECULAR)
    MEL.recompile_material(ml); EAL.save_loaded_asset(ml)
    # vo: texture vo RIENG tung loai (than moi tren Drive, da co mau)
    mb = new_material('M_Map1_TreeBark', WD); mb.set_editor_property('used_with_instanced_static_meshes', True)
    bl = node(mb, unreal.MaterialExpressionTextureSampleParameter2D); bl.set_editor_property('parameter_name', 'BarkTex')
    bl.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)
    out(mb, bl, P.MP_BASE_COLOR, 'RGB'); out(mb, mul(mb, bl, k1(mb, .25), 'RGB'), P.MP_EMISSIVE_COLOR); out(mb, k1(mb, .9), P.MP_ROUGHNESS)
    MEL.recompile_material(mb); EAL.save_loaded_asset(mb)
    for sp in ('ForestCanopy', 'PineCedar', 'Sakura', 'Ginkgo', 'MapleBrush', 'MapleClean', 'Willow', 'Bamboo'):
        d = os.path.join(N3T, sp)
        fbx = os.path.join(d, 'Mesh_FBX/SM_N3_Tree_%s.fbx' % sp)
        if not os.path.exists(fbx):
            continue
        leaf = import_file(os.path.join(d, 'Textures/T_N3_Leaf_%s.png' % sp), WD + '/Trees', 'T_N3_Leaf_%s' % sp)
        leaf.set_editor_property('srgb', True); EAL.save_loaded_asset(leaf)
        lutl = lutimp(os.path.join(d, 'Textures/LUT/T_N3_LUT_Leaf_%s.png' % sp), 'T_N3_LUT_Leaf_%s' % sp)
        bark = import_file(os.path.join(d, 'Textures/T_N3_Bark_%s.png' % sp), WD + '/Trees', 'T_N3_Bark_%s' % sp)   # sRGB mac dinh
        mis = []
        for nm, parent in (('MI_Map1_Leaf_%s' % sp, ml), ('MI_Map1_Bark_%s' % sp, mb)):
            p = WD + '/Trees/' + nm
            mi = unreal.load_asset(p) if EAL.does_asset_exist(p) else \
                TOOLS.create_asset(nm, WD + '/Trees', unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
            MEL.set_material_instance_parent(mi, parent); mis.append(mi)
        sz = rep.get('SM_N3_Tree_%s' % sp, {}).get('size_m', [5, 5, 7])
        MEL.set_material_instance_texture_parameter_value(mis[0], 'LeafTex', leaf)
        MEL.set_material_instance_texture_parameter_value(mis[0], 'LeafLUT', lutl)
        MEL.set_material_instance_scalar_parameter_value(mis[0], 'CanopyZ', sz[2] * 100 * .62)
        MEL.set_material_instance_texture_parameter_value(mis[1], 'BarkTex', bark)
        for mi in mis: EAL.save_loaded_asset(mi)
        sm = import_mesh(fbx, 'SM_N3_Tree_%s' % sp, False)
        slots = [str(sl.get_editor_property('material_slot_name')) for sl in sm.get_editor_property('static_materials')]
        for i, sn in enumerate(slots):
            sm.set_material(i, mis[0] if 'Leaf' in sn else mis[1])
        if len(slots) == 2 and not any('Leaf' in sn for sn in slots):
            sm.set_material(0, mis[1]); sm.set_material(1, mis[0])
        EAL.save_loaded_asset(sm); TREES[sp] = sm
    REPORT['tree_species'] = len(TREES)

LM = {}
@step('landscape_material')
def _():
    lm = new_material('M_Map1_Landscape', ART)            # ghi de material Landscape dang dung (doi asset moi khong cap nhat component)
    splat = unreal.load_asset(ART + '/T_Map1_Splat')
    wp = node(lm, unreal.MaterialExpressionWorldPosition); wxy = mask(lm, wp, True, True)
    uv = add(lm, mul(lm, wxy, k2(lm, 1.0 / 50400, -1.0 / 50400)), k2(lm, .5, .5))
    t = node(lm, unreal.MaterialExpressionTextureSample); t.set_editor_property('texture', splat)
    t.set_editor_property('sampler_type', unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR); con(uv, '', t, 'UVs')
    zz = one(lm, unreal.MaterialExpressionSaturate, mul(lm, mask(lm, wp, False, False, True), k1(lm, 1.0 / 6000)))
    nt = tex(lm, T['noise'], mul(lm, wxy, k2(lm, 1 / 4200., 1 / 4200.)))
    # NEN CUA MAP NHA (MeadowTest v18 mat_ground_grass): cung cong thuc mau co (Half-Lambert -> dai 5 mau, noise, mang 4-8 m)
    # + dat nau cam ham co van (hat, mang, ranh, soi) + ranh dat-co vo vun (nhieu 2 tang) + tum co lam tam tren duong.
    # Mat na dat = kenh R cua splat Map1 (map nha dung vertex color R).
    gnd = node(lm, unreal.MaterialExpressionCustom)
    gnd.set_editor_property('code', GROUND_HLSL)
    gnd.set_editor_property('output_type', unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    gin = []
    for nm in ('W', 'VN', 'CP', 'SR'):
        ci = unreal.CustomInput(); ci.set_editor_property('input_name', nm); gin.append(ci)
    gnd.set_editor_property('inputs', gin)
    con(wp, '', gnd, 'W'); con(node(lm, unreal.MaterialExpressionVertexNormalWS), '', gnd, 'VN')
    con(node(lm, unreal.MaterialExpressionCameraPositionWS), '', gnd, 'CP'); con(mask(lm, t, True, False), '', gnd, 'SR')
    l1 = gnd
    l2 = lerp(lm, l1, k3(lm, '#BFA27A'), t, 'G')       # da lat am (truoc #988C7A trong nhu xi mang)
    l3 = lerp(lm, l2, k3(lm, '#B09A78'), t, 'B')       # vach da: dat am sang (truoc #72685F -> suon doc bi den)
    sand = one(lm, unreal.MaterialExpressionOneMinus, t, 'A')
    l4 = lerp(lm, l3, k3(lm, '#B89A6E'), mul(lm, sand, k1(lm, .85)))   # bo suoi: dat am (truoc #CDB383 trang nhu cat)
    out(lm, l4, P.MP_BASE_COLOR)
    lift = add(lm, k1(lm, .34), mul(lm, t, k1(lm, .20), 'B'))          # map nha: tu sang 0.55 x 0.62; vach da them sang
    out(lm, mul(lm, l4, lift), P.MP_EMISSIVE_COLOR)   # co 0.08 (truoc 0.30 -> bong bi bac)
    out(lm, k1(lm, .92), P.MP_ROUGHNESS); out(lm, k1(lm, .15), P.MP_SPECULAR)
    MEL.recompile_material(lm); EAL.save_loaded_asset(lm); LM['m'] = lm

@step('n3_params')
def _():
    # co / hoa / lua mi Nature3: lop sang nen thap (het bac), co xanh nang am
    n = 0
    for p in EAL.list_assets(ND, recursive=False, include_folder=False):
        mi = unreal.load_asset(p.split('.')[0])
        if isinstance(mi, unreal.MaterialInstanceConstant):
            MEL.set_material_instance_scalar_parameter_value(mi, 'Ambient', 0.26)   # map nha 0.34 -> dam hon
            if '_Wheat_' in mi.get_name():
                MEL.set_material_instance_scalar_parameter_value(mi, 'PatchLo', 0.55)   # lua: dam toi Ghibli ro hon (LUT vang lan mat)
            if '_Grass_' in mi.get_name():
                MEL.set_material_instance_vector_parameter_value(mi, 'Tint', unreal.LinearColor(.90, .93, .74, 1))
                # Tiny Delivery: ngon o liu nang vang, goc xanh reu dam (dam hon, khong neon)
                MEL.set_material_instance_scalar_parameter_value(mi, 'TDMix', 1.0)
                MEL.set_material_instance_vector_parameter_value(mi, 'BaseCol', hexcol('#007059'))
                MEL.set_material_instance_vector_parameter_value(mi, 'TipCol', hexcol('#8AC200'))
                MEL.set_material_instance_vector_parameter_value(mi, 'TipCol2', hexcol('#9BC81E'))
            EAL.save_loaded_asset(mi); n += 1
    REPORT['n3_ambient'] = n

# PHAN 2 - MAP: mo lai Map1, chi dung / gan actor
levels.load_level(MAP_PATH)
_W2 = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
def land_z(xc, yc):
    # cao do LANDSCAPE tai x, y (cm): do lai, bo qua actor trung truoc (mat nuoc, cau, da...) toi da 6 lan
    ign = []
    for _ in range(6):
        hit = unreal.SystemLibrary.line_trace_single_for_objects(_W2, unreal.Vector(xc, yc, 30000), unreal.Vector(xc, yc, -30000),
            [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1], True, ign, unreal.DrawDebugTrace.NONE, True)
        if not hit:
            return None
        tt = hit.to_tuple()
        hz = [v.z for v in tt if isinstance(v, unreal.Vector) and abs(v.x - xc) < 1 and abs(v.y - yc) < 1]
        ha = [v for v in tt if isinstance(v, unreal.Actor)]
        if not ha or ha[0].get_class().get_name().startswith('Landscape'):
            return hz[0] if hz else None
        ign.append(ha[0])
    return None
old = [a for a in actors.get_all_level_actors() if TAG in [str(t) for t in a.tags]]
for a in old:
    actors.destroy_actor(a)
log('map_pass removed_old', len(old))

@step('water_assign')
def _():
    n = 0
    for a in actors.get_all_level_actors():
        if a.get_actor_label().startswith('SM_Map1_Water'):
            a.static_mesh_component.set_material(0, MAT['water']); n += 1
            a.static_mesh_component.set_editor_property('translucency_sort_priority', -1)   # vong gon / la troi ve sau mat nuoc
            tg = [str(x) for x in a.tags]
            if 'HanaWater' not in tg:                                                  # C++ tim mat nuoc theo tag nay
                a.tags = [unreal.Name(x) for x in tg + ['HanaWater']]
    REPORT['water_actors'] = n

@step('rocks_rings')
def _():
    rings = []
    for i, (x, y, z, yaw, s, _k) in enumerate(W['rocks']):
        sm = MESH['rock%d' % (i % 3 + 1)]; bb = sm.get_bounding_box()
        foot = max(bb.max.x - bb.min.x, bb.max.y - bb.min.y) / M
        sc = s * 1.1 / max(foot, .05)
        hgt = (bb.max.z - bb.min.z) / M * sc
        # da cam xuong tan DAY song (truoc lo lung 40-107 cm tren day), dinh nho khoi mat nuoc ~35 % chieu cao
        bed = land_z(x * M, y * M)
        bed = (bed / M - .1) if bed is not None else WZ - .6 * hgt
        top = WZ + .35 * hgt * .8
        mh = (bb.max.z - bb.min.z) / M
        sz = max(top - bed, .2) / max(mh, .01)
        a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * M, y * M, (bed - bb.min.z / M * sz) * M),
                                          unreal.Rotator(roll=0, pitch=0, yaw=yaw))
        a.static_mesh_component.set_static_mesh(sm); a.set_actor_scale3d(unreal.Vector(sc, sc, sz))
        a.set_actor_label('River_Rock%02d' % i); a.tags = [TAG]; a.set_folder_path('Map1/Water')
        rings.append(tf(x, y, WZ + .02, random.uniform(0, 360), s * 1.1 * 2.3))
    LIB.spawn_instanced_mesh_actor(MESH['ring'], rings, 'River_RockRings_HISM', TAG, 6000, 9000, False, False)
    # la tinh cu bo: vat troi gio ve trong material nuoc (T_Map1_Debris), troi theo dong
    REPORT['rocks'] = len(W['rocks']); REPORT['leaves'] = 0

@step('bank_plants')
def _():
    groups = {}
    for x, y, z, yaw, s, k in W['bank']:
        if k.startswith('Flower') and random.random() > .25:      # bot hoa ven bo (qua nhieu)
            continue
        groups.setdefault(k, []).append((x, y, z, yaw, s))
    n = 0
    for k, pts in groups.items():
        meadow = False                                           # giu co Nature3 (shader kieu map nha dung chung M_N3_Card)
        sm = unreal.load_asset('/Game/DrameWorld/MeadowTest_v18/Meshes/DWM_Grass2') if meadow else unreal.load_asset('%s/Mesh/SM_N3_%s' % (ND, k))
        if not sm:
            log('NO_MESH', k); continue
        if meadow:
            tfs = [tf(x, y, z - .02, random.uniform(0, 360), random.uniform(.7, 1.0)) for x, y, z, yaw, s in pts]
        else:
            tfs = [tf(x, y, z - .02, 0.0, s * .6, s * .6 * random.uniform(.95, 1.25)) for x, y, z, yaw, s in pts]   # yaw 0: M_N3_Card xoay ve camera
        a = LIB.spawn_instanced_mesh_actor(sm, tfs, 'River_Bank_%s_HISM' % k, TAG, 4500, 6500, False, False)
        if a: a.set_folder_path('Map1/Water')
        n += len(tfs)
    bush = unreal.load_asset(DST + '/SH/SH_bushes')
    if bush:
        tfs = [tf(x, y, z - .1, yaw, s * .7) for x, y, z, yaw, s, _k in W['bush']]   # bui bo nho lai (truoc x1.1 qua to)
        a = LIB.spawn_instanced_mesh_actor(bush, tfs, 'River_Bank_Bushes_HISM', TAG, 9000, 13000, True, False)
        if a: a.set_folder_path('Map1/Water')
        n += len(tfs)
    REPORT['bank_instances'] = n

_GSM = []
def foot_grass(x, y, g0, sk, label, n=14, dense=True):
    # co Nature3 (4 loai x n cay) quanh chan vat (x, y cm; g0 = mat dat cm). dense: don sat chan r = .18 + rand^1.5 * .9 m
    if not _GSM:
        _GSM.extend(m for m in (unreal.load_asset('%s/Mesh/SM_N3_Grass_%s' % (ND, k)) for k in ('03', '05', '06', '07')) if m)
    tot = 0
    for gi, gm in enumerate(_GSM):
        bbz = gm.get_bounding_box().min.z
        tfs = []
        for _ in range(n):
            ang = random.uniform(0, 6.283); s2 = random.uniform(1.6, 2.6)
            r = (.18 + random.random() ** 1.5 * .9) * sk if dense else random.uniform(.3, 1.4) * sk
            tfs.append(unreal.Transform(location=unreal.Vector(x + math.cos(ang) * r * M, y + math.sin(ang) * r * M, g0 - .03 * M - bbz * s2),
                                        rotation=unreal.Rotator(roll=0, pitch=random.uniform(-5, 5), yaw=0.0), scale=unreal.Vector(s2, s2, s2)))
        a = LIB.spawn_instanced_mesh_actor(gm, tfs, '%s_%d' % (label, gi), TAG, 6000, 8500, False, False)
        if a: a.set_folder_path('Map1/FootGrass')
        tot += len(tfs)
    return tot

# ------------------------------------------------------------------ mau: landscape moi + suong + hau ky
@step('fix_placement')
def _():
    # sua asset dat sai (nguoi dung bao): ghe / gieng bi chon -> nang len mat dat; be leo + ban cong lo lung quanh coi xay -> an
    world2 = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    def gz(x, y, a):
        hit = unreal.SystemLibrary.line_trace_single_for_objects(world2, unreal.Vector(x, y, 30000), unreal.Vector(x, y, -30000),
            [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1], True, [a], unreal.DrawDebugTrace.NONE, True)
        if hit:
            for v in hit.to_tuple():
                if isinstance(v, unreal.Vector) and abs(v.x - x) < 1 and abs(v.y - y) < 1:
                    return v.z
        return None
    raised, hidden = [], 0
    for a in actors.get_all_level_actors():
        lab = a.get_actor_label()
        if lab in ('Plaza_Bench3', 'FishingDock_3_Bench', 'Well_PlazaMoss'):
            o, e = a.get_actor_bounds(False)
            g = gz(o.x, o.y, a)
            if g is not None and abs((o.z - e.z) - g) > 15:
                l = a.get_actor_location(); a.set_actor_location(unreal.Vector(l.x, l.y, l.z + (g - (o.z - e.z)) - 2), False, False)
                raised.append(lab)
        if lab.startswith('Windmill_ClimbPlatform') or lab.startswith('Windmill_AtticBalcony') or \
           lab in ('Field_Fence010', 'Field_Fence011', 'Field_Fence012', 'Field_Fence013', 'Field_Fence014', 'Field_Fence015', 'Field_Fence084'):
            c = a.get_component_by_class(unreal.StaticMeshComponent)
            if c:
                c.set_visibility(False); c.set_collision_profile_name('NoCollision')
            a.set_actor_hidden_in_game(True); hidden += 1
    REPORT['raised'] = raised; REPORT['hidden_windmill_platforms'] = hidden
    # co moc quanh go dat chan bien chi duong / cot den / dong rom (nguoi dung: co bao quanh, sat chan)
    ns = 0
    for a in actors.get_all_level_actors():
        c = a.get_component_by_class(unreal.StaticMeshComponent)
        if not (c and c.static_mesh and c.static_mesh.get_name() in ('SM_Signpost_Hana', 'SM_LampPost_Hana', 'SM_Haystack_Hana') and c.is_visible()):
            continue
        l = a.get_actor_location(); sk = a.get_actor_scale3d().x
        g0 = land_z(l.x, l.y)
        g0 = l.z if g0 is None else g0
        dense = c.static_mesh.get_name() != 'SM_Haystack_Hana'               # dong rom to: giu vanh rong nhu cu
        ns += foot_grass(l.x, l.y, g0, sk, 'Signpost_Grass_%s' % a.get_actor_label(), 14 if dense else 8, dense)
    REPORT['signpost_grass'] = ns

SIGNS = []                                               # bien CAM CAU CA (m) -> tree_scatter khong trong cay de len
@step('pond_life')
def _():
    # theo anh mau nguoi dung: la sen + hoa sen tren ho / mep song, cot go duoi nuoc (chim boi ca dau), co nen ngau nhien doc bo
    rnd = random.Random(1201)
    LCX, LCY, LRX, LRY = 137.0, -111.0, 27.0, 19.0
    terr = json.load(open(os.path.join(GEN, 'map1_terrain.json')))
    RIV = [(p[0], p[1], p[2]) for p in terr['river']]
    def water_ok(x, y, need=.25):
        g = land_z(x * M, y * M)
        return g is not None and g < (WZ - need) * M
    def put(sm, pts, label, cull=(7000, 10000)):
        if sm and pts:
            a = LIB.spawn_instanced_mesh_actor(sm, pts, label, TAG, cull[0], cull[1], False, False)
            if a: a.set_folder_path('Map1/PondLife')
            return a
    pads, lotus = [], []
    for c in range(22):
        for _ in range(20):
            ang = rnd.uniform(0, 6.283); e = rnd.uniform(.45, .9)
            cx, cy = LCX + math.cos(ang) * LRX * e, LCY + math.sin(ang) * LRY * e
            if water_ok(cx, cy): break
        for _ in range(rnd.randint(4, 9)):
            a2 = rnd.uniform(0, 6.283); r = math.sqrt(rnd.random()) * 1.6
            pads.append(tf(cx + math.cos(a2) * r, cy + math.sin(a2) * r, WZ + .012, rnd.uniform(0, 360), rnd.uniform(.75, 1.35)))
        if rnd.random() < .35:
            for _ in range(rnd.randint(1, 2)):
                a2 = rnd.uniform(0, 6.283); r = rnd.uniform(.2, 1.2)
                lotus.append(tf(cx + math.cos(a2) * r, cy + math.sin(a2) * r, WZ + .015, rnd.uniform(0, 360), rnd.uniform(.9, 1.25)))
    for i in range(0, len(RIV), 3):                      # cum la sen sat bo song (nguoi dung: them o song)
        if rnd.random() > .7: continue
        x, y, hw = RIV[i]
        j = min(i + 1, len(RIV) - 1); dx, dy = RIV[j][0] - x, RIV[j][1] - y; ln = math.hypot(dx, dy) or 1
        sx, sy = -dy / ln, dx / ln; side = rnd.choice((-1, 1))
        cx, cy = x + sx * side * hw * .7, y + sy * side * hw * .7
        for _ in range(rnd.randint(3, 7)):
            pads.append(tf(cx + rnd.uniform(-.9, .9), cy + rnd.uniform(-.9, .9), WZ + .012, rnd.uniform(0, 360), rnd.uniform(.7, 1.15)))
        if rnd.random() < .4:
            lotus.append(tf(cx + rnd.uniform(-.5, .5), cy + rnd.uniform(-.5, .5), WZ + .015, rnd.uniform(0, 360), rnd.uniform(.85, 1.2)))
    put(MESH.get('SM_Map1_LilyPad'), pads, 'Pond_LilyPads_HISM')
    put(MESH.get('SM_Map1_Lotus'), lotus, 'Pond_Lotus_HISM')
    # cot go (StaticMeshActor + tag HanaPerch cho chim boi ca)
    posts = []
    for _ in range(10):
        for _t in range(25):
            ang = rnd.uniform(0, 6.283); e = rnd.uniform(.72, .95)
            px, py = LCX + math.cos(ang) * LRX * e, LCY + math.sin(ang) * LRY * e
            if water_ok(px, py, .15): posts.append((px, py)); break
    for _ in range(14):
        i = rnd.randrange(4, len(RIV) - 4); x, y, hw = RIV[i]
        dx, dy = RIV[i + 1][0] - x, RIV[i + 1][1] - y; ln = math.hypot(dx, dy) or 1
        side = rnd.choice((-1, 1)); posts.append((x - dy / ln * side * hw * .78, y + dx / ln * side * hw * .78))
    # vat can tranh (m): cau (cot / co nen khong moc giua gam cau), ben cau (bien CAM CAU CA khong dung canh ben)
    def boxes(key):
        bx = []
        for a in actors.get_all_level_actors():
            if key in a.get_actor_label().lower() and TAG not in [str(t) for t in a.tags]:
                o, e = a.get_actor_bounds(False)
                if max(e.x, e.y) > 50: bx.append((o.x / M, o.y / M, max(e.x, e.y) / M))
        return bx
    BRIDGE, DOCK = boxes('bridge'), boxes('dock')
    def near(bx, x, y, pad): return any(math.hypot(x - ox, y - oy) < r + pad for ox, oy, r in bx)
    def rpt(i, off):                                     # diem lech `off` (m, + = ben trai) so voi tim song tai RIV[i]
        x, y, hw = RIV[i]; j = min(i + 1, len(RIV) - 1); dx, dy = RIV[j][0] - x, RIV[j][1] - y; ln = math.hypot(dx, dy) or 1
        return x - dy / ln * off, y + dx / ln * off, -dy / ln, dx / ln
    # GIUA song cung co cot (nguoi dung): ~6 cot lech 0-0.45 hw so voi tim, cach nhau >= 18 m
    mid = []
    for _t in range(300):
        if len(mid) >= 6: break
        i = rnd.randrange(6, len(RIV) - 6); hw = RIV[i][2]
        px, py, _nx, _ny = rpt(i, rnd.uniform(-.45, .45) * hw)
        if near(BRIDGE, px, py, 6) or near(DOCK, px, py, 6) or any(math.hypot(px - qx, py - qy) < 18 for qx, qy in mid): continue
        if water_ok(px, py, .15): mid.append((px, py))
    posts += mid
    sm = MESH.get('SM_Map1_WaterPost')
    for k, (px, py) in enumerate(posts):
        if not sm: break
        # cot 2.6 m (local -1.4 .. +1.2): giu dinh ~1 m tren mat nuoc, keo dai Z cho chan cam xuong DAY (nuoc trong, khong de cot lo lung)
        top = WZ + 1.0 + rnd.uniform(-.15, .2)
        g = land_z(px * M, py * M); bot = (g / M - .15) if g is not None else top - 2.6
        sz = max(1.0, (top - bot) / 2.6)
        a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(px * M, py * M, (top - 1.2 * sz) * M),
                                          unreal.Rotator(roll=rnd.uniform(-4, 4), pitch=rnd.uniform(-4, 4), yaw=rnd.uniform(0, 360)))
        a.static_mesh_component.set_static_mesh(sm); a.set_actor_scale3d(unreal.Vector(1, 1, sz))
        a.set_actor_label('Pond_Post%02d' % k); a.tags = [unreal.Name(TAG), unreal.Name('HanaPerch')]; a.set_folder_path('Map1/PondLife')
    # co nen: quanh cot + khom ngau nhien doc bo song / mep ho + giua song / giua ho (nguoi dung)
    if CATT and MESH.get('cattail'):
        spots = [(px, py, 7, .12, .85) for px, py in posts]                # ~7 the sat chan moi cot
        for _ in range(90):
            i = rnd.randrange(0, len(RIV) - 1); hw = RIV[i][2]
            x, y, _nx, _ny = rpt(i, rnd.choice((-1, 1)) * hw * rnd.uniform(.85, 1.08))
            spots.append((x, y, rnd.randint(2, 6), .25, 1.3))
        for _ in range(30):
            ang = rnd.uniform(0, 6.283); e = rnd.uniform(.93, 1.08)
            spots.append((LCX + math.cos(ang) * LRX * e, LCY + math.sin(ang) * LRY * e, rnd.randint(2, 6), .25, 1.3))
        nmr = nml = 0
        for _t in range(200):                                              # ~25 khom giua song (lech +-0.6 hw)
            if nmr >= 25: break
            i = rnd.randrange(6, len(RIV) - 6); hw = RIV[i][2]
            x, y, _nx, _ny = rpt(i, rnd.uniform(-.6, .6) * hw)
            if near(BRIDGE, x, y, 4) or near(DOCK, x, y, 4) or not water_ok(x, y, .1): continue
            spots.append((x, y, rnd.randint(3, 6), .15, 1.0)); nmr += 1
        for _t in range(200):                                              # ~20 khom giua ho (e .35-.85)
            if nml >= 20: break
            ang = rnd.uniform(0, 6.283); e = rnd.uniform(.35, .85)
            x, y = LCX + math.cos(ang) * LRX * e, LCY + math.sin(ang) * LRY * e
            if near(DOCK, x, y, 4) or not water_ok(x, y, .1): continue
            spots.append((x, y, rnd.randint(3, 6), .15, 1.0)); nml += 1
        REPORT['cattail_mid_river'] = nmr; REPORT['cattail_mid_lake'] = nml
        per = [[] for _ in CATT]
        for sx, sy, n, r0, rr in spots:
            for _ in range(n):
                a2 = rnd.uniform(0, 6.283); r = rnd.uniform(r0, rr)
                x, y = sx + math.cos(a2) * r, sy + math.sin(a2) * r
                g = land_z(x * M, y * M); z = max((g / M) if g is not None else WZ, WZ - .6) - .05
                s = rnd.uniform(1.1, 1.9)
                per[rnd.randrange(len(CATT))].append(unreal.Transform(location=unreal.Vector(x * M, y * M, z * M),
                    rotation=unreal.Rotator(roll=0, pitch=rnd.uniform(-5, 5), yaw=0.0), scale=unreal.Vector(s, s, s * rnd.uniform(.9, 1.2))))
        nc = 0
        for vi, tfs in enumerate(per):
            a = put(MESH['cattail'], tfs, 'Pond_Cattail_%02d_HISM' % (vi + 1), (6000, 9000))
            if a:
                hc = a.get_component_by_class(unreal.HierarchicalInstancedStaticMeshComponent) or a.get_component_by_class(unreal.InstancedStaticMeshComponent)
                if hc: hc.set_material(0, CATT[vi])
            nc += len(tfs)
        REPORT['cattails'] = nc
    REPORT['lily_pads'] = len(pads); REPORT['lotus'] = len(lotus); REPORT['posts'] = len(posts); REPORT['posts_mid_river'] = len(mid)
    # bien CAM CAU CA (nguoi dung): 3 bo song + 2 bo ho, tren dat kho, mat bang song song huong ra nuoc, co day quanh chan
    sm = MESH.get('nofish')
    if not sm:
        REPORT['nofish_signs'] = 'NO_MESH'; return
    def top_is_land(x, y):                               # vat dau tien tu tren xuong la landscape (khong dung tren nha / cau / hang rao)
        hit = unreal.SystemLibrary.line_trace_single_for_objects(_W2, unreal.Vector(x * M, y * M, 30000), unreal.Vector(x * M, y * M, -30000),
            [unreal.ObjectTypeQuery.OBJECT_TYPE_QUERY1], True, [], unreal.DrawDebugTrace.NONE, True)
        ha = [v for v in hit.to_tuple() if isinstance(v, unreal.Actor)] if hit else []
        return bool(ha) and ha[0].get_class().get_name().startswith('Landscape')
    def bank_ok(x, y):
        g = land_z(x * M, y * M)
        if g is None or not ((WZ + .15) * M < g < (WZ + 3.0) * M): return None      # dat kho, khong tren vach cao
        zs = [land_z((x + ox) * M, (y + oy) * M) for ox, oy in ((.7, 0), (-.7, 0), (0, .7), (0, -.7))]
        if any(z is None for z in zs) or max(zs + [g]) - min(zs + [g]) > 45: return None   # doc qua
        if not all(top_is_land(x + ox, y + oy) for ox, oy in ((0, 0), (.8, 0), (-.8, 0), (0, .8), (0, -.8))): return None
        return g
    cand = []                                            # (x, y, huong ra nuoc dx, dy, 'river'|'lake')
    for i in range(8, len(RIV) - 8, 2):
        hw = RIV[i][2]
        for side in (-1, 1):
            for kk in (1.25, 1.45, 1.7):
                x, y, nx, ny = rpt(i, side * hw * kk); cand.append((x, y, -nx * side, -ny * side, 'river'))
    for k in range(72):
        ang = k * 6.283 / 72
        for e in (1.0, 1.06, 1.12, 1.25):
            x, y = LCX + math.cos(ang) * LRX * e, LCY + math.sin(ang) * LRY * e
            d = math.hypot(LCX - x, LCY - y) or 1; cand.append((x, y, (LCX - x) / d, (LCY - y) / d, 'lake'))
    rnd.shuffle(cand)
    want = {'river': 3, 'lake': 2}; signs = []
    for pas in (0, 1):                                   # vong 2: ben nao thieu cho thi bu sang ben kia (tong 5 bien)
        for x, y, dx, dy, kind in cand:
            if len(signs) >= 5: break
            if pas == 0 and want[kind] <= 0: continue
            if near(BRIDGE, x, y, 10) or near(DOCK, x, y, 20) or any(math.hypot(x - s[0], y - s[1]) < 45 for s in signs): continue
            if not any(water_ok(x + dx * t, y + dy * t, 0.0) for t in (1.0, 2.0, 3.0, 4.0)): continue      # sat mep nuoc (<= 4 m)
            g = bank_ok(x, y)
            if g is None: continue
            signs.append((x, y, g, dx, dy, kind)); want[kind] -= 1
    views = []
    for k, (x, y, g, dx, dy, kind) in enumerate(signs):
        yaw = math.degrees(math.atan2(dy, dx)) - 90.0 + rnd.uniform(-8, 8)    # truc Y cua mesh (phap tuyen mat bang) = huong ra nuoc
        s = rnd.uniform(1.0, 1.12)
        a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * M, y * M, g - 4.0),
                                          unreal.Rotator(roll=rnd.uniform(-2, 2), pitch=rnd.uniform(-2, 2), yaw=yaw))
        a.static_mesh_component.set_static_mesh(sm); a.set_actor_scale3d(unreal.Vector(s, s, s))
        a.set_actor_label('NoFishSign_%02d_%s' % (k, kind)); a.tags = [unreal.Name(TAG), unreal.Name('HanaNoFish')]; a.set_folder_path('Map1/NoFishSigns')
        foot_grass(x * M, y * M, g, s, 'NoFishSign_Grass_%02d' % k, 14, True)
        SIGNS.append((x, y))
        # anh kiem tra: dung tren bo, sau bien 6 m, nhin qua bien ra mat nuoc
        cx, cy = x - dx * 6.0, y - dy * 6.0; cg = land_z(cx * M, cy * M)
        cz = max(g, cg if cg is not None else g) / M + 2.2                     # bo doc len: camera khong chui vao dat
        views.append(('07_nofish_sign_%02d' % k, (cx, cy, cz), (x + dx * 2.0, y + dy * 2.0, g / M + 1.0), 60, None, 'day'))
    if mid:
        px, py = mid[0]
        views.append(('08_mid_river_post', (px + 7.0, py - 7.0, WZ + 4.0), (px, py, WZ + .4), 58, None, 'day'))
    REPORT['nofish_signs'] = [(round(x, 1), round(y, 1), kind) for x, y, _g, _dx, _dy, kind in signs]
    try:
        os.makedirs(os.path.join(PROJ, 'Saved/map1/stage5'), exist_ok=True)
        json.dump(views, open(os.path.join(PROJ, 'Saved/map1/stage5/extra_shots.json'), 'w'))   # ue_map1_capture.py chup them
    except Exception as ex:
        log('extra_shots', ex)

@step('tree_scatter')
def _():
    # cay (Nature3): xoay ngau nhien truc Z, co ngau nhien (nguoi dung); bo cay de len nha / cong trinh
    data = json.load(open(os.path.join(GEN, 'map1_scatter.json')))
    foot = []
    for a in actors.get_all_level_actors():
        if not isinstance(a, unreal.StaticMeshActor): continue
        ts = [str(x) for x in a.tags]
        if not any(t in ts for t in ('Map1S2', 'Map1S3', 'Map1S4')): continue
        c = a.static_mesh_component
        if not c or not c.is_visible(): continue
        o, e = a.get_actor_bounds(False)
        if max(e.x, e.y) > 120 and e.z > 60:
            foot.append((o.x - e.x - 300, o.y - e.y - 300, o.x + e.x + 300, o.y + e.y + 300))
    tot = 0
    for sp, sm in TREES.items():
        tfs = []
        for x, y, z, yaw, s in data.get('Tree_' + sp, []):
            X, Y = x * M, y * M
            if any(x0 < X < x1 and y0 < Y < y1 for x0, y0, x1, y1 in foot): continue
            if any(math.hypot(x - sx, y - sy) < 3.0 for sx, sy in SIGNS): continue
            g = land_z(X, Y)
            zz = (g if g is not None else z * M) - 15
            tfs.append(unreal.Transform(location=unreal.Vector(X, Y, zz), rotation=unreal.Rotator(roll=0, pitch=0, yaw=yaw),
                                        scale=unreal.Vector(s, s, s * random.uniform(.92, 1.1))))
        if tfs:
            a = LIB.spawn_instanced_mesh_actor(sm, tfs, 'Map1_Trees_%s_HISM' % sp, TAG, 22000, 30000, True, False)
            if a: a.set_folder_path('Map1/Trees')
            tot += len(tfs)
    REPORT['trees'] = tot

@step('map_bounds')
def _():
    # gioi han map (nguoi dung: tranh di ra ngoai map): 4 tuong vo hinh quanh ria, cao 60 m
    cube = unreal.load_asset('/Engine/BasicShapes/Cube')
    for k, (x, y, sx, sy) in enumerate(((245, 0, 2, 500), (-245, 0, 2, 500), (0, 245, 500, 2), (0, -245, 500, 2))):
        a = actors.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x * M, y * M, 20 * M))
        a.static_mesh_component.set_static_mesh(cube)
        a.set_actor_scale3d(unreal.Vector(sx, sy, 60))
        a.static_mesh_component.set_collision_profile_name('BlockAll')
        a.static_mesh_component.set_editor_property('cast_shadow', False)
        a.set_actor_hidden_in_game(True); a.static_mesh_component.set_visibility(False)
        a.set_actor_label('Map_Bound_%d' % k); a.tags = [unreal.Name(TAG)]; a.set_folder_path('Map1/Bounds')
    REPORT['map_bounds'] = 4

@step('landscape_assign')
def _():
    n = 0
    for a in actors.get_all_level_actors():
        if isinstance(a, unreal.LandscapeProxy) or a.get_class().get_name() in ('Landscape', 'LandscapeStreamingProxy'):
            a.set_editor_property('landscape_material', LM['m']); n += 1
    REPORT['landscape_actors'] = n

@step('grade')
def _():
    for a in actors.get_all_level_actors():
        fc = a.get_component_by_class(unreal.ExponentialHeightFogComponent)
        if fc:
            fc.set_editor_property('fog_density', 0.0009); fc.set_editor_property('fog_height_falloff', 0.2)   # it suong -> het bac
            fc.set_editor_property('start_distance', 12000.0)
            for pn in ('fog_inscattering_luminance', 'fog_inscattering_color'):
                try: fc.set_editor_property(pn, unreal.LinearColor(.30, .40, .48, 1)); break
                except Exception: pass
        sl = a.get_component_by_class(unreal.SkyLightComponent)
        if sl:
            sl.set_editor_property('intensity', 0.9)         # skylight phang lam bac -> giam (truoc 1.2)
        dl = a.get_component_by_class(unreal.DirectionalLightComponent)
        if dl:
            dl.set_editor_property('intensity', 6.0)      # nang ro, am
            dl.set_editor_property('light_color', unreal.Color(255, 236, 205, 255))
        if isinstance(a, unreal.PostProcessVolume):
            ps = a.get_editor_property('settings')
            ps.set_editor_property('override_auto_exposure_bias', True); ps.set_editor_property('auto_exposure_bias', 0.35)   # truoc 0.7 -> qua sang
            ps.set_editor_property('override_color_saturation', True); ps.set_editor_property('color_saturation', unreal.Vector4(1.0, 1.0, 1.0, 1))   # 1.16 -> co neon; mau dam lay tu bang mau
            ps.set_editor_property('override_color_contrast', True); ps.set_editor_property('color_contrast', unreal.Vector4(1.08, 1.08, 1.08, 1))
            ps.set_editor_property('override_vignette_intensity', True); ps.set_editor_property('vignette_intensity', 0.25)
            a.set_editor_property('settings', ps)

levels.save_current_level()
log('REPORT', json.dumps(REPORT))
log('DONE')
