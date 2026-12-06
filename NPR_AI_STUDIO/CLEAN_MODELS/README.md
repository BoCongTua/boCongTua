# CLEAN_MODELS
`TEST_House03_clean.blend` + `_report.json`: bài thử tool `mesh_cleanup.py` trên asset nhà DreamWorld (bản sao; file gốc không bị sửa).
Kết quả:
- Planar dissolve: 30 048 → 22 524 tris, non-manifold giữ 0.
- Merge-by-distance tự bỏ qua vì sẽ nối các mảnh rời.
- Collapse xuống 15k bị từ chối vì tạo 122 cạnh non-manifold → cần retopo tay nếu muốn thấp hơn.
