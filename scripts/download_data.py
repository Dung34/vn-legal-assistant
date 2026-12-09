"""Chuẩn bị dữ liệu theo configs/scope.yaml.

  python scripts/download_data.py bench    # lọc câu đất đai của VLegal-Bench (chỉ dùng để eval)
  python scripts/download_data.py fetch    # tải kho văn bản (~3 GB, tải tiếp được khi đứt)
  python scripts/download_data.py select [--out-dir DIR]   # chọn kho cho RAG

Đầu ra: xem docs/ARCHITECTURE.md, mục Dữ liệu và cấu hình.
"""

import argparse
import json
from pathlib import Path

from vnlegal_common import load_scope
from vnlegal_common.laws import LawBook
from vnlegal_common.paths import CORPUS, PROCESSED
from vnlegal_dataprep import bench, corpus_select, hf, paths, vbpl
from vnlegal_dataprep.golden import io as golden_io


def step_bench(scope: dict, _: argparse.Namespace) -> None:
    summary = bench.run(
        scope["datasets"]["vlegal_bench"]["hf_repo"], paths.RAW_BENCH, paths.EVAL_ONLY
    )
    for task, s in summary.items():
        print(f"  {task:16s} {s['task']:30s} {s['dat_dai']:4d}/{s['total']}")


def step_fetch(scope: dict, _: argparse.Namespace) -> None:
    hf.fetch_dataset(scope["datasets"]["vbpl"]["hf_repo"], "documents", paths.RAW_VBPL)


def step_select(scope: dict, args: argparse.Namespace) -> None:
    con = vbpl.connect(paths.RAW_VBPL)
    replaced = LawBook.from_scope(scope).replaced_by_current()
    golden = golden_io.required_so_hieu(
        [paths.GOLDEN / "candidates.jsonl", paths.GOLDEN / "reserve.jsonl"], replaced
    )
    bench_so_hieu, bench_named = bench.required_docs(paths.EVAL_ONLY)
    chosen, report = corpus_select.select(
        con,
        vbpl.load_index(con),
        required={"golden": golden, "vlegal_bench": bench_so_hieu},
        named=bench_named,
        legal_areas=scope["filters"]["vbpl_legal_area"],
        limit=scope["max_documents"],
    )
    out_dir: Path = args.out_dir
    corpus_select.write(con, chosen, out_dir / CORPUS.name)
    corpus_select.write_manifest(
        report,
        out_dir / "corpus_manifest.json",
        domain=scope["domain"],
        max_documents=scope["max_documents"],
    )
    summary = {k: report[k] for k in ("total", "by_reason", "required_found", "required_total")}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print(f"  chưa tra được tên luật (VLegal-Bench): {len(report['unresolved_named_bench'])}")


STEPS = {"bench": step_bench, "fetch": step_fetch, "select": step_select}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("steps", nargs="+", choices=list(STEPS))
    ap.add_argument("--out-dir", type=Path, default=PROCESSED)
    args = ap.parse_args()
    scope = load_scope()
    if not scope.get("domain"):
        raise SystemExit("Chưa chọn lĩnh vực: điền `domain` trong configs/scope.yaml")
    for step in args.steps:
        print(f"[{step}]")
        STEPS[step](scope, args)


if __name__ == "__main__":
    main()
