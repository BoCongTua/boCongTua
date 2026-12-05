import sys, math, bpy
sys.path.insert(0, '/home/user/boCongTua/NPR_7_DAY_CHALLENGE/SHADER_LIBRARY')
import npr_lib as L
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
L.build_all_groups(); L.ng_grass_color_v2(); L.ng_grass_v2(); L.ng_leaf_face_camera()
src = bpy.data.collections.new('SRC'); sc.collection.children.link(src); src.hide_render = True
for i, k in enumerate(['MapleBrush', 'MapleClean', 'Willow']):
    L.place_map1_tree(k, f'T_{k}', (i * 7 - 7, 0, 0), 0.3 * i, 1.0, src_coll=src, seed=i)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=60, y_subdivisions=60, size=30)
g = bpy.context.object; g.name = 'Ground'
a = g.data.attributes.new('grassmask', 'FLOAT', 'POINT'); a.data.foreach_set('value', [1.0] * len(g.data.vertices))
a = g.data.attributes.new('path', 'FLOAT', 'POINT'); a.data.foreach_set('value', [0.0] * len(g.data.vertices))
gm = L.mat_ground_v2(); g.data.materials.append(gm)
blade = L.gen_blade_v2_texture('/tmp/claude-0/s/163211250285/scratchpad/T_GrassV2_Blades.png')
gr = bpy.data.objects.new('GrassV2', g.data); sc.collection.objects.link(gr)
L.add_gn(gr, bpy.data.node_groups['GrassV2 | Surface Deform'], Material=L.mat_grass_v2('NPR_GrassV2', blade), Density=60.0, **{'Max Distance': 30.0, 'Length': 0.5})
L.world_npr()
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = math.pi; sun.data.angle = math.radians(1.5); sun.rotation_euler = (math.radians(50), 0, math.radians(-40))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
import mathutils
which = sys.argv[-1]
pos = {'front': (0, -18, 2.5), 'side': (-17, -6, 6)}[which]
cam.location = pos
d = mathutils.Vector((0, 0, 3.5)) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 32
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 8; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.render.filepath = f'/tmp/claude-0/s/163211250285/scratchpad/test_map1_{which}.png'
bpy.ops.render.render(write_still=True)
