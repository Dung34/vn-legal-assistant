# Dự án 4: Gateway và semantic cache theo phiên bản văn bản (tuần 11–13)

FastAPI tương thích OpenAI + LiteLLM (≥ 3 provider), circuit breaker 3 trạng thái, cache 3 lớp. Cache key gồm model, version system prompt, **phiên bản kho văn bản**, **ngày hiệu lực được hỏi**.

Observability: `docker compose --profile observability up -d`

## Ship gate
- [ ] Video 90 giây: provider lỗi → breaker mở → failover → tự đóng
- [ ] 1.000 câu: tỷ lệ hit, chi phí tiết kiệm, thay đổi p50/p95
- [ ] Tỷ lệ cache trả nhầm < 1% (judge dự án 1), đường cong precision theo ngưỡng
- [ ] Nạp văn bản sửa đổi xóa đúng các câu trả lời lỗi thời
