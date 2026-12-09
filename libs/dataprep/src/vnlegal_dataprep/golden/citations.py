"""Ghép trích dẫn cấp điều trong câu trả lời gốc với số hiệu văn bản.

Trích dẫn cấp điều ('Điều 52 Nghị định') không có số hiệu. Ghép theo thứ tự:
1. câu trả lời trích đúng một văn bản cùng loại -> văn bản đó;
2. trích dẫn có tên luật -> phiên bản có hiệu lực tại ngày đăng câu hỏi.
"""

from vnlegal_common.laws import LawBook

SAME_TYPE = "same_type_document"
BY_NAME = "law_name+published_date"


def resolve(row: dict, book: LawBook) -> list[dict]:
    citations = row["citations"] or []
    docs_by_type: dict[str, set[str]] = {}
    for c in citations:
        if c["kind"] == "document" and c["id"]:
            docs_by_type.setdefault(c["law_type"], set()).add(c["id"])

    refs, seen = [], set()
    for c in citations:
        if c["kind"] != "provision" or not (c["article"] or "").isdigit():
            continue
        same_type = docs_by_type.get(c["law_type"], set())
        if len(same_type) == 1:
            so_hieu, how = next(iter(same_type)), SAME_TYPE
        elif c["law_name"]:
            name = f"{c['law_type']} {c['law_name']}"
            so_hieu, how = book.version_at(name, row["published_date"]), BY_NAME
        else:
            continue
        if not so_hieu:
            continue
        ref = {
            "so_hieu": so_hieu,
            "dieu": int(c["article"]),
            "khoan": int(c["clause"]) if (c["clause"] or "").isdigit() else None,
            "diem": c["point"],
            "resolved_by": how,
        }
        key = (ref["so_hieu"], ref["dieu"], ref["khoan"])
        if key not in seen:
            seen.add(key)
            refs.append(ref)
    return refs
