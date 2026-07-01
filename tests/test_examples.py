"""Tests for example pipelines."""

from examples.translation_pipeline import build_translation_pipeline, simulate_agent_executor
from examples.code_review_pipeline import build_code_review_pipeline, simulate_review_executor
from examples.content_pipeline import build_content_pipeline, simulate_content_executor


def test_translation_pipeline():
    pipeline = build_translation_pipeline()
    issues = pipeline.validate()
    assert len(issues) == 0
    result = pipeline.run(simulate_agent_executor)
    assert result.status == "completed"
    assert result.completed_phases == 4


def test_code_review_pipeline():
    pipeline = build_code_review_pipeline()
    issues = pipeline.validate()
    assert len(issues) == 0
    result = pipeline.run(simulate_review_executor)
    assert result.status == "completed"


def test_content_pipeline():
    pipeline = build_content_pipeline()
    issues = pipeline.validate()
    assert len(issues) == 0
    result = pipeline.run(simulate_content_executor)
    assert result.status == "completed"
