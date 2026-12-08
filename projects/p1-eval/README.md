# Dự án 1: Bộ eval pháp luật (tuần 1–3)

Bộ đo cho mọi dự án sau: golden set, benchmark độc lập (VLegal-Bench), LLM judge hiệu chỉnh bằng nhãn người, cổng CI.

**Hệ thống được đo:** RAG chỉ dùng vector (baseline mà dự án 2 phải vượt).

## Cấu trúc
```
evals/<feature>/
  CONTRACT.md      quyết định eval phục vụ, contract, luật chấp nhận (viết TRƯỚC khi chạy)
  taxonomy.md      nhóm lỗi rút ra từ trace
  cases.jsonl      ca dev (mỗi ca: source, category, expected properties)
  holdout.jsonl    20% giữ riêng, không tinh chỉnh trên đó
  results/         mỗi lần chạy một thư mục
  REPORT.md        so từng ca baseline vs candidate, slice, kappa, chi phí, độ trễ
src/vnlegal_eval/  grader, metric retrieval (recall@k, MRR, nDCG ở cấp điều), judge, gate
```

## Ship gate
- [ ] Bảng so sánh 3 cấu hình: kích thước chunk, hybrid so với dense, có/không reranker
- [ ] Kappa judge–người, kèm biểu đồ kappa qua các lần sửa rubric
- [ ] Ba con số bias (position, length, self-preference)
- [ ] Một PR cố tình làm hỏng bị CI chặn, có video
- [ ] Phân tích 5 câu vẫn sai và lý do
