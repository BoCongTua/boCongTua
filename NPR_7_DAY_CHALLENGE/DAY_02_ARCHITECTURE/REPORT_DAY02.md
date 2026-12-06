# REPORT — DAY 02: Fantasy Architecture + Hand-painted Material — "Watermill bakery by the stream"

**Final v001 — 88/100** (chi tiết trong `../QUALITY_REVIEW.md`):
- Render:
  - `07_render/final/DAY02_WatermillBakery_HERO_v001.png` (hero) và `..._SIDE_v001.png` (bánh xe + suối): dùng **asset đã bake**.
  - `..._CLOSE_v001.png` (cận mặt tiền): dùng material procedural, vì atlas ~40 px/m không đủ nét ở 8 m.
- Breakdown: `08_breakdown/BD_D2_shader_passes_HERO.png`, `BD_D2_procedural_vs_baked_CLOSE.png`, `BD_D2_outline_selfshadow_fix_HERO.png`
- Blend: `05_blender/blend/DAY02_WatermillBakery_v001.blend`
- Asset game-ready: `06_shader/baked/SM_MillBakery.blend` / `.fbx` + `T_MillBakery_BaseColor.png`
- Chạy lại:
  - `build_day02.py --cam HERO --res 1920 --samples 16 --baked ../06_shader/baked/SM_MillBakery.blend`
  - `bake_mill.py --res 2048`

## Pipeline đã đi
1. RESEARCH (`01_research/RESEARCH_DAY02.md`; ghi rõ nguồn nào không truy cập được).
2. ART DIRECTION: bản nháp Claude trong `NPR_AI_STUDIO/ART_DIRECTION.md`, chờ Art Dept duyệt.
3. MODELING: **Tripo bị chặn (401, user không cấp key mới), nên Claude tự dựng bằng code** (`mill_kit.py`).
4. HAND-PAINTED SHADER (`painterly()`, neo về ROOT).
5. OUTLINE (inverted hull).
6. ENVIRONMENT (`build_day02.py`: suối, cầu đá, cây Map1, cỏ Grass V2).
7. BAKE ra UV atlas (`bake_mill.py`).
8. KIỂM CHỨNG asset bake trong cùng cảnh.
9. REVIEW → sửa lỗi (xem bên dưới) → FINAL RENDER.

## Phần AI làm / chỉnh tay
| Thành phần | Nguồn | Ai làm |
|---|---|---|
| Tòa nhà cối xay + tiệm bánh: thân, khung gỗ, mái võng, đầu hồi chéo, ống khói + lò, cửa vòm, ô cửa, bánh xe nước 18 cánh, máng nước, mái che sọc, biển hiệu, bao bột, thùng, tử đằng, mèo, ổ bánh | Procedural (`mill_kit.py`) | **Claude (AI) viết toàn bộ bằng code.** Không dùng asset game khác. |
| Vật liệu vẽ tay (nét cọ, ngói đất nung + rêu mép mái, đá móng, gạch ống khói, vữa có mảng gạch lộ, gỗ thớ dọc, kính vẽ gradient + vệt sáng) | `painterly()` (Day01 `house_plus.py`) + `mat_glass()` | Claude |
| Bake atlas, swatch palette, ghép thành 1 mesh, xuất FBX | `bake_mill.py` | Claude |
| Địa hình, suối, cầu đá vòm, núi xa, mây | Procedural (`build_day02.py`) | Claude |
| Cây | Drive Asset Map 1 (của user) | Asset gốc; Claude đổi material sang NPR (như Day01) |
| Cỏ, lá | Grass V2 (`SHADER_LIBRARY/grass_v2.py`); texture lá/cỏ lấy từ `COURSE_LOCAL` **chỉ khi file đó có trên máy** (không commit, không pack) | Claude; tài liệu khoá học được dùng đúng điều khoản thực hành ("Coloso – Tawan Sunflower 例題の実習") |
| Model Tripo | — | **Không có** (API 401). Không mua credit. |
| Concept art của Art Dept | — | Chưa nhận được. Claude dựng theo bản nháp ART_DIRECTION. |

## Lỗi gặp trong ngày và cách sửa (có render chứng minh trong `07_render/wip/`)
| Lỗi | Thấy ở | Sửa |
|---|---|---|
| Cầu che tầng trệt | v01 | Lùi và nâng camera HERO, dời cầu tới y −11.2 |
| Cây liễu che bánh xe | v02 | Dời liễu tới (13.5, 8) |
| Vòm cửa thành hình lưỡi liềm; kính phẳng; vệt bẩn và mảng gạch sai chỗ (Object coords của từng khối) | v03 CLOSE | `half_ring`, `mat_glass`, `anchor_object_space(ROOT)` |
| Máng nước che cửa sổ hông | v03 SIDE | Nâng cửa sổ hông lên cz 5.3 |
| SIDE chỉ thấy bánh xe, không có câu chuyện | final SIDE lần 1 | Camera mới (17, −7.5), lens 28: nhà + bánh xe + suối |
| **Vỏ outline tự đổ bóng lên tòa nhà** (cả mặt tiền nằm trong bóng, ánh nắng chỉ lọt qua thành noise) | pass `light` (`BDpass_D2_light.png`) | Material viền: Light Path *Is Shadow Ray* → Transparent, bật Backface Culling Shadow. So sánh `d2_v05_baked_HERO` (trước) với `d2_v08_HERO` (sau). |
| Atlas 2048 chỉ ~41 px/m, tường mờ khi nhìn gần | final CLOSE lần 1 | Palette swatch cho material màu phẳng, dành diện tích UV cho phần vẽ tay |
| Bake 4096 vượt 30 phút, bị dừng | log | Ghi nhận; quay về 2048 + swatch, thêm log thời gian từng bước |
| **Mái và đầu hồi màu xám-xanh** trong render final (bake 2): mesh grid không có UV nên script tạo layer `UV_Atlas`; `join()` gộp UV theo tên nên mái mất UV | final HERO/SIDE lần 2 | Chuẩn hoá đúng 1 layer `UVMap` cho mọi mảnh, assert sau join, bake lại, render lại |

## UE5 feasibility
- **Mesh:** `SM_MillBakery.fbx`: 1 mesh, 2 material slot (vẽ tay / kính), 1 texture BaseColor.
- **Toon:** NPR_Surface → Material Function (Lambert step từ vector Directional Light + shadow tint), hoặc post-process toon.
- **Outline:** mesh hull riêng (vertex offset theo normal, material two-sided, cull front), hoặc outline bằng post-process theo depth/normal.
- **Khói:** Niagara sprite. **Nước:** làm ở D4.

## Kỹ năng mới
- `MASTER_SKILLS/SKILL_BakePainterly_Atlas_Outline.md`.
- Bằng chứng: `08_breakdown/BD_D2_procedural_vs_baked_CLOSE.png`.
