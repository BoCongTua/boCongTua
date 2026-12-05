# SKILL — Lá xoay về camera (Map1 / Tawan leaf quads) — NPR_LeafFaceCamera

**Đã chứng minh bằng render**: `DAY_01_COMPOSITION/07_render/wip/test_map1_front.png`, `test_map1_side.png` (cùng 3 cây, 2 góc camera khác nhau → tán vẫn đầy, không lộ card).
Code: `SHADER_LIBRARY/npr_lib.py` → `ng_leaf_face_camera()`, `load_map1_tree()`, `place_map1_tree()`, `mat_leaves_map1()`.

## Vấn đề
Cây Map1 (FBX) = thân + ~170–310 quad lá, mỗi quad là **1 mesh island riêng** (4 vertex không chia sẻ), UV nằm trong 1 ô atlas 2×2, có custom normal hình cầu (ball normal).
Khi nhìn ngang mặt card → card mỏng như sợi, tán thủng. Yêu cầu: **lá luôn xoay về camera**.

## Giải pháp (Geometry Nodes, không phá mesh gốc)
1. `Material Selection(Leaf)` → chỉ tác động lên quad lá, thân giữ nguyên.
2. `Mesh Island.Island Index` làm **Group ID** cho `Accumulate Field (Total)`:
   - tâm card `c = Σpos / Σ1`; tâm UV `uvc = Σuv / Σ1`.
3. Góc của vertex trong card: `sign(uv − uvc)` → (±1, ±1) → giữ đúng ô atlas, không méo UV.
4. Kích thước: `|pos − c| · 0.7071 · CardScale`.
5. Random roll theo island (Random Value ID = island) → tránh lặp.
6. Hệ trục camera: `Active Camera → Object Info (RELATIVE) → Rotation`, `Rotate Vector(corner2D)` → corner trong mặt phẳng camera, biểu diễn trong object space.
7. `Set Position = mix(pos, c + corner·size, FaceCamera)` (FaceCamera = 1 → billboard hoàn toàn; 0.5 → nửa).

## Ánh sáng không được lấy từ normal card
Card đã quay về camera → normal card = hướng camera (phẳng). Vì vậy **trước GN** bake ball normal:
`me.corner_normals → attribute 'norm' (CORNER, FLOAT_VECTOR)`; shader đọc `Attribute 'norm'` → `NPR_HalfLambert` → ramp.
=> tán cây sáng/tối theo khối cầu như vẽ tay, bất kể camera.

## Material `mat_leaves_map1`
value = HalfLambert(norm) × remap(texture gray, .45–1.1) × remap(vertex color 'Col', .6–1.05) → ColorRamp EASE (palette riêng mỗi loài) → HSV jitter theo UV 'Rand' → fog → Emission; alpha > .5 → Transparent (cả shadow ray, `use_transparent_shadow`).

## UE5 feasibility
Tương đương trong UE5: Material **World Position Offset** dùng `Camera Vector` + pivot từng card (bake pivot vào UV2/UV3 như Pivot Painter) → billboard per-card; ball normal bake vào vertex normal. Chi phí thấp (vertex shader).

## Bẫy đã gặp
- Map1 trees vẫn giữ cho rừng xa **không** dùng face-camera (instance qua Collection Info có rotation ngẫu nhiên → hướng camera relative sai; ở xa không cần).
