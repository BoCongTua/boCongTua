# TARGET LOOK v003 — "cảnh mong muốn" (user's Drive folders)

## What was actually opened (honest log)
| Item | Accessed? | Notes |
|---|---|---|
| Folder 1: Chinese Blender anime-scene course (课时2…37 .mp4) | Listing only | Videos can't be watched from the cloud session, and no transcript was available. **Not watched.** |
| Folder 2 › tawan-sunflower › c09 › `Blender.png` (2000×2000) | **Viewed** | Final "Sunset" render, used as the main target |
| c11 › `mid_ground.png` | **Viewed** | Painted mid-ground layer: olive tree, warm lit patch |
| c09 › `gouache_leaves.png` | **Viewed** | 4×4 square-brush leaf clump atlas, used only to understand the brush shape |
| c09 › `Illustration.png` (12 MB) | No | Over the 10 MB connector limit |
| `-お知らせ-` PDF (course material terms) | **Read** | IP belongs to Coloso and the instructor. Use is limited to taking the course, and material must not be disclosed to third parties. Work made while practising may be posted with a credit line. |

→ **None of the course files (images, .blend) are copied into this repo.** Every technique below is re-implemented in our own code.
Credit: look inspired by the exercise "Coloso – Tawan Sunflower" (practice reference).

## Target analysis (in my own words)
1. **Light:** low golden-hour sun. **Most of the ground is in cool olive or grey shadow**, with a single warm gold pool that pulls the eye to the focal subject. The value split is strong (about 70% dark, 30% lit).
2. **Palette:**
   - Lit grass: gold / orange #E8B33A.
   - Shadowed grass: olive grey.
   - Lit trees: ochre / yellow. Trees in shadow: blue-green silhouettes.
   - Background: blue / violet fog. Sky: painted blue with broad brush bands.
3. **Foliage:** blocky leaf clumps built from **flat square-brush strokes** with dry-brush edges. They are not real leaf shapes, but read as gouache painting.
4. **Depth:** dark foreground, lit mid-ground, and a background washed out by blue fog (aerial perspective).

## Translation into Blender (v003)
| Target | Implementation | File |
|---|---|---|
| Light pool + land in shadow | `LOOK['pool']` cookie inside `NPR_ToonLight`: a noisy ellipse; everything outside goes to shadow (shared by all materials) | `SHADER_LIBRARY/npr_lib.py` |
| Low golden sun | Back-right sun at ~22° along the valley axis (a left sun was blocked by the 22 m hill, see `BD_sunset_lighting_fixes_CamC.png`) | `build_day01.py` |
| Warm light / cool shadow | `sun_tint` (1.30, 0.98, 0.62) and `shadow_mul` in `NPR_Surface`; Grass V2 palette switched to gold, shadow multiply #6F7C98 | npr_lib / build_day01 |
| Gouache leaf clumps | `paint_gouache_atlas()`: random-walk clusters of square-brush dabs with grain-threshold dry edges and bristle streaks, in the same 2×2 layout as the Map1 atlas | npr_lib |
| Lit / dark tree masses | `foliage_dir` (a fixed foliage key) × visibility of the real sun (ToonLight with an up normal) → dappled canopies | npr_lib `mat_leaves_map1` |
| Painted sky | `world_npr(brush=…, sun_dir=…)`: noise bands plus a warm glow toward the sun | npr_lib |
| Blue aerial perspective | Fog #7590BE; mountains #7286B0; far forest #4A6A66 | LOOK fog / build_day01 |
| Painterly finish | Kuwahara scaled to resolution, cool-shadow / warm-highlight grade, stronger vignette | `comp_day01.py` |
