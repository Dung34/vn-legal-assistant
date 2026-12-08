"""Phần dùng chung cho cả 6 dự án."""

from vnlegal_common.config import Settings, load_scope
from vnlegal_common.schema import ArticleRef, LegalDocument, ValidityStatus

__all__ = ["ArticleRef", "LegalDocument", "Settings", "ValidityStatus", "load_scope"]
