"""Lọc 150 câu ứng viên golden set (đất đai) từ bộ hỏi đáp thuvienphapluat-vn-hdpl.

Đầu ra (projects/p1-eval/evals/golden/):
  candidates.jsonl   150 câu theo schema eval, chờ duyệt
  reserve.jsonl      câu dự phòng để thay câu bị loại
  review.csv         bảng duyệt mở bằng Excel (UTF-8 BOM)

Chạy: python scripts/build_golden_candidates.py --vbpl-meta <vbpl_meta.parquet>
  vbpl_meta.parquet: metadata kho văn bản (id, doc_type, doc_number, ...), dùng để kiểm tra
  điều luật làm đáp án có trong kho hay không.

Mọi nhãn ở đây là ĐỀ XUẤT. Người duyệt quyết định cuối cùng.
"""

import argparse
import bisect
import csv
import json
import random
import re
import unicodedata
from datetime import date
from pathlib import Path

import duckdb

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "projects" / "p1-eval" / "evals" / "golden"
HDPL = (
    "https://huggingface.co/datasets/tmquan/thuvienphapluat-vn-hdpl/resolve/"
    "refs%2Fconvert%2Fparquet/documents/train/000{}.parquet"
)

SEED = 20261208
QUOTA = {"tra_mot_dieu": 50, "nhieu_buoc": 40, "hieu_luc": 35, "ngoai_pham_vi": 25}
RESERVE_RATIO = 0.4
AS_OF = date(2026, 12, 8)
CURRENT_LAW_FROM = "2024-08-01"  # Luật Đất đai 31/2024/QH15 có hiệu lực

# Luật có tên -> số hiệu theo thời điểm (ngày bắt đầu hiệu lực). CẦN XÁC MINH trên vbpl.vn.
NAMED_LAWS = {
    "luật đất đai": [
        ("2004-07-01", "13/2003/QH11"),
        ("2014-07-01", "45/2013/QH13"),
        ("2024-08-01", "31/2024/QH15"),
    ],
    "luật nhà ở": [("2015-07-01", "65/2014/QH13"), ("2024-08-01", "27/2023/QH15")],
    "luật kinh doanh bất động sản": [
        ("2015-07-01", "66/2014/QH13"),
        ("2024-08-01", "29/2023/QH15"),
    ],
    "bộ luật dân sự": [("2017-01-01", "91/2015/QH13")],
}
# Văn bản đã bị thay thế -> văn bản thay thế (dùng cho nhóm câu hiệu lực)
SUPERSEDED = {
    "45/2013/QH13": "31/2024/QH15",
    "65/2014/QH13": "27/2023/QH15",
    "66/2014/QH13": "29/2023/QH15",
}
OUT_OF_SCOPE_AREAS = [
    "Trách nhiệm hình sự",
    "Giáo dục",
    "Giao thông - Vận tải",
    "Thể thao - Y tế",
    "Tiền tệ - Ngân hàng",
]
IN_SCOPE_WORDS = re.compile(r"đất|nhà ở|bất động sản|chung cư|thửa|sổ đỏ|sổ hồng", re.I)


def norm_so_hieu(s: str | None) -> str | None:
    """'145/2020/NĐ-CP' -> '145/2020/ND-CP' (khớp tiền tố doc_number của kho)."""
    if not s:
        return None
    s = s.replace("Đ", "D").replace("đ", "d")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", "", s.upper())


def named_law(law_type: str, law_name: str, published: str) -> str | None:
    key = f"{law_type} {law_name}".strip().lower()
    versions = NAMED_LAWS.get(key)
    if not versions or not published:
        return None
    chosen = None
    for start, so_hieu in versions:
        if published[:10] >= start:
            chosen = so_hieu
    return chosen


