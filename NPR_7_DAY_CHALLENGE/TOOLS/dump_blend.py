"""Headless inspector: python dump_blend.py file.blend -> objects, dims, tris, materials, node groups."""
import sys, bpy
path = sys.argv[-1]
bpy.ops.wm.open_mainfile(filepath=path, load_ui=False, use_scripts=False)
dg = bpy.context.evaluated_depsgraph_get()
print('FILE', path, 'saved with', bpy.data.version)
for o in bpy.data.objects:
    tris = 0
    if o.type == 'MESH':
        m = o.evaluated_get(dg).to_mesh(); m.calc_loop_triangles(); tris = len(m.loop_triangles); o.evaluated_get(dg).to_mesh_clear()
    print(' OBJ %-28s %-6s dim=(%.2f %.2f %.2f) loc=(%.2f %.2f %.2f) tris=%d mats=%s mods=%s' % (o.name, o.type, *o.dimensions, *o.location, tris,
          [s.material.name for s in o.material_slots if s.material], [m.type for m in o.modifiers]))
for m in bpy.data.materials:
    if m.node_tree:
        print(' MAT', m.name, sorted({n.bl_idname for n in m.node_tree.nodes}))
for g in bpy.data.node_groups:
    print(' NG', g.name, g.bl_idname, len(g.nodes))
for i in bpy.data.images:
    print(' IMG', i.name, i.filepath, i.size[:], 'packed' if i.packed_file else '')
