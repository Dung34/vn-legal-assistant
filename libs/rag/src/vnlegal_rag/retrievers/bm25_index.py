"""Chỉ mục BM25 (bm25s, k1=1.5, b=0.75 mặc định; không tinh chỉnh trên golden set).

Hai chỉ mục dựng chung một lượt tách token: 'co_dau' giữ dấu, 'khong_dau' bỏ dấu.
"""

import json
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path

import bm25s
import numpy as np
from bm25s.tokenization import Tokenized
from vnlegal_common.text.normalize import strip_accents
from vnlegal_common.text.tokenize import tokenize

from vnlegal_rag.chunking import Chunk

CO_DAU, KHONG_DAU = "co_dau", "khong_dau"


class Bm25Index:
    def __init__(self, model: bm25s.BM25, chunk_ids: list[str], accents: bool):
        self.model = model
        self.chunk_ids = chunk_ids
        self.accents = accents

    def search(self, query: str, k: int) -> list[tuple[str, float]]:
        tokens = [t for t in tokenize(query, accents=self.accents) if t in self.model.vocab_dict]
        if not tokens:
            return []
        k = min(k, len(self.chunk_ids))
        docs, scores = self.model.retrieve([tokens], k=k, show_progress=False)
        return [
            (self.chunk_ids[d], float(s)) for d, s in zip(docs[0], scores[0], strict=True) if s > 0
        ]

    def save(self, path: Path) -> None:
        self.model.save(path, show_progress=False)
        meta = {"accents": self.accents, "chunk_ids": self.chunk_ids}
        (path / "chunks.json").write_text(json.dumps(meta), encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> "Bm25Index":
        meta = json.loads((path / "chunks.json").read_text(encoding="utf-8"))
        return cls(bm25s.BM25.load(path), meta["chunk_ids"], meta["accents"])


def build(chunks: Iterable[Chunk]) -> dict[str, Bm25Index]:
    ids: list[str] = []
    vocab = {CO_DAU: {}, KHONG_DAU: {}}
    encoded = {CO_DAU: [], KHONG_DAU: []}
    unaccent = lru_cache(maxsize=None)(strip_accents)
    for c in chunks:
        ids.append(c.id)
        tokens = tokenize(c.search_text())
        encoded[CO_DAU].append(_encode(tokens, vocab[CO_DAU]))
        encoded[KHONG_DAU].append(_encode(map(unaccent, tokens), vocab[KHONG_DAU]))
    indexes = {}
    for name in (CO_DAU, KHONG_DAU):
        model = bm25s.BM25()
        model.index(Tokenized(ids=encoded[name], vocab=vocab[name]), show_progress=False)
        indexes[name] = Bm25Index(model, ids, accents=name == CO_DAU)
    return indexes


def _encode(tokens: Iterable[str], vocab: dict[str, int]) -> np.ndarray:
    return np.fromiter((vocab.setdefault(t, len(vocab)) for t in tokens), dtype=np.int32)
