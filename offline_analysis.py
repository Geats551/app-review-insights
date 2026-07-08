"""Rule-based offline analysis grounded in real cached reviews (no LLM).

Used for Demo mode / API-unavailable path. Every issue and requirement
must cite real review_ids from sample_reviews.json.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from typing import Any


ISSUE_RULES: list[dict[str, Any]] = [
    {
        "issue_id": "ISSUE-001",
        "title": "Aggressive paywalls on previously free content",
        "category": "subscription",
        "priority": "P0",
        "severity": "high",
        "keywords": [
            "paywall",
            "paywalls",
            "previously",
            "used to be free",
            "restrict",
            "locked",
            "force you to purchase",
            "ask you to pay",
        ],
        "summary_template": (
            "Many long-term users report that previously free workouts/features "
            "are now locked behind subscriptions."
        ),
    },
    {
        "issue_id": "ISSUE-002",
        "title": "Billing after cancel / unexpected charges",
        "category": "subscription",
        "priority": "P0",
        "severity": "high",
        "keywords": [
            "cancelled",
            "canceled",
            "charged",
            "charges",
            "billing",
            "double",
            "refund",
            "bank",
            "free trial",
            "charged $",
        ],
        "summary_template": (
            "Users report unexpected charges after cancel or during free-trial "
            "signup, with weak in-app billing support."
        ),
    },
    {
        "issue_id": "ISSUE-003",
        "title": "Paid subscription access / restore / login failures",
        "category": "bug",
        "priority": "P0",
        "severity": "high",
        "keywords": [
            "cannot log",
            "logged out",
            "restore",
            "subscription not",
            "paid subscription",
            "cannot access",
            "login",
        ],
        "summary_template": (
            "Paying users cannot reliably restore purchases or log back into "
            "subscription benefits."
        ),
    },
    {
        "issue_id": "ISSUE-004",
        "title": "Intrusive upgrade popups block free workouts",
        "category": "ux",
        "priority": "P1",
        "severity": "medium",
        "keywords": [
            "pop up",
            "popup",
            "no continuation",
            "ads",
            "advertising the paid",
            "frustrating",
        ],
        "summary_template": (
            "Free-tier users hit upgrade popups with no continue path, blocking "
            "ad-supported workouts."
        ),
    },
    {
        "issue_id": "ISSUE-005",
        "title": "Offline / download feature broken for paid users",
        "category": "bug",
        "priority": "P1",
        "severity": "medium",
        "keywords": [
            "download",
            "downloaded",
            "offline",
            "cannot download",
            "downloads impossible",
        ],
        "summary_template": (
            "Even paid subscribers report inability to download workouts for offline use."
        ),
    },
]


def classify_review_rules(review: dict[str, Any]) -> dict[str, Any]:
    text = f"{review.get('title', '')} {review.get('body', '')}".lower()
    rating = int(review.get("rating", 0) or 0)

    category = "other"
    if any(k in text for k in ("paywall", "subscription", "charged", "trial", "expensive", "scam", "refund")):
        category = "subscription"
    elif any(k in text for k in ("crash", "bug", "error", "broken", "login", "restore", "download", "offline")):
        category = "bug"
    elif any(k in text for k in ("ad", "ads", "popup", "pop up", "ui", "navigation")):
        category = "ux"
    elif any(k in text for k in ("slow", "load", "lag", "battery")):
        category = "performance"
    elif any(k in text for k in ("beginner", "workout", "routine", "exercise", "plan")):
        category = "content" if rating <= 3 else "praise"
    elif rating >= 4:
        category = "praise"
    elif rating <= 2:
        category = "other"

    if rating >= 4:
        sentiment = "positive"
    elif rating <= 2:
        sentiment = "negative"
    else:
        sentiment = "neutral"

    return {
        **review,
        "category": category,
        "sentiment": sentiment,
        "summary": (review.get("title") or review.get("body", ""))[:160],
        "key_issue": category if category not in ("praise", "other") else None,
        "classification_method": "rule_based",
    }


def build_issue_clusters(classified: list[dict[str, Any]]) -> list[dict[str, Any]]:
    clusters: list[dict[str, Any]] = []
    for rule in ISSUE_RULES:
        matched: list[dict[str, Any]] = []
        for review in classified:
            if int(review.get("rating", 5)) > 3:
                continue
            text = f"{review.get('title', '')} {review.get('body', '')}".lower()
            if any(k in text for k in rule["keywords"]):
                matched.append(review)
        if not matched:
            continue
        quotes = []
        for r in matched[:3]:
            quotes.append(
                {
                    "review_id": r["review_id"],
                    "quote": (r.get("body") or r.get("title") or "")[:180],
                }
            )
        clusters.append(
            {
                "issue_id": rule["issue_id"],
                "title": rule["title"],
                "category": rule["category"],
                "priority": rule["priority"],
                "severity": rule["severity"],
                "affected_review_count": len(matched),
                "summary": rule["summary_template"]
                + f" Matched {len(matched)} low/mid-rating reviews in cache.",
                "sample_quotes": quotes,
                "source_review_ids": [r["review_id"] for r in matched],
            }
        )
    clusters.sort(key=lambda c: (0 if c["priority"] == "P0" else 1, -c["affected_review_count"]))
    return clusters


def build_prd(issues: list[dict[str, Any]], app_name: str) -> dict[str, Any]:
    requirements = []
    for i, issue in enumerate(issues, start=1):
        requirements.append(
            {
                "req_id": f"REQ-{i:03d}",
                "title": f"Address: {issue['title']}",
                "description": (
                    f"Ship a fix/improvement for '{issue['title']}'. "
                    f"Grounded in {issue['affected_review_count']} user reviews. "
                    f"{issue['summary']}"
                ),
                "priority": issue.get("priority", "P1"),
                "acceptance_criteria": [
                    f"Related complaint volume for this issue drops after release",
                    f"QA verifies the scenario described in sample quotes",
                    "No regression on paid unlock / restore purchase flows",
                ],
                "source_review_ids": issue.get("source_review_ids", [])[:20],
                "linked_issue_ids": [issue["issue_id"]],
            }
        )

    p0 = [r["req_id"] for r in requirements if r["priority"] == "P0"]
    p1 = [r["req_id"] for r in requirements if r["priority"] != "P0"]
    return {
        "product_overview": (
            f"Next release for {app_name} prioritizes subscription trust, "
            "billing clarity, and restoring reliability for paying users — "
            "the dominant themes in recent U.S. App Store reviews."
        ),
        "goals": [
            "Restore trust around paywalls and freemium boundaries",
            "Eliminate unexpected charges after cancel / trial misuse perceptions",
            "Make paid entitlements (login/restore/download) reliable",
            "Reduce blocking upgrade popups on free workouts",
        ],
        "requirements": requirements,
        "out_of_scope": [
            "Android parity",
            "Full redesign of workout content library",
            "Non-U.S. storefront localization (this analysis uses U.S. reviews only)",
        ],
        "multi_version_plan": [
            {
                "version": "vNext",
                "theme": "Trust & entitlements (P0)",
                "requirement_ids": p0,
                "rationale": "Highest volume / severity: paywalls, billing, restore.",
            },
            {
                "version": "vNext+1",
                "theme": "Free-tier UX & offline reliability",
                "requirement_ids": p1,
                "rationale": "Important but secondary after monetization trust issues.",
            },
        ],
        "data_limitations": (
            "Analysis uses iTunes RSS U.S. storefront reviews only "
            "(up to ~500 most recent). Historical reviews beyond RSS window "
            "are not included. Do not treat as complete App Store population."
        ),
    }


def build_test_cases(prd: dict[str, Any]) -> list[dict[str, Any]]:
    cases = []
    for i, req in enumerate(prd.get("requirements", []), start=1):
        rid = req["req_id"]
        source = req.get("source_review_ids", [])
        issue_title = req.get("title", "").replace("Address: ", "")
        cases.append(
            {
                "tc_id": f"TC-{i:03d}",
                "title": f"Verify fix for: {issue_title}",
                "requirement_id": rid,
                "source_review_ids": source[:10],
                "preconditions": "Fresh install on latest iOS; test account prepared",
                "steps": [
                    "Reproduce the scenario described in the linked source reviews",
                    "Apply the new build / feature flag",
                    "Repeat the same user flow",
                    "Confirm entitlement / billing / UX matches acceptance criteria",
                ],
                "expected_result": (
                    f"Requirement {rid} is satisfied; the original review pain point "
                    f"no longer occurs under the reproduced conditions."
                ),
                "verifies_user_problem": (
                    f"Validates whether '{issue_title}' reported by reviews "
                    f"{', '.join(source[:3])} has been resolved."
                ),
            }
        )
    return cases


def run_offline_pipeline(
    cleaned_reviews: list[dict[str, Any]],
    app_name: str,
) -> dict[str, Any]:
    classified = [classify_review_rules(r) for r in cleaned_reviews]
    issues = build_issue_clusters(classified)
    prd = build_prd(issues, app_name)
    test_cases = build_test_cases(prd)

    category_counts = Counter(r.get("category") for r in classified)
    stage_logs = [
        {
            "stage": "classify",
            "detail": f"Rule-based classification ({dict(category_counts)})",
            "count": len(classified),
        },
        {
            "stage": "analyze",
            "detail": f"Identified {len(issues)} issue clusters from keyword+rating evidence",
            "count": len(issues),
        },
        {
            "stage": "prd",
            "detail": f"Generated PRD with {len(prd.get('requirements', []))} requirements",
            "count": len(prd.get("requirements", [])),
        },
        {
            "stage": "testcases",
            "detail": f"Generated {len(test_cases)} traceable test cases",
            "count": len(test_cases),
        },
    ]
    return {
        "classified_reviews": classified,
        "issue_clusters": issues,
        "prd": prd,
        "test_cases": test_cases,
        "stage_logs": stage_logs,
        "analysis_mode": "offline_rules",
    }
