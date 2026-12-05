# TECHNICAL_TASKS (Claude = Technical Artist)

## Day01 — DONE / WIP
- [x] Blender 5.3 headless (bpy PyPI) + EEVEE/EGL trong container
- [x] `SHADER_LIBRARY/npr_lib.py`: NPR_ToonLight, NPR_HalfLambert, NPR_Surface (step, cool shadow, warm light, terminator, AO, fog), NPR_AtmosFog, NPR_GroundColor
- [x] Foliage cards GN (bush) — card hướng camera + blob shadow
- [x] **Grass V2 (Cỏ Dại)** — `ng_grass_v2` + `mat_grass_v2` + `Grass Color` + `mat_ground_v2` (xem MASTER_SKILLS/SKILL_GrassV2_CoDai.md)
- [x] **Map1 trees** import FBX + NPR leaf/bark + **lá xoay về camera** `NPR_LeafFaceCamera` (MASTER_SKILLS/SKILL_LeafFaceCamera_Map1.md)
- [x] Far forest = Map1 trees instanced theo `forestmask`
- [x] Props Hana: bỏ đĩa cỏ gốc (strip_grass_disc) để đất + Grass V2 liền mạch
- [x] Compositor COMP_Day01 (Kuwahara anisotropic, bloom, lift/gain, vignette)
- [ ] Gió animation preview (scene time đã nối vào wind; cần render turntable/loop ngắn) → Day03

## Backlog
- D3: wind cho lá Map1 (vertex offset theo noise world + mask ngọn)
- D4: NPR water node group (depth color, foam ring, flow map, toon specular)
- D5: 3 lighting preset (morning / sunset / night) thành hàm `light_preset(name)`
- UE5: port NPR_Surface → Material Function, LeafFaceCamera → WPO + Pivot Painter
