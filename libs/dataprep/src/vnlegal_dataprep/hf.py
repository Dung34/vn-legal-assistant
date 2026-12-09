"""Tải file từ Hugging Face: danh sách file parquet của một dataset và tải tiếp được khi đứt."""

import json
import urllib.request
from pathlib import Path


def parquet_files(dataset: str, config: str) -> list[dict]:
    url = f"https://datasets-server.huggingface.co/parquet?dataset={dataset}"
    with urllib.request.urlopen(url, timeout=60) as r:
        files = json.load(r)["parquet_files"]
    return [f for f in files if f["config"] == config]


def download(url: str, dest: Path, size: int | None = None) -> None:
    if dest.exists() and (size is None or dest.stat().st_size == size):
        return
    tmp = dest.with_suffix(dest.suffix + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=120) as r, tmp.open("wb") as f:
        while chunk := r.read(1 << 20):
            f.write(chunk)
    if size is not None and tmp.stat().st_size != size:
        raise RuntimeError(f"Tải thiếu {dest.name}: {tmp.stat().st_size} != {size}")
    tmp.replace(dest)


def fetch_dataset(dataset: str, config: str, dest_dir: Path) -> list[Path]:
    files = parquet_files(dataset, config)
    paths = []
    for i, f in enumerate(files):
        dest = dest_dir / f"{i:04d}.parquet"
        download(f["url"], dest, f["size"])
        paths.append(dest)
        print(f"\r  {i + 1}/{len(files)}", end="", flush=True)
    print()
    return paths
