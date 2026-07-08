"""Refresh cached U.S. App Store reviews via iTunes RSS.

Usage (from this project folder):
    python refresh_cache.py
"""

from __future__ import annotations

from collector import fetch_reviews_from_rss, save_reviews_cache
from config import DEFAULT_APP_URL, SAMPLE_REVIEWS_PATH


def main() -> None:
    reviews, metadata = fetch_reviews_from_rss(DEFAULT_APP_URL)
    metadata["app_name"] = "Workout for Women: Home Gym"
    metadata["storefront"] = "United States"
    save_reviews_cache(reviews, metadata, SAMPLE_REVIEWS_PATH)
    print(f"Saved {len(reviews)} reviews → {SAMPLE_REVIEWS_PATH}")
    print(metadata)


if __name__ == "__main__":
    main()
