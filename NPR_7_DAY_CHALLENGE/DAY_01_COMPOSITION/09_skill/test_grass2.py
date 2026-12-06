import sys, math, bpy, mathutils
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)), '..', '..', 'SHADER_LIBRARY'))
import npr_lib as L, grass_v2 as G
S = __import__('tempfile').gettempdir() + '/'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
L.build_all_groups()
mg, mgr = G.setup(S)
bpy.ops.mesh.primitive_grid_add(x_subdivisions=40, y_subdivisions=40, size=14)
g = bpy.context.object
for v in g.data.vertices: v.co.z = 0.4 * math.sin(v.co.x * 0.4) * math.cos(v.co.y * 0.3)
for nm in ('grassmask', 'path'):
    a = g.data.attributes.new(nm, 'FLOAT', 'POINT'); a.data.foreach_set('value', [1.0 if nm == 'grassmask' else 0.0] * len(g.data.vertices))
g.data.materials.append(mgr)
gr = bpy.data.objects.new('GrassV2', g.data); sc.collection.objects.link(gr)
L.add_gn(gr, bpy.data.node_groups['GrassV2 | Surface Deform'], Material=mg)
# a blocker to see cast shadow on grass
bpy.ops.mesh.primitive_cube_add(size=1.2, location=(1.5, 1, 0.8))
sc.world = L.world_npr()
sun = bpy.data.objects.new('Sun', bpy.data.lights.new('Sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = math.pi; sun.rotation_euler = (math.radians(50), 0, math.radians(-40))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.location = (0, -6.5, 1.4); d = mathutils.Vector((0, 2, 0.2)) - cam.location; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); cam.data.lens = 35
sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 8; sc.view_settings.view_transform = 'Standard'
sc.render.resolution_x, sc.render.resolution_y = 960, 540
sc.render.filepath = S + 'test_grass2.png'
bpy.ops.render.render(write_still=True)
