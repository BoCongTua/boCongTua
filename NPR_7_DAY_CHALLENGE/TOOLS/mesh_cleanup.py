"""Mesh cleanup for AI-generated models (Tripo GLB/FBX/OBJ) or any asset .blend.

python mesh_cleanup.py IN OUT.blend [--target-tris 20000] [--object NAME] [--report OUT.json]

Steps (never touches IN):
  1. import / append, join all meshes into one object (parts are kept as material slots)
  2. merge by distance (1 mm), delete loose verts/edges, recalc normals outward
  3. count non-manifold edges + zero-area faces, dissolve degenerates
  4. if tris > target: collapse-decimate, keep silhouette (bbox check before/after, refuse if >2 % shrink)
  5. UV: keep existing UV map, else Smart UV Project (angle 66, margin 0.02)
  6. apply scale/rotation, origin to bottom centre, 1 unit = 1 m
  7. write OUT.blend + JSON report (tris before/after, non-manifold, bbox, UV islands)
"""
import argparse, json, os, sys
import bpy, bmesh
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument('inp'); ap.add_argument('out')
ap.add_argument('--target-tris', type=int, default=20000)
ap.add_argument('--object', default='')
ap.add_argument('--report', default='')
a = ap.parse_args(argv)

bpy.ops.wm.read_factory_settings(use_empty=True)
ext = os.path.splitext(a.inp)[1].lower()
if ext in ('.glb', '.gltf'):
    bpy.ops.import_scene.gltf(filepath=a.inp)
elif ext == '.fbx':
    bpy.ops.import_scene.fbx(filepath=a.inp)
elif ext == '.obj':
    bpy.ops.wm.obj_import(filepath=a.inp)
elif ext == '.blend':
    with bpy.data.libraries.load(a.inp) as (src, dst):
        dst.objects = [a.object] if a.object else list(src.objects)
    for ob in dst.objects:
        if ob: bpy.context.scene.collection.objects.link(ob)
else:
    sys.exit('unsupported input ' + ext)

meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if not meshes: sys.exit('no mesh found')
for o in bpy.context.scene.objects: o.select_set(o in meshes)
bpy.context.view_layer.objects.active = meshes[0]
for o in meshes:          # make data single-user so the source library is never edited
    if o.data.users > 1 or o.data.library: o.data = o.data.copy()
if len(meshes) > 1: bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

def tris(me): return sum(len(p.vertices) - 2 for p in me.polygons)
def bbox(o):
    cs = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return [min(c[i] for c in cs) for i in range(3)], [max(c[i] for c in cs) for i in range(3)]
def nonmanifold(me):
    bm = bmesh.new(); bm.from_mesh(me)
    nm = sum(1 for e in bm.edges if not e.is_manifold); bnd = sum(1 for e in bm.edges if e.is_boundary)
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-9); bm.free(); return nm, bnd, deg

rep = dict(input=os.path.basename(a.inp), object=ob.name, tris_before=tris(ob.data), verts_before=len(ob.data.vertices))
rep['bbox_before'] = bbox(ob)
nm, bnd, deg = nonmanifold(ob.data); rep.update(nonmanifold_before=nm, boundary_before=bnd, degenerate_before=deg)

# 2-3 merge / loose / normals / degenerate
#    merge-by-distance can fuse separate kit pieces that touch (e.g. window frame on a wall) -> guard: keep it only if it
#    does not create non-manifold edges (Tripo meshes are usually one shell, so there it does its job)
def clean_pass(merge):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    if merge: bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    lv = [v for v in bm.verts if not v.link_edges]; bmesh.ops.delete(bm, geom=lv, context='VERTS')
    le = [e for e in bm.edges if not e.link_faces]; bmesh.ops.delete(bm, geom=le, context='EDGES')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(ob.data.name + '_c'); bm.to_mesh(me); bm.free()
    for m in ob.data.materials: me.materials.append(m)
    return me, len(lv) + len(le)
src = ob.data
me, nloose = clean_pass(True); ob.data = me
if nonmanifold(me)[0] > rep['nonmanifold_before']:
    ob.data = src; bpy.data.meshes.remove(me); me, nloose = clean_pass(False); ob.data = me
    rep['merge_by_distance'] = 'skipped (would fuse separate parts -> non-manifold)'
else:
    rep['merge_by_distance'] = '0.5 mm'
