"""Configuration for App Review Insights homework."""

from __future__ import annotations

import os
import re
from pathlib import Path

from dotenv import load_dotenv

# Standalone project root = this folder
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
SAMPLE_REVIEWS_PATH = DATA_DIR / "sample_reviews.json"

DEFAULT_APP_URL = (
    "https://apps.apple.com/us/app/workout-for-women-home-gym/id839285684"
)
DEFAULT_APP_ID = "839285684"
DEFAULT_APP_NAME = "Workout for Women: Home Gym"

load_dotenv(PROJECT_ROOT / ".env")


def extract_app_id(url: str) -> str:
    match = re.search(r"/id(\d+)", url)
    if not match:
        raise ValueError(f"Cannot extract app id from URL: {url}")
    return match.group(1)


def get_llm_config() -> dict[str, str]:
    api_key = (os.getenv("DASHSCOPE_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if not api_key:
        raise ValueError(
            "Missing API key. Set DASHSCOPE_API_KEY or OPENAI_API_KEY in .env"
        )
    return {
        "model": os.getenv("MODEL_NAME", "qwen-plus"),
        "api_key": api_key,
        "base_url": os.getenv(
            "BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
        ),
    }
