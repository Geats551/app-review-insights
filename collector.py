"""Collect App Store reviews via iTunes RSS Customer Reviews feed."""

from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from config import DEFAULT_APP_ID, SAMPLE_REVIEWS_PATH, extract_app_id

USER_AGENT = "AppReviewInsights/1.0 (homework; educational use)"
MAX_PAGES = 10  # iTunes RSS supports pages 1-10, ~50 reviews each
REQUEST_DELAY_SEC = 1.2


def _rss_url(app_id: str, page: int) -> str:
    return (
        f"https://itunes.apple.com/rss/customerreviews/"
        f"page={page}/id={app_id}/sortby=mostrecent/json"
    )


def _parse_entry(entry: dict[str, Any], app_id: str) -> dict[str, Any] | None:
    """Parse one RSS entry into a normalized review dict."""
    if entry.get("im:rating") is None:
        return None

    review_id = entry.get("id", {}).get("label", "")
    if not review_id:
        return None

    updated = entry.get("updated", {}).get("label", "")
    review_date = updated[:10] if updated else ""

    return {
        "review_id": review_id,
        "app_id": app_id,
        "author": entry.get("author", {}).get("name", {}).get("label", "Anonymous"),
        "rating": int(entry.get("im:rating", {}).get("label", 0)),
        "title": entry.get("title", {}).get("label", ""),
        "body": entry.get("content", {}).get("label", ""),
        "version": entry.get("im:version", {}).get("label", ""),
        "vote_sum": int(entry.get("im:voteSum", {}).get("label", 0)),
        "vote_count": int(entry.get("im:voteCount", {}).get("label", 0)),
        "review_date": review_date,
        "source": "itunes_rss_us",
        "collected_at": datetime.utcnow().isoformat() + "Z",
    }


def fetch_reviews_from_rss(
    app_url_or_id: str,
    max_pages: int = MAX_PAGES,
    delay_sec: float = REQUEST_DELAY_SEC,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """
    Fetch reviews from U.S. App Store iTunes RSS API.

    Returns:
        (reviews, metadata)
    """
    app_id = extract_app_id(app_url_or_id) if app_url_or_id.startswith("http") else app_url_or_id
    all_reviews: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    pages_fetched = 0
    errors: list[str] = []

    for page in range(1, max_pages + 1):
        url = _rss_url(app_id, page)
        try:
            req = Request(url, headers={"User-Agent": USER_AGENT})
            with urlopen(req, timeout=20) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
            errors.append(f"page {page}: {exc}")
            break

        feed = payload.get("feed", {})
        entries = feed.get("entry", [])
        if not isinstance(entries, list):
            entries = [entries] if entries else []

        page_count = 0
        for entry in entries:
            parsed = _parse_entry(entry, app_id)
            if parsed and parsed["review_id"] not in seen_ids:
                seen_ids.add(parsed["review_id"])
                all_reviews.append(parsed)
                page_count += 1

        pages_fetched += 1
        if page_count == 0:
            break

        if page < max_pages:
            time.sleep(delay_sec)

    metadata = {
        "app_id": app_id,
        "source": "itunes_rss_us",
        "pages_fetched": pages_fetched,
        "total_reviews": len(all_reviews),
        "max_pages_requested": max_pages,
        "errors": errors,
        "note": (
            "Data from Apple iTunes RSS Customer Reviews (U.S. storefront). "
            "Each page returns up to ~50 reviews; max 10 pages (~500 reviews)."
        ),
    }
    return all_reviews, metadata


def load_cached_reviews(path=SAMPLE_REVIEWS_PATH) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Load offline sample/cached reviews for reviewers without network."""
    with open(path, encoding="utf-8") as f:
        payload = json.load(f)
    return payload["reviews"], payload["metadata"]


def save_reviews_cache(
    reviews: list[dict[str, Any]],
    metadata: dict[str, Any],
    path=SAMPLE_REVIEWS_PATH,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"reviews": reviews, "metadata": metadata}, f, ensure_ascii=False, indent=2)


def collect_reviews(
    app_url: str,
    use_cache_on_failure: bool = True,
    force_cache: bool = False,
) -> tuple[list[dict[str, Any]], dict[str, Any], str]:
    """
    Collect reviews live or from cache.

    Returns:
        (reviews, metadata, data_source_label)
    """
    if force_cache:
        reviews, metadata = load_cached_reviews()
        metadata = {**metadata, "loaded_from_cache": True}
        return reviews, metadata, "cache"

    try:
        reviews, metadata = fetch_reviews_from_rss(app_url)
        if reviews:
            return reviews, metadata, "live_rss"
    except Exception as exc:
        metadata = {"errors": [str(exc)]}
        if use_cache_on_failure and SAMPLE_REVIEWS_PATH.exists():
            reviews, cached_meta = load_cached_reviews()
            cached_meta = {
                **cached_meta,
                "fallback_reason": str(exc),
                "loaded_from_cache": True,
            }
            return reviews, cached_meta, "cache_fallback"
        raise

    if not reviews and use_cache_on_failure and SAMPLE_REVIEWS_PATH.exists():
        reviews, cached_meta = load_cached_reviews()
        cached_meta = {**cached_meta, "loaded_from_cache": True, "fallback_reason": "empty_rss"}
        return reviews, cached_meta, "cache_fallback"

    return reviews, metadata, "live_rss"
