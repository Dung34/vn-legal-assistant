import pytest
from vnlegal_rag.chunking import Chunk
from vnlegal_rag.retrievers import bm25, bm25_index


def chunk(i, title, text):
    return Chunk(
        f"d#{i}",
        "d",
        "Luật",
        "31/2024/QH15",
        "31/2024/QH15",
        "Luật đất đai",
        "article",
        i,
        title,
        0,
        text,
    )


CHUNKS = [
    chunk(1, "Điều 1. Thuê đất", "Nhà nước cho thuê đất trả tiền thuê đất hằng năm."),
    chunk(2, "Điều 2. Thuế", "Thuế sử dụng đất phi nông nghiệp."),
    chunk(3, "Điều 3. Bồi thường", "Bồi thường khi Nhà nước thu hồi đất."),
]


@pytest.fixture(scope="module")
def index_dir(tmp_path_factory):
    path = tmp_path_factory.mktemp("bm25")
    for name, index in bm25_index.build(CHUNKS).items():
        index.save(path / name)
    return path


def retriever(name, index_dir):
    return bm25.load(name, index_dir, {c.id: c for c in CHUNKS})


def top(hits):
    return hits[0].chunk.dieu


def test_accented_config_separates_thue_and_thue(index_dir):
    r = retriever("bm25_co_dau", index_dir)
    assert top(r.search("tiền thuê đất", 3)) == 1
    assert top(r.search("thuế sử dụng đất", 3)) == 2


def test_unaccented_query_falls_back_to_plain_index(index_dir):
    assert top(retriever("bm25_co_dau", index_dir).search("boi thuong thu hoi dat", 3)) == 3
    assert top(retriever("bm25_khong_dau", index_dir).search("bồi thường thu hồi", 3)) == 3


def test_article_token_and_unknown_query(index_dir):
    r = retriever("bm25_khong_dau", index_dir)
    assert top(r.search("Điều 2", 3)) == 2
    assert r.search("xyz qqq", 3) == []
