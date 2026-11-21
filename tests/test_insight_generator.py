import json

import pandas as pd
import pytest

import src.insight_generator as insights


def make_result(frame, truncated=False):
    return {
        "sql": "SELECT category, revenue FROM example",
        "data": frame,
        "truncated": truncated,
        "returned_rows": len(frame),
    }


@pytest.fixture
def forbid_api(monkeypatch):
    def fail_if_called(payload):
        pytest.fail("An API request was not expected.")

    monkeypatch.setattr(
        insights,
        "_request_summary",
        fail_if_called,
    )


def test_empty_result_skips_api(forbid_api):
    result = make_result(
        pd.DataFrame(columns=["category", "revenue"])
    )

    answer = insights.generate_insight("Show revenue.", result)

    assert "no matching rows" in answer.lower()


def test_truncated_result_skips_api(forbid_api):
    result = make_result(
        pd.DataFrame({"revenue": [100.0]}),
        truncated=True,
    )

    answer = insights.generate_insight("Show revenue.", result)

    assert "incomplete" in answer.lower()


def test_all_null_result_skips_api(forbid_api):
    result = make_result(
        pd.DataFrame({"revenue": [None]})
    )

    answer = insights.generate_insight("Show revenue.", result)

    assert "undefined" in answer.lower()


def test_zero_is_not_treated_as_missing(monkeypatch):
    monkeypatch.setattr(
        insights,
        "_request_summary",
        lambda payload: "The returned revenue is zero.",
    )

    result = make_result(
        pd.DataFrame({"revenue": [0.0]})
    )

    answer = insights.generate_insight("Show revenue.", result)

    assert answer == "The returned revenue is zero."


def test_payload_contains_scope_and_actual_rows(monkeypatch):
    captured = {}

    def fake_summary(payload):
        captured.update(json.loads(payload))
        return "Category A has merchandise revenue of 100."

    monkeypatch.setattr(
        insights,
        "_request_summary",
        fake_summary,
    )

    frame = pd.DataFrame(
        {
            "product_category": ["A"],
            "total_merchandise_revenue": [100.0],
        }
    )
    original = frame.copy(deep=True)

    result = make_result(frame)
    answer = insights.generate_insight("Which category?", result)

    assert captured["returned_rows"] == 1
    assert captured["truncated"] is False
    assert "sidebar filters do not apply" in captured["scope"]
    assert captured["rows"][0]["total_merchandise_revenue"] == 100.0
    assert answer.startswith("Category A")
    pd.testing.assert_frame_equal(frame, original)


def test_oversized_payload_skips_api(monkeypatch, forbid_api):
    monkeypatch.setattr(
        insights,
        "MAX_SUMMARY_PAYLOAD_BYTES",
        100,
    )

    result = make_result(
        pd.DataFrame({"label": ["x" * 200]})
    )

    answer = insights.generate_insight("Show labels.", result)

    assert "too large" in answer.lower()


def test_summary_failure_preserves_result(monkeypatch):
    def unavailable(payload):
        raise insights.InsightGenerationError(
            "Summary service unavailable."
        )

    monkeypatch.setattr(
        insights,
        "_request_summary",
        unavailable,
    )

    result = make_result(
        pd.DataFrame({"revenue": [100.0]})
    )

    with pytest.raises(insights.InsightGenerationError):
        insights.generate_insight("Show revenue.", result)

    assert result["data"].iloc[0]["revenue"] == 100.0


def test_empty_question_is_rejected():
    result = make_result(
        pd.DataFrame({"revenue": [100.0]})
    )

    with pytest.raises(ValueError):
        insights.generate_insight(" ", result)