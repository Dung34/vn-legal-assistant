"""Bố cục văn bản trong kho: dòng bị ngắt cứng giữa câu, tên và số hiệu ở phần đầu văn bản."""

import re

from vnlegal_common.so_hieu import extract_so_hieu

_BLOCK_START_RE = re.compile(
    r"^(?:Điều\s+\d+|Chương\s+\w+|Mục\s+\d+|Phần\s+\w+|PHỤ LỤC|Phụ lục"
    r"|\d+(?:\.\d+)*\.\s|[a-zđ]\)\s|[IVXLC]+\.\s|[-+•*]\s)"
)
_BARE_ARTICLE_RE = re.compile(r"^Điều(?:\s+\d+)?\s*[.:]?$")
_PARAGRAPH_END_RE = re.compile(r"[.;:!?]\s*$")
_DATE_LINE_RE = re.compile(r"ngày\s+\d+\s+tháng\s+\d+\s+năm\s+\d[\d ]*\n")
_HEADER_CHARS = 2000
_MAX_NAME_CHARS = 250


def paragraphs(text: str) -> list[str]:
    """Nối dòng bị ngắt giữa câu; đoạn mới bắt đầu ở mốc cấu trúc hoặc sau dấu câu."""
    out: list[str] = []
    for raw in text.split("\n"):
        line = " ".join(raw.split())
        if not line:
            continue
        if out and not _BLOCK_START_RE.match(line) and not _PARAGRAPH_END_RE.search(out[-1]):
            out[-1] += " " + line
        else:
            out.append(line)
    return out


def heading_lines(lines: list[str]) -> tuple[str, list[str]]:
    """Tiêu đề điều bị ngắt dòng: nối khi tiêu đề mới có 'Điều N.' hoặc dòng sau viết thường."""
    head, i = lines[0].strip(), 1
    while i < len(lines) and (_BARE_ARTICLE_RE.match(head) or lines[i].strip()[:1].islower()):
        head += " " + lines[i].strip()
        i += 1
    return " ".join(head.split()), lines[i:]


def doc_name(text: str, fallback: str) -> str:
    """'LUẬT\\nĐẤT ĐAI' sau dòng ngày ban hành -> 'Luật đất đai'."""
    header = text[:_HEADER_CHARS]
    m = _DATE_LINE_RE.search(header)
    if not m:
        return fallback
    caps: list[str] = []
    for line in header[m.end() :].split("\n"):
        line = line.strip()
        if not line or line != line.upper():
            break
        caps.append(line)
    name = " ".join(" ".join(caps).split()).lower()[:_MAX_NAME_CHARS]
    return name[:1].upper() + name[1:] if name else fallback


def header_so_hieu(text: str) -> str | None:
    """Số hiệu ghi ở dòng 'Số:' đầu văn bản, giữ dấu như bản gốc."""
    m = _DATE_LINE_RE.search(text[:_HEADER_CHARS])
    found = extract_so_hieu(text[: m.start()] if m else "")
    return found[0] if found else None
