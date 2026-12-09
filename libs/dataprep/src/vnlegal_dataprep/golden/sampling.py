"""Phân câu hỏi vào 4 nhóm golden set và lấy mẫu có kiểm soát độ đa dạng."""

import random
import re
from dataclasses import dataclass

from vnlegal_common.laws import LawBook

from vnlegal_dataprep.corpus_index import CorpusIndex
from vnlegal_dataprep.golden.citations import resolve

QUOTA = {"tra_mot_dieu": 50, "nhieu_buoc": 40, "hieu_luc": 35, "ngoai_pham_vi": 25}
RESERVE_RATIO = 0.4
MAX_PER_ARTICLE = 2
OUT_OF_SCOPE_AREAS = [
    "Trách nhiệm hình sự",
    "Giáo dục",
    "Giao thông - Vận tải",
    "Thể thao - Y tế",
    "Tiền tệ - Ngân hàng",
]
IN_SCOPE_WORDS = re.compile(r"đất|nhà ở|bất động sản|chung cư|thửa|sổ đỏ|sổ hồng", re.I)


@dataclass
class Candidate:
    category: str
    row: dict
    refs: list[dict]
    published: str


def build_pools(
    in_scope: list[dict],
    out_of_scope: list[dict],
    index: CorpusIndex,
    book: LawBook,
    current_from: str,
) -> dict[str, list[Candidate]]:
    """Câu dựa trên luật cũ -> 'hieu_luc' (đáp án là luật thay thế, phải có trong kho).
    Câu tra cứu chỉ lấy câu đăng từ `current_from`, để đáp án gốc còn đúng theo luật hiện hành."""
    replaced = book.replaced_by_current()
    pools: dict[str, list[Candidate]] = {k: [] for k in QUOTA}
    seen: set[str] = set()
    for row in in_scope:
        normalized = re.sub(r"\W+", " ", row["question"].lower()).strip()
        if normalized in seen:
            continue
        seen.add(normalized)
        published = (row["published_date"] or "")[:10]
        refs = resolve(row, book)
        old = [r for r in refs if r["so_hieu"] in replaced]
        if old and published < current_from:
            if all(index.contains(replaced[r["so_hieu"]]) for r in old):
                pools["hieu_luc"].append(Candidate("hieu_luc", row, refs, published))
            continue
        if old or published < current_from:
            continue
        refs = [r for r in refs if index.contains(r["so_hieu"])]
        if refs:
            category = "tra_mot_dieu" if len(refs) == 1 else "nhieu_buoc"
            pools[category].append(Candidate(category, row, refs, published))

    pools["ngoai_pham_vi"] = [
        Candidate("ngoai_pham_vi", row, [], (row["published_date"] or "")[:10])
        for row in out_of_scope
        if not IN_SCOPE_WORDS.search(row["question"])
    ]
    return pools


def sample(pools: dict[str, list[Candidate]], seed: int) -> tuple[list[Candidate], list[Candidate]]:
    """Mỗi điều luật chính tối đa MAX_PER_ARTICLE câu; câu ngoài phạm vi chia đều theo lĩnh vực."""
    rng = random.Random(seed)
    picked, reserve = [], []
    for category, n in QUOTA.items():
        items = pools[category][:]
        rng.shuffle(items)
        used: dict[object, int] = {}
        chosen, rest = [], []
        for c in items:
            key = (c.refs[0]["so_hieu"], c.refs[0]["dieu"]) if c.refs else c.row["area"]
            limit = MAX_PER_ARTICLE if c.refs else -(-n // len(OUT_OF_SCOPE_AREAS))
            if len(chosen) < n and used.get(key, 0) < limit:
                used[key] = used.get(key, 0) + 1
                chosen.append(c)
            else:
                rest.append(c)
        picked += chosen
        reserve += rest[: int(n * RESERVE_RATIO)]
    return picked, reserve
