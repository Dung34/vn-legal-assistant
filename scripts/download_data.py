"""Tải dữ liệu theo configs/scope.yaml vào data/raw/.

TODO (tuần 1):
  1. Xác nhận tên repo Hugging Face chính xác của bộ thuvienphapluat-vn.
  2. Lọc theo `domain`, giới hạn `max_documents`.
  3. Lấy mẫu `sample_for_validity_check` văn bản để đối chiếu với vbpl.vn.
"""

from vnlegal_common import Settings, load_scope


def main() -> None:
    scope = load_scope()
    if not scope.get("domain"):
        raise SystemExit("Chưa chọn lĩnh vực: điền `domain` trong configs/scope.yaml")
    settings = Settings()
    raw_dir = settings.data_dir / "raw"
    raise NotImplementedError(f"Tải dữ liệu cho domain={scope['domain']} vào {raw_dir}")


if __name__ == "__main__":
    main()
