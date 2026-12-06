# TRIPO_TASKS — Modeling Department (Tripo AI)

## Trạng thái kết nối: ❌ BLOCKED từ 2026-12-05
- `GET /v2/openapi/user/balance` → 401, code 1002 "Authentication failed" (kiểm tra lại ngày 2026-12-06).
- 2026-12-06: Claude xin key mới qua form bảo mật, **user từ chối**. Ghi nhận, không hỏi lại, không mua credit.
- **Phương án thay thế** (cho đến khi có key hợp lệ):
  - (1) Asset Library Drive của user.
  - (2) Claude dựng model trong Blender theo concept của Art Dept: modular kit bằng bmesh/modifier, không chỉ dùng primitive thô.
  - Mọi model thay thế được ghi rõ "Claude-modeled, không phải Tripo" trong báo cáo.

## Hàng đợi (chạy ngay khi API hoạt động)
| ID | Ngày | Asset | Đầu vào | Prompt / ghi chú | Trạng thái |
|---|---|---|---|---|---|
| T02-01 | D2 | Watermill bakery (thân nhà) | Ảnh concept front/3-4 từ `CONCEPT_ART/DAY02/` | "stylized hand-painted fairytale watermill bakery, chunky rounded shapes, game asset, clean silhouette" | chờ concept + key |
| T02-02 | D2 | Bánh xe nước | concept | "stylized wooden water wheel, chunky planks, iron rim" | chờ |
| T03-01 | D3 | Đá rêu ×3, gốc cây đổ, nấm | concept | "stylized mossy boulder, soft rounded forms" | chờ |
| T06-01 | D6 | Đạo cụ cỡ lớn cho thế giới tí hon (ấm trà, cuộn chỉ, khuy áo) | concept | "oversized teacup, stylized, clean topology" | chờ |

## Kiểm tra bắt buộc sau khi Tripo trả model
1. Lưu bản gốc `TRIPO_MODELS/DAYxx/<asset>_raw.glb`, không sửa file này.
2. So silhouette và tỷ lệ với concept bằng render cùng góc. Lệch nhiều thì tạo lại.
3. Bàn giao Claude: `CLAUDE_TASKS.md` → mục Mesh Cleanup.
