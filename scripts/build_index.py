"""Chia kho văn bản thành đoạn và dựng hai chỉ mục BM25 (có dấu, không dấu).

  python scripts/build_index.py

Cần kho đã chọn (download_data.py select).
"""

from collections import Counter

from vnlegal_common.paths import CORPUS
from vnlegal_rag import chunk_store, paths
from vnlegal_rag.chunking import chunk_document
from vnlegal_rag.corpus import iter_documents
from vnlegal_rag.retrievers import bm25_index


def main() -> None:
    chunks = [c for doc in iter_documents(CORPUS) for c in chunk_document(doc)]
    chunk_store.write(chunks, paths.CHUNKS)
    kinds = Counter(c.kind for c in chunks)
    print(f"{len(chunks)} đoạn từ {len({c.doc_id for c in chunks})} văn bản: {dict(kinds)}")
    for name, index in bm25_index.build(chunks).items():
        index.save(paths.BM25 / name)
        print(f"  bm25 {name}: {len(index.model.vocab_dict)} token")
    print(f"-> {paths.CHUNKS}, {paths.BM25}")


if __name__ == "__main__":
    main()
