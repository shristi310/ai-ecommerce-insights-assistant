import json

import pytest

import src.sql_generator as generator


def proposal_json(**changes):
    payload = {
        "status": "ready",
        "sql": "SELECT COUNT(*) AS order_count FROM orders",
        "explanation": "Count all orders across all statuses.",
        "assumptions": ["Full database; all order statuses."],
        "limitations": ["Synthetic dataset."],
    }

    payload.update(changes)
    return json.dumps(payload)


@pytest.fixture
def fake_schema(monkeypatch):
    monkeypatch.setattr(
        generator,
        "get_database_schema",
        lambda: {
            "orders": [
                {
                    "name": "order_id",
                    "type": "TEXT",
                    "primary_key_position": 1,
                }
            ]
        },
    )


def test_ready_proposal_is_parsed(monkeypatch, fake_schema):
    monkeypatch.setattr(
        generator,
        "_request_proposal",
        lambda question, schema_text: proposal_json(),
    )

    result = generator.generate_sql_proposal("How many orders?")

    assert result.status == "ready"
    assert result.sql == (
        "SELECT COUNT(*) AS order_count FROM orders"
    )


def test_question_and_schema_are_forwarded(monkeypatch, fake_schema):
    captured = {}

    def fake_request(question, schema_text):
        captured["question"] = question
        captured["schema"] = schema_text
        return proposal_json()

    monkeypatch.setattr(
        generator,
        "_request_proposal",
        fake_request,
    )

    generator.generate_sql_proposal("  How many orders?  ")

    assert captured["question"] == "How many orders?"
    assert "orders(order_id TEXT PRIMARY KEY)" in captured["schema"]


def test_clarification_has_no_sql(monkeypatch, fake_schema):
    monkeypatch.setattr(
        generator,
        "_request_proposal",
        lambda question, schema_text: proposal_json(
            status="clarification_needed",
            sql=None,
            explanation="Payment refunds or return-record refunds?",
        ),
    )

    result = generator.generate_sql_proposal("What are total refunds?")

    assert result.status == "clarification_needed"
    assert result.sql is None


@pytest.mark.parametrize("question", ["", "   ", None, 123])
def test_invalid_question_is_rejected(question):
    with pytest.raises(ValueError):
        generator.generate_sql_proposal(question)


def test_long_question_is_rejected():
    with pytest.raises(ValueError):
        generator.generate_sql_proposal(
            "x" * (generator.MAX_QUESTION_LENGTH + 1)
        )


@pytest.mark.parametrize(
    "response",
    [
        "not JSON",
        proposal_json(status="unknown"),
        proposal_json(sql=None),
        proposal_json(explanation=" "),
        proposal_json(
            status="unsupported",
            sql="SELECT 1 AS value",
        ),
        proposal_json(extra_field="unexpected"),
    ],
)
def test_invalid_response_is_rejected(
    monkeypatch,
    fake_schema,
    response,
):
    monkeypatch.setattr(
        generator,
        "_request_proposal",
        lambda question, schema_text: response,
    )

    with pytest.raises(generator.SQLGenerationError):
        generator.generate_sql_proposal("How many orders?")