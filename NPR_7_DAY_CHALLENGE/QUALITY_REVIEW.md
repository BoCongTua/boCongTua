# QUALITY_REVIEW

## Day02 v001 — "Watermill bakery by the stream" (kiến trúc fantasy + vật liệu vẽ tay)
Final:
- `DAY_02_ARCHITECTURE/07_render/final/DAY02_WatermillBakery_HERO_v001.png`, `_SIDE_v001.png`: asset đã bake (game-ready).
- `_CLOSE_v001.png`: material procedural, vì atlas chỉ ~40 px/m, không đủ cho khoảng cách 8 m.

Breakdown:
- `08_breakdown/BD_D2_shader_passes_HERO.png` (wire / base / light / beauty)
- `BD_D2_procedural_vs_baked_CLOSE.png`
- `BD_D2_outline_selfshadow_fix_HERO.png`

| Tiêu chí | Điểm | Lý do |
|---|---|---|
| Composition (20) | 18 | Silhouette mái đỏ trên trời xanh và vòng bánh xe đọc rõ; cây trái và bụi phải đóng khung. Trừ: lan can cầu tiền cảnh trái là khối xám nặng, nhà nằm gần giữa khung |
| Lighting (15) | 13 | Nắng sáng ấm, bóng đổ sắc (mái che, bồn hoa, tử đằng) sau khi sửa lỗi hull tự đổ bóng. Trừ: không có bounce/GI; mặt bóng của nhà ở HERO ít thấy |
| Color (10) | 9 | Vữa kem, ngói đất nung, cửa teal bù màu, tử đằng tím nhấn. Trừ: cỏ hơi bão hoà so với nhà |
| Modeling (15) | 13 | Hero building tự dựng hoàn toàn: mái võng, tầng trên nhô ra, đầu hồi chéo, bánh xe 18 cánh. Trừ: bao bột và ổ bánh là primitive đơn giản, tử đằng là icosphere thô, nước máng gần như không thấy |
| Shader (15) | 13 | Painterly (nét cọ, ngói, rêu, gạch lộ), kính vẽ gradient, outline hull, bake ra atlas. Trừ: texel density atlas thấp; outline độ dày cố định, chưa có viền trong |
| Storytelling (10) | 9 | Tiệm bánh + cối xay: khói lò, ổ bánh trên bậu, mèo, biển hiệu, bao bột, suối quay bánh xe. Trừ: chưa có dấu hiệu người đang làm việc (cửa mở, khay bánh) |
| NPR style (10) | 9 | Đúng chất anime BG ban ngày. Trừ: mép mái và ván gió chưa có nét vẽ tay |
| Optimization (5) | 4 | 1 mesh 32.5k tris, 2 material, 1 texture 2048, FBX. Trừ: bake 6 phút do 418 object; atlas phí diện tích |
| **Tổng** | **88** | Đạt mục tiêu ≥ 80 |

**Để lên 90+:**
1. Atlas tách tường/mái tileable + trim sheet (512 px/m).
2. Viền trong bằng Line Art hoặc vẽ vào texture.
3. Đạo cụ bánh/bao bột dựng chi tiết hơn.
4. Nước máng + thác nhỏ ở bánh xe (D4).
5. Bounce light (D5).

## Day01 v003g — feedback: "nâng lên 100" (sửa 3 điểm bị trừ của v003f)
Final: `DAY_01_COMPOSITION/07_render/final/DAY01_ValleyHouse_CamD_sunset_v003g.png` · Blend `05_blender/DAY01_ValleyHouse_v003g.blend` · cận nhà vẫn là `..._CamH_house_v003f.png`
So sánh: `08_breakdown/BD_v003f_vs_v003g_CamD.png`
- **Tiền cảnh trái không còn đơn điệu:**
  - Thêm vũng nắng thứ hai (`LOOK['pool2']`, ellipse kéo dài theo x) trên sườn đồi, tạo nhịp tối → sáng → tối → nhà sáng.
  - Đặt cụm đá rêu và một bụi cây trong vũng nắng làm điểm dừng mắt.
