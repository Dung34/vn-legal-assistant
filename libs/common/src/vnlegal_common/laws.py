"""Phiên bản các luật chính (đọc từ configs/scope.yaml) và nhận dạng tên luật trong văn bản."""

import re
from dataclasses import dataclass
from datetime import date

from vnlegal_common.text.normalize import normalize

NAMED_LAW_RE = re.compile(
    r"\b(Bộ luật|Luật|Pháp lệnh)\s+((?:(?!Luật\b|luật\b)[^\d\s.:;,()]+\s+){0,7}?"
    r"(?:(?!Luật\b|luật\b)[^\d\s.:;,()]+))\s+(?:năm\s+)?(\d{4})\b"
)


@dataclass(frozen=True)
class LawVersion:
    so_hieu: str
    effective: date


@dataclass(frozen=True)
class Law:
    name: str
    versions: tuple[LawVersion, ...]

    @property
    def current(self) -> LawVersion:
        return self.versions[-1]


class LawBook:
    def __init__(self, laws: list[Law]):
        self._by_name = {normalize(law.name): law for law in laws}

    @classmethod
    def from_scope(cls, scope: dict) -> "LawBook":
        laws = []
        for item in scope.get("laws", []):
            versions = sorted(
                (LawVersion(v["so_hieu"], _as_date(v["effective"])) for v in item["versions"]),
                key=lambda v: v.effective,
            )
            laws.append(Law(item["name"], tuple(versions)))
        return cls(laws)

    def version_at(self, name: str, on: str | date) -> str | None:
        """Số hiệu của luật mang tên `name` có hiệu lực tại ngày `on`."""
        law = self._by_name.get(normalize(name))
        if not law or not on:
            return None
        on = _as_date(on)
        valid = [v for v in law.versions if v.effective <= on]
        return valid[-1].so_hieu if valid else None

    def replaced_by_current(self) -> dict[str, str]:
        """Phiên bản liền trước -> phiên bản hiện hành, vd '45/2013/QH13' -> '31/2024/QH15'."""
        return {
            law.versions[-2].so_hieu: law.current.so_hieu
            for law in self._by_name.values()
            if len(law.versions) >= 2
        }


def extract_named_laws(text: str) -> list[tuple[str, str, int]]:
    """'Điều 218 Luật Đất đai 2024' -> [('Luật', 'Đất đai', 2024)]."""
    out: list[tuple[str, str, int]] = []
    for law_type, name, year in NAMED_LAW_RE.findall(text or ""):
        item = (law_type, name.strip(), int(year))
        if item not in out:
            out.append(item)
    return out


def _as_date(value: str | date) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
