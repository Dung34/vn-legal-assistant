from vnlegal_common.config import REPO_ROOT
from vnlegal_common.paths import DATA, PROCESSED

RAW_VBPL = DATA / "raw" / "vbpl"
RAW_HDPL = DATA / "raw" / "hdpl" / "documents.parquet"
RAW_BENCH = DATA / "raw" / "vlegal_bench"
EVAL_ONLY = PROCESSED / "eval_only" / "vlegal_dat_dai"
GOLDEN = REPO_ROOT / "projects" / "p1-eval" / "evals" / "golden"
