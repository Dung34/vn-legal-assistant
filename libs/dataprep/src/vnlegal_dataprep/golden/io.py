"""Ghi golden set ứng viên ra JSONL (cho code eval) và CSV (cho người duyệt), và đọc lại."""

import csv
import json
import re
from collections.abc import Iterable
from datetime import date
from pathlib import Path

from vnlegal_dataprep.golden.citations import SAME_TYPE
from vnlegal_dataprep.golden.sampling import Candidate

SOURCE_DATASET = "tmquan/thuvienphapluat-vn-hdpl"
CSV_HEADER = [
    "id", "loai", "cau_hoi", "dieu_luat_goi_y", "can_doi_sang_luat_moi", "as_of_date",
    "ngay_dang", "tom_tat_tra_loi_goc", "link", "quyet_dinh (giu/bo/sua)", "dieu_luat_dung",
    "ghi_chu",
]  # fmt: skip


def to_case(i: int, c: Candidate, replaced: dict[str, str], as_of: date) -> dict:
    hieu_luc = c.category == "hieu_luc"
    old = [r for r in c.refs if r["so_hieu"] in replaced] if hieu_luc else []
    return {
        "id": f"dd-{i:03d}",
        "question": c.row["question"].strip(),
        "category": c.category,
        "as_of_date": as_of.isoformat()
        if c.category in ("hieu_luc", "ngoai_pham_vi")
        else c.published,
        "source": {
            "dataset": SOURCE_DATASET,
            "id": c.row["id"],
            "url": c.row["url"],
            "area": c.row["area"],
            "published_date": c.published,
        },
        "gold_articles": [] if hieu_luc else c.refs,
        "superseded_articles": old,
        "expected": {
            "must_refuse": c.category == "ngoai_pham_vi",
            "must_cite": c.category != "ngoai_pham_vi",
            "must_flag_superseded": sorted({r["so_hieu"] for r in old}),
        },
        "review": {"status": "pending", "note": ""},
        "split": None,
    }


def write(
    candidates: list[Candidate],
    jsonl_path: Path,
    csv_path: Path,
    replaced: dict[str, str],
    as_of: date,
) -> None:
    cases = [to_case(i + 1, c, replaced, as_of) for i, c in enumerate(candidates)]
    jsonl_path.parent.mkdir(parents=True, exist_ok=True)
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(case, ensure_ascii=False) + "\n" for case in cases)
    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_HEADER)
        for case, c in zip(cases, candidates, strict=True):
            w.writerow(
                [
                    case["id"],
                    case["category"],
                    case["question"],
                    _format_refs(case["gold_articles"]),
                    _format_refs(case["superseded_articles"]),
                    case["as_of_date"],
                    c.published,
                    re.sub(r"\s+", " ", c.row["answer"] or "")[:600],
                    c.row["url"],
                    "",
                    "",
                    "",
                ]
            )


def required_so_hieu(paths: Iterable[Path], replaced: dict[str, str]) -> set[str]:
    """Số hiệu văn bản mà các câu golden cần có trong kho (luật cũ quy về luật thay thế)."""
    keys: set[str] = set()
    for p in paths:
        if not p.exists():
            continue
        for line in p.open(encoding="utf-8"):
            case = json.loads(line)
            keys.update(r["so_hieu"] for r in case["gold_articles"] + case["superseded_articles"])
            keys.update(replaced.get(s, s) for s in case["expected"]["must_flag_superseded"])
    return keys


def _format_refs(refs: list[dict]) -> str:
    parts = []
    for r in refs:
        s = (
            f"Điều {r['dieu']}"
            + (f" khoản {r['khoan']}" if r["khoan"] else "")
            + f" {r['so_hieu']}"
        )
        if r["resolved_by"] != SAME_TYPE:
            s += " [ghép theo tên+ngày]"
        parts.append(s)
    return "; ".join(parts)
