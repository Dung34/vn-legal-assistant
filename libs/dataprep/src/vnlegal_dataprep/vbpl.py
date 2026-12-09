"""Đọc kho văn bản thuvienphapluat-vn-vbpl đã tải về máy."""

from pathlib import Path

import duckdb
from vnlegal_common.text.normalize import strip_accents

from vnlegal_dataprep.corpus_index import CorpusIndex, DocRow

CORPUS_COLUMNS = (
    "id, doc_type, doc_number, year, legal_area, title, url, issue_date, effective_date, "
    "status, parent_acts, citations, article_titles, vn_chars, vn_text"
)


def connect(raw_dir: Path) -> duckdb.DuckDBPyConnection:
    files = sorted(raw_dir.glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"Chưa có kho văn bản trong {raw_dir}: chạy bước `fetch` trước.")
    con = duckdb.connect()
    sources = [f.as_posix() for f in files]
    con.sql(f"CREATE VIEW vbpl AS SELECT * FROM read_parquet({sources})")
    con.sql(
        """CREATE TABLE meta AS SELECT id, doc_type, doc_number, year, legal_area,
               coalesce(is_english, false) AS is_english, coalesce(vn_chars, 0) AS vn_chars, title
           FROM vbpl"""
    )
    return con


def load_index(con: duckdb.DuckDBPyConnection) -> CorpusIndex:
    rows = con.sql(
        "SELECT id, doc_type, doc_number, is_english, vn_chars FROM meta "
        "WHERE doc_number IS NOT NULL"
    ).fetchall()
    return CorpusIndex(DocRow(*r) for r in rows)


def find_by_title(
    con: duckdb.DuckDBPyConnection, law_type: str, name: str, year: int
) -> str | None:
    """Văn bản tiếng Việt có tiêu đề bắt đầu bằng tên luật (tiêu đề trong kho là chữ không dấu),
    để không lấy nhầm 'Ke hoach trien khai Luat ...'."""
    prefix = strip_accents(f"{law_type} {name}").lower()
    hit = con.execute(
        """SELECT id FROM meta
           WHERE doc_type = ? AND year = ? AND lower(title) LIKE ? AND NOT is_english
           ORDER BY vn_chars DESC LIMIT 1""",
        [law_type, year, prefix + "%"],
    ).fetchall()
    return hit[0][0] if hit else None
