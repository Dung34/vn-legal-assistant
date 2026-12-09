"""Tra văn bản trong kho theo số hiệu.

`doc_number` của kho không đáng tin: Kế hoạch, Quyết định triển khai một luật có thể mang
chính số hiệu của luật đó, và văn bản HĐND/UBND đánh số riêng theo từng tỉnh.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass

from vnlegal_common.so_hieu import (
    doc_number_matches,
    expected_doc_types,
    is_local,
    normalize_so_hieu,
)

_PREFIX_RE = re.compile(r"^\d+/\d{4}/")


@dataclass(frozen=True)
class DocRow:
    id: str
    doc_type: str | None
    doc_number: str
    is_english: bool
    vn_chars: int


class CorpusIndex:
    def __init__(self, rows: Iterable[DocRow]):
        self._by_prefix: dict[str, list[DocRow]] = {}
        for r in rows:
            m = _PREFIX_RE.match(r.doc_number)
            if m:
                self._by_prefix.setdefault(m.group(0), []).append(r)

    def find(self, so_hieu: str) -> list[DocRow]:
        m = _PREFIX_RE.match(normalize_so_hieu(so_hieu) or "")
        pool = self._by_prefix.get(m.group(0), []) if m else []
        return [r for r in pool if doc_number_matches(r.doc_number, so_hieu)]

    def contains(self, so_hieu: str) -> bool:
        return bool(self.find(so_hieu))

    def pick(self, so_hieu: str) -> list[DocRow]:
        """Văn bản ứng với số hiệu. Văn bản địa phương trả mọi bản tiếng Việt cùng loại,
        vì không biết tỉnh; còn lại trả một bản: đúng loại > khớp nguyên văn > tiếng Việt > dài."""
        cands = self.find(so_hieu)
        if not cands:
            return []
        types = expected_doc_types(so_hieu)
        if is_local(so_hieu):
            local = [r for r in cands if r.doc_type in types and not r.is_english]
            if local:
                return local
        key = normalize_so_hieu(so_hieu)
        best = max(
            cands,
            key=lambda r: (r.doc_type in types, r.doc_number == key, not r.is_english, r.vn_chars),
        )
        return [best]
