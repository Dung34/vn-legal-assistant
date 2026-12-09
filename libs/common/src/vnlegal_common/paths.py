"""Đường dẫn dữ liệu dùng chung giữa các package."""

from vnlegal_common.config import Settings

DATA = Settings().data_dir
PROCESSED = DATA / "processed"
CORPUS = PROCESSED / "corpus_dat_dai.parquet"
