"""Prompt templates for review analysis pipeline."""

CLASSIFY_SYSTEM = """You are a senior mobile product analyst.
Classify each App Store review into exactly ONE primary category:
- bug: crashes, errors, broken features
- performance: lag, slow load, battery drain
- ux: confusing UI, navigation, onboarding
- content: workout quality, variety, difficulty
- subscription: pricing, paywall, billing, ads
- feature_request: explicit new feature asks
- praise: mostly positive feedback
- other: does not fit above

Also assign sentiment: positive, neutral, negative.
Return strict JSON only."""

CLASSIFY_USER = """Classify these reviews. For each item return:
review_id, category, sentiment, summary (one sentence), key_issue (short phrase or null)

Reviews:
{reviews_json}
"""

ANALYZE_SYSTEM = """You are a product manager analyzing App Store reviews for a fitness app.
Group reviews into concrete user problems with evidence.
Prioritize by impact (frequency x severity).
Return strict JSON only."""

ANALYZE_USER = """Based on classified reviews, produce issue clusters.

Each cluster must include:
- issue_id (e.g. ISSUE-001)
- title
- category
- priority (P0/P1/P2)
- severity (high/medium/low)
- affected_review_count
- summary
- sample_quotes (array of {{review_id, quote}})
- source_review_ids (all related review ids)

Classified reviews:
{classified_json}
"""

PRD_SYSTEM = """You are writing a product requirements document grounded in user reviews.
Every requirement MUST cite source review IDs.
Avoid inventing problems not supported by reviews.
Return strict JSON only."""

PRD_USER = """Create a PRD for the next app version based on these issue clusters.

App: {app_name}
Target version: vNext

Output JSON with:
- product_overview
- goals (array)
- requirements (array of {{
    req_id, title, description, priority, acceptance_criteria,
    source_review_ids, linked_issue_ids
  }})
- out_of_scope (array)
- multi_version_plan (array of {{
    version, theme, requirement_ids, rationale
  }})

If scope is large, split into multi_version_plan (vNext, vNext+1).

Issue clusters:
{issues_json}
"""

TESTCASE_SYSTEM = """You are a QA lead writing test cases from a PRD.
Each test case MUST trace to requirement_id and source_review_ids.
Return strict JSON only."""

TESTCASE_USER = """Generate test cases for this PRD.

Each test case:
- tc_id (e.g. TC-001)
- title
- requirement_id
- source_review_ids
- preconditions
- steps (array)
- expected_result
- verifies_user_problem (one sentence linking back to review pain point)

PRD:
{prd_json}
"""
