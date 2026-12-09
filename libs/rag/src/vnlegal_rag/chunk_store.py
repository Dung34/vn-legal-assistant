"""Lưu và đọc các đoạn đã chia (parquet)."""

import json
from collections.abc import Iterable
from dataclasses import asdict, fields
from pathlib import Path

import duckdb

from vnlegal_rag.chunking import Chunk

_TYPES = {"dieu": "INTEGER", "part": "INTEGER"}
_COLUMNS = {f.name: _TYPES.get(f.name, "VARCHAR") for f in fields(Chunk)}


def write(chunks: Iterable[Chunk], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".jsonl")
    with tmp.open("w", encoding="utf-8") as f:
        for c in chunks:
            f.write(json.dumps(asdict(c), ensure_ascii=False) + "\n")
    duckdb.connect().execute(
        f"COPY (SELECT * FROM read_json('{tmp.as_posix()}', format='newline_delimited', "
        f"columns={_COLUMNS})) TO '{path.as_posix()}' (FORMAT parquet)"
    )
    tmp.unlink()


def read(path: Path) -> dict[str, Chunk]:
    rows = duckdb.connect().execute(f"SELECT {', '.join(_COLUMNS)} FROM '{path.as_posix()}'")
    return {c.id: c for c in (Chunk(*r) for r in rows.fetchall())}