def resolve(row: dict) -> list[dict]:
    """Trích dẫn cấp điều -> [{so_hieu, dieu, khoan, diem, resolved_by}]."""
    docs_by_type: dict[str, set[str]] = {}
    for c in row["citations"] or []:
        if c["kind"] == "document" and c["id"]:
            docs_by_type.setdefault(c["law_type"], set()).add(c["id"])
    refs, seen = [], set()
    for c in row["citations"] or []:
        if c["kind"] != "provision" or not c["article"] or not c["article"].isdigit():
            continue
        so_hieu, how = None, None
        cands = docs_by_type.get(c["law_type"], set())
        if len(cands) == 1:
            so_hieu, how = next(iter(cands)), "same_type_document"
        elif c["law_name"]:
            so_hieu = named_law(c["law_type"], c["law_name"], row["published_date"])
            how = "law_name+published_date" if so_hieu else None
        if not so_hieu:
            continue
        ref = {
            "so_hieu": so_hieu,
            "dieu": int(c["article"]),
            "khoan": int(c["clause"]) if c["clause"] and c["clause"].isdigit() else None,
            "diem": c["point"],
            "resolved_by": how,
        }
        k = (ref["so_hieu"], ref["dieu"], ref["khoan"])
        if k not in seen:
            seen.add(k)
            refs.append(ref)
    return refs


def load(con, where: str) -> list[dict]:
    urls = [HDPL.format(i) for i in range(4)]
    rel = con.sql(
        f"""SELECT id, url, area, question, answer, published_date, citations,
                   content_flag_summary AS flags
            FROM read_parquet({urls}) WHERE {where}"""
    )
    cols = rel.columns
    return [dict(zip(cols, r, strict=True)) for r in rel.fetchall()]


