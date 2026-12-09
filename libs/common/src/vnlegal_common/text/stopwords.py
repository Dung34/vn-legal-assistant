"""Hư từ bỏ khi đánh chỉ mục.

Giữ lại từ phủ định và từ điều kiện (không, chưa, chỉ, nếu, trừ, ngoài) vì chúng đổi nghĩa
quy phạm, và giữ 'ở' vì là một phần của 'đất ở', 'nhà ở'.
"""

STOPWORDS = frozenset(
    {
        "của", "và", "các", "những", "được", "do", "theo", "là", "thì", "mà",
        "này", "đó", "với", "cho", "về", "tại", "trong", "một", "như",
    }
)  # fmt: skip
