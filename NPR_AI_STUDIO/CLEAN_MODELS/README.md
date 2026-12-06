# CLEAN_MODELS
`TEST_House03_clean.blend` + `_report.json`: bài thử tool `mesh_cleanup.py` trên asset nhà DreamWorld (bản sao; file gốc không bị sửa).
Kết quả:
- Planar dissolve: 30 048 → 22 524 tris, non-manifold giữ 0.
- Merge-by-distance tự bỏ qua vì sẽ nối các mảnh rời.
- Collapse xuống 15k bị từ chối vì tạo 122 cạnh non-manifold → cần retopo tay nếu muốn thấp hơn.

## D2 — `SM_MillBakery` (game-ready, Claude tự dựng vì Tripo 401)
- Nằm ở `NPR_7_DAY_CHALLENGE/DAY_02_ARCHITECTURE/06_shader/baked/`: `.blend`, `.fbx`, `T_MillBakery_BaseColor.png` (2048), `_report.json`.
- Thông số: 1 mesh, 32 528 tris, 2 material (vẽ tay / kính), 1 texture, UV coverage 43 %, ~40 px/m.
- Tạo bằng `bake_mill.py`.
