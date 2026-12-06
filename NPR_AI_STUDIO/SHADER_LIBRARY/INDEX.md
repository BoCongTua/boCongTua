# SHADER_LIBRARY — chỉ mục (code: `NPR_7_DAY_CHALLENGE/SHADER_LIBRARY/`)
| Node group / hàm | File | Thông số chính |
|---|---|---|
| `NPR_ToonLight` | npr_lib.py | cloud shadow (LOOK.cloud), light pool `LOOK.pool` + `pool2` |
| `NPR_Surface` | npr_lib.py | Base, Step, Softness, Shadow/Light Tint, Terminator, AO, Emission, Fog Amount |
| `NPR_AtmosFog` | npr_lib.py | LOOK.fog (start, falloff, max, height) |
| `GrassV2 | Surface Deform`, `Grass Color` | grass_v2.py | Density, Card Width, Length, Wind, Far Scale |
| `NPR_LeafFaceCamera` + `mat_leaves_map1` | npr_lib.py | card scale, roll, ramp, foliage key |
| `world_npr` | npr_lib.py | top/mid/horizon, sun glow, brush bands |
| `painterly()` | DAY_01/05_blender/house_plus.py | 2 tông, stretch, grad, tiles (ngói/gạch), patches (gạch lộ) |
| `mat_smoke`, `mat_cloud_sunset` | house_plus.py, build_day01.py | alpha theo Facing / Generated Z + rim |
| comp `comp_day01` | DAY_01/05_blender | Kuwahara theo độ phân giải, bloom, lift/gain, vignette |
| `NPR_Outline` (inverted hull) | DAY_02/05_blender/mill_kit.py `add_outline` | Solidify 0.03, offset +1, flip, material offset; Emission #3B2A2A; **Is Shadow Ray → Transparent** + backface cull shadow |
| `mat_glass` | mill_kit.py | Kính vẽ: gradient Generated Z + 2 vệt sáng chéo, Emission |
| bake atlas | DAY_02/05_blender/bake_mill.py | Base Color → Emission → Cycles EMIT, palette swatch cho material màu phẳng |
