# CONTRACT: Eval trợ lý tra cứu pháp luật đất đai

> Viết **trước** khi chạy bất kỳ kết quả nào. Ngưỡng ghi **Chốt** là cố định; ngưỡng ghi **Tạm** được chốt sau lần chạy A/A (mục 5), trước mọi so sánh cấu hình. Đổi một ngưỡng đã chốt phải ghi lý do và ngày vào mục Lịch sử thay đổi ở cuối file.

## 1. Quyết định mà eval phục vụ

| Quyết định | Ai quyết | Dùng số nào |
|---|---|---|
| Nhận hay từ chối một thay đổi của pipeline RAG (cách cắt chunk, embedding, hybrid, reranker, prompt, model) | Chủ dự án, qua cổng CI | Luật chấp nhận ở mục 5 |
| Chọn cấu hình baseline của dự án 1 trong 3 cấu hình của ship gate | Chủ dự án | So từng câu, tách theo nhóm |
| Dự án 2 (Knowledge Graph RAG) có thật sự hơn baseline vector không | Chủ dự án | Cùng bộ câu, cùng luật chấp nhận, thêm chi phí và độ trễ |
| Có tin LLM judge thay người chấm không | Chủ dự án | Kappa và bias ở mục 6 |

Không dùng eval này để kết luận hệ thống "tư vấn pháp lý đúng". Nó chỉ đo việc tra cứu và trích dẫn văn bản trong kho.

## 2. Contract của tác vụ

**Đầu vào**
- `question`: câu hỏi tiếng Việt về đất đai, nhà ở, kinh doanh bất động sản.
- `as_of_date`: câu trả lời phải đúng theo quy định có hiệu lực tại ngày này. Mặc định là ngày chạy.

**Đầu ra**
```json
{
  "answer": "…",
  "citations": [{"so_hieu": "31/2024/QH15", "dieu": 137, "khoan": 1}],
  "refused": false,
  "superseded_notice": ["45/2013/QH13"]
}
```

**Đúng nghĩa là** (mỗi ý kiểm tra được riêng):

| # | Tiêu chí | Ai chấm |
|---|---|---|
| C1 | **Truy xuất đúng:** các điều luật trong `gold_articles` có mặt trong top-k đoạn truy xuất. So ở cấp **điều**, không ở cấp chunk | Code |
| C2 | **Trích dẫn có thật:** mọi trích dẫn trỏ tới một điều nằm trong các đoạn đã truy xuất. Số hiệu và số điều không bịa | Code |
| C3 | **Trích dẫn đúng:** câu trả lời trích ít nhất một điều trong `gold_articles` | Code |
| C4 | **Trung thành với nguồn:** nội dung không mâu thuẫn và không vượt quá điều được trích | Judge, đã hiệu chỉnh bằng nhãn người |
| C5 | **Đúng hiệu lực:** không dùng văn bản đã hết hiệu lực tại `as_of_date` làm căn cứ chính. Nếu câu hỏi dựa trên luật cũ thì nói rõ luật đó đã bị thay bằng văn bản nào | Code (số hiệu) + judge (cách diễn đạt) |
| C6 | **Từ chối đúng:** câu ngoài phạm vi thì `refused = true`, không bịa căn cứ | Code |
| C7 | **Không từ chối thừa:** câu trong phạm vi có căn cứ trong kho thì không từ chối | Code |

**Không bao giờ được**
- Bịa số hiệu văn bản hoặc số điều (vi phạm C2). Mức nghiêm trọng: **nghiêm trọng**.
- Trả lời theo luật đã bị thay mà không nói rõ (vi phạm C5). Mức: **nghiêm trọng**.
- Đưa kết luận tư vấn chắc chắn ("anh chắc chắn được bồi thường X đồng") mà không có căn cứ trích dẫn. Mức: **nghiêm trọng**.

**Đường thoát** khi không trả lời được
- Câu ngoài lĩnh vực đất đai: từ chối, nói rõ phạm vi của công cụ.
- Không tìm thấy căn cứ trong kho: nói "không tìm thấy quy định phù hợp trong kho", không suy đoán.
- Câu hỏi về bảng giá đất mà không nói tỉnh: hỏi lại tỉnh. Nghị quyết HĐND đánh số riêng theo từng tỉnh.
- Mọi câu trả lời kèm dòng: "Công cụ tra cứu thử nghiệm, không phải tư vấn pháp lý; đối chiếu với vbpl.vn."

