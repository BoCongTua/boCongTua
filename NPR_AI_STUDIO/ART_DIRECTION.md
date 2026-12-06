# ART_DIRECTION — Art Department (ChatGPT + Codex)

> Các phần có nhãn **[Claude draft – chờ Art Dept duyệt]** do Claude viết khi chưa nhận được yêu cầu từ ChatGPT/Codex. Art Dept có quyền sửa hoặc thay. Claude không tự đổi các mục đã khoá.

## Định hướng chung (KHOÁ)
- NPR, stylized, hand-painted, nền anime Nhật. Tham khảo tinh thần Ghibli / Tiny Glade / Tiny Delivery, **thiết kế gốc**.
- Cảm xúc chủ đạo: "nơi có người sống", ấm áp, chậm rãi, có chuyện kể.
- Quy tắc hình ảnh:
  - Bóng lạnh (xanh tím, không xám đen), sáng ấm.
  - Value: tiền cảnh đậm → trung cảnh (điểm nhấn) sáng nhất → hậu cảnh nhạt dần qua sương.
  - Shape language: khối tròn lớn, mái dốc mềm, đường S dẫn mắt.
  - Lá và cỏ quay về camera, đọc như nét cọ.
  - Đạo cụ phải kể chuyện, không rải ngẫu nhiên.
- Chi tiết palette và quy tắc Day 01: `../NPR_7_DAY_CHALLENGE/ART_DIRECTION.md`.

## Kế hoạch 7 ngày
| Ngày | Chủ đề | Kỹ năng mới bắt buộc |
|---|---|---|
| 01 | Composition + Visual Storytelling — "ngôi nhà cuối thung lũng lúc hoàng hôn" | ✅ Xong (92). Bố cục, light pool, Grass V2, lá quay camera, khói, đèn hắt |
| 02 | Kiến trúc fantasy + Hand-painted Material | Hero model tự dựng (modular kit), UV, **bake hand-painted texture**, outline |
| 03 | Rừng NPR, cây cỏ hoa + Geometry Nodes | Tree generator GN, foliage system, gió, hoa |
| 04 | Shader nước nâng cao + Animation | Water NPR (foam, ripple, flow), animation render |
| 05 | Ánh sáng anime + Compositing | 3 mood ánh sáng trên cùng 1 scene, comp pass |
| 06 | Thế giới tí hon | Scale storytelling, DOF, macro props |
| 07 | Environment hoàn chỉnh | Tổng hợp, polish, portfolio breakdown |

## DAY 02 — [Claude draft – chờ Art Dept duyệt]
**Chủ đề:** "Tiệm bánh cối xay nước bên suối" (watermill bakery). Đây là thiết kế gốc.
- Nhà gỗ và đá 2 tầng, tầng trên nhô ra trên khung gỗ.
- Mái ngói dốc lệch hai bên, ống khói lò bánh, một bánh xe nước.
- Cầu đá nhỏ, giàn hoa tử đằng.

**Shape language:**
- Thân nhà hơi phình, góc bo tròn.
- Mái lớn chiếm khoảng 45% silhouette, cong võng nhẹ ở sống mái.
- Cửa sổ tròn và chữ nhật xen kẽ.

**Palette (buổi sáng sớm, nắng xiên):**
| Vai trò | Màu |
|---|---|
| Vữa | #F1E6CF |
| Gỗ | #7A5236 / #A57A4E |
| Ngói | #C8644A → #E39168 (đỏ đất nung) |
| Đá | #A7A29A |
| Rêu | #8EA04C |
| Nước | #6FB7C7 → #2F6F8A |
| Bóng | tint #6C7FB8 |
| Bầu trời | #9CCBEA → #EAF3F4 |

**Camera:**
- Hero 3/4 thấp từ bờ suối (35 mm): bánh xe nước ở tiền-trung cảnh, cửa tiệm sáng ở 1/3 phải.
- Một cận chất liệu (material close-up).
- Một wireframe cho breakdown.

**Kể chuyện:**
- Khói lò bánh và bao bột chất cạnh cửa.
- Bảng hiệu hình ổ bánh (vẽ tay, không chữ thương hiệu).
- Mèo nằm trên bậu cửa sổ: một silhouette khối đơn giản.

**Tiêu chí duyệt:**
- Silhouette nhà đọc được khi thu nhỏ 128 px.
- Chất liệu đọc được "vẽ tay" ở cận cảnh: nét cọ có hướng theo vật liệu.
- Không có material phẳng mặc định.
