"""Tách token cho tìm kiếm từ khóa: âm tiết, cặp âm tiết liền nhau, token đặc biệt."""

import re

from vnlegal_common.so_hieu import SO_HIEU_RE, normalize_so_hieu
from vnlegal_common.text.normalize import normalize, strip_accents
from vnlegal_common.text.stopwords import STOPWORDS

_SPECIAL_RE = re.compile(
    rf"(?P<so_hieu>{SO_HIEU_RE.pattern})|(?P<unit>\b(?:điều|khoản)\s+(?P<num>\d+)\b)",
    re.IGNORECASE,
)
_PHRASE_SPLIT_RE = re.compile(r"[^\w\s]+")
_SYLLABLE_RE = re.compile(r"\w+")


def tokenize(text: str, *, accents: bool = True, bigrams: bool = True) -> list[str]:
    """Token của một đoạn văn.

    Số hiệu văn bản giữ nguyên thành một token ('103/2024/nd-cp'); 'Điều 153' thành
    'điều_153'. Cặp âm tiết chỉ nối hai âm tiết liền nhau trong câu gốc, không bắc qua
    dấu câu, token đặc biệt hay stopword.
    """
    text = normalize(text)
    tokens: list[str] = []
    pos = 0
    for m in _SPECIAL_RE.finditer(text):
        tokens += _phrase_tokens(text[pos : m.start()], bigrams)
        if m.group("so_hieu"):
            tokens.append(normalize_so_hieu(m.group("so_hieu")).lower())
        else:
            unit = m.group("unit").split()[0]
            tokens += [unit, m.group("num"), f"{unit}_{m.group('num')}"]
        pos = m.end()
    tokens += _phrase_tokens(text[pos:], bigrams)
    return tokens if accents else [strip_accents(t) for t in tokens]


def _phrase_tokens(text: str, bigrams: bool) -> list[str]:
    tokens: list[str] = []
    for phrase in _PHRASE_SPLIT_RE.split(text):
        syllables = _SYLLABLE_RE.findall(phrase)
        tokens += [s for s in syllables if s not in STOPWORDS]
        if bigrams:
            tokens += [
                f"{a}_{b}"
                for a, b in zip(syllables, syllables[1:], strict=False)
                if a not in STOPWORDS and b not in STOPWORDS
            ]
    return tokens
