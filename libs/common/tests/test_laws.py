from vnlegal_common import load_scope
from vnlegal_common.laws import LawBook, extract_named_laws

BOOK = LawBook.from_scope(load_scope())


def test_version_at_date():
    assert BOOK.version_at("Luật Đất đai", "2016-09-07") == "45/2013/QH13"
    assert BOOK.version_at("luật đất đai", "2024-08-01") == "31/2024/QH15"
    assert BOOK.version_at("Luật Đất đai", "2000-01-01") is None
    assert BOOK.version_at("Luật không có", "2024-08-01") is None


def test_replaced_by_current():
    assert BOOK.replaced_by_current() == {
        "45/2013/QH13": "31/2024/QH15",
        "65/2014/QH13": "27/2023/QH15",
        "66/2014/QH13": "29/2023/QH15",
    }


def test_extract_named_laws():
    assert extract_named_laws("C: Điều 218 Luật Đất đai 2024") == [("Luật", "Đất đai", 2024)]
    assert extract_named_laws("Luật sư TP. Hà Nội Luật Đất đai 2024") == [("Luật", "Đất đai", 2024)]
    assert extract_named_laws("theo Bộ luật Dân sự năm 2015") == [("Bộ luật", "Dân sự", 2015)]
