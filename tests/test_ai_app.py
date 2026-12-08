from pathlib import Path
from unittest.mock import Mock

import pandas as pd
from streamlit.testing.v1 import AppTest

from src import insight_generator, query_executor, sql_generator


APP_PATH = Path(__file__).resolve().parents[1] / "ai_app.py"

QUESTION = "How many orders are in the database?"

SQL = "SELECT COUNT(*) AS order_count FROM orders"


def ready_proposal():
    return sql_generator.SQLProposal(
        status="ready",
        sql=SQL,
        explanation="Count orders across all statuses.",
        assumptions=["All order statuses are included."],
        limitations=["Synthetic data."],
    )


def execution_result():
    return {
        "sql": SQL,
        "data": pd.DataFrame({"order_count": [10]}),
        "truncated": False,
        "returned_rows": 1,
    }


def make_app(monkeypatch):
    generate = Mock(return_value=ready_proposal())
    execute = Mock(return_value=execution_result())
    summarize = Mock(
        return_value="The result contains 10 orders."
    )

    monkeypatch.setattr(
        sql_generator,
        "generate_sql_proposal",
        generate,
    )
    monkeypatch.setattr(
        query_executor,
        "execute_read_only_query",
        execute,
    )
    monkeypatch.setattr(
        insight_generator,
        "generate_insight",
        summarize,
    )

    app = AppTest.from_file(str(APP_PATH)).run()

    return app, generate, execute, summarize


def generate_proposal(app):
    app.text_area[0].input(QUESTION).run()
    app.button(key="generate_sql").click().run()


def execute_proposal(app):
    generate_proposal(app)
    app.button(key="execute_sql").click().run()


def test_generation_does_not_execute_sql(monkeypatch):
    app, generate, execute, summarize = make_app(monkeypatch)

    generate_proposal(app)

    assert not app.exception
    generate.assert_called_once_with(QUESTION)
    execute.assert_not_called()
    summarize.assert_not_called()
    assert app.session_state["ai_proposal"].sql == SQL


def test_execution_requires_approval(monkeypatch):
    app, _, execute, summarize = make_app(monkeypatch)

    execute_proposal(app)

    assert not app.exception
    execute.assert_called_once_with(SQL)
    summarize.assert_not_called()
    assert app.session_state["ai_result"]["returned_rows"] == 1


def test_summary_uses_stored_result(monkeypatch):
    app, _, execute, summarize = make_app(monkeypatch)

    execute_proposal(app)
    app.button(key="generate_summary").click().run()

    assert not app.exception
    execute.assert_called_once_with(SQL)
    summarize.assert_called_once()

    called_question, called_result = summarize.call_args.args
    assert called_question == QUESTION
    assert called_result["sql"] == SQL
    assert called_result["data"].iloc[0]["order_count"] == 10
    assert app.session_state["ai_summary"] is not None


def test_question_change_clears_workflow(monkeypatch):
    app, _, _, _ = make_app(monkeypatch)

    execute_proposal(app)
    app.text_area[0].input(
        "How many products are in the database?"
    ).run()

    assert not app.exception
    assert app.session_state["ai_proposal"] is None
    assert app.session_state["ai_result"] is None
    assert app.session_state["ai_summary"] is None


def test_summary_failure_preserves_result(monkeypatch):
    app, _, _, summarize = make_app(monkeypatch)

    summarize.side_effect = (
        insight_generator.InsightGenerationError(
            "Summary unavailable."
        )
    )

    execute_proposal(app)
    app.button(key="generate_summary").click().run()

    assert not app.exception
    assert app.session_state["ai_result"]["returned_rows"] == 1
    assert app.session_state["ai_summary"] is None
    assert len(app.error) == 1


