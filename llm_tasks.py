"""LLM helpers for structured JSON outputs."""

from __future__ import annotations

import json
import re
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from config import get_llm_config


def get_model() -> ChatOpenAI:
    cfg = get_llm_config()
    return ChatOpenAI(
        model=cfg["model"],
        api_key=cfg["api_key"],
        base_url=cfg["base_url"],
        temperature=0.2,
    )


def _extract_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
        if match:
            return json.loads(match.group(1))
        raise


def llm_json(system: str, user: str) -> Any:
    model = get_model()
    response = model.invoke(
        [SystemMessage(content=system), HumanMessage(content=user)]
    )
    content = response.content
    if isinstance(content, list):
        content = "".join(
            block.get("text", "") if isinstance(block, dict) else str(block)
            for block in content
        )
    return _extract_json(str(content))


def classify_reviews_batch(reviews: list[dict[str, Any]], batch_size: int = 15) -> list[dict[str, Any]]:
    from prompts import CLASSIFY_SYSTEM, CLASSIFY_USER

    results: list[dict[str, Any]] = []
    review_map = {r["review_id"]: r for r in reviews}

    for i in range(0, len(reviews), batch_size):
        batch = reviews[i : i + batch_size]
        payload = [
            {
                "review_id": r["review_id"],
                "rating": r["rating"],
                "title": r.get("title", ""),
                "body": r.get("body", ""),
            }
            for r in batch
        ]
        parsed = llm_json(
            CLASSIFY_SYSTEM,
            CLASSIFY_USER.format(reviews_json=json.dumps(payload, ensure_ascii=False)),
        )
        items = parsed if isinstance(parsed, list) else parsed.get("reviews", parsed.get("items", []))
        for item in items:
            rid = item.get("review_id")
            base = review_map.get(rid, {})
            results.append({**base, **item})

    # Fallback rule-based for any missed reviews
    classified_ids = {r["review_id"] for r in results}
    for r in reviews:
        if r["review_id"] not in classified_ids:
            results.append(_rule_classify(r))
    return results


def _rule_classify(review: dict[str, Any]) -> dict[str, Any]:
    text = review.get("full_text", "").lower()
    category = "other"
    if any(w in text for w in ("crash", "freeze", "bug", "error", "broken")):
        category = "bug"
    elif any(w in text for w in ("slow", "lag", "load", "battery")):
        category = "performance"
    elif any(w in text for w in ("subscription", "pay", "price", "ad", "premium")):
        category = "subscription"
    elif any(w in text for w in ("workout", "exercise", "plan", "routine")):
        category = "content"
    elif review.get("is_high_rating"):
        category = "praise"

    sentiment = "negative" if review.get("is_low_rating") else (
        "positive" if review.get("is_high_rating") else "neutral"
    )
    return {
        **review,
        "category": category,
        "sentiment": sentiment,
        "summary": review.get("title") or review.get("body", "")[:120],
        "key_issue": None,
    }


def analyze_issues(classified: list[dict[str, Any]]) -> list[dict[str, Any]]:
    from prompts import ANALYZE_SYSTEM, ANALYZE_USER

    # Focus on non-praise for product planning
    actionable = [r for r in classified if r.get("category") != "praise"]
    if not actionable:
        actionable = classified[:20]

    parsed = llm_json(
        ANALYZE_SYSTEM,
        ANALYZE_USER.format(
            classified_json=json.dumps(actionable[:80], ensure_ascii=False)
        ),
    )
    clusters = parsed if isinstance(parsed, list) else parsed.get("issue_clusters", parsed.get("clusters", []))
    return _ensure_issue_traceability(clusters, actionable)


def _ensure_issue_traceability(
    clusters: list[dict[str, Any]], classified: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    valid_ids = {r["review_id"] for r in classified}
    normalized = []
    for idx, cluster in enumerate(clusters, start=1):
        source_ids = [
            rid for rid in cluster.get("source_review_ids", []) if rid in valid_ids
        ]
        if not source_ids:
            # derive from sample quotes
            source_ids = [
                q.get("review_id")
                for q in cluster.get("sample_quotes", [])
                if q.get("review_id") in valid_ids
            ]
        cluster.setdefault("issue_id", f"ISSUE-{idx:03d}")
        cluster["source_review_ids"] = list(dict.fromkeys(source_ids))
        cluster["affected_review_count"] = len(cluster["source_review_ids"])
        normalized.append(cluster)
    return normalized


def generate_prd(issues: list[dict[str, Any]], app_name: str) -> dict[str, Any]:
    from prompts import PRD_SYSTEM, PRD_USER

    return llm_json(
        PRD_SYSTEM,
        PRD_USER.format(
            app_name=app_name,
            issues_json=json.dumps(issues, ensure_ascii=False),
        ),
    )


def generate_test_cases(prd: dict[str, Any]) -> list[dict[str, Any]]:
    from prompts import TESTCASE_SYSTEM, TESTCASE_USER

    parsed = llm_json(
        TESTCASE_SYSTEM,
        TESTCASE_USER.format(prd_json=json.dumps(prd, ensure_ascii=False)),
    )
    cases = parsed if isinstance(parsed, list) else parsed.get("test_cases", [])
    return _ensure_testcase_traceability(cases, prd)


def _ensure_testcase_traceability(
    cases: list[dict[str, Any]], prd: dict[str, Any]
) -> list[dict[str, Any]]:
    req_map = {r.get("req_id"): r for r in prd.get("requirements", [])}
    normalized = []
    for idx, case in enumerate(cases, start=1):
        case.setdefault("tc_id", f"TC-{idx:03d}")
        req_id = case.get("requirement_id")
        if req_id and req_id in req_map:
            req = req_map[req_id]
            if not case.get("source_review_ids"):
                case["source_review_ids"] = req.get("source_review_ids", [])
        normalized.append(case)
    return normalized
