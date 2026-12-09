"""Chọn kho cho RAG: văn bản là đáp án (bắt buộc) + văn bản cùng lĩnh vực làm nhiễu."""

import json
from collections import Counter
from pathlib import Path

import duckdb

from vnlegal_dataprep.corpus_index import CorpusIndex
from vnlegal_dataprep.vbpl import CORPUS_COLUMNS, find_by_title

CENTRAL_TYPES = ("Luật", "Bộ luật", "Nghị định", "Thông tư", "Thông tư liên tịch", "Pháp lệnh")
LOCAL_TYPES = ("Nghị quyết", "Quyết định")
CENTRAL_SHARE = 0.7


def select(
    con: duckdb.DuckDBPyConnection,
    index: CorpusIndex,
    *,
    required: dict[str, set[str]],
    named: set[tuple[str, str, int]],
    legal_areas: list[str],
    limit: int,
) -> tuple[dict[str, str], dict]:
    """Trả {id văn bản: lý do chọn} và báo cáo những gì còn thiếu."""
    chosen: dict[str, str] = {}
    missing: dict[str, list[str]] = {}
    for reason, keys in required.items():
        for so_hieu in sorted(keys):
            docs = index.pick(so_hieu)
            if not docs:
                missing.setdefault(reason, []).append(so_hieu)
            for d in docs:
                chosen.setdefault(d.id, reason)

    unresolved_named = []
    for law_type, name, year in sorted(named):
        doc_id = find_by_title(con, law_type, name, year)
        if doc_id:
            chosen.setdefault(doc_id, "vlegal_bench")
        else:
            unresolved_named.append(f"{law_type} {name} {year}")

    n_fill = max(0, limit - len(chosen))
    central = _fill(con, chosen, legal_areas, CENTRAL_TYPES, round(n_fill * CENTRAL_SHARE))
    chosen.update(dict.fromkeys(central, "distractor_central"))
    local = _fill(con, chosen, legal_areas, LOCAL_TYPES, n_fill - len(central))
    chosen.update(dict.fromkeys(local, "distractor_local"))

    report = {
        "total": len(chosen),
        "by_reason": dict(Counter(chosen.values())),
        "required_found": {k: len(v) - len(missing.get(k, [])) for k, v in required.items()},
        "required_total": {k: len(v) for k, v in required.items()},
        "missing_so_hieu": missing,
        "unresolved_named_bench": unresolved_named,
    }
    return chosen, report


def write(con: duckdb.DuckDBPyConnection, chosen: dict[str, str], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    con.sql("CREATE OR REPLACE TEMP TABLE pick (id VARCHAR, reason VARCHAR)")
    con.executemany("INSERT INTO pick VALUES (?, ?)", list(chosen.items()))
    con.sql(
        f"""COPY (SELECT p.reason, {", ".join("d." + c.strip() for c in CORPUS_COLUMNS.split(","))}
                  FROM vbpl d JOIN pick p USING (id))
            TO '{out.as_posix()}' (FORMAT parquet)"""
    )


def write_manifest(report: dict, out: Path, **extra) -> None:
    out.write_text(json.dumps({**extra, **report}, ensure_ascii=False, indent=2), encoding="utf-8")


def _fill(con, chosen: dict, areas: list[str], types: tuple[str, ...], n: int) -> list[str]:
    rows = con.execute(
        """SELECT id FROM meta
           WHERE list_contains(?, legal_area) AND list_contains(?, doc_type)
             AND NOT is_english AND vn_chars > 500
           ORDER BY year DESC NULLS LAST, vn_chars DESC""",
        [areas, list(types)],
    ).fetchall()
    return [r[0] for r in rows if r[0] not in chosen][:n]
