import unicodedata

from vnlegal_common.text.normalize import has_diacritics, normalize, strip_accents
from vnlegal_common.text.tokenize import tokenize


def test_nfc_decomposed_input():
    decomposed = unicodedata.normalize("NFD", "Thuế")
    assert normalize(decomposed) == "thuế"


def test_old_tone_placement():
    assert normalize("Uỷ ban") == "ủy ban"
    assert normalize("hoà giải") == "hòa giải"
    assert normalize("khoẻ") == "khỏe"
    assert normalize("thuỷ lợi") == "thủy lợi"


def test_tone_placement_keeps_qu_and_inner_vowels():
    assert normalize("quý") == "quý"
    assert normalize("hoàn thành") == "hoàn thành"


def test_strip_accents_and_detection():
    assert strip_accents("Đất đai") == "Dat dai"
    assert has_diacritics("thu hồi đất")
    assert not has_diacritics("thu hoi dat")


def test_syllables_and_bigrams():
    assert tokenize("Chưa dùng thư viện") == [
        "chưa", "dùng", "thư", "viện", "chưa_dùng", "dùng_thư", "thư_viện",
    ]  # fmt: skip


def test_unaccented_config():
    assert tokenize("Chưa dùng thư viện", accents=False) == [
        "chua", "dung", "thu", "vien", "chua_dung", "dung_thu", "thu_vien",
    ]  # fmt: skip


def test_stopwords_do_not_create_bridging_bigrams():
    tokens = tokenize("đất được miễn")
    assert "được" not in tokens
    assert "đất_miễn" not in tokens


def test_keeps_negation_and_o():
    tokens = tokenize("không được cấp sổ đất ở")
    assert "không" in tokens
    assert "đất_ở" in tokens


def test_punctuation_breaks_bigrams():
    assert "đất_nhà" not in tokenize("đất, nhà")


def test_special_tokens():
    tokens = tokenize("Điều 153 Nghị định 103/2024/NĐ-CP do Uỷ ban quyết định")
    assert "điều_153" in tokens
    assert "103/2024/nd-cp" in tokens
    assert "ủy_ban" in tokens
    assert not any(t.startswith("2024") or t == "nđ" for t in tokens)


def test_thue_vs_thue_dat():
    assert "thuê_đất" in tokenize("tiền thuê đất")
    assert "thuê_đất" not in tokenize("thuế sử dụng đất")
    assert "thue_dat" in tokenize("tiền thuê đất", accents=False)
