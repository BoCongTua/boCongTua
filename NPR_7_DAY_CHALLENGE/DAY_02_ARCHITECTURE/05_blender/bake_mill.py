"""DAY 02 - bake the procedural hand-painted materials of the watermill bakery to one UV atlas (game-ready asset).

python bake_mill.py [--res 2048] [--samples 4]

Pipeline (Claude-written, all steps run headless in Blender 5.3 bpy):
  1. build the mill with mill_kit (no smoke, no outline) in an empty scene
  2. freeze modifiers (bevel ...) into real meshes, move every part to world space (no parent, identity transform)
  3. every material: the input of NPR_Surface 'Base Color' (painterly brush noise, tiles, gradients, patches)
     is re-wired to an Emission shader -> Cycles EMIT bake = pure albedo, no light baked in
     (the toon light is still computed live by NPR_Surface in the engine)
  4. one shared UV atlas: multi-object Smart UV Project, same texel density for all parts
  5. bake to T_MillBakery_BaseColor.png, join all parts -> SM_MillBakery
     slot 0 M_MillBakery_Baked   (texture -> NPR_Surface Base Color, toon lit)
     slot 1 M_MillBakery_Glass   (texture -> emission, windows glow)
     slot 2 NPR_Outline          (used only by the inverted-hull modifier)
  6. save SM_MillBakery.blend + FBX + JSON report (tris, verts, UV islands, texel density)
Never touches the source scripts or Day01 files.
"""
import argparse, json, math, os, sys, time
T0 = time.time()
def step(msg): print('STEP %6.1fs %s' % (time.time() - T0, msg), flush=True)
import bpy, bmesh
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'SHADER_LIBRARY')); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, 'DAY_01_COMPOSITION', '05_blender'))
import npr_lib as L

