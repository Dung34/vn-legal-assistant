from vnlegal_rag.layout import doc_name, header_so_hieu, heading_lines, paragraphs

HEADER = (
    "QUỐC\n HỘI -------\nLuật\n số: 31/2024/QH15\nHà\n Nội, ngày 18 tháng 01 năm 2024\n"
    "LUẬT\nĐẤT ĐAI\nCăn cứ Hiến pháp nước Cộng hòa xã hội chủ nghĩa Việt Nam ;\n"
)


def test_paragraphs_join_hard_wraps_and_keep_structure():
    text = "1. Các khoản thu\nngân sách bao gồm:\na) Tiền sử\ndụng đất;\nb) Tiền\nthuê đất;"
    assert paragraphs(text) == [
        "1. Các khoản thu ngân sách bao gồm:",
        "a) Tiền sử dụng đất;",
        "b) Tiền thuê đất;",
    ]


def test_heading_lines_joins_wrapped_title():
    title, rest = heading_lines(["Điều 1. Phạm", "vi điều chỉnh", "Luật này quy định"])
    assert title == "Điều 1. Phạm vi điều chỉnh"
    assert rest == ["Luật này quy định"]
    title, rest = heading_lines(["Điều", "106. Cấp Giấy chứng nhận", "1. Nội dung"])
    assert title == "Điều 106. Cấp Giấy chứng nhận"
    title, _ = heading_lines(["Điều 154.", "Các khoản thu từ dịch vụ", "1. Dịch vụ"])
    assert title == "Điều 154. Các khoản thu từ dịch vụ"


def test_doc_name_and_so_hieu_from_header():
    assert doc_name(HEADER, "Luật") == "Luật đất đai"
    assert header_so_hieu(HEADER) == "31/2024/QH15"
    assert doc_name("không có tiêu đề", "Công văn") == "Công văn"
