"""Cấu hình đọc từ .env và configs/scope.yaml."""

from pathlib import Path
from typing import Any

import yaml
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=REPO_ROOT / ".env", extra="ignore")

    postgres_dsn: str = "postgresql://vnlegal:vnlegal@localhost:5432/vnlegal"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "vnlegal-dev"
    redis_url: str = "redis://localhost:6379/0"
    hf_token: str | None = None

    data_dir: Path = REPO_ROOT / "data"


def load_scope(path: Path | None = None) -> dict[str, Any]:
    path = path or REPO_ROOT / "configs" / "scope.yaml"
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)
