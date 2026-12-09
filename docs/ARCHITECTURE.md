# Kiến trúc

Tài liệu duy nhất mô tả các thành phần của dự án, cách tổ chức và vai trò của chúng trong pipeline. Cập nhật cùng lần thay đổi code, không để lệch.

Trạng thái: **có** = đã có code chạy được · **kế hoạch** = đã chốt thiết kế, chưa code.

## Pipeline tổng thể

```
 Hugging Face                     scripts/ (lệnh mỏng, logic nằm trong libs/dataprep)
 ├─ thuvienphapluat-vn-vbpl ──► download_data fetch ──► data/raw/vbpl/*.parquet
 ├─ thuvienphapluat-vn-hdpl ──► build_golden_candidates ──► candidates.jsonl ──► viewer.html (người duyệt)
 │                                 ──► finalize_golden ──► golden.jsonl (120 dev + 30 holdout)
 └─ VLegal-Bench ─────────────► download_data bench ──► data/processed/eval_only/

 data/raw/vbpl ──► download_data select ──► data/processed/corpus_dat_dai.parquet (3.000 văn bản)
               ──► build_index ──► data/processed/chunks_dat_dai.parquet + data/indexes/bm25/{co_dau,khong_dau}

 libs/rag (hệ thống được đo)                       projects/p1-eval (phép đo)
 corpus ─► chunk theo Điều ─► chỉ mục ─► retriever ─► generator ─► câu trả lời
                               ├─ BM25 có dấu       │                    │
                               ├─ BM25 không dấu    ▼                    ▼
                               └─ vector (pgvector) metrics retrieval   metrics câu trả lời + judge
                                                    └──────────► runner ─► results/ ─► gate (CI)
```

Ranh giới quan trọng: **`libs/rag` là hệ thống được đo, `projects/p1-eval` là phép đo.** Code eval không import chi tiết bên trong retriever; chỉ gọi qua giao diện `Retriever`. Nhờ vậy dự án 2 thay retriever mà không đổi phép đo.

Chiều phụ thuộc: `common` ← `dataprep`, `common` ← `rag` ← `p1-eval`. `dataprep` và `rag` không import lẫn nhau; chúng chỉ gặp nhau qua file trong `data/`.

## Thành phần

### `libs/common` (`vnlegal_common`): dùng chung mọi dự án

| Module | Trạng thái | Vai trò |
|---|---|---|
| `config.py` | có | `Settings` đọc `.env`; `load_scope()` đọc `configs/scope.yaml` |
| `paths.py` | có | Đường dẫn dữ liệu dùng chung: `data/`, `data/processed/`, file kho đã chọn |
| `schema.py` | có | `ArticleRef` (đơn vị so khớp ở cấp điều), `LegalDocument`, `ValidityStatus` |
| `so_hieu.py` | có | Chuẩn hóa số hiệu (`145/2020/NĐ-CP` → `145/2020/ND-CP`), so khớp với `doc_number` dạng slug của kho, trích số hiệu, suy loại văn bản từ ký hiệu |
| `laws.py` | có | `LawBook` đọc các phiên bản luật trong `scope.yaml`: tra số hiệu theo tên luật + ngày, bản đồ luật cũ → luật hiện hành; trích tên luật trong câu ("Luật Đất đai 2024") |
| `text/normalize.py` | có | NFC, chuẩn vị trí dấu (`uỷ` → `ủy`, không đụng `quý`), chữ thường, bỏ dấu, kiểm tra câu có dấu |
| `text/tokenize.py` | có | Token cho tìm kiếm từ khóa (chi tiết ở mục BM25) |
| `text/stopwords.py` | có | Stopword ngắn; giữ từ phủ định, điều kiện (`không`, `chưa`, `nếu`, `trừ`) và `ở` (`đất ở`) |

### `libs/dataprep` (`vnlegal_dataprep`): chuẩn bị dữ liệu

