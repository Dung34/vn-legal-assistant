import json

import pytest
from vnlegal_dataprep.golden import finalize


def case(i, category, status="keep"):
    return {"id": f"dd-{i:03d}", "category": category, "review": {"status": status}, "split": None}


def write_jsonl(path, cases):
    path.write_text("".join(json.dumps(c) + "\n" for c in cases), encoding="utf-8")
    return path


def test_drops_removed_and_unresolved_rejected(tmp_path):
    kept = finalize.load_reviewed(write_jsonl(tmp_path / "a", [case(1, "x"), case(2, "x", "drop")]))
    assert [c["id"] for c in kept] == ["dd-001"]
    with pytest.raises(ValueError, match="dd-002"):
        finalize.load_reviewed(write_jsonl(tmp_path / "b", [case(1, "x"), case(2, "x", "edit")]))


def test_holdout_is_stratified_and_deterministic():
    cases = [case(i, "a") for i in range(50)] + [case(100 + i, "b") for i in range(25)]
    out = finalize.assign_splits(cases, seed=1)
    holdout = [c for c in out if c["split"] == "holdout"]
    assert sum(c["category"] == "a" for c in holdout) == 10
    assert sum(c["category"] == "b" for c in holdout) == 5
    assert all("review" not in c for c in out)
    assert out == finalize.assign_splits(list(reversed(cases)), seed=1)
