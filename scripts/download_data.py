"""Chuẩn bị dữ liệu cho dự án 1 theo configs/scope.yaml.

Ba bước, chạy riêng hoặc lần lượt:

  python scripts/download_data.py bench    # VLegal-Bench -> lọc câu đất đai (chỉ dùng để eval)
  python scripts/download_data.py fetch    # tải các file parquet kho văn bản (~3 GB, tải tiếp được)
  python scripts/download_data.py select   # chọn ~max_documents văn bản đất đai -> corpus

Đầu ra:
  data/raw/vbpl/*.parquet                     kho văn bản đầy đủ (không commit)
  data/raw/vlegal_bench/*.jsonl               file gốc VLegal-Bench
  data/processed/eval_only/vlegal_dat_dai/    câu đất đai của VLegal-Bench, KHÔNG dùng để train
  data/processed/corpus_dat_dai.parquet       kho cho RAG baseline
  data/processed/corpus_manifest.json         văn bản nào được chọn, vì sao
"""

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

from vnlegal_common import Settings, load_scope
from vnlegal_common.so_hieu import doc_number_matches, extract_so_hieu, normalize_so_hieu

REPO = Path(__file__).resolve().parents[1]
DATA = Settings().data_dir
RAW_VBPL = DATA / "raw" / "vbpl"
RAW_BENCH = DATA / "raw" / "vlegal_bench"
EVAL_ONLY = DATA / "processed" / "eval_only" / "vlegal_dat_dai"
GOLDEN = REPO / "projects" / "p1-eval" / "evals" / "golden"

# Task VLegal-Bench liên quan tới RAG (xem phân tích ngày 2026-12-08)
BENCH_TASKS = {
    "3.1/3_1.jsonl": "truy xuất điều/khoản",
    "4.3/4_3.jsonl": "trả lời có grounding",
    "3.4/3_4.jsonl": "mâu thuẫn giữa quy phạm",
    "2.3/2_3.jsonl": "trích xuất quan hệ (dự án 6)",
}
LAND_RE = re.compile(r"đất đai|quyền sử dụng đất|thửa đất|thu hồi đất|nhà ở|bất động sản", re.I)

CENTRAL_TYPES = ("Luật", "Bộ luật", "Nghị định", "Thông tư", "Thông tư liên tịch", "Pháp lệnh")
LOCAL_TYPES = ("Nghị quyết", "Quyết định")
CENTRAL_SHARE = 0.7  # phần văn bản nhiễu là văn bản trung ương; còn lại là văn bản địa phương


def hf_parquet_files(dataset: str, config: str) -> list[dict]:
    url = f"https://datasets-server.huggingface.co/parquet?dataset={dataset}"
    with urllib.request.urlopen(url, timeout=60) as r:
        files = json.load(r)["parquet_files"]
    return [f for f in files if f["config"] == config]


