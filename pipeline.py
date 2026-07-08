"""LangGraph pipeline orchestrating the full review analysis workflow."""

from __future__ import annotations

from typing import Any

from langgraph.graph import END, START, StateGraph

from cleaner import clean_reviews
from collector import collect_reviews, save_reviews_cache
from config import DEFAULT_APP_NAME, DEFAULT_APP_URL
from llm_tasks import (
    analyze_issues,
    classify_reviews_batch,
    generate_prd,
    generate_test_cases,
)
from states import PipelineState, StageName


def _log_stage(state: PipelineState, stage: StageName, detail: str, **extra: Any) -> dict[str, Any]:
    entry = {"stage": stage, "detail": detail, **extra}
    logs = list(state.get("stage_logs", []))
    logs.append(entry)
    return {"current_stage": stage, "stage_logs": logs}


def node_collect(state: PipelineState) -> dict[str, Any]:
    app_url = state.get("app_url") or DEFAULT_APP_URL
    use_cache = state.get("use_cache", False)
    reviews, metadata, source = collect_reviews(
        app_url,
        use_cache_on_failure=True,
        force_cache=use_cache,
    )
    if source.startswith("live") and reviews:
        save_reviews_cache(reviews, metadata)

    updates = _log_stage(
        state,
        "collect",
        f"Collected {len(reviews)} reviews via {source}",
        count=len(reviews),
        data_source=source,
    )
    updates.update(
        {
            "raw_reviews": reviews,
            "collection_metadata": metadata,
            "data_source": source,
        }
    )
    return updates


def node_clean(state: PipelineState) -> dict[str, Any]:
    cleaned = clean_reviews(state.get("raw_reviews", []))
    updates = _log_stage(
        state,
        "clean",
        f"Cleaned to {len(cleaned)} unique reviews",
        count=len(cleaned),
    )
    updates["cleaned_reviews"] = cleaned
    return updates


def node_classify(state: PipelineState) -> dict[str, Any]:
    cleaned = state.get("cleaned_reviews", [])
    classified = classify_reviews_batch(cleaned)
    updates = _log_stage(
        state,
        "classify",
        f"Classified {len(classified)} reviews",
        count=len(classified),
    )
    updates["classified_reviews"] = classified
    return updates


def node_analyze(state: PipelineState) -> dict[str, Any]:
    classified = state.get("classified_reviews", [])
    issues = analyze_issues(classified)
    updates = _log_stage(
        state,
        "analyze",
        f"Identified {len(issues)} issue clusters",
        count=len(issues),
    )
    updates["issue_clusters"] = issues
    return updates


def node_prd(state: PipelineState) -> dict[str, Any]:
    issues = state.get("issue_clusters", [])
    app_name = state.get("app_name") or DEFAULT_APP_NAME
    prd = generate_prd(issues, app_name)
    req_count = len(prd.get("requirements", []))
    updates = _log_stage(
        state,
        "prd",
        f"Generated PRD with {req_count} requirements",
        count=req_count,
    )
    updates["prd"] = prd
    return updates


def node_testcases(state: PipelineState) -> dict[str, Any]:
    prd = state.get("prd", {})
    cases = generate_test_cases(prd)
    updates = _log_stage(
        state,
        "testcases",
        f"Generated {len(cases)} test cases",
        count=len(cases),
    )
    updates["test_cases"] = cases
    updates["current_stage"] = "done"
    return updates


def build_pipeline():
    graph = StateGraph(PipelineState)
    graph.add_node("collect", node_collect)
    graph.add_node("clean", node_clean)
    graph.add_node("classify", node_classify)
    graph.add_node("analyze", node_analyze)
    graph.add_node("prd", node_prd)
    graph.add_node("testcases", node_testcases)

    graph.add_edge(START, "collect")
    graph.add_edge("collect", "clean")
    graph.add_edge("clean", "classify")
    graph.add_edge("classify", "analyze")
    graph.add_edge("analyze", "prd")
    graph.add_edge("prd", "testcases")
    graph.add_edge("testcases", END)
    return graph.compile()


def run_pipeline(
    app_url: str = DEFAULT_APP_URL,
    app_name: str = DEFAULT_APP_NAME,
    use_cache: bool = False,
) -> PipelineState:
    pipeline = build_pipeline()
    return pipeline.invoke(
        {
            "app_url": app_url,
            "app_name": app_name,
            "use_cache": use_cache,
            "stage_logs": [],
        }
    )
