# Dự án 3: Agent nghiên cứu pháp lý có trạng thái bền (tuần 8–10)

LangGraph supervisor + Planner / Researcher (gọi KG-RAG dự án 2) / Writer; trao đổi bằng Pydantic model; checkpoint Redis sau mỗi node; trần ngân sách bằng code.

API: `POST /research` · `GET /research/{id}` · `GET /research/{id}/trace`

## Ship gate
- [ ] 30 lần chạy có trace
- [ ] Kill giữa chừng, chạy tiếp, cùng kết quả
- [ ] Biểu đồ chi phí mỗi lần chạy, trần chi phí thực thi bằng code
- [ ] Bản ghi nhớ được judge dự án 1 chấm
