# SKILL — Grass V2 (Cỏ Dại Studio / Tawan Sunflower "Anime Grass Part 2", grass v2.1)

Code: `SHADER_LIBRARY/grass_v2.py` (`setup()`, `ng_surface_deform()`, `mat_grass()`, `mat_ground()`, `paint_atlas()`).
Spec: Drive `skills/.../01-grass-blend-breakdown.md` (đọc từ chính file "grass Do It With Me.blend") + `grass-system.md`.
Test: `DAY_01_COMPOSITION/09_skill/test_grass2.py` → `08_breakdown/BD_GrassV2_v2_closeup.png`.

## v001 SAI ở đâu (user: "Cỏ sai") → v002 sửa
| Bản gốc Grass V2 | v001 (sai) | v002 |
|---|---|---|
| Mỗi card là **sprite bụi cỏ vẽ tay** từ atlas 3×3, `random.x` chọn ô, `random.z>.5` lật X | 1 lá tam giác procedural | atlas tự vẽ: bụi cỏ 3×3, cỏ cao 4×4, hoa 3×3 + Collage Selector + flip |
| ~10% cỏ cao (`random.y>.9`), ~6% hoa (`random.z>.94`, constant ramp #F5D04B/#F5EDAB, bóng #9FB6BB) | không có; hoa là mesh rời như cây ghim | có, hoa trong atlas |
| Bóng: Diffuse(normal mặt đất)→ShaderToRGB→1−x→**Multiply #96A195** | tint xanh lam | đúng |
| Grass Color sRGB #1F3933→#386238→#7AA324→#CBCB1E, Noise world Scale 0.19 | ramp khác, vàng | đúng (vị trí stop .10/.31/.61/.83 lấy từ grass-system.md, đảo theo thứ tự vàng→tối) |
| Gió: tint #D7F55D theo `wind` (MapRange .5–.91), Hue←random.y, Value←random.z | khác | đúng |
| Hướng camera lấy **tại gốc** sợi (chống "đấm" camera khi gió), Poisson, random **mỗi card** | theo từng điểm, random thường | đúng |
| Profile Line (−0.5,0,0)→(0.5,0,0), Resample 4 điểm trước Curve to Mesh, UVMap store trước mesh | profile ±1 | đúng |

## Giới hạn trung thực
- Ảnh atlas gốc (grass.png / grass_tall.png / flowers.png) **không được pack** trong .blend và không có trên Drive (chỉ có `GRASSPIECE.png` = khuôn UV trắng) → atlas trong bài là **tự vẽ bằng code** (không copy).
- Uốn gió dùng offset t²·strength·length (tương đương trực quan với Rotate Vector + Accumulate Field của bản gốc).

## Bẫy Blender 5.x
- `Curve to Mesh` có input **Scale** → phải nối field `Radius`, nếu không radius bị bỏ qua.
- Tilt = atan2(dot(N,toCam), dot(N×T,toCam)) với profile trục **X** (profile Y ⇒ edge-on).
