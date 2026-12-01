"""Bien CAM CAU CA (nguoi dung): coc go + bang go, mat bang = texture (vong do gach cheo + ca + chu 'CAM CAU CA').
Chu viet bang net ve tay (polyline) de khong phu thuoc phong chu. Mat bang UV 0..1, go = vertex color.
blender -b --factory-startup --python gen_map1_nofish_sign.py
"""
import math, os
import numpy as np
import bpy, bmesh

GEN = r'C:\HanaWorldOnline\Assets\Generated\Map1'
W, H = 512, 640
ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
ys = (H - 1) - ys                                   # y len tren (Blender pixel row 0 = duoi)
img = np.zeros((H, W, 4), np.float32)
img[..., :3] = np.array([0.93, 0.88, 0.76]); img[..., 3] = 1     # nen go sang (kem)
# vien go toi
edge = (xs < 18) | (xs > W - 19) | (ys < 18) | (ys > H - 19)
img[edge, :3] = [0.45, 0.30, 0.18]


def disc_mask(cx, cy, r): return ((xs - cx) ** 2 + (ys - cy) ** 2) < r * r


def seg_mask(x0, y0, x1, y1, w):
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
    t = np.clip(((xs - x0) * dx + (ys - y0) * dy) / L2, 0, 1)
    return ((xs - (x0 + t * dx)) ** 2 + (ys - (y0 + t * dy)) ** 2) < w * w


cx, cy, R = W / 2, 400, 170
ring = disc_mask(cx, cy, R) & ~disc_mask(cx, cy, R - 30)
img[disc_mask(cx, cy, R - 30), :3] = [0.98, 0.97, 0.94]
# ca (xanh) trong vong
fish = (((xs - (cx - 15)) / 85) ** 2 + ((ys - cy) / 45) ** 2) < 1
tail = (xs > cx + 60) & (xs < cx + 115) & (np.abs(ys - cy) < (xs - (cx + 60)) * 0.9)
img[fish | tail, :3] = [0.20, 0.50, 0.78]
img[disc_mask(cx - 60, cy + 12, 9), :3] = [0.1, 0.1, 0.12]
img[ring, :3] = [0.85, 0.15, 0.12]
img[seg_mask(cx - 118, cy + 118, cx + 118, cy - 118, 15) & disc_mask(cx, cy, R - 15), :3] = [0.85, 0.15, 0.12]
# chu 'CAM CAU CA' (net ve tay, mau do) + dau tieng Viet: Ấ = A + mu + sac, Â = A + mu, Á = A + sac
TXT = [0.70, 0.12, 0.10]
def stroke(pts, w=7):
    m = np.zeros((H, W), bool)
    for (a, b), (c, d) in zip(pts[:-1], pts[1:]): m |= seg_mask(a, b, c, d, w)
    return m
def letter(ch, x, y, s=34):
    P = {'C': [(x + s * .9, y + s * 1.6), (x + s * .3, y + s * 1.8), (x, y + s * 1.0), (x + s * .3, y + s * .2), (x + s * .9, y + s * .4)],
         'A': [(x, y), (x + s * .5, y + s * 1.8), (x + s, y)],
         'M': [(x, y), (x, y + s * 1.8), (x + s * .5, y + s * .9), (x + s, y + s * 1.8), (x + s, y)],
         'U': [(x, y + s * 1.8), (x, y + s * .4), (x + s * .5, y), (x + s, y + s * .4), (x + s, y + s * 1.8)]}
    m = stroke(P[ch])
    if ch == 'A': m |= stroke([(x + s * .25, y + s * .8), (x + s * .75, y + s * .8)])
    return m
def hat(x, y, s=34): return stroke([(x + s * .2, y + s * 2.05), (x + s * .5, y + s * 2.35), (x + s * .8, y + s * 2.05)], 5)
def acute(x, y, s=34, dy=0): return stroke([(x + s * .55, y + s * 2.15 + dy), (x + s * .85, y + s * 2.5 + dy)], 5)
words = [('CAM', 60, 120), ('CAU', 205, 120), ('CA', 350, 120)]
m = np.zeros((H, W), bool)
for word, x0, y0 in words:
    for i, ch in enumerate(word):
        x = x0 + i * 42
        m |= letter(ch, x, y0)
        if word == 'CAM' and ch == 'A': m |= hat(x, y0) | acute(x, y0, dy=22)      # Ấ
        if word == 'CAU' and ch == 'A': m |= hat(x, y0)                            # Â
        if word == 'CA' and ch == 'A': m |= acute(x, y0)                            # Á
img[m, :3] = TXT
o = bpy.data.images.new('T_Map1_NoFishSign', W, H, alpha=True)
o.colorspace_settings.name = 'sRGB'
lin = np.where(img[..., :3] <= 0.04045, img[..., :3] / 12.92, ((img[..., :3] + 0.055) / 1.055) ** 2.4)
img2 = img.copy(); img2[..., :3] = lin
o.pixels.foreach_set(img2.ravel()); o.filepath_raw = os.path.join(GEN, 'T_Map1_NoFishSign.png'); o.file_format = 'PNG'; o.save()

# mesh: coc go (vertex color) + bang (UV)
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new(); col = {}
def box(cx_, cy_, cz, sx, sy, sz, c):
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r['verts']:
        v.co.x = v.co.x * sx + cx_; v.co.y = v.co.y * sy + cy_; v.co.z = v.co.z * sz + cz; col[v] = c
box(0, 0, .65, .09, .09, 1.3, (0.30, 0.18, 0.10, 1))                 # coc
box(0, 0, 1.25, .78, .16, .96, (0.32, 0.20, 0.11, 1))               # khung bang (2 mat deu co chu)
bw, bh, bz = .7, .875, 1.25
for yb, order in ((-.081, (0, 1, 2, 3)), (.081, (1, 0, 3, 2))):
    q = ((-bw / 2, yb, bz - bh / 2), (bw / 2, yb, bz - bh / 2), (bw / 2, yb, bz + bh / 2), (-bw / 2, yb, bz + bh / 2))
    vs = [bm.verts.new(q[i]) for i in order]
    bm.faces.new(vs)
    for v in vs: col[v] = (1, 1, 1, 1)
me = bpy.data.meshes.new('SM_Map1_NoFishSign'); bm.to_mesh(me)
ca = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
for i, v in enumerate(list(bm.verts)): ca.data[i].color = col.get(v, (1, 1, 1, 1))
uv = me.uv_layers.new(name='UVMap')
m_wood = bpy.data.materials.new('M_Map1_VColor'); m_board = bpy.data.materials.new('M_Map1_NoFishBoard')
me.materials.append(m_wood); me.materials.append(m_board)
for p in me.polygons:
    is_board = all(abs(abs(me.vertices[i].co.y) - .081) < 1e-4 for i in p.vertices)
    back = is_board and me.vertices[p.vertices[0]].co.y > 0
    p.material_index = 1 if is_board else 0
    for li in p.loop_indices:
        co = me.vertices[me.loops[li].vertex_index].co
        u = (co.x + bw / 2) / bw
        uv.data[li].uv = ((1 - u) if back else u, (co.z - (bz - bh / 2)) / bh) if is_board else (0.0, 0.0)
bm.free()
ob = bpy.data.objects.new('SM_Map1_NoFishSign', me); bpy.context.scene.collection.objects.link(ob)
ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=os.path.join(GEN, 'SM_Map1_NoFishSign.fbx'), use_selection=True, apply_unit_scale=True,
                         mesh_smooth_type='FACE', colors_type='LINEAR')
print('NOFISH_OK')
