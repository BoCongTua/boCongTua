# HANDOVER (cho Codex / ChatGPT / phiên Claude sau)

## Chạy lại Day01 (headless, không cần mở Blender UI)
```
cd NPR_7_DAY_CHALLENGE/DAY_01_COMPOSITION/05_blender
python build_day01.py --cam C --res 1920 --samples 16 --comp 1 --save DAY01_ValleyHouse_v00X.blend --out ../07_render/final/x.png
```
- `--look noon|sunset` (noon = v001/v002, sunset = v003 beauty pass; hero cam D), `--cam A|B|C|D`, `--grass 1.0` (hệ số mật độ cỏ), `--comp 0|1`, `--norender`, `--frame N` (gió theo scene time).
- Python: bpy 5.3.0 (PyPI wheel). Mở file .blend bằng Blender ≥ 5.0.
- Script idempotent: dựng toàn bộ scene từ asset gốc → **không bao giờ ghi đè file asset gốc** (append, rồi lưu file .blend mới).

## Cấu trúc scene
`01_Terrain` · `02_Architecture` · `03_Props_Story` · `04_Vegetation` (Map1 trees, bushes, GN_GrassV2, GN_Wildflowers, GN_FarForest) · `05_Sky_Background` · `06_Light_Camera` (Sun_Key + CAM_A/B/C) · `99_Instance_Sources` (ẩn: nguồn FBX Map1, hoa, cây xa)

## Thư viện dùng chung
`SHADER_LIBRARY/npr_lib.py` (NPR surface, cây Map1, lá xoay camera) + `SHADER_LIBRARY/grass_v2.py` (Grass V2) — mọi node group/material tạo bằng code.
Skill notes: `MASTER_SKILLS/SKILL_GrassV2_CoDai.md`, `MASTER_SKILLS/SKILL_LeafFaceCamera_Map1.md`.

## Blocker đang mở
- Tripo API 401 → xem TRIPO_TASKS.md.
- Grass V2 .blend gốc (16.7 MB) không tải được qua connector → đang dùng bản rebuild. Nếu user muốn đối chiếu bản gốc: chia nhỏ/nén < 10 MB rồi đưa lên Drive.
- Pinterest không truy cập được từ cloud.

## LOOK preset (v003)
`npr_lib.set_look('sunset')` phải gọi **trước** `build_all_groups()`. Một dict điều khiển: sun_tint, shadow_mul, cloud, pool (x,y,r,amount), fog, gouache, foliage_dir.
Lưu ý: nắng thấp từ bên trái bị đồi trái 22 m che cả thung lũng (bóng ~70 m) → v003 để nắng ngược sáng phía sau-phải dọc trục thung lũng.
Tài liệu khoá Coloso (Tawan Sunflower) trên Drive user: **không** copy/commit vào repo (điều khoản khoá học cấm chia sẻ cho bên thứ ba).

## Texture khoá học (v003c/d)
`NPR_7_DAY_CHALLENGE/COURSE_LOCAL/` (bị gitignore): cần `c08_grass_2.png` và `c06_leaves_grid_collage.png`, tải từ Drive của user (Tawan Sunflower c08 / c06).
- Có hai file này: `--look sunset` dùng lá và cỏ của bài 7–8.
- Không có: build tự quay về atlas tự vẽ (`T_GrassV2_Atlas_Wisp`, `T_GouacheLeaf_*`).
- Tuyệt đối không commit hoặc pack các file này vào .blend.

## Nâng cấp nhà v003e/f (`05_blender/house_plus.py`, chỉ chạy với `--look sunset`)
- `build_day01.py` gọi `house_plus.build(house, L, C_PROPS, PROP_HOLES)` ngay sau dây phơi.
- Mọi đạo cụ được parent vào nhà và dùng toạ độ object space của nhà:
  - Mặt cửa quay về −Y, cửa ở x −0.5, mặt đất ở z ≈ 0.1.
  - Thân chính x −2.26..2.26, cánh phải x 2.3..5.0.
  - Cửa sổ trước: (1.25, −2.5, 2.05), (3.65, −2.2, 1.95), (0, −2.6, 4.1). Đèn lồng (−1.55, −2.93, 2.2).
- `painterly(m, c1, c2, …, grad, tiles, patches)` thay material phẳng của asset nhà.
  - Chỉ đổi material trong scene. File asset gốc ở ASSET_LIBRARY không bị sửa.
- Thêm camera `--cam H` (cận nhà) để kiểm tra chi tiết.