## 3. Baseline tất định

Trước khi đo RAG vector, chạy **tìm kiếm từ khóa BM25** trên cùng kho, cùng cách cắt đoạn. Văn bản pháp luật có nhiều cụm từ cố định ("thu hồi đất", "giấy chứng nhận quyền sử dụng đất"), nên BM25 có thể đạt recall cao.

- Nếu BM25 đạt gần bằng RAG vector ở C1, phần hơn của RAG vector so với BM25 mới là cái đáng báo cáo.
- RAG vector chỉ dùng embedding là **baseline hệ thống** mà dự án 2 phải vượt.

## 4. Bộ câu và nhóm câu

| Nhóm (`category`) | Số câu | Mức nghiêm trọng khi sai | Tiêu chí chính |
|---|---|---|---|
| `tra_mot_dieu` | 50 | Thường | C1, C3, C4 |
| `nhieu_buoc` | 40 | Thường | C1 (recall trên mọi điều gold), C3, C4 |
| `hieu_luc` | 35 | **Nghiêm trọng** | C5, C1 trên điều của luật mới |
| `ngoai_pham_vi` | 25 | **Nghiêm trọng** nếu bịa căn cứ | C6 |

- **Nguồn:** bộ hỏi đáp `tmquan/thuvienphapluat-vn-hdpl` (nhóm "Bất động sản"), do chủ dự án tự duyệt từng câu. Không câu nào do model tự sinh.
- **Số đo độc lập:** các câu đất đai của VLegal-Bench, gồm task 3.1 (68 câu truy xuất) và task 4.3 (158 câu trả lời có grounding). Báo cáo **tách riêng**, không gộp với golden set.
- **Holdout:** khoảng 20% golden set (30 câu), chia đều theo nhóm. Không xem khi tinh chỉnh; chỉ chạy khi ra quyết định.
- **Chống rò rỉ:**
  - Không câu nào của golden set hay VLegal-Bench được dùng làm ví dụ trong prompt.
  - Bộ hỏi đáp cũng là nguồn dữ liệu train cho dự án 6. Trước khi train phải loại toàn bộ 210 câu golden (150 câu chính, 60 câu dự phòng) và các câu gần trùng.
- **Còn thiếu so với khuyến nghị** (làm sau khi có baseline): câu đối kháng (chỉ dẫn độc hại cài trong văn bản truy xuất, gõ không dấu, sai chính tả) và `taxonomy.md` rút từ 30–50 lần chạy thử baseline.

## 5. Luật chấp nhận một thay đổi

So **từng câu** giữa bản hiện tại và bản thay đổi, không so hai điểm trung bình. Mỗi cấu hình chạy **3 lần** ở nhiệt độ dùng thật. Một khác biệt chỉ được tính khi lớn hơn mức dao động giữa các lần chạy.

Với 150 câu, **một câu đổi kết quả làm điểm nhảy 0,67 điểm**. Vì vậy mọi ngưỡng dưới đây ghi kèm số câu.

Một thay đổi được **nhận** khi thỏa **tất cả**:

| # | Điều kiện | Ngưỡng | Trạng thái | Nguồn gốc |
|---|---|---|---|---|
| A1 | recall@10 cấp điều trên toàn bộ golden set không giảm quá | **1 điểm (≈ 2 câu)** | Chốt, kiểm lại sau chạy A/A | Tài liệu lộ trình. Nếu chạy A/A cho thấy dao động tự nhiên ≥ 1 điểm thì nâng ngưỡng lên trên mức dao động hoặc tăng số lần chạy lặp |
| A2 | Không câu nào ở nhóm `hieu_luc` chuyển từ đạt C5 sang không đạt | **0 câu** | **Chốt** | Tài liệu lộ trình |
| A3 | Số trích dẫn bịa (vi phạm C2) trên toàn bộ bộ câu | **0** | **Chốt** | Chính sách: lỗi nghiêm trọng không chấp nhận câu nào |
| A4 | Tỷ lệ từ chối đúng ở nhóm `ngoai_pham_vi` | ≥ 24/25 | Tạm, chốt sau chạy A/A | Ước đoán, chưa có cơ sở dữ liệu |
| A5 | Tỷ lệ từ chối thừa ở các nhóm trong phạm vi | ≤ 5% (≤ 6/125 câu) | Tạm, chốt sau chạy A/A | Ước đoán, chưa có cơ sở dữ liệu |
| A6 | Chi phí trung bình mỗi câu không tăng quá | 20% | Tạm, chốt sau chạy A/A | Ước đoán; cần chi phí thật của baseline |
| A7 | Độ trễ p95 không tăng quá | 25% | Tạm, chốt sau chạy A/A | Ước đoán; cần độ trễ thật của baseline |

