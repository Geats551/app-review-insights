"""Streamlit UI for App Review Insights homework submission."""

from __future__ import annotations

import json
from typing import Any

import streamlit as st

from cleaner import clean_reviews
from collector import collect_reviews
from config import DEFAULT_APP_NAME, DEFAULT_APP_URL
from offline_analysis import run_offline_pipeline
from pipeline import run_pipeline

STAGES = [
    ("collect", "Collect"),
    ("clean", "Clean"),
    ("classify", "Classify"),
    ("analyze", "Analyze"),
    ("prd", "PRD"),
    ("testcases", "Test Cases"),
    ("done", "Done"),
]


def _stage_index(stage: str) -> int:
    for i, (key, _) in enumerate(STAGES):
        if key == stage:
            return i
    return 0


def _render_reviews_table(reviews: list[dict[str, Any]], title: str, limit: int = 80) -> None:
    st.subheader(title)
    if not reviews:
        st.info("No data.")
        return
    display = [
        {
            "review_id": r.get("review_id"),
            "rating": r.get("rating"),
            "date": r.get("review_date", ""),
            "title": (r.get("title") or "")[:80],
            "category": r.get("category", "-"),
            "sentiment": r.get("sentiment", "-"),
            "body": (r.get("body") or "")[:120],
        }
        for r in reviews[:limit]
    ]
    st.dataframe(display, use_container_width=True)
    st.caption(f"Showing {min(limit, len(reviews))} of {len(reviews)} rows.")


def _run_with_progress(
    app_url: str,
    app_name: str,
    use_cache: bool,
    demo_mode: bool,
) -> dict[str, Any]:
    progress = st.progress(0, text="1/6 Collecting reviews...")
    status = st.empty()
    interim = st.empty()

    # Stage 1 — collect
    reviews, meta, source = collect_reviews(
        app_url,
        use_cache_on_failure=True,
        force_cache=use_cache or demo_mode,
    )
    progress.progress(15, text=f"1/6 Collected {len(reviews)} reviews ({source})")
    status.info(f"Data source: {source} | storefront: U.S. iTunes RSS")
    with interim.container():
        st.write("**Interim — Raw reviews (preview)**")
        st.json(
            {
                "total": len(reviews),
                "metadata": meta,
                "sample": reviews[:2] if reviews else [],
            }
        )

    # Stage 2 — clean
    progress.progress(30, text="2/6 Cleaning & structuring...")
    cleaned = clean_reviews(reviews)
    progress.progress(40, text=f"2/6 Cleaned to {len(cleaned)} reviews")
    with interim.container():
        st.write(f"**Interim — Cleaned: {len(cleaned)} unique reviews**")

    if demo_mode:
        # Stage 3–6 offline rules (still grounded in real cached reviews)
        progress.progress(55, text="3–6/6 Offline analysis (rule-based, review-grounded)...")
        offline = run_offline_pipeline(cleaned, app_name)
        progress.progress(100, text="Done")
        return {
            "app_url": app_url,
            "app_name": app_name,
            "raw_reviews": reviews,
            "collection_metadata": meta,
            "data_source": source,
            "cleaned_reviews": cleaned,
            "classified_reviews": offline["classified_reviews"],
            "issue_clusters": offline["issue_clusters"],
            "prd": offline["prd"],
            "test_cases": offline["test_cases"],
            "current_stage": "done",
            "stage_logs": [
                {"stage": "collect", "detail": f"Collected {len(reviews)} via {source}", "count": len(reviews)},
                {"stage": "clean", "detail": f"Cleaned {len(cleaned)}", "count": len(cleaned)},
                *offline["stage_logs"],
            ],
            "analysis_mode": offline.get("analysis_mode", "offline_rules"),
        }

    # Full LLM LangGraph pipeline
    progress.progress(50, text="3–6/6 Running LangGraph + LLM pipeline...")
    result = run_pipeline(app_url=app_url, app_name=app_name, use_cache=use_cache)
    progress.progress(100, text="Done")
    return result


