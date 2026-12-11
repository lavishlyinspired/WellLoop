from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def _resolve(value: str, default: str) -> Path:
    raw = os.getenv(value, default)
    path = Path(raw)
    if not path.is_absolute():
        path = ROOT / path
    return path


@dataclass(frozen=True)
class Settings:
    db_path: Path
    person_id: str
    api_host: str
    api_port: int
    timezone: str
    llm_provider: str
    llm_model: str
    openai_api_key: str | None
    github_repo_url: str | None


def get_settings() -> Settings:
    return Settings(
        db_path=_resolve("WELLLOOP_DB", "examples/demo.rl"),
        person_id=os.getenv("WELLLOOP_PERSON_ID", "demo-person"),
        api_host=os.getenv("WELLLOOP_API_HOST", "127.0.0.1"),
        api_port=int(os.getenv("WELLLOOP_API_PORT", "8000")),
        timezone=os.getenv("WELLLOOP_TIMEZONE", "Europe/Berlin"),
        llm_provider=os.getenv("WELLLOOP_LLM_PROVIDER", "none"),
        llm_model=os.getenv("WELLLOOP_LLM_MODEL", ""),
        openai_api_key=os.getenv("OPENAI_API_KEY"),
        github_repo_url=os.getenv("GITHUB_REPO_URL"),
    )