def download(url: str, dest: Path, size: int | None = None) -> None:
    if dest.exists() and (size is None or dest.stat().st_size == size):
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r, tmp.open("wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    if size is not None and tmp.stat().st_size != size:
        raise RuntimeError(f"Tải thiếu {dest.name}: {tmp.stat().st_size} != {size}")
    tmp.replace(dest)


# ---------------------------------------------------------------- bench
def step_bench(scope: dict) -> None:
    repo = scope["datasets"]["vlegal_bench"]["hf_repo"]
    EVAL_ONLY.mkdir(parents=True, exist_ok=True)
    summary = {}
    for path, desc in BENCH_TASKS.items():
        raw = RAW_BENCH / Path(path).name
        download(f"https://huggingface.co/datasets/{repo}/resolve/main/{path}", raw)
        rows = [json.loads(line) for line in raw.open(encoding="utf-8") if line.strip()]
        kept = []
        for r in rows:
            text = " ".join(str(v) for k, v in r.items() if k != "instruction")
            if not LAND_RE.search(text):
                continue
            r["_gold_so_hieu"] = bench_gold(path, r)
            r["_gold_named"] = bench_gold_named(path, r)
            r["_eval_only"] = True
            kept.append(r)
        out = EVAL_ONLY / Path(path).name
        with out.open("w", encoding="utf-8", newline="\n") as f:
            for r in kept:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        summary[path] = {"task": desc, "total": len(rows), "dat_dai": len(kept)}
        print(f"  {path:16s} {desc:30s} {len(kept):4d}/{len(rows)}")
    (EVAL_ONLY / "SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )


# Tên luật: 1–8 từ viết liền sau "Luật", không chứa chữ "Luật" khác (tránh "Luật sư TP. Hà Nội...")
NAMED_RE = re.compile(
    r"\b(Bộ luật|Luật|Pháp lệnh)\s+((?:(?!Luật\b|luật\b)[^\d\s.:;,()]+\s+){0,7}?"
    r"(?:(?!Luật\b|luật\b)[^\d\s.:;,()]+))\s+(?:năm\s+)?(\d{4})\b"
)

# Ký hiệu trong số hiệu -> loại văn bản mong đợi (để không chọn nhầm Kế hoạch mang cùng số hiệu)
EXPECTED_TYPE = [
    (r"/QH\d*$", ("Luật", "Bộ luật")),
    (r"/(NĐ|ND)-CP$", ("Nghị định",)),
    (r"/(TT|TTLT)", ("Thông tư", "Thông tư liên tịch")),
    (r"/NQ", ("Nghị quyết",)),
    (r"/(QĐ|QD)", ("Quyết định",)),
]


def expected_types(so_hieu: str) -> tuple[str, ...]:
    for pat, types in EXPECTED_TYPE:
        if re.search(pat, so_hieu):
            return types
    return ()


def unaccent(s: str) -> str:
    return (normalize_so_hieu(s) or "").lower().replace("-", " ")


def bench_gold_text(path: str, r: dict) -> str:
    """Đoạn chứa đáp án (3.1: dòng phương án đúng) hoặc căn cứ (các task khác)."""
    if path.startswith("3.1"):
        gt = str(r.get("ground_truth", "")).strip()
        for line in str(r.get("answers", "")).splitlines():
            if line.strip().startswith((gt + ":", gt + ".")):
                return line
        return ""
    return " ".join(str(r.get(k, "")) for k in ("grounding", "article", "answer"))


def bench_gold(path: str, r: dict) -> list[str]:
    return extract_so_hieu(bench_gold_text(path, r))


def bench_gold_named(path: str, r: dict) -> list[list[str]]:
    """Văn bản ghi bằng tên + năm, vd 'Luật Đất đai 2024' -> ['Luật', 'Đất đai', '2024']."""
    out = []
    for t, name, year in NAMED_RE.findall(bench_gold_text(path, r)):
        item = [t, name.strip(), year]
        if item not in out:
            out.append(item)
    return out


# ---------------------------------------------------------------- fetch
def step_fetch(scope: dict) -> None:
    files = hf_parquet_files(scope["datasets"]["vbpl"]["hf_repo"], "documents")
    total = sum(f["size"] for f in files)
    print(f"  {len(files)} file, {total / 1e9:.2f} GB -> {RAW_VBPL}")
    for i, f in enumerate(files, 1):
        dest = RAW_VBPL / f"{i - 1:04d}.parquet"
        download(f["url"], dest, f["size"])
        print(f"\r  {i}/{len(files)}", end="", flush=True)
    print()


# ---------------------------------------------------------------- select
def golden_so_hieu() -> set[str]:
    keys = set()
    for name in ("candidates.jsonl", "reserve.jsonl"):
        p = GOLDEN / name
        if not p.exists():
            continue
        for line in p.open(encoding="utf-8"):
            c = json.loads(line)
            for a in c["gold_articles"] + c["superseded_articles"]:
                keys.add(a["so_hieu"])
            keys.update(SUPERSEDED_TO_NEW.get(s, s) for s in c["expected"]["must_flag_superseded"])
    return keys


SUPERSEDED_TO_NEW = {
    "45/2013/QH13": "31/2024/QH15",
    "65/2014/QH13": "27/2023/QH15",
    "66/2014/QH13": "29/2023/QH15",
}


def bench_so_hieu() -> tuple[set[str], set[tuple[str, str, str]]]:
    keys, named = set(), set()
    for p in EVAL_ONLY.glob("*.jsonl"):
        for line in p.open(encoding="utf-8"):
            r = json.loads(line)
            keys.update(r["_gold_so_hieu"])
            named.update(tuple(n) for n in r.get("_gold_named", []))
    return keys, named


def step_select(scope: dict) -> None:
    import duckdb

    files = sorted(RAW_VBPL.glob("*.parquet"))
    if not files:
        sys.exit("Chưa có kho văn bản: chạy bước `fetch` trước.")
    con = duckdb.connect()
    src = [str(f) for f in files]
    con.sql(f"""CREATE TABLE meta AS SELECT id, doc_type, doc_number, year, legal_area,
                    is_english, vn_chars, title FROM read_parquet({src})""")

    areas = scope["filters"]["vbpl_legal_area"]
    limit = scope["max_documents"]
    bench_keys, bench_named = bench_so_hieu()
    need = {"golden": golden_so_hieu(), "vlegal_bench": bench_keys}

    # văn bản VLegal-Bench ghi bằng tên + năm ('Luật Đất đai 2024') -> tra theo loại, năm, tiêu đề
    # Tiêu đề trong kho là chữ không dấu ('Luat Dat dai 2024 31 2024 QH15'): so ở dạng bỏ dấu,
    # và bắt tiêu đề BẮT ĐẦU bằng tên luật để không lấy nhầm 'Ke hoach trien khai Luat Dat dai'.
    unresolved_named, named_ids = [], []
    for t, name, year in sorted(bench_named):
        hit = con.execute(
            """SELECT id FROM meta
               WHERE doc_type = ? AND year = ? AND lower(title) LIKE ?
                 AND NOT coalesce(is_english, false)
               ORDER BY vn_chars DESC LIMIT 1""",
            [t, int(year), f"{unaccent(t)} {unaccent(name)}%"],
        ).fetchall()
        if hit:
            named_ids.append(hit[0][0])
        else:
            unresolved_named.append(f"{t} {name} {year}")

    # 1) văn bản bắt buộc: đáp án golden set + đáp án VLegal-Bench (mọi lĩnh vực)
    rows = con.sql("""SELECT id, doc_type, doc_number, coalesce(is_english, false), vn_chars
                      FROM meta WHERE doc_number IS NOT NULL""").fetchall()
    by_prefix: dict[str, list[tuple]] = {}
    for r in rows:
        m = re.match(r"^\d+/\d{4}/", r[2])
        if m:
            by_prefix.setdefault(m.group(0), []).append(r)
    chosen: dict[str, str] = {}
    missing: dict[str, list[str]] = {k: [] for k in need}
    for reason, keys in need.items():
        for sh in sorted(keys):
            m = re.match(r"^\d+/\d{4}/", normalize_so_hieu(sh) or "")
            pool = by_prefix.get(m.group(0), []) if m else []
            cands = [r for r in pool if doc_number_matches(r[2], sh)]
            if not cands:
                missing[reason].append(sh)
                continue
            types = expected_types(normalize_so_hieu(sh) or "")
            key = normalize_so_hieu(sh)
            # văn bản địa phương đánh số riêng theo tỉnh: cùng số hiệu có thể là nhiều tỉnh,
            # nên lấy tất cả bản tiếng Việt cùng loại; người duyệt golden set chọn đúng tỉnh.
            if re.search(r"HDND|UBND", key or ""):
                local = [r for r in cands if r[1] in types and not r[3]]
                if local:
                    for r in local:
                        chosen.setdefault(r[0], reason)
                    continue
            # ưu tiên: đúng loại văn bản theo ký hiệu > số hiệu khớp nguyên văn > tiếng Việt > dài
            best = max(
                cands,
                key=lambda r: (r[1] in types, r[2] == key, not r[3], r[4] or 0),
            )
            chosen.setdefault(best[0], reason)
    for i in named_ids:
        chosen.setdefault(i, "vlegal_bench")

    # 2) văn bản nhiễu: đất đai, tiếng Việt, mới trước; 70% trung ương, 30% địa phương
    n_fill = max(0, limit - len(chosen))
    area_list = ", ".join(f"'{a}'" for a in areas)

    def fill(types: tuple, n: int) -> list[str]:
        t = ", ".join(f"'{x}'" for x in types)
        q = f"""SELECT id FROM meta WHERE legal_area IN ({area_list}) AND doc_type IN ({t})
                AND NOT coalesce(is_english, false) AND vn_chars > 500
                ORDER BY year DESC NULLS LAST, vn_chars DESC"""
        return [r[0] for r in con.sql(q).fetchall() if r[0] not in chosen][:n]

    central = fill(CENTRAL_TYPES, round(n_fill * CENTRAL_SHARE))
    local = fill(LOCAL_TYPES, n_fill - len(central))
    for i in central:
        chosen[i] = "distractor_central"
    for i in local:
        chosen[i] = "distractor_local"

    # 3) ghi kho
    out = DATA / "processed" / "corpus_dat_dai.parquet"
    out.parent.mkdir(parents=True, exist_ok=True)
    con.sql("CREATE TABLE pick (id VARCHAR, reason VARCHAR)")
    con.executemany("INSERT INTO pick VALUES (?, ?)", list(chosen.items()))
    con.sql(f"""COPY (
        SELECT d.id, p.reason, d.doc_type, d.doc_number, d.year, d.legal_area, d.title, d.url,
               d.issue_date, d.effective_date, d.status, d.parent_acts, d.citations,
               d.article_titles, d.vn_chars, d.vn_text
        FROM read_parquet({src}) d JOIN pick p USING (id)
    ) TO '{out.as_posix()}' (FORMAT parquet)""")

    counts: dict[str, int] = {}
    for r in chosen.values():
        counts[r] = counts.get(r, 0) + 1
    manifest = {
        "domain": scope["domain"],
        "max_documents": limit,
        "total": len(chosen),
        "by_reason": counts,
        "missing_so_hieu": {k: v for k, v in missing.items() if v},
        "unresolved_named_bench": unresolved_named,
        "required_found": {k: len(v) - len(missing[k]) for k, v in need.items()},
        "required_total": {k: len(v) for k, v in need.items()},
    }
    (DATA / "processed" / "corpus_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {k: v for k, v in manifest.items() if k != "missing_so_hieu"},
            ensure_ascii=False,
            indent=2,
        )
    )
    for k, v in manifest["missing_so_hieu"].items():
        print(f"  thiếu trong kho ({k}): {len(v)} số hiệu, vd {v[:5]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("steps", nargs="+", choices=["bench", "fetch", "select"])
    args = ap.parse_args()
    scope = load_scope()
    if not scope.get("domain"):
        sys.exit("Chưa chọn lĩnh vực: điền `domain` trong configs/scope.yaml")
    for s in args.steps:
        print(f"[{s}]")
        {"bench": step_bench, "fetch": step_fetch, "select": step_select}[s](scope)


if __name__ == "__main__":
    main()
