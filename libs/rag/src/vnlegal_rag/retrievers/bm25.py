"""Hai cấu hình BM25 để so sánh.

bm25_co_dau: câu hỏi có dấu tra chỉ mục có dấu; câu hỏi gõ không dấu tra chỉ mục không dấu.
bm25_khong_dau: luôn tra chỉ mục không dấu.
"""

from pathlib import Path

from vnlegal_common.text.normalize import has_diacritics

from vnlegal_rag.chunking import Chunk
from vnlegal_rag.retrievers.base import Hit
from vnlegal_rag.retrievers.bm25_index import CO_DAU, KHONG_DAU, Bm25Index

CONFIGS = {"bm25_co_dau": True, "bm25_khong_dau": False}


class Bm25Retriever:
    def __init__(
        self,
        name: str,
        chunks: dict[str, Chunk],
        plain: Bm25Index,
        accented: Bm25Index | None = None,
    ):
        self.name = name
        self.chunks = chunks
        self.plain = plain
        self.accented = accented

    def search(self, query: str, k: int = 10) -> list[Hit]:
        index = self.accented if self.accented and has_diacritics(query) else self.plain
        return [Hit(self.chunks[cid], score) for cid, score in index.search(query, k)]


def load(name: str, index_dir: Path, chunks: dict[str, Chunk]) -> Bm25Retriever:
    accented = Bm25Index.load(index_dir / CO_DAU) if CONFIGS[name] else None
    return Bm25Retriever(name, chunks, Bm25Index.load(index_dir / KHONG_DAU), accented)
