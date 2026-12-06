# CLAUDE_TASKS — Technical Art Department (Claude)

## A. Mesh cleanup pipeline (sẵn sàng cho model Tripo)
- Tool: `NPR_7_DAY_CHALLENGE/TOOLS/mesh_cleanup.py <in.glb|.fbx|.obj|.blend> <out.blend> [--target-tris N] [--object NAME]`
- Các bước script làm:
  - Merge by distance, xoá loose verts/edges, recalc normals ra ngoài, đếm và báo non-manifold.
  - Decimate về target nhưng giữ silhouette: chỉ collapse, có kiểm tra bbox trước và sau.
  - Smart UV nếu thiếu UV, apply scale, origin ở đáy giữa, 1 unit = 1 m.
  - Xuất báo cáo `.json`: tris trước/sau, non-manifold, bbox, số UV island.
- Đã thử trên asset `SM_House03_MossCottage_Hana`, báo cáo ở `CLEAN_MODELS/TEST_House03_report.json`.

## B. Shader library — trạng thái
| Nhóm | Node group / code | Trạng thái |
|---|---|---|
| Toon / NPR surface | `NPR_ToonLight`, `NPR_Surface` (npr_lib.py) | ✅ dùng ở D1 |
| Hand-painted | `painterly()` (house_plus.py) + `bake_mill.py` (bake ra UV atlas + palette swatch, FBX) | ✅ D1, D2 |
| Grass | `GrassV2 | Surface Deform` + `mat_grass` (grass_v2.py, bài 8 Tawan) | ✅ |
| Tree / leaves | `NPR_LeafFaceCamera`, `mat_leaves_map1` (bài 6–7) | ✅ |
| Sky / atmosphere | `world_npr`, `NPR_AtmosFog`, light pool, cloud shader | ✅ |
| Smoke | `mat_smoke` (alpha theo Facing) | ✅ |
| Outline | inverted hull `mill_kit.add_outline` (+ trong suốt với tia bóng) | ✅ D2 · ⏳ độ dày theo khoảng cách, viền trong (D5) |
| Water | — | ⏳ D4 |
| Rock / terrain | ground color dùng chung | ⏳ D3 nâng cấp |
| Shader animation | gió cỏ có | ⏳ D4 nước, D3 cây |

## C. Việc của Day 02 (chờ Art Dept duyệt concept)
1. Dựng hero building theo concept. Tripo bị chặn nên dựng modular kit trong Blender: tường bo, khung gỗ, mái ngói cong, cửa sổ, bánh xe nước.
2. UV unwrap từng phần. Bake hand-painted albedo (painterly procedural → 1K/2K PNG) để dùng được trong game / UE5.
3. Outline inverted hull.
4. Render beauty, wireframe, shader breakdown (pass `base`, `light`, `final`) và close-up chất liệu.
5. Viết SKILL.md mới: bake hand-painted và outline.
