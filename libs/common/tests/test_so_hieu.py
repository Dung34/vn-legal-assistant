from vnlegal_common.so_hieu import (
    doc_number_matches,
    expected_doc_types,
    extract_so_hieu,
    is_local,
    normalize_so_hieu,
)


def test_expected_doc_types_and_local():
    assert expected_doc_types("31/2024/QH15") == ("Luật", "Bộ luật")
    assert expected_doc_types("103/2024/NĐ-CP") == ("Nghị định",)
    assert is_local("12/2025/NQ-HĐND")
    assert not is_local("31/2024/QH15")


def test_normalize():
    assert normalize_so_hieu("145/2020/NĐ-CP") == "145/2020/ND-CP"
    assert normalize_so_hieu(" 31/2024/QH15 ") == "31/2024/QH15"
    assert normalize_so_hieu("33/2025/NQ-HĐND") == "33/2025/NQ-HDND"
    assert normalize_so_hieu("") is None


def test_doc_number_matches_slug():
    assert doc_number_matches("145/2020/ND-CP-HUONG-DAN-BO-LUAT-LAO-DONG", "145/2020/NĐ-CP")
    assert doc_number_matches("45/2013/QH13-DATED-NOVEMBER-29-2013", "45/2013/QH13")
    assert doc_number_matches("31/2024/QH15", "31/2024/QH15")
    # không khớp nhầm số hiệu dài hơn
    assert not doc_number_matches("145/2020/ND-CPX", "145/2020/NĐ-CP")
    assert not doc_number_matches("1145/2020/ND-CP", "145/2020/NĐ-CP")


def test_extract():
    text = "A: Khoản 4 Điều 10 Nghị định 88/2023/NĐ-CP\nC: Điều 8 Luật 31/2024/QH15"
    assert extract_so_hieu(text) == ["88/2023/NĐ-CP", "31/2024/QH15"]
