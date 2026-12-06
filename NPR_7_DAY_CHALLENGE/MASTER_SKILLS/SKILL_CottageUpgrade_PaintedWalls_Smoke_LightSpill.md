# SKILL — Nâng cấp nhà NPR: tường vẽ tay, khói ống khói, ánh đèn hắt, đạo cụ kể chuyện

Code: `DAY_01_COMPOSITION/05_blender/house_plus.py` (gọi từ `build_day01.py --look sunset`)
Chứng minh: `08_breakdown/BD_v003e_house_before_after_CamH.png`, `BD_v003d_vs_v003e_CamD.png`

## 1. `painterly()` — màu nền vẽ tay cho NPR_Surface
Thay màu phẳng của asset bằng chuỗi node sau:
- Texture Coordinate **Object** → nhân với vector `stretch` (z nhỏ = nét cọ dọc dài) → Noise (scale 2–8, detail 4, roughness 0.62).
- ColorRamp có 2 tông sơn (mix ± 0.14), để thành vệt cọ chứ không thành nhiễu.
- Gradient theo **z object** (`grad=(z0, z1, màu, lượng)`) dùng cho vệt bẩn/hắt đất ở chân tường hoặc rêu ở chân đá. Mép gradient được phá bằng chính noise đó (MULTIPLY_ADD), nên trông như vẽ chứ không như airbrush.
- `shadow_tint` riêng cho tường: (0.60, 0.58, 0.80), để mặt tiền ngược sáng đọc như **xám tím trung tính** chứ không trắng phẳng.

## 2. Ánh đèn hắt từ cửa sổ/đèn lồng = point light đi vào toon light
`NPR_ToonLight` = Diffuse → Shader to RGB, nên **mọi đèn trong scene** đều cộng vào giá trị L trước toon step.
- Đặt point light 9–32 W cách tường 0.3–0.6 m, `cutoff_distance` 3.2: trên tường hiện một vùng "lit" ấm có mép mềm (Softness 0.12), mặt đất trước cửa cũng ấm lên.
- Màu đèn mất khi qua RGBtoBW. Màu ấm đến từ `sun_tint` của LOOK, vì vậy vùng sáng tự khớp bảng màu hoàng hôn.
- Lỗi đã gặp: ở mức 34–55 W cả mặt tiền sáng đều, mất cảm giác ngược sáng → giảm còn khoảng 1/3.

## 3. Khói ống khói NPR
- 24 icosphere (subdiv 3, jitter đỉnh), dọc theo đường cong `top + z·t + wind·t^1.5·7 + lắc (biên độ tăng theo t)`; bán kính 0.26 → 1.46.
- Material: NPR_Surface (base #EDE3E3, bóng tím, sáng cam), trộn với Transparent bằng `ObjectInfo.Alpha × (1 − smoothstep(LayerWeight.Facing))`.
  - Độ mờ từng cụm nằm ở `ob.color.a`: 0.8·(1−t)^1.6.
  - Mép mềm nhờ Facing, không cần volume (EEVEE CPU vẫn nhanh).
- `visible_shadow = False` để khói không đổ bóng lên mái.

## 4. Đạo cụ kể chuyện (parent vào nhà, toạ độ object space)
- Đống củi dưới mái trái: đầu khúc gỗ màu sáng nhờ `cap_material` (mặt có normal song song trục).
- Thùng gỗ có đai sắt, thùng thưa, luống rau nâng, hướng dương quay về người xem, bậc đá dẫn từ cuối đường vào cửa.
- Mỗi cụm gọi `prop_holes.append(world_xy(...))`, nên cỏ GN được khoét chỗ, không mọc xuyên đạo cụ.

## UE5
- `painterly` → Material Function (WorldAligned/LocalPosition noise + 2 màu).
- Light spill → point light có Light Channel riêng cho nhà.
- Khói → Niagara sprite dùng cùng NPR material (alpha theo tuổi hạt).
