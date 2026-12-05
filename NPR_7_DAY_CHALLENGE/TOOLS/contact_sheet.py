"""Side-by-side / grid contact sheet with bpy only (no PIL needed).
python contact_sheet.py out.png cols img1 img2 ..."""
import sys, numpy as np, bpy
out, cols, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
ims = []
for f in files:
    im = bpy.data.images.load(f); w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a); ims.append(a.reshape(h, w, 4))
h, w = ims[0].shape[:2]; rows = (len(ims) + cols - 1) // cols; pad = 8
sheet = np.ones(((h + pad) * rows + pad, (w + pad) * cols + pad, 4), np.float32) * np.array([0.12, 0.12, 0.13, 1], np.float32)
for i, a in enumerate(ims):
    r, c = divmod(i, cols); r = rows - 1 - r       # blender pixel rows start at bottom
    y0 = pad + r * (h + pad); x0 = pad + c * (w + pad)
    sheet[y0:y0 + h, x0:x0 + w] = a[:h, :w]
H, W = sheet.shape[:2]
img = bpy.data.images.new('sheet', W, H); img.pixels.foreach_set(sheet.ravel())
img.filepath_raw = out; img.file_format = 'PNG'; img.save(); print('SHEET', out, W, H)
