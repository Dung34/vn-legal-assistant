"""Bộ hỏi đáp thuvienphapluat-vn-hdpl: lưu các cột cần dùng về máy một lần rồi đọc tại chỗ."""

from pathlib import Path

import duckdb

from vnlegal_dataprep.hf import parquet_files

COLUMNS = (
    "id, url, area, question, answer, published_date, citations, content_flag_summary AS flags"
)


def fetch(dataset: str, dest: Path) -> None:
    if dest.exists():
        return
    urls = [f["url"] for f in parquet_files(dataset, "documents")]
    dest.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.sql("INSTALL httpfs; LOAD httpfs;")
    con.sql(f"COPY (SELECT {COLUMNS} FROM read_parquet({urls})) TO '{dest.as_posix()}'")


def load(path: Path, areas: list[str]) -> list[dict]:
    rel = duckdb.connect().execute(
        f"SELECT * FROM '{path.as_posix()}' WHERE list_contains(?, area)", [areas]
    )
    cols = [d[0] for d in rel.description]
    return [dict(zip(cols, r, strict=True)) for r in rel.fetchall()]


def usable(row: dict) -> bool:
    question = (row["question"] or "").strip()
    flags = row["flags"] or {}
    return 20 <= len(question) <= 600 and not flags.get("has_ad") and not flags.get("n_high")
