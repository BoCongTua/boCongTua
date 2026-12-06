# NPR_AI_STUDIO — trung tâm phối hợp (master prompt mục 7)

**Mọi AI đọc `HANDOVER.md` trước khi làm việc** và cập nhật file của bộ phận mình sau khi làm xong.

| File | Ai ghi | Nội dung |
|---|---|---|
| `ART_DIRECTION.md` | ChatGPT + Codex (Art Dept) | Chủ đề, palette, bố cục, camera, cảm xúc, yêu cầu sửa sau review |
| `TRIPO_TASKS.md` | Art Dept giao → Tripo | Hàng đợi model: ảnh concept, prompt, trạng thái, file kết quả |
| `CLAUDE_TASKS.md` | Art Dept giao → Claude (Tech Art) | Mesh cleanup, shader, GN, lighting, tối ưu |
| `QUALITY_REVIEW.md` | Art Dept chấm, Claude ghi số liệu | Thang 100 điểm, điểm từng ngày, lỗi còn lại |
| `PROGRESS.md` | Tất cả | Tiến độ 7 ngày |
| `HANDOVER.md` | Tất cả | Trạng thái hiện tại, đường dẫn, lệnh chạy, cảnh báo |

## Thư mục
| Thư mục | Nội dung | Ghi chú |
|---|---|---|
| `REFERENCES/` | Link + phân tích tham khảo (Pinterest/ArtStation/YouTube) | Chỉ lưu link và phân tích, không lưu ảnh bản quyền của người khác |
| `COURSES/` | Ghi chú đã học từ khoá học (tóm tắt kỹ thuật bằng lời của mình) | File gốc của khoá chỉ ở `NPR_7_DAY_CHALLENGE/COURSE_LOCAL/` (gitignore, điều khoản Coloso) |
| `SKILLS/` | Chỉ mục skill (`INDEX.md`) | SKILL.md thực tế: `NPR_7_DAY_CHALLENGE/MASTER_SKILLS/` + Drive skill folder |
| `CONCEPT_ART/` | Concept, moodboard, bảng màu, ảnh model cho Tripo | |
| `TRIPO_MODELS/` | Model thô từ Tripo (`DAYxx/<asset>_raw.glb`) | Không bao giờ dùng trực tiếp làm sản phẩm cuối |
| `CLEAN_MODELS/` | Model đã cleanup (`<asset>_clean.blend`) + báo cáo mesh | Tạo bằng `NPR_7_DAY_CHALLENGE/TOOLS/mesh_cleanup.py` |
| `SHADER_LIBRARY/` | Chỉ mục node group | Code: `NPR_7_DAY_CHALLENGE/SHADER_LIBRARY/` |
| `BLENDER_PROJECTS/` | Chỉ mục file .blend của từng ngày | File thật nằm trong `NPR_7_DAY_CHALLENGE/DAY_xx/05_blender/` |
| `RENDERS/` | Chỉ mục render final + breakdown | |
| `DAILY_STUDIES/` | Chỉ mục 7 bài | Thư mục sản xuất: `NPR_7_DAY_CHALLENGE/DAY_0x_*` |
| `PORTFOLIO/` | Ảnh chọn lọc cho portfolio + chú thích ghi nguồn | |

Thư mục sản xuất `NPR_7_DAY_CHALLENGE/` được giữ nguyên, không di chuyển. Các script build dùng đường dẫn tương đối, và nguyên tắc là không phá file gốc. `NPR_AI_STUDIO` là lớp điều phối nằm trên thư mục đó.
