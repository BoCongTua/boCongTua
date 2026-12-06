# HANDOVER — đọc trước khi bắt đầu (cập nhật: 2026-12-06)

## Kiểm tra môi trường (2026-12-06)
| Hạng mục | Trạng thái | Ghi chú |
|---|---|---|
| Blender | ✅ 5.3.0 headless (bpy) | EEVEE trên CPU (không GPU): 1920 px, 16 spp ≈ 5 phút/ảnh |
| Tripo AI (`api.tripo3d.ai`) | ❌ 401 "Authentication failed" (code 1002) | Key đang lưu không hợp lệ. Đã xin key mới qua form bảo mật nhưng user từ chối, nên không hỏi lại. Không mua credit |
| ChatGPT / Codex | ⚠️ Không có kết nối trực tiếp từ phiên Claude này | Phối hợp **qua các file trong thư mục này**. Khi Art Dept chưa ghi, Claude ghi bản nháp có nhãn `[Claude draft – chờ Art Dept duyệt]` và không tự đổi hướng đã thống nhất |
| Drive Skill folder | ✅ Đọc được | blender-anime-npr, GRASS-NPR-MASTER-SKILLS, grass-v2.1, anime-character-modeling, mecha-octane-toon |
| Drive Asset Library | ✅ Đã dùng | DreamWorld_Hana (nhà, giếng, props), Map1 trees |
| Drive nhân vật / Pet / Shadow | ⚠️ Chỉ có file RAR 4–5 GB/phần | Vượt dung lượng đĩa của phiên cloud; chưa giải nén được |
| Khoá Tawan Sunflower (Coloso) | ✅ texture bài 6–8 + transcript 7–8 | Chỉ ở `COURSE_LOCAL/` (gitignore, không pack vào .blend) |
| Pinterest / YouTube | ⚠️ Không xem được từ cloud (bị chặn / không phát video) | Dùng ArtStation, 80 Level, docs, transcript khoá học thay thế |

## Đang ở đâu
- **Day 01 xong: v003g, 92/100.** `NPR_7_DAY_CHALLENGE/DAY_01_COMPOSITION/`
  - Chạy lại: `python build_day01.py --look sunset --cam D|H --res 1920 --samples 16 [--renderpass wire|base|light]`
- Tiếp theo là **Day 02 — Kiến trúc fantasy + Hand-painted Material**. Kế hoạch ở `ART_DIRECTION.md` và `CLAUDE_TASKS.md`.

## Quy tắc (không đổi)
- Không phá hoặc ghi đè file gốc; không sao chép tài sản game khác; không mua credit.
- Không báo xong khi chưa có render thật; không giả vờ đã đọc hoặc xem tài liệu không truy cập được.
- Ghi rõ phần AI làm và phần chỉnh tay.
- File khoá học không bao giờ commit. Khi đăng ảnh có dùng texture khoá: ghi "Coloso – Tawan Sunflower 例題の実習".
