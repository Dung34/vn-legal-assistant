# Trợ lý tra cứu văn bản pháp luật Việt Nam

6 dự án nối tiếp trên **một hệ thống**: dự án sau đo, mở rộng, bảo vệ hoặc làm rẻ phần dự án trước.

> Công cụ tra cứu thử nghiệm, **không phải tư vấn pháp lý**. Dữ liệu có thể đã cũ; luôn đối chiếu với [vbpl.vn](https://vbpl.vn/).

| Tuần | Dự án | Thư mục | Trạng thái |
|---|---|---|---|
| 1–3 | Bộ eval pháp luật | [projects/p1-eval](projects/p1-eval) | Chưa bắt đầu |
| 4–7 | Knowledge Graph RAG theo hiệu lực | [projects/p2-kg-rag](projects/p2-kg-rag) | Chưa bắt đầu |
| 8–10 | Agent nghiên cứu pháp lý | [projects/p3-agent](projects/p3-agent) | Chưa bắt đầu |
| 11–13 | Gateway và semantic cache | [projects/p4-gateway](projects/p4-gateway) | Chưa bắt đầu |
| 14–16 | Red-team harness | [projects/p5-redteam](projects/p5-redteam) | Chưa bắt đầu |
| 17–20 | Distill bước trích xuất | [projects/p6-distill](projects/p6-distill) | Chưa bắt đầu |

## Cấu trúc

Kiến trúc chi tiết và vai trò từng thành phần: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```
libs/common/        config, schema chung (ArticleRef = đơn vị so khớp ở cấp điều)
projects/p1..p6/    mỗi dự án một package Python + README có ship gate
configs/scope.yaml  lĩnh vực và giới hạn số văn bản
data/               raw / interim / processed (không commit)
scripts/            tải và chuẩn bị dữ liệu
docker-compose.yml  Postgres+pgvector, Neo4j, Redis (+ Prometheus/Grafana ở profile observability)
```

## Bắt đầu

```bash
cp .env.example .env            # điền API key
docker compose up -d            # Postgres, Neo4j, Redis

# Cách 1: uv (khuyên dùng)
uv sync --all-packages

# Cách 2: pip
python -m venv .venv && source .venv/Scripts/activate   # Windows Git Bash
pip install -e libs/common -e projects/p1-eval pytest ruff

pytest
```

## Dữ liệu

| Nguồn | Dùng cho |
|---|---|
| thuvienphapluat-vn (Hugging Face) | Kho chính, nguồn golden set, train distill |
| VLegal-Bench | **Chỉ đánh giá**, không bao giờ train |
| vietnamese-legal-qa | Đối chiếu, bổ sung câu hỏi |
| vbpl.vn | Kiểm tra tình trạng hiệu lực trên mẫu nhỏ |

Giấy phép từng bộ ghi tại [docs/DATA_LICENSES.md](docs/DATA_LICENSES.md).

## Quy tắc chung

- Không dùng code, dữ liệu, prompt của công ty hay khách hàng.
- VLegal-Bench và golden set không lọt vào dữ liệu train: kiểm tra trùng lặp trước khi train.
- Đặt hạn mức chi tiêu trên mọi tài khoản API; cache kết quả trích xuất theo hash văn bản.
- Thử mọi bước trên vài trăm văn bản trước khi chạy toàn phạm vi.
