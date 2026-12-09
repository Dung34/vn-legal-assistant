"""Chia văn bản thành đoạn để truy hồi: mỗi Điều một đoạn, Điều dài tách theo khoản."""

import re
import textwrap
from collections.abc import Iterator
from dataclasses import dataclass

from vnlegal_rag.corpus import Document
from vnlegal_rag.layout import doc_name, header_so_hieu, heading_lines, paragraphs

MAX_CHARS = 4000
MAX_APPENDIX_CHUNKS = 20
_MAX_ARTICLE_GAP = 3

_ARTICLE_RE = re.compile(r"^Điều\s+(\d+)\s*[.:]", re.MULTILINE)
_APPENDIX_RE = re.compile(r"^PHỤ LỤC\b", re.MULTILINE)
_KHOAN_RE = re.compile(r"^\d+\.\s")


@dataclass(frozen=True)
class Chunk:
    id: str
    doc_id: str
    doc_type: str | None
    doc_number: str | None
    so_hieu: str | None
    doc_name: str
    kind: str
    dieu: int | None
    title: str
    part: int
    text: str

    def search_text(self) -> str:
        head = " ".join(filter(None, [self.doc_name, self.so_hieu]))
        return "\n".join(filter(None, [head, self.title, self.text]))


def chunk_document(doc: Document) -> list[Chunk]:
    name = doc_name(doc.text, doc.doc_type or "Văn bản")
    so_hieu = header_so_hieu(doc.text)
    chunks: list[Chunk] = []
    appendix = 0
    for kind, dieu, title, paras in _segments(doc.text):
        bodies = _fit(paras, MAX_CHARS) or ([""] if title else [])
        for part, body in enumerate(bodies):
            if kind == "appendix":
                if appendix == MAX_APPENDIX_CHUNKS:
                    break
                appendix += 1
            chunks.append(
                Chunk(
                    f"{doc.id}#{len(chunks)}",
                    doc.id,
                    doc.doc_type,
                    doc.doc_number,
                    so_hieu,
                    name,
                    kind,
                    dieu,
                    title,
                    part,
                    body,
                )
            )
    return chunks


def _segments(text: str) -> Iterator[tuple[str, int | None, str, list[str]]]:
    """(kind, số điều, tiêu đề, các đoạn văn); kind: preamble | article | section | appendix."""
    starts = _article_starts(text)
    appendix = _APPENDIX_RE.search(text, starts[-1][0] if starts else 0)
    end = appendix.start() if appendix else len(text)
    first = starts[0][0] if starts else end
    if text[:first].strip():
        yield "preamble" if starts else "section", None, "", paragraphs(text[:first])
    bounds = [s for s, _ in starts[1:]] + [end] if starts else []
    for (start, n), stop in zip(starts, bounds, strict=True):
        title, rest = heading_lines(text[start:stop].split("\n"))
        yield "article", n, title, paragraphs("\n".join(rest))
    if appendix:
        yield "appendix", None, "", paragraphs(text[end:])


def _article_starts(text: str) -> list[tuple[int, int]]:
    """Chỉ nhận số điều tăng (cho phép hụt vài điều do kho mất dòng tiêu đề) hoặc đánh lại
    từ 1 (quyết định ban hành kèm quy định), để bỏ qua dòng trích dẫn 'Điều 136.' bị ngắt
    xuống đầu dòng."""
    starts: list[tuple[int, int]] = []
    for m in _ARTICLE_RE.finditer(text):
        n = int(m.group(1))
        if not starts or n == 1 or 0 < n - starts[-1][1] <= _MAX_ARTICLE_GAP:
            starts.append((m.start(), n))
    return starts


def _fit(paras: list[str], max_chars: int) -> list[str]:
    """Gom các khoản liền nhau thành đoạn không quá max_chars; khoản quá dài cắt theo câu chữ."""
    pieces: list[str] = []
    for unit in _khoan_units(paras):
        if len(unit) <= max_chars:
            pieces.append(unit)
        else:
            pieces += [w for p in unit.split("\n") for w in textwrap.wrap(p, max_chars)]
    groups: list[str] = []
    for piece in pieces:
        if groups and len(groups[-1]) + 1 + len(piece) <= max_chars:
            groups[-1] += "\n" + piece
        else:
            groups.append(piece)
    return groups


def _khoan_units(paras: list[str]) -> list[str]:
    units: list[str] = []
    for p in paras:
        if units and not _KHOAN_RE.match(p):
            units[-1] += "\n" + p
        else:
            units.append(p)
    return units
