"""Chuẩn hóa chữ tiếng Việt trước khi so khớp hoặc đánh chỉ mục."""

import re
import unicodedata

_TONES = "̣̀́̃̉"


def _move_tone_table() -> dict[str, str]:
    """Kiểu bỏ dấu cũ -> mới cho vần cuối 'oa', 'oe', 'uy': 'hoà' -> 'hòa', 'uỷ' -> 'ủy'."""
    table = {}
    for first, second in (("o", "a"), ("o", "e"), ("u", "y")):
        for tone in _TONES:
            old = first + unicodedata.normalize("NFC", second + tone)
            new = unicodedata.normalize("NFC", first + tone) + second
            table[old] = new
    return table


_MOVE_TONE = _move_tone_table()
# 'qu' là phụ âm đầu nên 'quý', 'quỷ' giữ nguyên; chỉ sửa khi vần đứng cuối âm tiết.
_MOVE_TONE_RE = re.compile(r"(?<![qQ])(" + "|".join(_MOVE_TONE) + r")(?!\w)")


def nfc(text: str) -> str:
    return unicodedata.normalize("NFC", text)


def fix_tone_placement(text: str) -> str:
    return _MOVE_TONE_RE.sub(lambda m: _MOVE_TONE[m.group(1)], text)


def strip_accents(text: str) -> str:
    text = text.replace("Đ", "D").replace("đ", "d")
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()


def has_diacritics(text: str) -> bool:
    return strip_accents(text) != text


def normalize(text: str, *, accents: bool = True) -> str:
    """NFC -> chữ thường -> chuẩn vị trí dấu -> (tùy chọn) bỏ dấu."""
    text = fix_tone_placement(nfc(text).lower())
    return text if accents else strip_accents(text)
