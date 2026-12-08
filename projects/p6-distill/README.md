# Dự án 6: Distill bước trích xuất quan hệ văn bản (tuần 17–20)

Thay model lớn trong bước nạp dữ liệu của dự án 2 bằng model 7–8B tự host (LoRA/QLoRA, serve bằng vLLM).

Cài phụ thuộc nặng trên máy GPU: `pip install -e "projects/p6-distill[train]"` / `[serve]`.

## Ship gate
- [ ] Bảng student vs teacher: chất lượng, chi phí, độ trễ
- [ ] Con số điểm hòa vốn
- [ ] Endpoint có đường chuyển sang teacher
- [ ] Đề xuất trung thực, kể cả khi nên giữ model lớn
