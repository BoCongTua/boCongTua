# TRIPO_TASKS — trạng thái Tripo AI

## Trạng thái: BLOCKED (ghi nhận lỗi, tiếp tục bằng asset có sẵn)
- Endpoint `api.tripo3d.ai` trả **401 Unauthorized** kể cả sau khi credential được lưu qua form bảo mật.
- **Không dùng/mua thêm credit** (đúng luật).
- Day01 dùng thay thế: Asset Library trên Drive của user (DreamWorld_Hana house + props, Map1 trees). Không có model Tripo nào trong scene Day01.

## Việc Tripo dự kiến (khi API hoạt động lại)
| Ngày | Model | Prompt gợi ý (concept) | Kiểm tra bắt buộc |
|---|---|---|---|
| D2 | Nhà ven sông cổ tích (mái dốc, cối xay nước) | "stylized fairytale riverside cottage, hand-painted, chunky shapes, low poly game asset" | scale 1u = 1m, tris < 40k, UV không chồng, pivot ở đáy |
| D3 | Tảng đá rêu / gốc cây đổ | "stylized mossy boulder, ghibli, game-ready" | retopo nếu > 20k, normal sạch |
| D6 | Đồ vật cỡ lớn (khuy áo, kim, ấm trà) cho thế giới tí hon | "oversized teacup, stylized, clean topology" | scale ×20–50, UV mới |

## Quy trình kiểm tra model Tripo (khi có)
1. Import → `TOOLS/dump_blend.py` đo dims/tris/materials.
2. Apply scale, đặt pivot đáy, unit 1 m.
3. Decimate/retopo nếu tris quá cao; Weighted/ball normals nếu cần NPR.
4. Thay material bằng `npr_lib.convert_principled_to_npr` hoặc `mat_npr`.
5. Ghi vào báo cáo: "AI-generated (Tripo) + chỉnh tay: …".
