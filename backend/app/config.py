from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    data_dir: Path
    db_path: Path
    media_dir: Path
    embedding_provider: str


def load_settings(data_dir: Path | None = None) -> Settings:
    root = data_dir or Path(os.getenv("RECALLAI_DATA_DIR", Path(__file__).resolve().parents[1] / "data"))
    root = root.resolve()
    return Settings(
        data_dir=root,
        db_path=root / "recallai.sqlite3",
        media_dir=root / "media",
        embedding_provider=os.getenv("RECALLAI_EMBEDDING_PROVIDER", "fallback").lower(),
    )

