# DAY 02 – Research: fantasy architecture + hand-painted material

Bài: **"Watermill bakery by the stream"**. Đây là thiết kế gốc: tiệm bánh trong cối xay nước, tường trát vữa, khung gỗ, mái ngói đất nung, bánh xe nước, giàn hoa tử đằng. Không sao chép công trình nào của game khác.

## Đã thực sự truy cập (ghi trung thực)

| Nguồn | Cách truy cập | Kết quả |
|---|---|---|
| Web search: "Blender inverted hull outline NPR solidify backface culling EEVEE line width by distance" | WebSearch (chỉ có bản tóm tắt kết quả) | Có danh sách tiêu đề và URL: bnpr.gitbook.io "inverse hull method" / "adjusting line thickness on inverse hulls", Blender Studio "toon character workflow", "shading and rendering of Wing It", BlenderNation tip, surf-visualization "black outline in EEVEE", GeoNodes outline (19829984.github.io) |
| bnpr.gitbook.io, 80.lv | Agent web-fetch | **Không đọc được** (bị DNS / chính sách mạng chặn). Không trích dẫn nội dung các trang này. |
| Drive `blender-anime-npr` skill (từ Day 01) | Đọc file Drive | Đã dùng lại: toon ramp, shadow tint, rim |
| Thư viện của chính mình: `SHADER_LIBRARY/npr_lib.py`, `DAY_01/house_plus.py` (painterly) | Code trong repo | Dùng làm nền |
| Pinterest / YouTube / ArtStation | — | Không xem được trong container này (đã ghi ở NPR_AI_STUDIO/HANDOVER.md) |

## Kiến thức rút ra (từ tóm tắt search, sau đó tự kiểm tra bằng render)

1. **Viền inverted hull** = modifier Solidify (offset +1, Flip Normals, Rim tắt) cộng với material offset trỏ tới material viền dạng Emission. Material viền phải bật **Backface Culling**, nếu không lớp vỏ sẽ che kín vật thể.
   - Đã kiểm chứng trên render d2_v03 / v04: viền nâu #3B2A2A hiện rõ quanh cửa sổ, cửa và bánh xe.
2. **Giới hạn:** hull chỉ vẽ viền ở bóng ngoài (silhouette), không vẽ nếp gấp hay góc lõm phía trước. Với kiến trúc, cách này đủ cho mép hộp, nhưng các khe ngói cần **tô bằng texture** (mortar tối trong painterly tiles). Vì vậy D2 dùng cả hai cách.
3. **Độ dày viền theo khoảng cách:** hull có độ dày cố định theo mét, nên ở xa viền mảnh đi và ở gần thì dày lên.
   - Trong cảnh này, camera HERO ở khoảng 25 m và CLOSE ở khoảng 8 m. Dùng 0.03 m là ổn cho cả hai.
   - Ghi việc cho D5: chỉnh độ dày theo khoảng cách camera bằng Geometry Nodes hoặc theo vertex group.
4. **Texture vẽ tay cho game:** shader procedural (noise brush, brick, gradient) không xuất sang UE5 được. Cách xử lý là **bake albedo ra UV atlas**: nối đầu vào Base Color thẳng vào Emission rồi bake kiểu EMIT bằng Cycles. Ánh sáng toon vẫn được tính live trong engine. Đây là kỹ năng mới của D2, xem `SKILL_BakePainterly_Atlas.md`.

## Ý đồ nghệ thuật (Claude nháp – chờ Art Dept duyệt)

- **Hình khối:** nhà hai tầng, tầng trên nhô ra (jetty). Mái dốc, võng ở giữa (sag 0.32), mép mái loe ra. Có thêm một đầu hồi chéo với cửa sổ tròn.
  - Silhouette đọc được ở thumbnail nhờ mái đỏ trên nền trời xanh và vòng tròn của bánh xe nước.
- **Kể chuyện:** khói từ lò bánh, ổ bánh trên bậu cửa, con mèo nằm phơi nắng, bao bột, biển hiệu hình ổ bánh. Dòng suối quay bánh xe để xay bột cho tiệm.
- **Màu:**
  - Vữa kem ấm #F3E8D2.
  - Gỗ nâu #6E4A30.
  - Ngói #C8644A, có rêu #8EA04C ở mép mái.
  - Cửa và cửa chớp teal #4F7C8C, bù màu với ngói.
  - Hoa tử đằng tím, nhấn màu cạnh cửa.
