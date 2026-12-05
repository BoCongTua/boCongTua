# SKILL — Grass V2 (phương pháp Cỏ Dại Studio, rebuild bằng script)

Nguồn phương pháp: `grass-system.md` trong Drive skills (mô tả graph "grass Do It With Me.blend" / grass v2.1).
File .blend gốc 16.7 MB **không tải được** qua connector → node graph được dựng lại bằng Python (`npr_lib.ng_grass_v2`, `mat_grass_v2`, `ng_grass_color_v2`, `mat_ground_v2`, `gen_blade_v2_texture`). Texture lá cỏ là texture TỰ TẠO (procedural), không copy.

## Graph `GrassV2 | Surface Deform` (4 frame)
1. **GRASS GENERATOR** — Distribute (density × mask 'grassmask' × falloff khoảng cách camera) → Store `normal` (normal mặt đất), `random` (vector 0..1).
2. **BLADES** — Line 5 điểm, random yaw + nghiêng nhẹ + random length → Realize (curve).
3. **WIND GENERATOR** — Noise tại **vị trí gốc** (Field at Index của điểm đầu curve) + time·Speed → cả cụm cỏ chuyển động cùng nhau. Hướng = mix(hướng gió, random, Randomness). Uốn = t²·strength·length (gốc cố định, ngọn lắc nhiều nhất) + rủ xuống. Store `wind`, `uvy`.
4. **ALIGN TILT TO CAMERA** — `tilt = atan2(dot(N, toCam), dot(N×T, toCam))` → Set Curve Tilt → Curve to Mesh với profile theo **trục X** (đã kiểm chứng: dot(normal, toCam) median 0.976; profile Y cho 0.004 = edge-on). Store `UVMap` (uvx,uvy) CORNER.

## Material
- `Grass Color` group = Noise(world Position, scale .06) → ramp tuyến tính đúng số liệu v2: 0.10 (0.86,0.72,0.09) / 0.31 (0.59,0.67,0.05) / 0.61 (0.21,0.26,0.04) / 0.83 (0.07,0.12,0.05). **Đất và cỏ cùng dùng group này → không seam.**
- Toon light từ `normal` mặt đất (Diffuse → Shader to RGB → smoothstep) → cỏ sáng/tối theo địa hình chứ không theo từng lá.
- HSV: Value theo chiều cao lá (texture R), Hue theo random.y; vùng gió mạnh `wind` → Screen vàng nhạt (gust highlight).
- Collage Selector: random.x chọn 1/4 ô atlas.
- Alpha > .5 & Is Camera Ray → cỏ không đổ bóng (nhẹ, sạch).

## Bẫy Blender 5.x
- `Curve to Mesh` có input **Scale** riêng; nếu gán default 1.0 thì bán kính bị bỏ qua → nối `Radius` field vào Scale.
- Socket `Fac` → `Factor`.

## Tham số Day01
Density 48 (× falloff 60 m), Radius .05, Length .45, Wind 1.0 / Speed 1.2.