- **Mây bớt phẳng** (`mat_cloud_sunset`):
  - Chuyển màu theo Generated Z: đáy hồng tím, đỉnh kem ấm, mép được phá bằng noise.
  - Viền vàng ngược nắng bằng LayerWeight × Z.
  - Shadow tint sáng hơn nên mây có khối tròn.
- **Khói bớt đều:** kích thước và độ dẹt từng cụm ngẫu nhiên; nửa trên tản ra; cột ngắn hơn.
  - Đã thử thêm khoảng hở và cụm khói rời, nhưng ở 6–16 spp chúng thành chấm nhiễu nên đã bỏ.

| Tiêu chí | v003f | v003g | Lý do |
|---|---|---|---|
| Composition (20) | 18 | **19** | Sườn trái có nhịp sáng/tối và điểm dừng mắt. Trừ: nhà vẫn nhỏ trong khung hero |
| Lighting (15) | 14 | 14 | Trừ: không có GI/bounce thật, ánh sáng phụ là giả lập |
| Color (10) | 9 | 9 | Mây đã có khối nhưng vẫn ngả tím hồng; bụi cây tiền cảnh hơi xanh lạnh so với bảng màu |
| Modeling (15) | 12 | 12 | Thân nhà là asset thư viện, chi tiết bằng primitive; chưa có hero model tự dựng (Tripo 401) |
| Shader (15) | 14 | 14 | Chưa có line-art/outline pass, nét vẽ ở mép vật thể chưa đều như tranh tay |
| Storytelling (10) | 10 | 10 | |
| NPR style (10) | 10 | 10 | |
| Optimization (5) | 4 | 4 | 1920 16 spp khoảng 5 phút CPU, chưa tối ưu instancing của đạo cụ |
| **Tổng** | 91 | **92** | **Không chấm 100**: các điểm còn thiếu (model nhà tự dựng, line-art pass, GI) cần thêm hạng mục mới, không thể đạt bằng tinh chỉnh |

## Day01 v003f — feedback: "nhà quá sơ sài" → "nâng cấp cảnh" → "nhà chưa đủ chi tiết" → "chấm điểm"
Final: `DAY_01_COMPOSITION/07_render/final/DAY01_ValleyHouse_CamD_sunset_v003f.png` (hero) · cận nhà `..._CamH_house_v003f.png` · Blend `05_blender/DAY01_ValleyHouse_v003f.blend`
So sánh: `08_breakdown/BD_v003f_house_detail_steps_CamH.png` (trước → v003e → v003f) · Code: `05_blender/house_plus.py` · Skill: `MASTER_SKILLS/SKILL_CottageUpgrade_PaintedWalls_Smoke_LightSpill.md`
- **Vật liệu nhà vẽ tay:**
  - Vữa có nét cọ, dải bẩn ấm ở chân tường, mảng gạch lộ dưới vữa.
  - Mái ngói rêu chia hàng có viền vữa, gỗ và đá có biến thiên màu.
- **Chi tiết kiến trúc:**
  - Ống khói gạch, cửa chớp xanh ngọc, vòng hoa trên cửa.
  - Hoa hồng leo góc trái, bồn hoa ở cửa sổ tầng trên.
- **Ánh sáng thực tế:** đèn lồng và 4 đèn hắt cửa sổ (point light đi vào toon light), tạo vùng ấm trên tường ngược sáng và trước cửa.
- **Kể chuyện:**
  - Khói bếp bay theo gió (24 cụm NPR có mép mềm).
  - Đống củi, thùng gỗ, thùng thưa, luống rau, hướng dương, bình tưới, chổi, nhà chim.
  - Bậc đá dẫn từ cuối đường vào cửa.

