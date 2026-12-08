"""Chuẩn hóa và so khớp số hiệu văn bản.

Kho thuvienphapluat-vn-vbpl lưu `doc_number` dạng slug không dấu, có thể nối tên văn bản:
  '145/2020/ND-CP-HUONG-DAN-BO-LUAT-LAO-DONG-...'   '45/2013/QH13-DATED-NOVEMBER-29-2013'
Trong khi câu hỏi và trích dẫn ghi '145/2020/NĐ-CP'. Hai bên khớp theo tiền tố đã chuẩn hóa.
"""

import re
import unicodedata

SO_HIEU_RE = re.compile(r"\b\d{1,4}/\d{4}/[A-ZĐa-zđ0-9]+(?:-[A-ZĐa-zđ0-9]+)*")


def normalize_so_hieu(s: str | None) -> str | None:
    """'145/2020/NĐ-CP' -> '145/2020/ND-CP'. Trả None nếu rỗng."""
    if not s:
        return None
    s = s.strip().replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", "", s.upper())


def doc_number_matches(doc_number: str | None, so_hieu: str | None) -> bool:
    """doc_number của kho có phải là văn bản mang số hiệu này không."""
    key = normalize_so_hieu(so_hieu)
    if not doc_number or not key:
        return False
    return doc_number == key or doc_number.startswith(key + "-")


def extract_so_hieu(text: str) -> list[str]:
    """Lấy các số hiệu xuất hiện trong một đoạn văn (vd đáp án VLegal-Bench)."""
    return list(dict.fromkeys(m.group(0) for m in SO_HIEU_RE.finditer(text or "")))