| Module | Vai trò |
|---|---|
| `paths.py` | Đường dẫn dữ liệu thô, eval-only, golden set |
| `hf.py` | Liệt kê và tải file parquet của dataset Hugging Face (tải tiếp khi đứt) |
| `vbpl.py` | Mở kho đã tải bằng DuckDB; tra văn bản theo tên luật + năm (so khớp tiêu đề không dấu) |
| `corpus_index.py` | Chỉ mục số hiệu → văn bản trong kho; chọn đúng văn bản khi `doc_number` trùng (ưu tiên đúng loại văn bản, bản tiếng Việt; văn bản địa phương lấy mọi tỉnh) |
| `bench.py` | Lọc câu đất đai của VLegal-Bench, trích số hiệu và tên luật làm đáp án |
| `corpus_select.py` | Chọn kho: văn bản đáp án golden + VLegal-Bench, phần còn lại là văn bản nhiễu (70% trung ương, 30% địa phương) |
| `golden/hdpl.py` | Tải và đọc bộ hỏi đáp (lưu cột cần dùng ở `data/raw/hdpl/`), lọc câu dùng được |
| `golden/citations.py` | Ghép trích dẫn của câu trả lời với số hiệu (cùng câu, hoặc tên luật + ngày đăng) |
| `golden/sampling.py` | Chia câu vào 4 nhóm (tra một điều, nhiều bước, hiệu lực, ngoài phạm vi) và lấy mẫu theo hạn mức |
| `golden/io.py` | Ghi golden set ứng viên (jsonl + csv duyệt); đọc số hiệu đáp án |
| `golden/finalize.py` | Chốt golden set từ file đã duyệt: bỏ câu bị loại, chặn câu chưa duyệt hoặc cần sửa tay, chia dev/holdout 20% đều theo nhóm |

### `libs/rag` (`vnlegal_rag`): hệ thống RAG baseline

| Module | Trạng thái | Vai trò |
|---|---|---|
| `paths.py` | có | File đoạn đã chia, thư mục chỉ mục |
| `corpus.py` | có | Đọc kho đã chọn theo lô thành `Document` |
| `layout.py` | có | Văn bản kho bị ngắt dòng cứng giữa câu: nối lại thành đoạn; lấy tên văn bản ("Luật đất đai") và số hiệu có dấu ở phần đầu |
| `chunking.py` | có | Chia theo Điều (chi tiết ở mục Chunking) |
| `chunk_store.py` | có | Lưu và đọc đoạn (parquet) |
| `retrievers/base.py` | có | Giao diện chung `Retriever.search(query, k) -> list[Hit]` |
| `retrievers/bm25_index.py` | có | Một chỉ mục `bm25s`; dựng hai chỉ mục có dấu / không dấu trong một lượt tách token |
| `retrievers/bm25.py` | có | Hai cấu hình `bm25_co_dau`, `bm25_khong_dau` |
| `retrievers/vector.py` | kế hoạch | Embedding `baai/bge-m3` qua OpenRouter, lưu và tìm trong pgvector |
| `llm.py` | kế hoạch | Client OpenRouter dùng chung cho embedding và sinh câu trả lời |
| `generate.py` | kế hoạch | Prompt bắt buộc trích dẫn theo định dạng của `CONTRACT.md`, từ chối câu ngoài phạm vi |

#### Chunking

- Mỗi Điều một đoạn. Dòng "Điều N." chỉ được nhận là đầu điều khi số tăng liên tiếp hoặc đánh lại từ 1 (quyết định ban hành kèm quy định); nhờ vậy trích dẫn "Điều 136." bị ngắt xuống đầu dòng không cắt nhầm.
- Điều dài hơn 4.000 ký tự: gom các khoản liền nhau thành nhiều phần, phần nào cũng mang tiêu đề điều.
- Phần trước Điều đầu tiên (căn cứ ban hành) là đoạn `preamble`; văn bản không có Điều chia thành `section` theo đoạn văn.
- Phụ lục (từ dòng "PHỤ LỤC" sau Điều cuối) cắt riêng, tối đa 20 đoạn mỗi văn bản để bảng giá đất không lấn kho.
- Văn bản tìm kiếm của một đoạn = tên văn bản + số hiệu + tiêu đề điều + nội dung.

#### BM25

Tách token (`text/tokenize.py`): NFC → chuẩn vị trí dấu → chữ thường → token đặc biệt (số hiệu giữ nguyên một token `103/2024/nd-cp`; "Điều 153" thành `điều`, `153`, `điều_153`) → âm tiết + cặp âm tiết liền nhau (không nối qua dấu câu, token đặc biệt, stopword) → bỏ stopword. Không dùng thư viện tách từ.

