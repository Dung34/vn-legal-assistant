from vnlegal_rag import chunking
from vnlegal_rag.chunking import chunk_document
from vnlegal_rag.corpus import Document

TEXT = (
    "Số: 31/2024/QH15\nHà Nội, ngày 18 tháng 01 năm 2024\nLUẬT\nĐẤT ĐAI\n"
    "Căn cứ Hiến pháp;\n"
    "Điều 1. Phạm\nvi điều chỉnh\nLuật này quy định về chế độ sở hữu đất đai.\n"
    "Điều 2. Đối tượng áp dụng\n1. Cơ quan nhà nước.\n2. Người sử dụng\nđất theo quy định tại\n"
    "Điều 136. Đây là trích dẫn bị ngắt dòng.\n"
    "Điều 3. Hiệu lực\nLuật này có hiệu lực.\n"
    "PHỤ LỤC\nBảng giá đất\n"
)


def doc(text=TEXT):
    return Document("1", "Luật", "31/2024/QH15", "2024-01-18", text)


def test_one_chunk_per_article_with_preamble_and_appendix():
    chunks = chunk_document(doc())
    assert [(c.kind, c.dieu) for c in chunks] == [
        ("preamble", None),
        ("article", 1),
        ("article", 2),
        ("article", 3),
        ("appendix", None),
    ]
    first = chunks[1]
    assert first.title == "Điều 1. Phạm vi điều chỉnh"
    assert first.so_hieu == "31/2024/QH15"
    assert first.search_text().startswith("Luật đất đai 31/2024/QH15\nĐiều 1. Phạm vi điều chỉnh\n")
    assert "Điều 136. Đây là trích dẫn" in chunks[2].text
    assert len({c.id for c in chunks}) == len(chunks)


def test_article_numbering_restarts_for_attached_regulation():
    text = "Điều 1. Ban hành quy định\nNội dung.\nĐiều 2. Thi hành\nX.\nĐiều 1. Phạm vi\nY.\n"
    assert [c.dieu for c in chunk_document(doc(text))] == [1, 2, 1]


def test_small_gap_in_article_numbers_is_tolerated():
    text = "Điều 1. A\nX.\nĐiều 3. C\nY.\nĐiều 9. Trích dẫn ngắt dòng.\nĐiều 4. D\nZ.\n"
    assert [c.dieu for c in chunk_document(doc(text))] == [1, 3, 4]


def test_long_article_split_at_khoan(monkeypatch):
    monkeypatch.setattr(chunking, "MAX_CHARS", 60)
    text = "Điều 5. Dài\n" + "".join(f"{i}. {'chữ ' * 8}\n" for i in range(1, 5))
    parts = chunk_document(doc(text))
    assert len(parts) > 1
    assert all(c.dieu == 5 and c.title == "Điều 5. Dài" for c in parts)
    assert all(c.text.split("\n")[0][0].isdigit() for c in parts)
    assert [c.part for c in parts] == list(range(len(parts)))


def test_appendix_chunks_are_capped(monkeypatch):
    monkeypatch.setattr(chunking, "MAX_CHARS", 30)
    monkeypatch.setattr(chunking, "MAX_APPENDIX_CHUNKS", 2)
    text = "Điều 1. A\nB.\nPHỤ LỤC\n" + "".join(f"Dòng giá đất số {i}.\n" for i in range(10))
    kinds = [c.kind for c in chunk_document(doc(text))]
    assert kinds.count("appendix") == 2


def test_document_without_articles_becomes_sections():
    chunks = chunk_document(doc("Kính gửi Sở Tài nguyên.\nVề việc cấp giấy chứng nhận.\n"))
    assert [(c.kind, c.dieu) for c in chunks] == [("section", None)]