ap = argparse.ArgumentParser()
ap.add_argument('--res', type=int, default=2048); ap.add_argument('--samples', type=int, default=4)
ap.add_argument('--outdir', default=os.path.join(HERE, '..', '06_shader', 'baked'))
args = ap.parse_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:])
OUT = os.path.abspath(args.outdir); os.makedirs(OUT, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
C = bpy.data.collections.new('MillBake'); scene.collection.children.link(C)
L.set_look('noon'); L.build_all_groups(palette=['#3D7A3C', '#5C993F', '#86B84A', '#BFD06A'])
import mill_kit as MK
root = MK.build(L, C, (0, 0, 0), 0.0, outline=False, smoke=False)
bpy.context.view_layer.update()

step('built mill')
# ---------------------------------------------------------------- 2 freeze to world-space meshes
dg = bpy.context.evaluated_depsgraph_get()
parts = [o for o in C.objects if o.type == 'MESH']
for ob in parts:
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    me.transform(ob.matrix_world)
    mw = ob.matrix_world.copy()
    ob.modifiers.clear(); ob.data = me; ob.parent = None; ob.matrix_world = Matrix.Identity(4)
    if mw.determinant() < 0: me.flip_normals()
# glass uses Generated coords = each pane's own bounding box; the bake runs before the join, so every pane keeps its gradient

step('frozen')
# ---------------------------------------------------------------- 3 albedo -> emission
GLASS = 'NPR_Mill_Glass'
def albedo_emission(m):
    nt = m.node_tree; out = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeOutputMaterial'), None)
    g = next((n for n in nt.nodes if n.bl_idname == 'ShaderNodeGroup' and n.node_tree and n.node_tree.name == 'NPR_Surface'), None)
    if not out or not g: return False
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    sk = g.inputs['Base Color']
    if not sk.is_linked: FLAT[m.name] = tuple(sk.default_value)
    if sk.is_linked: nt.links.new(sk.links[0].from_socket, em.inputs['Color'])
    else: em.inputs['Color'].default_value = sk.default_value
    nt.links.new(em.outputs[0], out.inputs['Surface']); return True
FLAT = {}          # flat-colour materials -> palette swatch cell instead of atlas area
mats = {s.material for o in parts for s in o.material_slots if s.material}
report = dict(materials_baked=[], materials_kept=[])
for m in mats:
    if m.name == GLASS: report['materials_kept'].append(m.name + ' (already emission)')
    elif albedo_emission(m): report['materials_baked'].append(m.name)
    else: report['materials_kept'].append(m.name)

step('albedo rewired')
# ---------------------------------------------------------------- 4 shared UV atlas
#    only painted faces get atlas area; flat-colour faces (flowers, iron, bread, cat, awning ...) point at one swatch texel
SW = 0.03                                   # swatch strip: top 3 % of the atlas, cells SW x SW
def is_flat_face(o, p):
    m = o.material_slots[p.material_index].material if o.material_slots else None
    return bool(m and m.name in FLAT)
for o in parts:
    # exactly one UV layer called 'UVMap' on every part: join() merges UV layers BY NAME, a part whose only layer has
    # another name would end up with zero UVs in the joined mesh (bug seen in bake 2: roof sampled one texel)
    uvs = o.data.uv_layers
    while len(uvs) > 1: uvs.remove(uvs[-1])
    if not uvs: uvs.new(name='UVMap')
    uvs[0].name = 'UVMap'; uvs.active = uvs[0]
    for p in o.data.polygons: p.select = not is_flat_face(o, p)
for o in scene.objects: o.select_set(o in parts)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0015, area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(margin=0.0015, rotate=True)
bpy.ops.object.mode_set(mode='OBJECT')
CELL = {n: i for i, n in enumerate(sorted(FLAT))}
for o in parts:
    uvd = o.data.uv_layers.active.data
    for p in o.data.polygons:
        if is_flat_face(o, p):
            i = CELL[o.material_slots[p.material_index].material.name]
            c = ((i + 0.5) * SW, 1.0 - SW * 0.5)
            for li in p.loop_indices: uvd[li].uv = c
        else:
            for li in p.loop_indices: uvd[li].uv = uvd[li].uv * (1.0 - SW)
report['palette_swatches'] = sorted(FLAT)

step('uv done')
# ---------------------------------------------------------------- 5 bake
img = bpy.data.images.new('T_MillBakery_BaseColor', args.res, args.res, alpha=False)
img.colorspace_settings.name = 'sRGB'
for m in mats:
    n = m.node_tree.nodes.new('ShaderNodeTexImage'); n.image = img
    for x in m.node_tree.nodes: x.select = False
    n.select = True; m.node_tree.nodes.active = n
scene.render.engine = 'CYCLES'; scene.cycles.device = 'CPU'; scene.cycles.samples = args.samples
scene.render.bake.margin = 6; scene.render.bake.margin_type = 'EXTEND'
import time; t = time.time()
bpy.ops.object.bake(type='EMIT', use_clear=True, margin=6)
report['bake_seconds'] = round(time.time() - t, 1)
import numpy as np
px = np.empty(args.res * args.res * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(args.res, args.res, 4)
def to_srgb(c): return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
cs = int(SW * args.res)
for n, i in CELL.items():      # byte image: pixels are the stored (sRGB) values
    col = [to_srgb(max(0.0, c)) for c in FLAT[n][:3]] + [1.0]
    px[args.res - cs:, i * cs:(i + 1) * cs] = col
img.pixels.foreach_set(px.ravel())
img.filepath_raw = os.path.join(OUT, 'T_MillBakery_BaseColor.png'); img.file_format = 'PNG'; img.save()

step('baked + saved png')
# ---------------------------------------------------------------- 5b join + game materials
glass_faces = {}
for o in parts:
    idx = [i for i, s in enumerate(o.material_slots) if s.material and s.material.name == GLASS]
    glass_faces[o.name] = idx
bpy.ops.object.join(); sm = bpy.context.view_layer.objects.active; sm.name = 'SM_MillBakery'; sm.data.name = 'SM_MillBakery'
me = sm.data
is_flat = [me.materials[p.material_index] is not None and me.materials[p.material_index].name in FLAT for p in me.polygons]
is_glass = [me.materials[p.material_index] is not None and me.materials[p.material_index].name == GLASS for p in me.polygons]

def game_mat(name, glass):
    m = L.mat_new(name); b = L.NB(m.node_tree)
    tx = b.new('ShaderNodeTexImage', -400, 0); tx.image = img; tx.interpolation = 'Linear'
    o = b.new('ShaderNodeOutputMaterial', 300, 0)
    if glass:
        em = b.new('ShaderNodeEmission', 0, 0); b.link(tx.outputs['Color'], em.inputs['Color']); b.link(em.outputs[0], o.inputs['Surface'])
    else:
        g = b.new('ShaderNodeGroup', 0, 0); g.node_tree = bpy.data.node_groups['NPR_Surface']
        b.link(tx.outputs['Color'], g.inputs['Base Color'])
        g.inputs['Shadow Tint'].default_value = (0.60, 0.60, 0.84, 1); g.inputs['Softness'].default_value = 0.1
        g.inputs['Terminator'].default_value = 0.25; g.inputs['AO Strength'].default_value = 0.5
        b.link(g.outputs['Shader'], o.inputs['Surface'])
    return m
mb, mg = game_mat('M_MillBakery_Baked', False), game_mat('M_MillBakery_Glass', True)
outl = bpy.data.materials['NPR_Outline']
me.materials.clear(); me.materials.append(mb); me.materials.append(mg); me.materials.append(outl)
for p, gl in zip(me.polygons, is_glass): p.material_index = 1 if gl else 0
assert len(me.uv_layers) == 1, 'joined mesh has %d UV layers' % len(me.uv_layers)
me.uv_layers[0].name = 'UV_Atlas'

# stats
bm = bmesh.new(); bm.from_mesh(me)
tris = sum(len(f.verts) - 2 for f in bm.faces)
uvl = bm.loops.layers.uv.active; bm.faces.ensure_lookup_table()
painted = [f for f in bm.faces if not is_flat[f.index]]
area3 = sum(f.calc_area() for f in painted)
area_uv = 0.0
for f in painted:
    uv = [l[uvl].uv for l in f.loops]
    area_uv += abs(sum(uv[i].x * uv[(i + 1) % len(uv)].y - uv[(i + 1) % len(uv)].x * uv[i].y for i in range(len(uv)))) / 2
bm.free()
report.update(object=sm.name, parts_joined=len(parts), tris=tris, verts=len(me.vertices), texture=os.path.basename(img.filepath_raw),
              texture_res=args.res, uv_coverage=round(area_uv, 3),
              texel_density_px_per_m=round(args.res * math.sqrt(area_uv / max(area3, 1e-6)), 1))
# outline for the game asset: same inverted hull, uses slot 2
sd = sm.modifiers.new('Outline', 'SOLIDIFY'); sd.thickness = 0.03; sd.offset = 1.0; sd.use_flip_normals = True
sd.use_rim = False; sd.material_offset = 2

# cleanup: remove everything that is not the asset
for o in list(scene.objects):
    if o is not sm: bpy.data.objects.remove(o)
bpy.data.orphans_purge(do_recursive=True)
img.filepath = '//T_MillBakery_BaseColor.png'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'SM_MillBakery.blend'), compress=True, relative_remap=True)
try:
    sm.modifiers['Outline'].show_viewport = False; sm.modifiers['Outline'].show_render = False
    bpy.ops.object.select_all(action='DESELECT'); sm.select_set(True)
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, 'SM_MillBakery.fbx'), use_selection=True, apply_unit_scale=True,
                             mesh_smooth_type='FACE', use_mesh_modifiers=True, path_mode='RELATIVE', bake_space_transform=False)
    report['fbx'] = 'SM_MillBakery.fbx (outline modifier off; do the hull in-engine)'
except Exception as e:
    report['fbx'] = 'FAILED: %s' % e
json.dump(report, open(os.path.join(OUT, 'SM_MillBakery_report.json'), 'w'), indent=1)
print('BAKE', json.dumps({k: report[k] for k in ('parts_joined', 'tris', 'verts', 'uv_coverage', 'texel_density_px_per_m', 'bake_seconds', 'fbx')}))
