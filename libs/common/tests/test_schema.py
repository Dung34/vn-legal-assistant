from vnlegal_common import ArticleRef, load_scope


def test_article_key_levels():
    ref = ArticleRef(so_hieu="145/2020/NĐ-CP", dieu=5, khoan=2, diem="a")
    assert ref.key() == "145/2020/NĐ-CP#d5"
    assert ref.key("khoan") == "145/2020/NĐ-CP#d5.k2"
    assert ref.key("diem") == "145/2020/NĐ-CP#d5.k2.a"


def test_scope_loads():
    scope = load_scope()
    assert "datasets" in scope
    assert "eval_only" in scope["datasets"]["vlegal_bench"]["use_for"]
