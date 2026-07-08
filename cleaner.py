"""Clean and normalize raw App Store reviews."""

from __future__ import annotations

import re
from typing import Any


def _normalize_text(text: str) -> str:
    text = text or ""
    text = re.sub(r"\s+", " ", text).strip()
    return text


def clean_reviews(reviews: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate, normalize, and enrich review records."""
    seen: set[str] = set()
    cleaned: list[dict[str, Any]] = []

    for review in reviews:
        review_id = str(review.get("review_id", "")).strip()
        if not review_id or review_id in seen:
            continue

        body = _normalize_text(review.get("body", ""))
        title = _normalize_text(review.get("title", ""))
        if not body and not title:
            continue

        seen.add(review_id)
        rating = int(review.get("rating", 0) or 0)
        cleaned.append(
            {
                **review,
                "review_id": review_id,
                "title": title,
                "body": body,
                "rating": rating,
                "full_text": f"{title}. {body}".strip(". "),
                "is_low_rating": rating <= 2,
                "is_high_rating": rating >= 4,
                "word_count": len(body.split()) if body else 0,
            }
        )

    return cleaned
