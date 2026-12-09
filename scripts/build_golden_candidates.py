"""Lọc 150 câu ứng viên golden set (đất đai) và câu dự phòng từ bộ hỏi đáp thuvienphapluat-vn-hdpl.

  python scripts/build_golden_candidates.py [--out DIR]

Ghi candidates.jsonl, reserve.jsonl và review*.csv. Mọi nhãn là đề xuất; người duyệt quyết định.
Cần kho văn bản đã tải (download_data.py fetch) để kiểm tra đáp án có trong kho.
"""

import argparse
from datetime import date
from pathlib import Path

from vnlegal_common import load_scope
from vnlegal_common.laws import LawBook
from vnlegal_dataprep import paths, vbpl
from vnlegal_dataprep.golden import hdpl, io, sampling

SEED = 20261208
AS_OF = date(2026, 12, 8)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--out", type=Path, default=paths.GOLDEN)
    out: Path = ap.parse_args().out

    scope = load_scope()
    book = LawBook.from_scope(scope)
    index = vbpl.load_index(vbpl.connect(paths.RAW_VBPL))

    hdpl.fetch(scope["datasets"]["hdpl"]["hf_repo"], paths.RAW_HDPL)
    in_scope = [
        r for r in hdpl.load(paths.RAW_HDPL, scope["filters"]["hdpl_area"]) if hdpl.usable(r)
    ]
    out_of_scope = [
        r for r in hdpl.load(paths.RAW_HDPL, sampling.OUT_OF_SCOPE_AREAS) if hdpl.usable(r)
    ]

    pools = sampling.build_pools(
        in_scope, out_of_scope, index, book, str(scope["current_law_from"])
    )
    picked, reserve = sampling.sample(pools, SEED)
    for category, pool in pools.items():
        n = sum(c.category == category for c in picked)
        print(f"{category:14s} pool={len(pool):5d} picked={n:3d}")

    replaced = book.replaced_by_current()
    io.write(picked, out / "candidates.jsonl", out / "review.csv", replaced, AS_OF)
    io.write(reserve, out / "reserve.jsonl", out / "review_reserve.csv", replaced, AS_OF)
    print(f"-> {out}")


if __name__ == "__main__":
    main()
