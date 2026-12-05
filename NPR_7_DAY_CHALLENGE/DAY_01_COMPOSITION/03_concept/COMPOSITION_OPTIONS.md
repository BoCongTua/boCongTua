# Day01 — 3 phương án bố cục (render thật, cùng 1 scene)

Contact sheet: `07_render/wip/DAY01_composition_contact_sheet.png` (A | B | C, 960px, EEVEE 6 samples, chưa compositor)

| | Camera | Ý đồ | Điểm mạnh | Điểm yếu |
|---|---|---|---|---|
| **A** `CAM_A_EyeLevel_Thirds` 30 mm, mắt người 1.65 m | Establishing shot: đứng trên đường đất nhìn vào thung lũng | Leading line con đường rất rõ, chiều sâu 3 lớp (cỏ FG → nhà → núi), trời rộng | Nhà nhỏ (~1/8 khung), biển chỉ đường chồng lên cây phải, cỏ FG to & thưa |
| **B** `CAM_B_Overlook` 40 mm, trên đồi trái | Góc "bản đồ" từ trên đồi xuống | Đọc được toàn bộ layout (đường, giếng, hàng rào) | Mặt đất rộng đơn điệu, không có trời, đường chân trời mất → ít cảm xúc |
| **C** `CAM_C_Tele_Frame` 62 mm (tele) | Cây lớn làm khung trái, nhà là tiêu điểm | Nhà rõ nhất, kể chuyện tốt nhất (dây phơi, giếng, liễu, rơm, hàng rào), nén phối cảnh kiểu nền anime | Ít trời → đã thêm shift Y 0.08 ở bản final |

## Chọn: **C** (hero) — A giữ làm shot phụ cho portfolio
Lý do: chủ đề là *"ngôi nhà nhỏ trong thung lũng"* → khán giả phải đọc được nhà + cuộc sống quanh nhà. C đặt nhà gần đường 1/3 giữa, khung tối ở trái (cây Map1 lá xoay camera), đường + hàng rào dẫn mắt từ góc phải dưới vào cửa, đồi phía sau có bóng mây chạy → chiều sâu mà không phân tán.