| Tiêu chí | v003d | v003f | Lý do |
|---|---|---|---|
| Composition (20) | 18 | 18 | Cột khói tạo đường chéo nối nhà với bầu trời. Trừ: sườn tiền cảnh trái vẫn là mảng lớn đơn điệu |
| Lighting (15) | 13 | **14** | Ánh đèn hắt từ cửa sổ/đèn lồng trên mặt tiền ngược sáng, tách ấm/lạnh rõ |
| Color (10) | 9 | 9 | Cửa chớp xanh ngọc và hoa hồng thêm điểm nhấn bổ sắc với vàng cam. Mây hồng còn hơi đậm |
| Modeling (15) | 10 | **12** | Thêm khoảng 25 loại chi tiết procedural. Trừ: thân nhà vẫn là asset thư viện, chi tiết bằng primitive; ở CAM_D nhà nhỏ nên chi tiết chỉ đọc rõ ở CAM_H |
| Shader (15) | 14 | 14 | `painterly()`: nét cọ, gradient, ngói, gạch lộ; khói NPR alpha theo Facing |
| Storytelling (10) | 9 | **10** | Khói bếp + đèn sáng + vườn + củi = "có người đang nấu bữa tối" |
| NPR style (10) | 10 | 10 | |
| Optimization (5) | 4 | 4 | Render 1920 16spp: 5m03s CPU (+20 s) |
| **Tổng** | 87 | **91** | Còn thiếu: tiền cảnh trái chưa có điểm nhấn; mây phẳng; khói hơi "sạch" và đều |

## Day01 v003d — feedback: "chưa đủ đẹp, thay lá cây và cỏ" → "cỏ … bài 7 8" → "phía sau còn quá đơn giản"
Final: `DAY_01_COMPOSITION/07_render/final/DAY01_ValleyHouse_CamD_sunset_v003d.png` · Blend `05_blender/DAY01_ValleyHouse_v003d.blend` · so sánh `08_breakdown/BD_v003_to_v003d_leaves_grass_background.png`
- **Lá (bài 6/7 Tawan):** texture `leaves_grid_collage` (2×2) của khoá đặt lên card cây Map1. Nhận xét: v003 dùng atlas gouache tự vẽ, trông như pixel vuông.
- **Cỏ (bài 8 Tawan):** atlas vẽ tay `grass_2` (3×3).
  - Mỗi card chọn ngẫu nhiên một ô; alpha dùng làm hệ số trộn (mép cọ mềm).
  - Màu lấy từ Grass Color dùng chung với mặt đất. Bóng chuyển sang ô-liu ấm thay vì xám xanh, hoa giảm còn khoảng 1.5%.
- **Texture khoá học** chỉ nằm ở `COURSE_LOCAL/` (gitignore, không pack vào .blend) theo điều khoản Coloso. Nếu không có thư mục này, build tự quay về atlas tự vẽ.
- **Hậu cảnh:**
  - Hàng rào cây và cây lẻ trên sườn sau nhà.
  - Dãy núi tầm trung.
  - Vũng sáng mờ dần ở xa, nên cánh đồng xa bắt nắng vàng.
  - Dải mây hồng và đàn chim về tổ.

| Tiêu chí | v003 | v003d | Lý do |
|---|---|---|---|
| Composition (20) | 17 | **18** | Hậu cảnh có 4–5 lớp chiều sâu (FG cỏ → nhà → cánh đồng + cây → rừng → núi giữa → núi xa → mây) |
| Lighting (15) | 13 | 13 | |
| Color (10) | 9 | 9 | Bóng cỏ ô-liu đúng tham chiếu; mây hồng hơi đậm |
| Modeling (15) | 10 | 10 | |
| Shader (15) | 14 | 14 | Cỏ/lá theo đúng bài 7–8 (collage selector, alpha factor, Grass Color dùng chung) |
| Storytelling (10) | 9 | 9 | Thêm chim về tổ lúc chiều |
| NPR style (10) | 9 | **10** | Tán cây và cỏ đọc như tranh vẽ tay |
| Optimization (5) | 4 | 4 | Render 1920 16spp: 4m40s CPU |
| **Tổng** | 85 | **87** | Chưa đạt 90: sườn phải sau cây vẫn tối trơn, mây còn phẳng, chưa có khói bếp |
| | | | **Lưu ý ghi nguồn:** lá và cỏ dùng texture của khoá. Khi đăng ảnh: "Coloso – Tawan Sunflower 例題の実習" |

