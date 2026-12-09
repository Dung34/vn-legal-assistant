"""Chốt golden set từ file đã duyệt trên viewer.html.

  python scripts/finalize_golden.py [--reviewed FILE] [--out FILE]

Ghi golden.jsonl: câu được giữ, trường split = dev | holdout (20%, đều theo nhóm, seed cố định).
"""

import argparse
from collections import Counter
from pathlib import Path

from vnlegal_dataprep import paths
from vnlegal_dataprep.golden import finalize

SEED = 20261209


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--reviewed", type=Path, default=paths.GOLDEN / "candidates.reviewed.jsonl")
    ap.add_argument("--out", type=Path, default=paths.GOLDEN / "golden.jsonl")
    args = ap.parse_args()
    cases = finalize.assign_splits(finalize.load_reviewed(args.reviewed), SEED)
    finalize.write(cases, args.out)
    for (category, split), n in sorted(Counter((c["category"], c["split"]) for c in cases).items()):
        print(f"  {category:14s} {split:8s} {n:3d}")
    print(f"{len(cases)} câu -> {args.out}")


if __name__ == "__main__":
    main()
