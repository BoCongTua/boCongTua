# SKILL — Sunset look: light-pool cookie + gouache leaves (Day01 v003)

**Use:** turn any NPR scene into an anime-style "golden hour" look. Mostly cool shadow, with one warm pool of light on the subject.

## Steps (code: `SHADER_LIBRARY/npr_lib.py`)
1. `L.set_look('sunset')` **before** `L.build_all_groups()`. Every shared group (ToonLight, Surface, Fog) reads `LOOK`.
2. **Light pool (cookie).** In `NPR_ToonLight`, the shadow amount is `max(cloud, smoothstep(.7, 1.1, |P.xy − c| / r + noise·.9 − .45) · amount)`.
   It is light-side only, so it also affects grass, ground and leaves. Put the centre `c` slightly in front of the subject.
3. **Sun direction.** First check the shadows that hills cast (shadow length = h / tan(elevation)).
   Day01: a 22 m hill at 17° gives a ~70 m shadow that blacks out the whole valley. Fix: light from the back along the valley axis.
4. **Colour.** `sun_tint` sets the warm lit side; `shadow_mul` sets the cool shadow side. Grass V2 changes only `GRASS_COLOR` / `SHADOW` (module constants).
5. **Gouache leaves.** `paint_gouache_atlas(path, seed)`:
   - Builds an atlas in the same layout as the existing card UVs.
   - Each clump is 12–18 rotated box-SDF dabs plus 3 small satellite dabs.
   - Edge: `d < e` and `grain·(.6 + .4·streak) > feather`, which gives a dry-brush edge.
   - Value: random per dab, with bristle streaks along v.
6. **Foliage key.** `half-lambert(norm · foliage_dir) × mix(foliage_shadow, 1, visibility)`.
   Visibility comes from `NPR_ToonLight` with normal (0, 0, 1). The tree keeps its cast shadows while still showing a lit gold side.
7. **Painted sky.** `world_npr(brush=.06, sun_dir=…, glow_power=28)`. A high power keeps the glow near the sun, so the sky stays blue.
8. **Compositor.** Kuwahara size scales with `resolution_x / 1920`, so tests and finals look the same.

## UE5
- Light pool: Light Function material on the Directional Light (same noise and ellipse maths).
- Gouache atlas: foliage texture.
- Foliage key: custom Material Parameter Collection vector.
- Sky: Sky Sphere material.