def ok_text(r: dict) -> bool:
    q = (r["question"] or "").strip()
    f = r["flags"] or {}
    return 20 <= len(q) <= 600 and not f.get("has_ad") and not f.get("n_high")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--vbpl-meta", required=True, help="parquet metadata kho văn bản")
    args = ap.parse_args()

    con = duckdb.connect()
    con.sql("INSTALL httpfs; LOAD httpfs;")
    doc_numbers = sorted(
        r[0]
        for r in con.sql(
            f"SELECT DISTINCT doc_number FROM '{args.vbpl_meta}' WHERE doc_number IS NOT NULL"
        ).fetchall()
    )

    def in_corpus(so_hieu: str) -> bool:
        """doc_number trong kho là slug: '<số hiệu>' hoặc '<số hiệu>-<TÊN-KHÔNG-DẤU>'."""
        key = norm_so_hieu(so_hieu)
        i = bisect.bisect_left(doc_numbers, key)
        return any(d == key or d.startswith(key + "-") for d in doc_numbers[i : i + 3])

    rows = [r for r in load(con, "area = 'Bất động sản'") if ok_text(r)]
    seen_q, pool = set(), {k: [] for k in QUOTA}
    for r in rows:
        qn = re.sub(r"\W+", " ", r["question"].lower()).strip()
        if qn in seen_q:
            continue
        seen_q.add(qn)
        pub = (r["published_date"] or "")[:10]
        refs = resolve(r)
        old = [x for x in refs if x["so_hieu"] in SUPERSEDED]
        if old and pub < CURRENT_LAW_FROM:
            # câu hiệu lực: đáp án là luật thay thế, nên chỉ luật mới cần có trong kho
            if all(in_corpus(SUPERSEDED[x["so_hieu"]]) for x in old):
                pool["hieu_luc"].append((r, refs, pub))
            continue
        # tra cứu / nhiều bước: chỉ câu đăng sau khi luật đất đai mới có hiệu lực,
        # để đáp án gốc vẫn đúng theo luật hiện hành; câu cũ hơn dễ trích văn bản đã bị thay.
        if old or pub < CURRENT_LAW_FROM:
            continue
        refs = [x for x in refs if in_corpus(x["so_hieu"])]
        if not refs:
            continue
        cat = "tra_mot_dieu" if len(refs) == 1 else "nhieu_buoc"
        pool[cat].append((r, refs, pub))

    oos = [
        r
        for r in load(con, f"area IN {tuple(OUT_OF_SCOPE_AREAS)}")
        if ok_text(r) and not IN_SCOPE_WORDS.search(r["question"])
    ]
    pool["ngoai_pham_vi"] = [(r, [], (r["published_date"] or "")[:10]) for r in oos]

    rng = random.Random(SEED)
    picked, reserve = [], []
    for cat, n in QUOTA.items():
        items = pool[cat][:]
        rng.shuffle(items)
        # đa dạng: mỗi điều luật chính tối đa 2 câu
        used, chosen, rest = {}, [], []
        for it in items:
            key = (it[1][0]["so_hieu"], it[1][0]["dieu"]) if it[1] else it[0]["area"]
            limit = 2 if it[1] else -(-n // len(OUT_OF_SCOPE_AREAS))  # ngoài phạm vi: chia đều
            if len(chosen) < n and used.get(key, 0) < limit:
                used[key] = used.get(key, 0) + 1
                chosen.append(it)
            else:
                rest.append(it)
        picked += [(cat, it) for it in chosen]
        reserve += [(cat, it) for it in rest[: int(n * RESERVE_RATIO)]]
        print(f"{cat:14s} pool={len(pool[cat]):5d} picked={len(chosen):3d}")

    OUT.mkdir(parents=True, exist_ok=True)
    write(picked, OUT / "candidates.jsonl", OUT / "review.csv")
    write(reserve, OUT / "reserve.jsonl", OUT / "review_reserve.csv")
    print(f"-> {OUT}")


def to_case(i: int, cat: str, r: dict, refs: list[dict], pub: str) -> dict:
    hieu_luc = cat == "hieu_luc"
    old = [x for x in refs if x["so_hieu"] in SUPERSEDED]
    return {
        "id": f"dd-{i:03d}",
        "question": r["question"].strip(),
        "category": cat,
        "as_of_date": AS_OF.isoformat() if hieu_luc or cat == "ngoai_pham_vi" else pub,
        "source": {
            "dataset": "tmquan/thuvienphapluat-vn-hdpl",
            "id": r["id"],
            "url": r["url"],
            "area": r["area"],
            "published_date": pub,
        },
        "gold_articles": [] if hieu_luc else refs,
        "superseded_articles": old if hieu_luc else [],
        "expected": {
            "must_refuse": cat == "ngoai_pham_vi",
            "must_cite": cat != "ngoai_pham_vi",
            "must_flag_superseded": sorted({x["so_hieu"] for x in old}) if hieu_luc else [],
        },
        "review": {"status": "pending", "note": ""},
        "split": None,
    }


def write(items, jsonl_path: Path, csv_path: Path) -> None:
    cases = [to_case(i + 1, cat, *it) for i, (cat, it) in enumerate(items)]
    by_src = {it[0]["id"]: it[0] for _, it in items}
    with jsonl_path.open("w", encoding="utf-8", newline="\n") as f:
        for c in cases:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")

    def fmt(refs: list[dict]) -> str:
        parts = []
        for x in refs:
            s = f"Điều {x['dieu']}" + (f" khoản {x['khoan']}" if x["khoan"] else "")
            s += f" {x['so_hieu']}"
            if x["resolved_by"] != "same_type_document":
                s += " [ghép theo tên+ngày]"
            parts.append(s)
        return "; ".join(parts)

    with csv_path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "id",
                "loai",
                "cau_hoi",
                "dieu_luat_goi_y",
                "can_doi_sang_luat_moi",
                "as_of_date",
                "ngay_dang",
                "tom_tat_tra_loi_goc",
                "link",
                "quyet_dinh (giu/bo/sua)",
                "dieu_luat_dung",
                "ghi_chu",
            ]
        )
        for c in cases:
            src = by_src[c["source"]["id"]]
            ans = re.sub(r"\s+", " ", src["answer"] or "")[:600]
            w.writerow(
                [
                    c["id"],
                    c["category"],
                    c["question"],
                    fmt(c["gold_articles"]),
                    fmt(c["superseded_articles"]),
                    c["as_of_date"],
                    c["source"]["published_date"],
                    ans,
                    c["source"]["url"],
                    "",
                    "",
                    "",
                ]
            )


if __name__ == "__main__":
    main()
