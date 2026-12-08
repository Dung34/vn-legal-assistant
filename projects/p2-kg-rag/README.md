# Dự án 2: Knowledge Graph RAG theo hiệu lực văn bản (tuần 4–7)

Graph quan hệ SỬA_ĐỔI / BÃI_BỎ / THAY_THẾ / HƯỚNG_DẪN / DẪN_CHIẾU có ngày hiệu lực (Neo4j) + vector index (pgvector) dùng chung chunk id. Router chỉ điền tham số vào mẫu Cypher có sẵn.

## Ship gate
- [ ] So với baseline dự án 1, tách theo loại câu: tra một điều, 2 bước, 3 bước, hiệu lực, ngoài phạm vi
- [ ] Độ trễ, chi phí mỗi câu, chi phí nạp graph một lần
- [ ] Kết quả VLegal-Bench nhóm suy luận nhiều bước
- [ ] Endpoint FastAPI, mọi trích dẫn đã được kiểm tra
