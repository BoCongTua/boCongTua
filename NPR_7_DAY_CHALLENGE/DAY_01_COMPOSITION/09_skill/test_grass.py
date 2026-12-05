import sys, math, bpy, mathutils
sys.path.insert(0, '/home/user/boCongTua/NPR_7_DAY_CHALLENGE/SHADER_LIBRARY')
import npr_lib as L
variant = sys.argv[-1]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
L.build_all_groups(); L.ng_grass_color_v2(); ng = L.ng_grass_v2()
if False:
    for n in ng.nodes:
        if n.bl_idname == 'GeometryNodeCurvePrimitiveLine' and tuple(n.inputs['Start'].default_value) == (-1, 0, 0):
            n.inputs['Start'].default_value = (0, -1, 0); n.inputs['End'].default_value = (0, 1, 0)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=30, y_subdivisions=30, size=8)
g = bpy.context.object
for nm in ('grassmask', 'path'):
    a = g.data.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', [1.0 if nm == 'grassmask' else 0.0] * len(g.data.vertices))
g.data.materials.append(L.mat_ground_v2())
blade = L.gen_blade_v2_texture('/tmp/claude-0/s/163211250285/scratchpad/T_GrassV2_Blades.png')
gr = bpy.data.objects.new('GrassV2', g.data); sc.collection.objects.link(gr)
L.add_gn(gr, ng, Material=L.mat_grass_v2('NPR_GrassV2', blade), Density=60.0, Length=0.5)
sc.world = bpy.data.worlds.new('W'); sc.world.color = (0.5, 0.7, 0.9)
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = math.pi; sun.rotation_euler = (math.radians(50), 0, math.radians(-40))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -4, 0.8); d = mathutils.Vector((0, 0, 0.2)) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 35
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 4; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 640, 360
sc.render.filepath = f'/tmp/claude-0/s/163211250285/scratchpad/test_grass_{variant}.png'
bpy.ops.render.render(write_still=True)
