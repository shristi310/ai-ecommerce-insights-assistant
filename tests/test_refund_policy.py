from unittest.mock import Mock

import pytest

from src import sql_generator


@pytest.mark.parametrize(
    "question",
    [
        "What is the total refund amount?",
        "Show refunds by month.",
        "What is the total REFUND_AMOUNT?",
        "Compare refund amounts in payments and returns.",
    ],
)
def test_unresolved_refund_source_requires_clarification(
    monkeypatch,
    question,
):
    schema = Mock()
    request = Mock()

    monkeypatch.setattr(
        sql_generator,
        "get_database_schema",
        schema,
    )
    monkeypatch.setattr(
        sql_generator,
        "_request_proposal",
        request,
    )

    proposal = sql_generator.generate_sql_proposal(question)

    assert proposal.status == "clarification_needed"
    assert proposal.sql is None
    assert "payments.refund_amount" in proposal.explanation
    assert "returns.refund_amount" in proposal.explanation

    schema.assert_not_called()
    request.assert_not_called()


@pytest.mark.parametrize(
    "question",
    [
        "What is the total payments.refund_amount?",
        "Sum refund_amount from the returns table.",
        "Which categories have the highest merchandise revenue?",
    ],
)
def test_guard_does_not_block_explicit_source_or_other_metrics(
    question,
):
    assert sql_generator._refund_clarification(question) is None