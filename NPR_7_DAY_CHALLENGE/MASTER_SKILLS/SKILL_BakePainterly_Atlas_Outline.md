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
| | bake 1 (2048, 4 spp) | bake 2 (swatch, **lỗi UV**) | bake 3 (4096, 1 spp) | **bake 4 (2048, 2 spp, swatch) – dùng** |
|---|---|---|---|---|
| Phần ghép | 418 → 1 mesh | 418 → 1 | — | 418 → 1 mesh |
| Tris / verts | 32 528 / 17 084 | | — | 32 528 / 17 084 |
| UV coverage | 46.8 % | (30.8 %, sai) | — | 43.1 % |
| Texel density (phần vẽ tay) | ~41 px/m | (sai) | — | ~40 px/m |
| Thời gian bake | 386 s | 362 s | **> 30 phút, bị dừng** | 350 s |

- **Bake 2 bị lỗi:** các mesh grid (mái, đầu hồi) không có UV, script tạo layer tên `UV_Atlas`, còn mảnh khác dùng `UVMap`.
  - `join()` gộp UV **theo tên**, nên mái mất UV và chỉ lấy 1 texel. Kết quả: mái thành màu xám-xanh trong render final (đã thấy và render lại).
  - **Quy tắc:** trước khi join, mọi mảnh phải có đúng 1 UV layer cùng tên; assert sau khi join.
- **Kết quả nhìn:** ở HERO (khoảng 25 m), render bản bake gần như trùng bản procedural (`d2_v04_HERO` so với `d2_v05_baked_HERO`).
- **Thời gian bake gần như không phụ thuộc số sample** (4 spp → 2 spp vẫn ~6 phút). Phần lớn thời gian là chi phí cố định của 418 object / 28 material trên CPU.
  - Muốn nhanh hơn: join trước khi bake (nhưng phải đổi kính sang toạ độ khác Generated), hoặc dùng GPU.

## Lỗi / giới hạn và cách sửa lần sau
- **Atlas chung cho 418 mảnh cho texel density thấp** (34–41 px/m; game thường cần 256–512 px/m cho hero asset nhìn gần). Ở CLOSE (8 m) tường bị mềm, nên render CLOSE final dùng material procedural.
  - Palette swatch đã làm: 14 material màu phẳng dồn về các ô trên cùng, đúng màu, không tốn diện tích.
  - Nhưng texel density gần như không tăng (41 → 40 px/m). Diện tích chủ yếu là tường, mái, gỗ, và `pack_islands` vẫn để nhiều chỗ trống.
  - **Cách đúng cho hero asset game:**
    - Tường, mái, đá móng dùng **texture tileable + trim sheet** (UV theo world scale, 512 px/m).
    - Chỉ bake **lớp unique** (dirt band, rêu mép mái, mảng gạch lộ) vào mask / vertex color.
    - Đạo cụ dùng palette swatch.
  - Ghi vào việc D6/D7.
- Smart Project tạo nhiều seam trên vật cong (bánh xe), nhưng màu gần đồng nhất nên không thấy seam. Nếu vẽ tay tiếp trong Substance hoặc Texture Paint thì cần unwrap tay.

## Bài học quan trọng nhất: hull outline đổ bóng
**Vỏ inverted hull là một lớp kín bao ngoài mesh 3 cm. Nếu để nó cast shadow, toàn bộ vật thể nằm trong bóng của chính nó.**
- Ánh nắng chỉ lọt qua thành noise. Beauty trông "xám lạnh, bẩn", và Kuwahara che mất lỗi.
- Chỉ phát hiện được nhờ render **pass light** (`BDpass_D2_light.png` trước khi sửa).
- **Sửa:** material viền = Mix(Emission, Transparent, Fac = Light Path *Is Shadow Ray*), bật `use_backface_culling_shadow`.
- **Luôn render pass light sau khi thêm outline.**
