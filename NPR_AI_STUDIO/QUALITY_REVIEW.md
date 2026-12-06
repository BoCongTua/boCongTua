# QUALITY_REVIEW — tổng hợp (Art Dept chấm; chi tiết từng phiên bản: `NPR_7_DAY_CHALLENGE/QUALITY_REVIEW.md`)

Thang điểm 100: Composition 20 · Lighting 15 · Color 10 · Modeling 15 · Shader 15 · Storytelling 10 · NPR style 10 · Optimization 5.
Đích: mỗi ngày ≥ 80, bài cuối ≥ 90.

| Ngày | Phiên bản | Điểm | Còn thiếu (giao bộ phận nào) |
|---|---|---|---|
| D2 | v001 | **88** | Shader 13/15: atlas ~40 px/m → **Claude** tách trim sheet (D6/D7). Modeling 13/15: đạo cụ primitive → **Tripo** khi có key / Claude. Lighting 13/15: chưa bounce → **Claude** (D5). Concept chưa có → **Art Dept** |
| D1 | v003g | **92** | Modeling 12/15: nhà là asset thư viện → **Tripo/Claude** dựng hero model (D2). Shader 14/15: chưa có outline → **Claude** (D2). Lighting 14/15: chưa có bounce → **Claude** (D5). Color 9/10: mây hơi tím → **Art Dept** duyệt màu |

## Deliverables mục 8 — Day 01
| Hạng mục | Có? | File |
|---|---|---|
| Concept / bố cục | ✅ (3 blockout camera) | `07_render/wip/DAY01_composition_contact_sheet.png`, `03_concept/COMPOSITION_OPTIONS.md` |
| Moodboard + reference | ⚠️ chỉ link + phân tích (Pinterest bị chặn) | `01_research/RESEARCH_DAY01.md` |
| Model gốc Tripo | ❌ Tripo 401 | dùng DreamWorld_Hana + Map1 (asset của user) |
| Model đã sửa mesh | ⚠️ bài thử tool | `NPR_AI_STUDIO/CLEAN_MODELS/TEST_House03_*` |
| File Blender | ✅ | `05_blender/DAY01_ValleyHouse_v003g.blend` |
| NPR shader | ✅ | `SHADER_LIBRARY/` + `house_plus.py` |
| Beauty render | ✅ | `07_render/final/..._CamD_sunset_v003g.png`, `..._CamH_house_v003f.png` |
| Wireframe | ✅ | `08_breakdown/BD_Day01_shader_passes_CamH.png` (ô 1) |
| Shader breakdown | ✅ | cùng sheet: wire → base color → toon light mask → beauty |
| Video animation | — (không yêu cầu D1) | |
| Skill đã dùng / skill mới | ✅ | `SKILLS/INDEX.md` |
| Báo cáo lỗi | ✅ | `REPORT_DAY01.md` mục "Lỗi / giới hạn" |