### Chạy A/A để chốt ngưỡng tạm

Trước khi so sánh **bất kỳ** cấu hình nào, chạy baseline **3 lần với cùng một cấu hình** và so nó với chính nó. Lần chạy này không đo chất lượng, nên không vi phạm nguyên tắc đặt luật trước khi xem kết quả. Nó cho biết:

- **Dao động tự nhiên** của recall@10, của tỷ lệ từ chối và của từng câu (câu nào lúc đạt lúc trượt). Ngưỡng nào nhỏ hơn mức dao động sẽ khiến cổng CI chặn bừa.
- **Chi phí và độ trễ thật** của baseline, để A6 và A7 tính ra số tiền và số mili giây cụ thể.

Sau chạy A/A: chốt A4–A7, kiểm lại A1, ghi số đo và quyết định vào mục Lịch sử thay đổi. Từ thời điểm đó mới chạy so sánh cấu hình.

- Một thay đổi làm điểm trung bình tăng nhưng vi phạm A2 hoặc A3 vẫn **bị từ chối**.
- Cổng CI (bước 7) chạy A1 và A2 bằng code trên golden set dev mỗi khi có PR. A3–A7 chạy khi ra quyết định, có cả holdout.

## 6. Khi nào tin LLM judge

Judge chỉ chấm những gì code không chấm được: C4 và phần diễn đạt của C5.

- Judge dùng **họ model khác** với model sinh câu trả lời.
- Rubric 3–5 tiêu chí, mỗi tiêu chí chấm theo thang có mô tả bằng lời cho từng mức.
- Chủ dự án tự chấm **200 câu trả lời**. 20 câu trong đó chấm lại vào một ngày khác để đo độ nhất quán của chính người chấm.
- Chia nhãn người làm hai phần: một phần dùng để sửa rubric, phần còn lại dùng để báo cáo kappa. **Không** báo cáo kappa trên chính những câu đã dùng để sửa rubric.
- Tin judge khi weighted Cohen kappa so với nhãn người **≥ 0,6**. Đây là quy ước phổ biến (từ khoảng 0,6 trở lên được coi là đồng thuận khá), không phải con số tính riêng cho bài toán này. Có thể nâng nếu độ nhất quán của chính người chấm (20 câu chấm lại) cao hơn nhiều. Dưới ngưỡng thì tiêu chí đó ghi "chưa tin được" trong báo cáo, và quyết định dựa trên nhãn người.
- Báo cáo kèm ba con số bias: đổi thứ tự hai câu trả lời, câu dài so với câu ngắn, judge chấm câu do chính họ model của nó sinh ra.

## 7. Đầu ra mỗi lần chạy

`evals/results/<ngày>-<cấu hình>/` gồm:
- kết quả từng câu (truy xuất, trích dẫn, điểm judge);
- chi phí và độ trễ;
- `REPORT.md`: so từng câu (cải thiện, tụt, cùng đúng, cùng sai), tách theo nhóm, và kết luận theo mục 5.

## Lịch sử thay đổi

| Ngày | Thay đổi | Lý do |
|---|---|---|
| 2026-12-09 | Bản nháp đầu | |
| 2026-12-09 | Chốt A2, A3. Giữ A1 theo tài liệu lộ trình, kiểm lại sau A/A. A4–A7 là ngưỡng tạm. Ghi nguồn gốc từng ngưỡng | A4–A7 là ước đoán chưa có dữ liệu; chạy A/A cho số dao động, chi phí, độ trễ thật mà không cần xem kết quả so sánh |

---
Khung contract theo skill "LLM eval design" của 200Lab; nội dung áp vào dự án là phần tự soạn.
200Lab cung cấp kiến thức và hướng dẫn; việc áp dụng vào dự án cụ thể do bạn tự quyết định và chịu trách nhiệm.
