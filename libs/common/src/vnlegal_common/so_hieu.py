"""Chuẩn hóa và so khớp số hiệu văn bản.

Kho thuvienphapluat-vn-vbpl lưu `doc_number` dạng slug không dấu, có thể nối tên văn bản:
  '145/2020/ND-CP-HUONG-DAN-BO-LUAT-LAO-DONG-...'   '45/2013/QH13-DATED-NOVEMBER-29-2013'
Trong khi câu hỏi và trích dẫn ghi '145/2020/NĐ-CP'. Hai bên khớp theo tiền tố đã chuẩn hóa.
"""

import re

from vnlegal_common.text.normalize import strip_accents

SO_HIEU_RE = re.compile(r"\b\d{1,4}/\d{4}/[A-ZĐa-zđ0-9]+(?:-[A-ZĐa-zđ0-9]+)*")

_EXPECTED_TYPES = (
    (re.compile(r"/QH\d*$"), ("Luật", "Bộ luật")),
    (re.compile(r"/ND-CP$"), ("Nghị định",)),
    (re.compile(r"/(TT|TTLT)"), ("Thông tư", "Thông tư liên tịch")),
    (re.compile(r"/NQ"), ("Nghị quyết",)),
    (re.compile(r"/QD"), ("Quyết định",)),
)


def normalize_so_hieu(s: str | None) -> str | None:
    """'145/2020/NĐ-CP' -> '145/2020/ND-CP'. Trả None nếu rỗng."""
    if not s:
        return None
    return re.sub(r"\s+", "", strip_accents(s.strip()).upper())


def doc_number_matches(doc_number: str | None, so_hieu: str | None) -> bool:
    """doc_number của kho có phải là văn bản mang số hiệu này không."""
    key = normalize_so_hieu(so_hieu)
    if not doc_number or not key:
        return False
    return doc_number == key or doc_number.startswith(key + "-")


def extract_so_hieu(text: str) -> list[str]:
    return list(dict.fromkeys(m.group(0) for m in SO_HIEU_RE.finditer(text or "")))


def expected_doc_types(so_hieu: str) -> tuple[str, ...]:
    """Loại văn bản suy từ ký hiệu: '/QH15' -> Luật, '/NĐ-CP' -> Nghị định."""
    key = normalize_so_hieu(so_hieu) or ""
    for pattern, types in _EXPECTED_TYPES:
        if pattern.search(key):
            return types
    return ()


def is_local(so_hieu: str) -> bool:
    """Văn bản địa phương đánh số riêng theo tỉnh, nên một số hiệu có thể ứng với nhiều tỉnh."""
    return bool(re.search(r"HDND|UBND", normalize_so_hieu(so_hieu) or ""))