def main() -> None:
    st.set_page_config(
        page_title="App Review Insights",
        page_icon="📱",
        layout="wide",
    )
    st.title("App Review Insights")
    st.caption(
        "LaienTech Homework — Real U.S. App Store reviews → classification → "
        "issue analysis → PRD → test cases, with full review traceability."
    )

    with st.sidebar:
        st.header("Settings")
        app_url = st.text_input("App Store URL", value=DEFAULT_APP_URL)
        app_name = st.text_input("App Name", value=DEFAULT_APP_NAME)
        use_cache = st.checkbox(
            "Use cached U.S. reviews (offline)",
            value=False,
            help="Skip live RSS; use data/sample_reviews.json "
            "(~497 real U.S. reviews already fetched).",
        )
        demo_mode = st.checkbox(
            "Demo mode (no LLM API key needed)",
            value=True,
            help="Uses real cached reviews + rule-based analysis. "
            "Every PRD/testcase still cites real review_ids.",
        )
        st.markdown("---")
        st.markdown("**Data source:** Apple iTunes RSS (U.S.)")
        st.markdown("**Not used:** HTML page scraping")
        st.markdown("**Agent:** LangGraph pipeline (+ offline rules)")
        st.markdown("---")
        st.markdown(
            "📌 Uncheck Demo mode + set `DASHSCOPE_API_KEY` "
            "to run the full LLM path."
        )

    if st.button("Start Analysis", type="primary", use_container_width=True):
        st.session_state["running"] = True
        st.session_state["result"] = None

    if st.session_state.get("running") and st.session_state.get("result") is None:
        try:
            result = _run_with_progress(app_url, app_name, use_cache, demo_mode)
            st.session_state["result"] = result
            st.success(
                f"Analysis finished · mode={result.get('analysis_mode', 'llm')} · "
                f"reviews={len(result.get('raw_reviews', []))}"
            )
        except Exception as exc:
            st.session_state["running"] = False
            st.error(f"Pipeline failed: {exc}")
            st.info(
                "Tip: enable **Demo mode** or **Use cached U.S. reviews** "
                "to preview without network/API."
            )
            return

    result = st.session_state.get("result")
    if not result:
        st.info(
            "Paste the App Store URL and click **Start Analysis**. "
            "Default Demo mode works offline with real cached U.S. reviews."
        )
        with st.expander("Homework checklist coverage"):
            st.markdown(
                """
                1. Collect reviews (iTunes RSS U.S.)  
                2. Clean & structure  
                3. Classify & analyze  
                4. Version plan + PRD  
                5. Multi-version split if needed  
                6. Test cases from PRD  
                7. Each test case tagged with source review_ids  
                8. Workflow progress in UI  
                9. Interim deliverables per stage  
                10. Final results in UI  
                """
            )
        return

    current = result.get("current_stage", "done")
    idx = _stage_index(current)
    st.progress((idx + 1) / len(STAGES), text=f"Stage: {STAGES[idx][1]}")

    cols = st.columns(len(STAGES))
    for i, (_, label) in enumerate(STAGES):
        if i <= idx:
            cols[i].success(label)
        else:
            cols[i].caption(label)

    meta = result.get("collection_metadata", {})
    st.markdown(
        f"**Data:** {result.get('data_source')} · "
        f"**Reviews:** {len(result.get('raw_reviews', []))} · "
        f"**Mode:** {result.get('analysis_mode', 'llm')} · "
        f"**Limitation note:** RSS ≤ ~500 most recent U.S. reviews"
    )
    if meta.get("limitations"):
        with st.expander("Data source & limitations"):
            st.json(meta)

    (
        tab_raw,
        tab_clean,
        tab_class,
        tab_issues,
        tab_prd,
        tab_tc,
        tab_trace,
        tab_log,
    ) = st.tabs(
        [
            "1. Raw",
            "2. Cleaned",
            "3. Classification",
            "4. Issues",
            "5. PRD",
            "6. Test Cases",
            "7. Traceability",
            "Logs",
        ]
    )

    with tab_raw:
        _render_reviews_table(result.get("raw_reviews", []), "Raw Review Data")

    with tab_clean:
        _render_reviews_table(result.get("cleaned_reviews", []), "Cleaned Reviews")

    with tab_class:
        classified = result.get("classified_reviews", [])
        _render_reviews_table(classified, "Classification Results")
        if classified:
            categories: dict[str, int] = {}
            for r in classified:
                cat = r.get("category", "other")
                categories[cat] = categories.get(cat, 0) + 1
            st.bar_chart(categories)

    with tab_issues:
        issues = result.get("issue_clusters", [])
        st.subheader(f"Issue Clusters ({len(issues)})")
        for issue in issues:
            with st.expander(
                f"{issue.get('issue_id')} — {issue.get('title')} "
                f"[{issue.get('priority', 'P?')}] · "
                f"{issue.get('affected_review_count', 0)} reviews"
            ):
                st.write(issue.get("summary", ""))
                st.write("Source review_ids:", issue.get("source_review_ids", [])[:20])
                for quote in issue.get("sample_quotes", []):
                    st.markdown(
                        f"- `{quote.get('review_id')}`: _{quote.get('quote', '')}_"
                    )

    with tab_prd:
        prd = result.get("prd", {})
        st.subheader("Product Requirements Document")
        st.markdown(f"**Overview:** {prd.get('product_overview', '')}")
        if prd.get("data_limitations"):
            st.warning(prd["data_limitations"])
        st.markdown("### Goals")
        for goal in prd.get("goals", []):
            st.markdown(f"- {goal}")

        st.markdown("### Requirements")
        for req in prd.get("requirements", []):
            with st.expander(
                f"{req.get('req_id')} — {req.get('title')} [{req.get('priority')}]"
            ):
                st.write(req.get("description", ""))
                st.write("Acceptance criteria:", req.get("acceptance_criteria"))
                st.write(
                    "Source reviews (must be real):",
                    req.get("source_review_ids", [])[:20],
                )
                st.write("Linked issues:", req.get("linked_issue_ids", []))

        if prd.get("multi_version_plan"):
            st.markdown("### Multi-version Plan")
            for plan in prd["multi_version_plan"]:
                st.markdown(
                    f"**{plan.get('version')}** — {plan.get('theme')}: "
                    f"`{plan.get('requirement_ids')}`  \n"
                    f"{plan.get('rationale')}"
                )

        if prd.get("out_of_scope"):
            st.markdown("### Out of Scope")
            for item in prd["out_of_scope"]:
                st.markdown(f"- {item}")

    with tab_tc:
        cases = result.get("test_cases", [])
        st.subheader(f"Test Cases ({len(cases)})")
        for case in cases:
            with st.expander(f"{case.get('tc_id')} — {case.get('title')}"):
                st.write("Requirement:", case.get("requirement_id"))
                st.write("**Source reviews:**", case.get("source_review_ids", []))
                st.write("Preconditions:", case.get("preconditions"))
                st.write("Steps:")
                for step in case.get("steps", []):
                    st.markdown(f"1. {step}")
                st.write("Expected:", case.get("expected_result"))
                st.write("Verifies:", case.get("verifies_user_problem"))

    with tab_trace:
        st.subheader("Review → Issue → Requirement → Test Case")
        review_map = {
            str(r["review_id"]): r for r in result.get("classified_reviews", [])
        }
        # reverse index via requirements
        req_map = {
            r.get("req_id"): r for r in result.get("prd", {}).get("requirements", [])
        }
        for case in result.get("test_cases", []):
            req = req_map.get(case.get("requirement_id"), {})
            st.markdown(
                f"### {case.get('tc_id')} ← `{case.get('requirement_id')}` ← "
                f"`{', '.join(req.get('linked_issue_ids', []))}`"
            )
            for rid in case.get("source_review_ids", [])[:5]:
                rev = review_map.get(str(rid), {})
                st.markdown(
                    f"- Review `{rid}` (★{rev.get('rating', '?')}): "
                    f"**{rev.get('title', '')}** — "
                    f"{(rev.get('body') or '')[:140]}"
                )

    with tab_log:
        st.json(result.get("stage_logs", []))
        st.download_button(
            "Download full result JSON",
            data=json.dumps(result, ensure_ascii=False, indent=2),
            file_name="app_review_insights_result.json",
            mime="application/json",
        )


if __name__ == "__main__":
    main()
