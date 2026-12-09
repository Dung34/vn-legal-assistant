"""Chốt golden set từ kết quả duyệt: giữ câu đã duyệt, chia dev/holdout đều theo nhóm."""

import json
import random
from collections import defaultdict
from pathlib import Path

HOLDOUT_RATIO = 0.2
KEPT = "keep"
DROPPED = "drop"


def load_reviewed(path: Path) -> list[dict]:
    cases = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
    unresolved = [c["id"] for c in cases if c["review"]["status"] not in (KEPT, DROPPED)]
    if unresolved:
        raise ValueError(f"Câu chưa duyệt xong hoặc cần sửa tay: {', '.join(unresolved)}")
    return [c for c in cases if c["review"]["status"] == KEPT]


def assign_splits(cases: list[dict], seed: int) -> list[dict]:
    rng = random.Random(seed)
    by_category: dict[str, list[dict]] = defaultdict(list)
    for c in sorted(cases, key=lambda c: c["id"]):
        by_category[c["category"]].append(c)
    holdout: set[str] = set()
    for group in by_category.values():
        n = round(len(group) * HOLDOUT_RATIO)
        holdout.update(c["id"] for c in rng.sample(group, n))
    return [
        {**{k: v for k, v in c.items() if k != "review"}, "split": _split(c["id"], holdout)}
        for c in sorted(cases, key=lambda c: c["id"])
    ]


def write(cases: list[dict], path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.writelines(json.dumps(c, ensure_ascii=False) + "\n" for c in cases)


def _split(case_id: str, holdout: set[str]) -> str:
    return "holdout" if case_id in holdout else "dev"
