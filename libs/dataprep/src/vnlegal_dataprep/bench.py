"""Lọc câu đất đai của VLegal-Bench và trích văn bản làm đáp án. Chỉ dùng để eval."""

import json
import re
from pathlib import Path

from vnlegal_common.laws import extract_named_laws
from vnlegal_common.so_hieu import extract_so_hieu

from vnlegal_dataprep.hf import download

TASKS = {
    "3.1/3_1.jsonl": "truy xuất điều/khoản",
    "4.3/4_3.jsonl": "trả lời có grounding",
    "3.4/3_4.jsonl": "mâu thuẫn giữa quy phạm",
    "2.3/2_3.jsonl": "trích xuất quan hệ (dự án 6)",
}
LAND_RE = re.compile(r"đất đai|quyền sử dụng đất|thửa đất|thu hồi đất|nhà ở|bất động sản", re.I)


def gold_text(task: str, row: dict) -> str:
    """Task 3.1: dòng phương án đúng. Task khác: phần căn cứ."""
    if task.startswith("3.1"):
        gt = str(row.get("ground_truth", "")).strip()
        for line in str(row.get("answers", "")).splitlines():
            if line.strip().startswith((gt + ":", gt + ".")):
                return line
        return ""
    return " ".join(str(row.get(k, "")) for k in ("grounding", "article", "answer"))


def filter_task(task: str, rows: list[dict]) -> list[dict]:
    kept = []
    for r in rows:
        if not LAND_RE.search(" ".join(str(v) for k, v in r.items() if k != "instruction")):
            continue
        text = gold_text(task, r)
        kept.append(
            {
                **r,
                "_gold_so_hieu": extract_so_hieu(text),
                "_gold_named": [list(n) for n in extract_named_laws(text)],
                "_eval_only": True,
            }
        )
    return kept


def run(repo: str, raw_dir: Path, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    summary = {}
    for task, desc in TASKS.items():
        raw = raw_dir / Path(task).name
        download(f"https://huggingface.co/datasets/{repo}/resolve/main/{task}", raw)
        rows = [json.loads(line) for line in raw.open(encoding="utf-8") if line.strip()]
        kept = filter_task(task, rows)
        with (out_dir / raw.name).open("w", encoding="utf-8", newline="\n") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in kept)
        summary[task] = {"task": desc, "total": len(rows), "dat_dai": len(kept)}
    (out_dir / "SUMMARY.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return summary


def required_docs(out_dir: Path) -> tuple[set[str], set[tuple[str, str, int]]]:
    """Số hiệu và (loại, tên, năm) của văn bản là đáp án, để đưa vào kho."""
    so_hieu, named = set(), set()
    for p in out_dir.glob("*.jsonl"):
        for line in p.open(encoding="utf-8"):
            r = json.loads(line)
            so_hieu.update(r["_gold_so_hieu"])
            named.update((t, n, int(y)) for t, n, y in r["_gold_named"])
    return so_hieu, named
