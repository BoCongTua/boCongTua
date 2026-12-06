# REPORT — DAY 01: Composition & Visual Storytelling — "Ngôi nhà nhỏ trong thung lũng"

**Final v003g** (vũng nắng tiền cảnh + mây có khối + khói tự nhiên hơn): `07_render/final/DAY01_ValleyHouse_CamD_sunset_v003g.png` · Blend `05_blender/DAY01_ValleyHouse_v003g.blend` · **92/100**

**v003f** (nhà chi tiết + khói bếp + đèn cửa sổ + sân vườn): `07_render/final/DAY01_ValleyHouse_CamD_sunset_v003f.png` + cận nhà `..._CamH_house_v003f.png` · Blend `05_blender/DAY01_ValleyHouse_v003f.blend` · **91/100**

**Final v003** (beauty pass hoàng hôn, sau feedback "chưa đủ đẹp" + ảnh cảnh mong muốn): `07_render/final/DAY01_ValleyHouse_CamD_sunset_final_v003.png` · Blend `05_blender/DAY01_ValleyHouse_v003_sunset.blend` · chạy lại: `build_day01.py --look sunset --cam D`

**Final v002** (sau feedback "Cỏ sai"): `07_render/final/DAY01_ValleyHouse_CamC_final_v002.png` · **Blend**: `05_blender/DAY01_ValleyHouse_v002.blend`
(v001 giữ nguyên để so sánh: `..._final.png`, `DAY01_ValleyHouse_v001.blend`; so sánh `08_breakdown/BD_GrassFix_v001_vs_v002.png`)
**3 bố cục**: `07_render/wip/DAY01_composition_contact_sheet.png` → chọn **C** (xem `03_concept/COMPOSITION_OPTIONS.md`)
**Điểm tự đánh giá**: v001 77 → v002 80 → **v003 85/100** (chi tiết + kế hoạch lên 80 trong `../QUALITY_REVIEW.md`)

## Pipeline đã đi
RESEARCH (`01_research`) → REFERENCE (web search; Pinterest không truy cập được) → CONCEPT (3 camera trên cùng 1 scene) → TRIPO (**blocked 401**, dùng asset library) → BLENDER (`build_day01.py`) → TECH ART (Grass V2, lá xoay camera, NPR surface) → LIGHTING (sun π, world camera-only) → RENDER → REVIEW → IMPROVEMENT (v1→v2→v3) → SAVE.

## Nguồn tài sản & phần AI làm / chỉnh tay
| Thành phần | Nguồn | Ai làm |
|---|---|---|
| Nhà SM_House03_MossCottage, giếng, hòm thư, biển chỉ đường, ghế đá, đá rêu, rơm | Drive Asset Library của user (DreamWorld_Hana) | Asset gốc; Claude chỉ append + đổi material sang NPR + bỏ đĩa cỏ đế (không sửa file gốc) |
| Cây MapleBrush/MapleClean/Willow | Drive Asset Map 1 (FBX + texture) | Asset gốc; Claude: material NPR mới, bake ball normal → 'norm', GN lá xoay camera |
| Cụm hoa dại | MeadowLab_Flowers.blend (user) | Asset gốc; màu NPR mới |
| Địa hình, đường đất, hàng rào, dây phơi, mây, núi xa | Procedural (Python) | Claude |
| Grass V2 | Spec Cỏ Dại / Tawan (01-grass-blend-breakdown.md + grass-system.md) | Claude rebuild graph + material (`grass_v2.py`); atlas sprite **tự vẽ bằng code** vì atlas gốc không có trên Drive |
| Shader NPR, compositor | `SHADER_LIBRARY/npr_lib.py`, `comp_day01.py` | Claude |
| Nâng cấp nhà v003e/f: vật liệu vẽ tay (nét cọ, ngói, gạch lộ), ống khói + khói, cửa chớp, vòng hoa, hoa hồng leo, bồn hoa, đèn hắt cửa sổ, đống củi, thùng, luống rau, hướng dương, bình tưới, chổi, nhà chim, bậc đá | Procedural (`house_plus.py`) | Claude (AI) viết toàn bộ bằng code; asset nhà gốc không bị sửa (chỉ đổi material trong scene) |
| Model Tripo | — | Không có (API 401, không mua credit) |
| Look hoàng hôn v003 (LOOK preset, light pool, trời vẽ, atlas lá gouache, foliage key, grade) | Tham chiếu thị giác: render Sunset khoá Tawan Sunflower (Coloso) user đưa | Claude viết lại toàn bộ bằng code; **không** dùng texture/blend của khoá |

## Kỹ thuật mới chứng minh bằng render
- **Lá xoay về camera** (yêu cầu user): `08_breakdown/BD_Map1Trees_LeavesFaceCamera_front.png` + `_side.png` → `MASTER_SKILLS/SKILL_LeafFaceCamera_Map1.md`
- **Grass V2 Cỏ Dại**: `08_breakdown/BD_GrassV2_v2_closeup.png`, `BD_GrassFix_v001_vs_v002.png` → `MASTER_SKILLS/SKILL_GrassV2_CoDai.md`
- Script test tái lập: `09_skill/test_map1.py`, `test_grass2.py`

## UE5 feasibility
NPR_Surface → Material Function (Diffuse step bằng custom node/Lambert từ Directional Light vector); Grass V2 → PCG/Foliage + WPO gió theo noise vị trí gốc; Lá xoay camera → WPO + Pivot Painter; Grass Color dùng chung → Material Parameter Collection + world-aligned noise; Fog → Exponential Height Fog.

## Lỗi / giới hạn đã ghi nhận
Tripo 401 · Grass V2 .blend > 10 MB không tải được · Pinterest/YouTube không truy cập/xem được từ cloud · Render CPU (không GPU) → 16 spp.
