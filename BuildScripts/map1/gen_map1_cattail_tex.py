"""Anh co nen cua nguoi dung (Drive 'anh texxture/18_cattail_brush_3x3', net co den tren nen trang) -> mask RGBA cho M_N3_Card
(alpha = do dam net), LUT mau theo chieu cao (than xanh -> bong nau o 62-97 %), the vuong 1x1 m (goc o day, quay ve camera).
blender -b --factory-startup --python gen_map1_cattail_tex.py
"""
import os, glob
import numpy as np
import bpy, bmesh

SRC = r'C:\HanaWorldOnline\Assets\Map1Cattail'
GEN = r'C:\HanaWorldOnline\Assets\Generated\Map1'


def hexc(h):
    c = [int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c]


n = 0
for fp in sorted(glob.glob(os.path.join(SRC, 'cattail_0*.png'))):
    im = bpy.data.images.load(fp)
    w, h = im.size
    px = np.array(im.pixels[:], np.float32).reshape(h, w, 4)
    lum = px[..., :3].mean(axis=2)
    src_a = px[..., 3]
    a = src_a if src_a.min() < 0.5 else np.clip((1.0 - lum) * 1.7 - 0.05, 0, 1)
    lum = np.where(a > 0.01, lum / np.maximum(a, 0.01), 1.0).clip(0, 1) if src_a.min() < 0.5 else lum
    out = np.zeros_like(px); out[..., 0] = lum; out[..., 1] = lum; out[..., 2] = lum; out[..., 3] = a
    name = 'T_Map1_Cattail_' + os.path.splitext(os.path.basename(fp))[0][-2:]
    o = bpy.data.images.new(name, w, h, alpha=True, float_buffer=False)
    o.colorspace_settings.name = 'Non-Color'
    o.pixels.foreach_set(out.ravel()); o.filepath_raw = os.path.join(GEN, name + '.png'); o.file_format = 'PNG'; o.save()
    n += 1

N = 256
v = np.linspace(0, 1, N)
g = np.array(hexc('#4E8A33')) * (1 - v[:, None]) + np.array(hexc('#86B54E')) * v[:, None]
b = np.array(hexc('#6B4226'))
t = np.clip((v - .60) / .06, 0, 1) * np.clip((.98 - v) / .03, 0, 1)
row = g * (1 - t[:, None]) + b * t[:, None]
lut = np.ones((4, N, 4), np.float32); lut[..., :3] = row[None, :, :]
o = bpy.data.images.new('T_Map1_LUT_Cattail', N, 4, alpha=True, float_buffer=False)
o.colorspace_settings.name = 'sRGB'
o.pixels.foreach_set(lut.ravel()); o.filepath_raw = os.path.join(GEN, 'T_Map1_LUT_Cattail.png'); o.file_format = 'PNG'; o.save()

bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new()
vs = [bm.verts.new(p) for p in ((-.5, 0, 0), (.5, 0, 0), (.5, 0, 1.0), (-.5, 0, 1.0))]
bm.faces.new(vs)
me = bpy.data.meshes.new('SM_Map1_CattailCard'); bm.to_mesh(me); bm.free()
uv = me.uv_layers.new(name='UVMap')
for li, lp in enumerate(me.loops):
    co = me.vertices[lp.vertex_index].co
    uv.data[li].uv = (co.x + .5, co.z)
me.materials.append(bpy.data.materials.new('MI_Map1_Cattail'))
ob = bpy.data.objects.new('SM_Map1_CattailCard', me); bpy.context.scene.collection.objects.link(ob)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(GEN, 'SM_Map1_CattailCard.fbx'), use_selection=True, apply_unit_scale=True, mesh_smooth_type='FACE')
print('CATTAIL_OK masks', n)
