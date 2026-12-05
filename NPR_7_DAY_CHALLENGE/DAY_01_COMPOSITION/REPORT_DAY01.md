# REPORT — DAY 01: Composition & Visual Storytelling — "Ngôi nhà nhỏ trong thung lũng"

**Final**: `07_render/final/DAY01_ValleyHouse_CamC_final.png` (1920×1080, EEVEE 16 spp, compositor COMP_Day01)
**Blend**: `05_blender/DAY01_ValleyHouse_v001.blend` (file mới, dựng lại hoàn toàn bằng `build_day01.py`)
**3 bố cục**: `07_render/wip/DAY01_composition_contact_sheet.png` → chọn **C** (xem `03_concept/COMPOSITION_OPTIONS.md`)
**Điểm tự đánh giá**: 77/100 (chi tiết + kế hoạch lên 80 trong `../QUALITY_REVIEW.md`)

## Pipeline đã đi
RESEARCH (`01_research`) → REFERENCE (web search; Pinterest không truy cập được) → CONCEPT (3 camera trên cùng 1 scene) → TRIPO (**blocked 401**, dùng asset library) → BLENDER (`build_day01.py`) → TECH ART (Grass V2, lá xoay camera, NPR surface) → LIGHTING (sun π, world camera-only) → RENDER → REVIEW → IMPROVEMENT (v1→v2→v3) → SAVE.

## Nguồn tài sản & phần AI làm / chỉnh tay
| Thành phần | Nguồn | Ai làm |
|---|---|---|
| Nhà SM_House03_MossCottage, giếng, hòm thư, biển chỉ đường, ghế đá, đá rêu, rơm | Drive Asset Library của user (DreamWorld_Hana) | Asset gốc; Claude chỉ append + đổi material sang NPR + bỏ đĩa cỏ đế (không sửa file gốc) |
| Cây MapleBrush/MapleClean/Willow | Drive Asset Map 1 (FBX + texture) | Asset gốc; Claude: material NPR mới, bake ball normal → 'norm', GN lá xoay camera |
| Cụm hoa dại | MeadowLab_Flowers.blend (user) | Asset gốc; màu NPR mới |
| Địa hình, đường đất, hàng rào, dây phơi, mây, núi xa | Procedural (Python) | Claude |
| Grass V2 | Phương pháp Cỏ Dại Studio (grass-system.md) | Claude rebuild node graph + texture lá cỏ tự tạo |
| Shader NPR, compositor | `SHADER_LIBRARY/npr_lib.py`, `comp_day01.py` | Claude |
| Model Tripo | — | Không có (API 401, không mua credit) |

## Kỹ thuật mới chứng minh bằng render
- **Lá xoay về camera** (yêu cầu user): `08_breakdown/BD_Map1Trees_LeavesFaceCamera_front.png` + `_side.png` → `MASTER_SKILLS/SKILL_LeafFaceCamera_Map1.md`
- **Grass V2 Cỏ Dại**: `08_breakdown/BD_GrassV2_closeup.png` (+ ảnh bug edge-on) → `MASTER_SKILLS/SKILL_GrassV2_CoDai.md`
- Script test tái lập: `09_skill/test_map1.py`, `test_grass.py`, `dbg_grass.py`

## UE5 feasibility
NPR_Surface → Material Function (Diffuse step bằng custom node/Lambert từ Directional Light vector); Grass V2 → PCG/Foliage + WPO gió theo noise vị trí gốc; Lá xoay camera → WPO + Pivot Painter; Grass Color dùng chung → Material Parameter Collection + world-aligned noise; Fog → Exponential Height Fog.

## Lỗi / giới hạn đã ghi nhận
Tripo 401 · Grass V2 .blend > 10 MB không tải được · Pinterest/YouTube không truy cập/xem được từ cloud · Render CPU (không GPU) → 16 spp.
