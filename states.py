"""Pipeline state definitions."""

from __future__ import annotations

from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import add_messages


StageName = Literal[
    "collect",
    "clean",
    "classify",
    "analyze",
    "prd",
    "testcases",
    "done",
]


class PipelineState(TypedDict, total=False):
    app_url: str
    app_name: str
    use_cache: bool

    current_stage: StageName
    stage_logs: list[dict[str, Any]]

    raw_reviews: list[dict[str, Any]]
    collection_metadata: dict[str, Any]
    data_source: str

    cleaned_reviews: list[dict[str, Any]]
    classified_reviews: list[dict[str, Any]]
    issue_clusters: list[dict[str, Any]]
    prd: dict[str, Any]
    test_cases: list[dict[str, Any]]

    error: str | None
    messages: Annotated[list, add_messages]
