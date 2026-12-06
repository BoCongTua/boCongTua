# SKILL – Bake procedural hand-painted materials to a game atlas + inverted-hull outline

Học từ thực hành **Day 02** (watermill bakery). Code: `DAY_02_ARCHITECTURE/05_blender/bake_mill.py`, `mill_kit.add_outline()`.
Bằng chứng:
- `DAY_02_ARCHITECTURE/08_breakdown/BD_D2_procedural_vs_baked_CLOSE.png`
- `06_shader/baked/T_MillBakery_BaseColor.png`
- `06_shader/baked/SM_MillBakery_report.json`

## Khi nào dùng
Khi một vật thể đang dùng shader procedural vẽ tay (`painterly()`: noise nét cọ, brick tiles, gradient dirt/moss, mảng gạch lộ) và cần:
- xuất sang UE5 hoặc engine khác,
- hoặc giảm chi phí shader (nhiều Noise, Brick, ColorRamp → 1 Texture sample).

## Quy trình (đã chạy thật, Blender 5.3, chạy headless)

1. **Freeze**: `bpy.data.meshes.new_from_object(ob.evaluated_get(dg))`, sau đó `me.transform(ob.matrix_world)`, xoá parent, đặt matrix = Identity.
   - Bevel và các modifier khác thành hình học thật.
   - Tắt modifier `Outline` trước khi freeze: lớp hull mà bị bake sẽ đè UV của mặt thật.
   - Nếu `matrix_world.determinant() < 0` (scale âm) thì `flip_normals()`.
2. **Chỉ lấy albedo**: trong mỗi material, tìm group `NPR_Surface`, lấy link vào `Base Color` rồi nối thẳng vào Emission → Material Output.
   - Bake kiểu `EMIT` bằng Cycles cho ra màu sơn thuần, **không lẫn ánh sáng hay bóng**.
   - Ánh sáng toon vẫn tính live bằng NPR_Surface (hoặc toon material trong UE).
   - Lý do: Cycles không hỗ trợ ShaderToRGB, nên không bake trực tiếp được.
3. **Toạ độ texture giữ nguyên**: painterly đọc Object coords của **ROOT** (`anchor_object_space`), nên khi di chuyển hay freeze mesh, các nét cọ vẫn nằm đúng chỗ.
   - Material kính dùng `Generated` (bbox riêng từng ô kính). Bake **trước** khi join nên mỗi ô vẫn giữ gradient riêng.
4. **Một UV atlas chung**: multi-object edit, chạy `smart_project(60°, margin 0.0015)` → `average_islands_scale()` → `pack_islands(rotate=True)`. Mật độ texel đều trên mọi phần.
5. **Bake**:
   - Thêm 1 node Image Texture (cùng ảnh) vào **mọi** material và đặt nó làm node active.
   - `bpy.ops.object.bake(type='EMIT', margin=6)` với `margin_type='EXTEND'`.
   - Ảnh 8-bit, colorspace sRGB. Blender tự chuyển linear → sRGB khi lưu.
6. **Join + material game**:
   - slot 0: texture → NPR_Surface (toon).
   - slot 1: texture → Emission (kính cửa sổ sáng).
   - slot 2: NPR_Outline (chỉ để modifier hull dùng).
7. **Kiểm chứng**: thay mill procedural bằng `SM_MillBakery` trong **cùng cảnh** (`build_day02.py --baked`), rồi render cạnh nhau.
   - Khi append, phải trỏ lại group về `NPR_Surface` của cảnh; nếu không sẽ dùng bản copy trong file asset với tint khác.

## Outline inverted hull
- Solidify: thickness 0.03, offset +1, Flip Normals, Rim tắt, `material_offset` = slot cuối (material Emission #3B2A2A, **Backface Culling bật**).
- Chỉ vẽ viền ở silhouette. Viền trong (khe ngói, mạch gạch) do texture lo (mortar tối).
- Dùng 1 hull cho cả mesh đã join: mọi đạo cụ (hoa, bánh mì, mèo) cũng có viền, nhìn thống nhất hơn bản procedural (vốn chỉ thêm viền cho một số phần).
- FBX xuất ra với Outline **tắt**. Trong UE5, làm hull bằng mesh copy + material two-sided, hoặc post-process.

## Số liệu thật (Day 02)
| | |
|---|---|
| Phần ghép | 418 objects → 1 mesh |
| Tris / verts | 32 528 / 17 084 |
| Atlas | 2048² PNG, phủ UV 46.8 % |
| Texel density | ~41 px/m |
| Bake time | 386 s (Cycles CPU, 4 spp) |
| Kết quả | Render bản bake gần như trùng bản procedural ở cả HERO (~25 m) và CLOSE (~8 m) |

## Lỗi / giới hạn và cách sửa lần sau
- **41 px/m là thấp** cho hero asset nhìn gần (game thường dùng 256–512 px/m). Ở CLOSE tường hơi mềm.
  - Cách sửa: tách 2 atlas (tường/mái 4096 + đạo cụ 1024), hoặc dùng **palette swatch**: các material màu phẳng (hoa, sắt, bánh, mèo) dồn UV về 1 ô màu → trả lại diện tích UV cho tường.
- Mỗi icosphere hoa/tử đằng thành nhiều island nhỏ, chiếm cả dải trên atlas → dùng palette swatch như trên.
- Smart Project tạo nhiều seam trên vật cong (bánh xe), nhưng màu gần đồng nhất nên không thấy seam. Nếu vẽ tay tiếp trong Substance hoặc Blender Texture Paint thì cần unwrap tay.