def test_clarification_has_no_execution_button(monkeypatch):
    app, generate, execute, _ = make_app(monkeypatch)

    generate.return_value = sql_generator.SQLProposal(
        status="clarification_needed",
        sql=None,
        explanation="Which refund measure do you mean?",
        assumptions=[],
        limitations=["The refund measure is ambiguous."],
    )

    generate_proposal(app)

    assert not app.exception
    assert app.session_state["ai_proposal"].status == (
        "clarification_needed"
    )
    assert "execute_sql" not in [
        button.key for button in app.button
    ]
    execute.assert_not_called()
def test_empty_question_shows_validation_error(monkeypatch):
    app, generate, execute, summarize = make_app(monkeypatch)

    generate.side_effect = ValueError(
    "Enter a nonempty business question."
    )

    app.button(key="generate_sql").click().run()

    assert not app.exception
    assert len(app.error) == 1
    assert app.error[0].value == (
        "Enter a nonempty business question."
    )
    execute.assert_not_called()
    summarize.assert_not_called()

def test_unsupported_request_cannot_execute(monkeypatch):
    app, generate, execute, summarize = make_app(monkeypatch)

    generate.return_value = sql_generator.SQLProposal(
        status="unsupported",
        sql=None,
        explanation=(
            "Net business profit cannot be calculated because "
            "complete business expenses are unavailable."
        ),
        assumptions=[],
        limitations=["Complete business expenses are unavailable."],
    )

    generate_proposal(app)

    assert not app.exception
    assert app.session_state["ai_proposal"].status == "unsupported"
    assert "execute_sql" not in [
        button.key for button in app.button
    ]
    assert app.session_state["ai_result"] is None
    execute.assert_not_called()
    summarize.assert_not_called()


def test_empty_result_does_not_offer_summary(monkeypatch):
    app, _, execute, summarize = make_app(monkeypatch)

    result = execution_result()
    result["data"] = pd.DataFrame(
        {"order_count": pd.Series(dtype="int64")}
    )
    result["returned_rows"] = 0
    execute.return_value = result

    execute_proposal(app)

    assert not app.exception
    assert app.session_state["ai_result"]["data"].empty
    assert "generate_summary" not in [
        button.key for button in app.button
    ]
    summarize.assert_not_called()


def test_truncated_result_does_not_offer_summary(monkeypatch):
    app, _, execute, summarize = make_app(monkeypatch)

    result = execution_result()
    result["truncated"] = True
    execute.return_value = result

    execute_proposal(app)

    assert not app.exception
    assert app.session_state["ai_result"]["truncated"] is True
    assert "generate_summary" not in [
        button.key for button in app.button
    ]
    summarize.assert_not_called()


def test_all_missing_result_does_not_offer_summary(monkeypatch):
    app, _, execute, summarize = make_app(monkeypatch)

    result = execution_result()
    result["data"] = pd.DataFrame({"order_count": [None]})
    execute.return_value = result

    execute_proposal(app)

    assert not app.exception
    assert app.session_state["ai_result"]["data"].isna().all().all()
    assert "generate_summary" not in [
        button.key for button in app.button
    ]
    summarize.assert_not_called()


def test_execution_failure_leaves_no_result(monkeypatch):
    app, _, execute, summarize = make_app(monkeypatch)

    execute.side_effect = query_executor.QueryExecutionError(
        "Query stopped: instruction budget reached."
    )

    execute_proposal(app)

    assert not app.exception
    assert app.session_state["ai_result"] is None
    assert app.session_state["ai_summary"] is None
    assert "generate_summary" not in [
        button.key for button in app.button
    ]
    assert len(app.error) == 1
    assert "instruction budget reached" in app.error[0].value
    summarize.assert_not_called()


def test_proposal_service_failure_executes_nothing(monkeypatch):
    app, generate, execute, summarize = make_app(monkeypatch)

    generate.side_effect = RuntimeError(
        "Simulated proposal service failure."
    )

    generate_proposal(app)

    assert not app.exception
    assert app.session_state["ai_proposal"] is None
    assert app.session_state["ai_result"] is None
    assert app.session_state["ai_summary"] is None
    assert len(app.error) == 1
    assert "proposal service failed" in app.error[0].value.lower()
    execute.assert_not_called()
    summarize.assert_not_called()