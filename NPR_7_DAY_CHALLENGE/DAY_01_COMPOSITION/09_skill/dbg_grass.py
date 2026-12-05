import sys, bpy, numpy as np
sys.path.insert(0, '/home/user/boCongTua/NPR_7_DAY_CHALLENGE/SHADER_LIBRARY')
import npr_lib as L
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
L.build_all_groups(); L.ng_grass_color_v2(); ng = L.ng_grass_v2()
bpy.ops.mesh.primitive_grid_add(x_subdivisions=10, y_subdivisions=10, size=4)
g = bpy.context.object
a = g.data.attributes.new('grassmask', 'FLOAT', 'POINT'); a.data.foreach_set('value', [1.0] * len(g.data.vertices))
cam = bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.location = (0, -4, 1)
L.add_gn(g, ng, Density=5.0, Length=0.5)
dg = bpy.context.evaluated_depsgraph_get(); ev = g.evaluated_get(dg); me = ev.to_mesh()
co = np.array([v.co[:] for v in me.vertices]); print('verts', len(co), 'min', co.min(0), 'max', co.max(0))
e = np.array([ed.vertices[:] for ed in me.edges]); ln = np.linalg.norm(co[e[:, 0]] - co[e[:, 1]], axis=1)
print('edge len pct', np.percentile(ln, [50, 90, 99, 100]))
w = np.array([d.value for d in me.attributes['wind'].data]) if 'wind' in me.attributes else None
print('wind', None if w is None else (w.min(), w.max()))
print([a.name + ':' + a.domain for a in me.attributes])
cp = np.array(cam.location[:])
fn = np.array([f.normal[:] for f in me.polygons]); fc = np.array([f.center[:] for f in me.polygons])
d = cp - fc; d /= np.linalg.norm(d, axis=1)[:, None]
print('abs dot(normal, toCam) pct', np.percentile(np.abs((fn * d).sum(1)), [10, 50, 90]))