| Cấu hình | Câu hỏi có dấu | Câu hỏi gõ không dấu |
|---|---|---|
| `bm25_co_dau` | chỉ mục có dấu (`thuê` ≠ `thuế`) | chỉ mục không dấu |
| `bm25_khong_dau` | chỉ mục không dấu | chỉ mục không dấu |

Tham số `bm25s` mặc định (k1=1.5, b=0.75), không tinh chỉnh trên golden set.

### `projects/p1-eval` (`vnlegal_eval`): phép đo

| Thành phần | Trạng thái | Vai trò |
|---|---|---|
| `CONTRACT.md` | có | Quyết định, tiêu chí đúng C1–C7, luật chấp nhận A1–A7, bước chạy A/A |
| `evals/golden/viewer.html` | có | Trang duyệt golden set chạy trên máy |
| `evals/golden/*.jsonl` | có, không commit | `candidates`/`reserve`: ứng viên; `candidates.reviewed`: kết quả duyệt xuất từ viewer; `golden.jsonl`: bản chốt có `split` (chờ rõ giấy phép) |
| `cases.py` | kế hoạch | Đọc golden set và VLegal-Bench thành một kiểu case chung |
| `metrics/retrieval.py` | kế hoạch | recall@k, MRR, nDCG ở cấp điều, tách theo nhóm câu |
| `metrics/answer.py` | kế hoạch | C2, C3, C5 (số hiệu), C6, C7 bằng code |
| `judge/` | kế hoạch | Rubric, gọi judge khác họ model, tính kappa và bias |
| `runner.py` | kế hoạch | Chạy một cấu hình trên bộ câu, ghi `results/<ngày>-<cấu hình>/` |
| `compare.py` | kế hoạch | So từng câu giữa hai lần chạy, áp luật chấp nhận |
| `gate.py` | kế hoạch | Lệnh cho CI: exit khác 0 khi vi phạm A1 hoặc A2 |

### `scripts/`: lệnh mỏng, chỉ đọc tham số và gọi `libs`

| Script | Vai trò |
|---|---|
| `download_data.py` | `bench`: lọc VLegal-Bench đất đai (chỉ để eval). `fetch`: tải kho ~3 GB. `select [--out-dir]`: chọn 3.000 văn bản |
| `build_golden_candidates.py [--out]` | Lọc 150 câu ứng viên + 60 câu dự phòng, đề xuất nhãn nhóm câu (seed cố định, chạy lại ra đúng file cũ) |
| `finalize_golden.py` | Chốt `golden.jsonl` từ `candidates.reviewed.jsonl` |
| `build_index.py` | Chia kho thành đoạn, dựng hai chỉ mục BM25 |
| `search.py` | Thử một câu hỏi trên các cấu hình retriever |

### `projects/p2`…`p6`

Mới có khung package và README kèm ship gate. Thêm vào tài liệu này khi bắt đầu.

## Dữ liệu và cấu hình

| Đường dẫn | Nội dung | Commit |
|---|---|---|
| `configs/scope.yaml` | Lĩnh vực, giới hạn số văn bản, bộ lọc từng dataset, các phiên bản luật và ngày hiệu lực | có |
| `.env` | API key (OpenRouter), chuỗi kết nối | **không** |
| `data/raw/` | Dữ liệu tải về nguyên gốc (kho văn bản, bộ hỏi đáp, VLegal-Bench) | không |
| `data/processed/` | Kho đã chọn + `corpus_manifest.json`, đoạn đã chia, VLegal-Bench đã lọc (`eval_only/`, không dùng để train) | không |
| `data/indexes/` | Chỉ mục BM25 | không |
| `docker-compose.yml` | Postgres + pgvector, Neo4j, Redis; Prometheus/Grafana ở profile `observability` | có |

## Quy ước

- Mỗi module một nhiệm vụ; file dài hoặc gộp nhiều việc thì tách.
- Không lặp code; logic và dữ liệu miền dùng chung đặt ở `libs/common` hoặc `configs/`.
- Script trong `scripts/` chỉ đọc tham số và gọi `libs`.
- Comment chỉ cho phần không tự hiển nhiên.
- Thêm hoặc đổi thành phần thì cập nhật tài liệu này trong cùng commit.
