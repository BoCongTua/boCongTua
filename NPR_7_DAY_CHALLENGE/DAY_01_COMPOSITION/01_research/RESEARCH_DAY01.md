# DAY 01 — Research: Composition & Visual Storytelling ("Ngôi nhà nhỏ trong thung lũng")

## Nguồn đã THỰC SỰ truy cập (trung thực)
| Nguồn | Trạng thái | Dùng cho |
|---|---|---|
| Drive `skills` folder → `grass-system.md` (Cỏ Dại Studio – Anime Grass Part 2 / grass v2.1 graph) | Đọc được | Rebuild Grass V2 trong GN + material |
| Drive `skills` → `Grass V2 .blend` (16.7 MB) | **Không tải được** (connector giới hạn 10 MB) | → rebuild từ tài liệu graph |
| Drive Asset Library → `DreamWorld_Hana/*` (house, well, sign, mailbox, bench, stones, haystack, MeadowLab flowers) | Tải được | Kiến trúc + props |
| Drive Asset Library → Map 1 → `SM_N3_Tree_{MapleBrush,MapleClean,Willow}.fbx` + leaf/bark textures | Tải được | Cây hero + rừng xa |
| Pinterest | **Không truy cập được** từ môi trường cloud (không có đăng nhập/không fetch được) | Thay bằng web search, ghi nhận lại |
| YouTube video (Cỏ Dại, DillonGoo) | **Không xem video** (không có công cụ xem video). Chỉ dùng tài liệu text trên Drive | — |
| Web search (danh sách bên dưới) | Đọc kết quả tìm kiếm | Ý tưởng kỹ thuật & bố cục |

## Tham khảo web (kết quả search, không phải ảnh copy)
1. Yoji Takeshige – painting the worlds of Studio Ghibli: https://www.itsnicethat.com/articles/yoji-takeshige-painting-the-worlds-of-studio-ghibli-publication-animation-050226 — "không có một Ghibli style", nền được thiết kế riêng cho mỗi phim → ta tự định nghĩa palette riêng.
2. My Neighbor Totoro – visual appreciation: https://nerdist.com/my-neighbor-totoro-anniversary-visual-appreciation-hayao-miyazaki-ghibli — nhà nhỏ dưới cây lớn, trời chiếm diện tích lớn.
3. Anime grass tutorial (Blender, GN + transfer normal): https://trungduyng.substack.com/p/anime-grass-tutorial-blender
4. Anime foliage pipeline (card face camera + focal length cao): https://trungduyng.substack.com/p/tutorial-blender-anime-foliage-pipeline
5. Ghibli-style grass GN (80 Level): https://80.lv/articles/fascinating-ghibli-style-grass-setup-crafted-with-geometry-nodes
6. Sphere-normal cho cây stylized (UE forum): https://forums.unrealengine.com/t/spherical-normals-for-trees-blender/98732
7. Polycount stylized tree workflow: https://polycount.com/discussion/203716/stylized-tree-workflow-from-blender — "clump lá thành khối lớn quan trọng hơn trick normal".
8. Blender Studio – cartoon shading with GN: https://studio.blender.org/blog/cartoon-character-shading-with-geometry-nodes

## Rút ra cho bài 1
- **Leading line**: con đường đất S-curve từ foreground → cửa nhà. Hàng rào chạy theo đường để nhấn hướng.
- **Framing**: cây lớn foreground một bên (dark value) → tạo khung, đẩy chiều sâu.
- **Value layering**: FG tối/bão hòa → MG sáng nhất ở nhà (tường trắng) → BG nhạt dần bằng atmospheric fog (xanh lam).
- **Storytelling props**: dây phơi đồ (có người ở), giếng, hòm thư, biển chỉ đường, đống rơm, ghế đá — mỗi prop kể "ai sống ở đây".
- **Lá xoay về camera** (yêu cầu của user) + normal hình cầu → tán cây đọc như khối vẽ tay từ mọi góc.
- **Cỏ**: Grass V2 của Cỏ Dại — ruy-băng cong theo gió, Tilt hướng camera, màu dùng chung với đất (không seam).