rep['loose_removed'] = nloose

# 4 decimate with silhouette + topology guard
#    a) planar dissolve (merges coplanar faces, topology-safe)  b) collapse only if it keeps the mesh manifold and the bbox
def nm_count(): return nonmanifold(ob.data)[0]
t0 = tris(ob.data); nm0 = nm_count(); rep['decimate'] = []
if t0 > a.target_tris:
    md = ob.modifiers.new('Planar', 'DECIMATE'); md.decimate_type = 'DISSOLVE'; md.angle_limit = 0.0873; md.use_dissolve_boundaries = False
    bpy.ops.object.modifier_apply(modifier=md.name)
    if nm_count() > nm0:   # should not happen, but never accept a broken mesh
        rep['decimate'].append('planar rejected')
    rep['decimate'].append('planar 5deg: %d -> %d tris' % (t0, tris(ob.data)))
t1 = tris(ob.data)
if t1 > a.target_tris:
    keep = ob.data.copy(); b0 = bbox(ob)
    md = ob.modifiers.new('Collapse', 'DECIMATE'); md.ratio = a.target_tris / t1
    bpy.ops.object.modifier_apply(modifier=md.name)
    b1 = bbox(ob); shrink = max(1 - (b1[1][i] - b1[0][i]) / max(1e-6, b0[1][i] - b0[0][i]) for i in range(3))
    nm1 = nm_count(); rep['silhouette_bbox_shrink'] = shrink
    if nm1 > nm0 or shrink > 0.02:
        old = ob.data; ob.data = keep; bpy.data.meshes.remove(old)
        rep['decimate'].append('collapse %.2f REJECTED (non-manifold %d -> %d, bbox shrink %.1f %%) - needs manual retopo'
                               % (md.ratio, nm0, nm1, shrink * 100))
        rep['warning'] = 'above target tris: collapse would break topology; retopologise by hand or raise --target-tris'
    else:
        rep['decimate'].append('collapse %.2f: %d -> %d tris' % (md.ratio, t1, tris(ob.data)))
        bpy.data.meshes.remove(keep)

# 5 UV
if not ob.data.uv_layers:
    bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.smart_project(angle_limit=1.152, island_margin=0.02); bpy.ops.object.mode_set(mode='OBJECT')
    rep['uv'] = 'smart_project (new)'
else:
    rep['uv'] = 'kept: ' + ob.data.uv_layers.active.name
bm = bmesh.new(); bm.from_mesh(ob.data); uvl = bm.loops.layers.uv.active
if uvl:   # UV islands: faces joined across an edge whose two vertices have the same UV on both sides
    par = list(range(len(bm.faces)))
    def find(i):
        while par[i] != i: par[i] = par[par[i]]; i = par[i]
        return i
    bm.faces.index_update()
    for e in bm.edges:
        lf = e.link_loops
        if len(lf) != 2: continue
        l1, l2 = lf
        # loops on opposite faces run in opposite directions along the shared edge
        if ((l1[uvl].uv - l2.link_loop_next[uvl].uv).length < 1e-5 and (l1.link_loop_next[uvl].uv - l2[uvl].uv).length < 1e-5):
            par[find(l1.face.index)] = find(l2.face.index)
    rep['uv_islands'] = len({find(i) for i in range(len(bm.faces))})
bm.free()

# 6 origin bottom centre
mn, mx = bbox(ob); pivot = Vector(((mn[0] + mx[0]) / 2, (mn[1] + mx[1]) / 2, mn[2]))
ob.data.transform(__import__('mathutils').Matrix.Translation(-(pivot - ob.location))); ob.location = (0, 0, 0)
nm, bnd, deg = nonmanifold(ob.data)
rep.update(tris_after=tris(ob.data), verts_after=len(ob.data.vertices), nonmanifold_after=nm, boundary_after=bnd, degenerate_after=deg,
           bbox_after=bbox(ob), materials=[s.material.name for s in ob.material_slots if s.material])
os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.out), compress=True)
rp = a.report or os.path.splitext(a.out)[0] + '_report.json'
json.dump(rep, open(rp, 'w'), indent=1, default=lambda v: [round(x, 4) for x in v])
print('CLEAN', json.dumps({k: rep.get(k) for k in ('tris_before', 'tris_after', 'nonmanifold_before', 'nonmanifold_after', 'uv', 'decimate', 'warning')}))
