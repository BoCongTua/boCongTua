# PROGRESS — 7 DAYS NPR ENVIRONMENT ARTIST CHALLENGE

| Ngày | Chủ đề | Trạng thái | Render | Điểm |
|---|---|---|---|---|
| D1 | Composition & Storytelling — nhà nhỏ trong thung lũng | **Xong v003g** (hoàng hôn, lá/cỏ bài 7–8, hậu cảnh nhiều lớp, nhà chi tiết + khói bếp + đèn cửa sổ, vũng nắng tiền cảnh, mây có khối) | `DAY_01_COMPOSITION/07_render/final/DAY01_ValleyHouse_CamD_sunset_v003g.png` | 92 (v003f: 91, v003d: 87, v003: 85, v002: 80, v001: 77) |
| D2 | Kiến trúc fantasy + vật liệu vẽ tay — tiệm bánh cối xay nước ven suối | **Xong v001**: hero building tự dựng (`mill_kit.py`), painterly → bake atlas 2048 (`bake_mill.py`, FBX), outline hull (đã sửa lỗi tự đổ bóng), 3 camera + breakdown | `DAY_02_ARCHITECTURE/07_render/final/DAY02_WatermillBakery_HERO_v001.png` | 88 |
| D3 | Stylized Nature — rừng anime có gió | Chưa bắt đầu | — | — |
| D4 | Advanced NPR Water (node group tái sử dụng) | Chưa bắt đầu | — | — |
| D5 | Anime Lighting & Compositing — làng hoàng hôn ×3 | Chưa bắt đầu | — | — |
| D6 | Miniature world (cảm hứng Arrietty, thiết kế gốc) | Chưa bắt đầu | — | — |
| D7 | Final environment + portfolio breakdown | Chưa bắt đầu | — | — |

## Skill đã chứng minh
- NPR_Surface / ToonLight / HalfLambert / AtmosFog (npr_lib)
- Grass V2 (Cỏ Dại) đúng spec — atlas sprite + flip + cỏ cao + hoa + bóng multiply + frustum cull (`grass_v2.py`)
- Lá xoay camera cho cây Map1 + ball normal bake
- Compositor Blender 5.x (Kuwahara theo độ phân giải, bloom, grade ấm/lạnh, vignette)
- LOOK preset (noon/sunset) dùng chung: sun tint/shadow mul, light-pool cookie, cloud shadow, fog, trời vẽ + sun glow
- Lá gouache 'square brush' tự vẽ bằng code + foliage key light (`npr_lib.paint_gouache_atlas`)
