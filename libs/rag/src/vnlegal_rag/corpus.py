"""Đọc kho văn bản đã chọn (data/processed/corpus_*.parquet)."""

from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import duckdb


@dataclass(frozen=True)
class Document:
    id: str
    doc_type: str | None
    doc_number: str | None
    issue_date: str | None
    text: str


def iter_documents(path: Path, batch: int = 200) -> Iterator[Document]:
    """Bỏ văn bản trùng nguyên văn (kho nguồn lưu một văn bản dưới nhiều doc_number)."""
    rel = duckdb.connect().execute(
        f"SELECT id, doc_type, doc_number, issue_date, vn_text FROM '{path.as_posix()}' "
        "WHERE vn_text IS NOT NULL "
        "QUALIFY row_number() OVER (PARTITION BY md5(vn_text) ORDER BY id) = 1 ORDER BY id"
    )
    while rows := rel.fetchmany(batch):
        yield from (Document(*r) for r in rows)
