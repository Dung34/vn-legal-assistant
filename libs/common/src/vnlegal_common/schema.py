"""Schema chung. Eval (dự án 1) và graph (dự án 2) cùng dùng ArticleRef làm đơn vị so khớp,
nên recall@k được tính ở cấp điều luật, không ở cấp chunk."""

from datetime import date
from enum import StrEnum

from pydantic import BaseModel, Field


class ValidityStatus(StrEnum):
    CON_HIEU_LUC = "con_hieu_luc"
    HET_HIEU_LUC_MOT_PHAN = "het_hieu_luc_mot_phan"
    HET_HIEU_LUC_TOAN_BO = "het_hieu_luc_toan_bo"
    CHUA_CO_HIEU_LUC = "chua_co_hieu_luc"
    KHONG_RO = "khong_ro"


class ArticleRef(BaseModel, frozen=True):
    """Trỏ tới một điều (và tùy chọn khoản, điểm) của một văn bản.

    `so_hieu` phải là số hiệu đã chuẩn hóa (vd "145/2020/NĐ-CP"); bước chuẩn hóa thuộc dự án 2.
    """

    so_hieu: str
    dieu: int
    khoan: int | None = None
    diem: str | None = None

    def key(self, level: str = "dieu") -> str:
        """Khóa so khớp. level='dieu' bỏ qua khoản/điểm khi chấm retrieval."""
        k = f"{self.so_hieu}#d{self.dieu}"
        if level in ("khoan", "diem") and self.khoan is not None:
            k += f".k{self.khoan}"
        if level == "diem" and self.diem is not None:
            k += f".{self.diem}"
        return k


class LegalDocument(BaseModel):
    so_hieu: str
    loai: str | None = None
    co_quan_ban_hanh: str | None = None
    ngay_ban_hanh: date | None = None
    ngay_hieu_luc: date | None = None
    tinh_trang: ValidityStatus = ValidityStatus.KHONG_RO
    tieu_de: str | None = None
    noi_dung: str = ""
    aliases: list[str] = Field(default_factory=list)