## Day01 v003 — beauty pass "hoàng hôn" (feedback: "chưa đủ đẹp ý là cảnh" + ảnh cảnh mong muốn)
Final: `DAY_01_COMPOSITION/07_render/final/DAY01_ValleyHouse_CamD_sunset_final_v003.png` (hero, CAM_D) · phụ: `..._CamC_sunset_v003.png`
So sánh: `08_breakdown/BD_v002noon_vs_v003sunset_CamC.png`, `BD_beautypass_iterations_CamD.png`, `BD_sunset_lighting_fixes_CamC.png`
Đích: render "Sunset" trong tài liệu khoá Tawan Sunflower (Coloso) user đưa — chỉ dùng làm tham chiếu thị giác.

| Tiêu chí | v002 | v003 | Bằng chứng / lý do |
|---|---|---|---|
| Composition (20) | 16 | **17** | CAM_D mở trời (~40% khung), cây gouache khung trái, đường + hàng rào dẫn vào nhà ở 1/2 giữa. Trừ: cây liễu trái bị cắt mép, 2 mây đặt hơi "đều". |
| Lighting (15) | 11 | **13** | Nắng thấp ngược sáng ~22°, bóng dài về phía camera, **vũng sáng art-direct** quanh nhà (cookie), tiền cảnh chìm bóng → mắt đi thẳng vào nhà; cửa sổ ấm. Trừ: mặt tiền nhà hơi phẳng, rim trên tán là "foliage key" giả lập. |
| Color (10) | 9 | **9** | Tách ấm/lạnh rõ (cỏ vàng #F2C24A ↔ bóng ô-liu/xanh, trời xanh tím + glow cam). Trừ: hoa trắng trong vùng bóng thành chấm nhiễu. |
| Modeling (15) | 10 | 10 | không đổi (asset library + procedural, Tripo vẫn 401) |
| Shader (15) | 13 | **14** | Atlas lá gouache tự vẽ bằng code (không dùng texture khoá học), LOOK preset dùng chung, trời vẽ (brush bands + sun glow), foliage key + sun visibility. |
| Storytelling (10) | 8 | **9** | "Chiều tối, đèn đã bật — có người ở nhà": giờ trong ngày kể chuyện. |
| NPR style (10) | 9 | **9** | Đọc như tranh gouache/nền anime. Trừ: mây toon phẳng, Kuwahara hơi mạnh ở cỏ tiền cảnh. |
| Optimization (5) | 4 | 4 | render 1920 16spp CPU: D 4m02s (gồm build), C 3m19s |
| **Tổng** | **80** | **85** | đạt mục tiêu 80+ cho ngày; chưa tới 90 (mức final tuần) |

Để lên 90: mây vẽ tay (alpha card + gouache), line art mảnh cho nhà, giảm Kuwahara ở FG, thêm khói bếp + dấu vết hành động.

## Day01 v002 — sửa cỏ (feedback user: "Cỏ sai")
Render: `DAY_01_COMPOSITION/07_render/final/DAY01_ValleyHouse_CamC_final_v002.png` · so sánh: `08_breakdown/BD_GrassFix_v001_vs_v002.png`
- Cỏ v001 sai so với Grass V2 của Cỏ Dại (lá tam giác procedural, ramp vàng, bóng xanh lam, không có atlas/cỏ cao/hoa). v002 dựng lại đúng spec trong `01-grass-blend-breakdown.md` (chi tiết: MASTER_SKILLS/SKILL_GrassV2_CoDai.md).
- Thêm frustum cull + card lớn dần theo khoảng cách → cỏ phủ tới nhà với camera tele mà vẫn nhẹ (render 1920: 1m53s).

| Tiêu chí | v001 | v002 | Lý do thay đổi |
|---|---|---|---|
| Composition (20) | 16 | 16 | không đổi |
| Lighting (15) | 11 | 11 | không đổi |
| Color (10) | 8 | 9 | palette Grass Color đúng, cỏ + đất + cây cùng một hệ xanh |
| Modeling (15) | 10 | 10 | không đổi |
| Shader (15) | 12 | 13 | Grass V2 đúng spec (atlas, flip, cỏ cao, hoa, bóng multiply #96A195, gió) |
| Storytelling (10) | 8 | 8 | |
| NPR style (10) | 8 | 9 | cánh đồng đọc như nền anime vẽ tay |
| Optimization (5) | 4 | 4 | |
| **Tổng** | **77** | **80** | đạt ngưỡng 80 (sát nút) — vẫn còn các điểm yếu dưới đây |

## Day01 v001 — render: `DAY_01_COMPOSITION/07_render/final/DAY01_ValleyHouse_CamC_final.png`
Chấm dựa trên render thật 1920×1080 (EEVEE 16 samples + compositor). Không tự chấm cao khi chưa có bằng chứng.

| Tiêu chí | Điểm | Bằng chứng / lý do |
|---|---|---|
| Composition (20) | **16** | Nhà là tiêu điểm rõ, cây Map1 làm khung trái, đường + hàng rào dẫn mắt từ góc phải dưới. Trừ: đỉnh núi tuyết chạm mép trên (tangent), thân cây FG cạnh tranh với nhà, trời quá ít. |
| Lighting (15) | **11** | Toon step + bóng lạnh/sáng ấm, bóng mây chạy trên đồi tạo chiều sâu. Trừ: ánh trưa khá phẳng, thiếu rim/bounce ấm trên tường nhà, chưa có điểm sáng nhấn (cửa sổ/đèn). |
| Color (10) | **8** | Palette vàng-lục Grass V2 thống nhất, fog xanh lam tách lớp xa. Trừ: đồi giữa hơi bệt một màu vàng-lục. |
| Modeling (15) | **10** | Nhà/props từ Asset Library (DreamWorld_Hana) + cây Map1; hàng rào, dây phơi, địa hình là procedural. Trừ: không có model Tripo (API 401), ghế đá đọc như hộp xám, chưa có chi tiết tự model mới. |
| Shader (15) | **12** | NPR_Surface, Grass V2 (wind/tilt/collage/shared Grass Color), lá xoay camera + ball normal, fog, Kuwahara. Trừ: cỏ ở trung cảnh thành chấm nhỏ, lá cây xa không có gió. |
| Storytelling (10) | **8** | Dây phơi, giếng, hòm thư, biển chỉ đường, đống rơm, chậu hoa → "có người sống". Trừ: chưa có dấu vết hành động (xe cút kít, cửa mở, khói bếp). |
| NPR style (10) | **8** | Đọc như nền anime vẽ tay (đặc biệt tán cây). Trừ: thiếu line art nhẹ ở kiến trúc. |
| Optimization (5) | **4** | Mesh cây linked data, cỏ giảm theo khoảng cách camera (Max Distance 60 m), render 2m37s CPU (llvmpipe, không GPU). |
| **Tổng** | **77 / 100** | **Chưa đạt mục tiêu 80** — ghi nhận thật. |

## Vòng cải thiện đã làm (có render chứng minh, `08_breakdown/BD_iteration_v2_to_v3.png`)
1. v1 → v2: thay cây procedural bằng **Map1 trees**, thay cỏ bằng **Grass V2**, đồi/núi thấp lại.
2. v2 → v3: lá **xoay về camera**; rừng xa bằng Map1 (bỏ blob như vách đá); bỏ đĩa cỏ dưới props (seam xanh nhạt); tăng mật độ cỏ, giảm hoa; cam C 75 → 62 mm + shift để thấy trời.
3. Bug cỏ: profile Y → edge-on (dot 0.004) → sửa về X (dot 0.976); Curve to Mesh Scale ghi đè radius → nối Radius field.

## Để lên ≥ 80 (Day01 v002, ưu tiên)
- Hạ shift để đỉnh núi không chạm mép, hoặc tăng shift cho đỉnh lọt hẳn + 1 đám mây lớn.
- Thêm khói bếp (volume card) + cửa sổ ấm → điểm nhấn kể chuyện + ánh sáng.
- Đổi ghế đá thành prop rõ hơn; thêm xe cút kít/giỏ rau cạnh đường.
- Line art (Line Art modifier/Freestyle mảnh) cho nhà.
