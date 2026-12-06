# PROGRESS — 7 ngày (chi tiết: `NPR_7_DAY_CHALLENGE/PROGRESS.md`)
| Ngày | Chủ đề | Trạng thái | Điểm |
|---|---|---|---|
| 01 | Composition + Visual Storytelling | ✅ v003g + đủ deliverables mục 8 (trừ Tripo) | 92 |
| 02 | Kiến trúc fantasy + Hand-painted Material | ✅ v001: tiệm bánh cối xay nước, Claude tự dựng (Tripo 401), bake atlas + FBX, outline | 88 |
| 03 | Rừng NPR + Geometry Nodes | — | — |
| 04 | Nước nâng cao + Animation | — | — |
| 05 | Ánh sáng anime + Compositing | — | — |
| 06 | Thế giới tí hon | — | — |
| 07 | Environment hoàn chỉnh | — | — |

## Nhật ký
- 2026-12-06:
  - Nhận MASTER PROMPT. Kiểm tra môi trường (xem `HANDOVER.md`) và tạo `NPR_AI_STUDIO`.
  - Viết tool `mesh_cleanup.py` có bảo vệ topology, thử trên asset nhà.
  - Render breakdown pass Day 01 (wire/base/light/beauty).
- 2026-12-06 (D2):
  - Dựng `mill_kit.py` (418 mảnh) và cảnh `build_day02.py` với 3 camera.
  - `bake_mill.py`: painterly → atlas 2048 + palette swatch → `SM_MillBakery` (32.5k tris, FBX).
  - Sửa lỗi outline hull tự đổ bóng (Is Shadow Ray → Transparent) và lỗi gộp UV theo tên khi join.
  - Final HERO/SIDE/CLOSE + breakdown. Tự chấm 88.
