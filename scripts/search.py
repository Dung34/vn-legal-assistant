"""Thử truy hồi một câu hỏi trên chỉ mục đã dựng.

python scripts/search.py "Thu hồi đất để làm dự án nhà ở" [-k 5] [-r bm25_co_dau bm25_khong_dau]
"""

import argparse

from vnlegal_rag import chunk_store, paths
from vnlegal_rag.retrievers import bm25


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("query")
    ap.add_argument("-k", type=int, default=5)
    ap.add_argument(
        "-r", "--retrievers", nargs="+", choices=list(bm25.CONFIGS), default=list(bm25.CONFIGS)
    )
    args = ap.parse_args()
    chunks = chunk_store.read(paths.CHUNKS)
    for name in args.retrievers:
        print(f"== {name}")
        for hit in bm25.load(name, paths.BM25, chunks).search(args.query, args.k):
            c = hit.chunk
            where = f"Điều {c.dieu}" if c.dieu else c.kind
            print(
                f"  {hit.score:6.2f}  {c.so_hieu or c.doc_number}  {where}  "
                f"{c.title[:70] or c.text[:70]}"
            )


if __name__ == "__main__":
    main()
