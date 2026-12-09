import logging

import streamlit as st

from src import insight_generator, query_executor, sql_generator
from src.sql_validator import SQLValidationError
from src.visualizer import build_chart

logger = logging.getLogger(__name__)


WORKFLOW_DEFAULTS = {
    "ai_proposal": None,
    "ai_proposal_question": None,
    "ai_result": None,
    "ai_summary": None,
    "ai_error": None,
}


def reset_workflow():
    """Invalidate artifacts when the question or proposal changes."""
    for key, value in WORKFLOW_DEFAULTS.items():
        st.session_state[key] = value


def initialize_state():
    for key, value in WORKFLOW_DEFAULTS.items():
        if key not in st.session_state:
            st.session_state[key] = value


def show_notes(label, values):
    if values:
        st.write(label)
        for value in values:
            st.text(f"- {value}")


def main():
    st.set_page_config(
        page_title="AI E-commerce Insights",
        layout="wide",
    )

    initialize_state()

    st.title("AI E-commerce Insights")
    st.caption("Synthetic data. Not actual company performance.")

    st.info(
        "Scope: full database, limited only by the generated SQL. "
        "Dashboard sidebar filters do not apply."
    )

    st.caption(
        "Generating a proposal sends your question and database schema "
        "to Gemini. Requesting a summary sends the question, SQL, "
        "scope, and returned result rows to Gemini. "
        "Do not enter secrets or personal information."
    )

    question = st.text_area(
        "Business question",
        key="ai_question",
        max_chars=sql_generator.MAX_QUESTION_LENGTH,
        height=100,
        placeholder=(
            "Which 5 product categories have the highest "
            "merchandise revenue for Delivered orders?"
        ),
        on_change=reset_workflow,
    )

    if st.button("Generate SQL proposal", key="generate_sql"):
        reset_workflow()

        try:
            with st.spinner("Generating a SQL proposal..."):
                proposal = sql_generator.generate_sql_proposal(
                    question
                )

            st.session_state["ai_proposal"] = proposal
            st.session_state["ai_proposal_question"] = question.strip()

        except ValueError as error:
                   st.session_state["ai_error"] = str(error)

        except sql_generator.SQLGenerationError:
            st.session_state["ai_error"] = (
                "Gemini did not return a usable SQL proposal. "
                "Try rephrasing the question."
            )
        except Exception:
            logger.exception("SQL proposal generation failed")

            st.session_state["ai_error"] = (
                "The proposal service failed. No query was executed. "
                "See the local Streamlit terminal for diagnostic details."
            )

    proposal = st.session_state["ai_proposal"]

    if proposal is not None:
        st.subheader("1. Review the proposal")

        st.text(proposal.explanation)
        show_notes("Assumptions", proposal.assumptions)
        show_notes("Limitations", proposal.limitations)

        if proposal.status == "clarification_needed":
            st.warning(
                "Clarification is required. Revise the question "
                "above and generate another proposal."
            )

        elif proposal.status == "unsupported":
            st.warning(
                "This request is unsupported. No query was executed."
            )

        elif proposal.status == "ready":
            st.caption(
                "This SQL is a proposal. It has not necessarily been "
                "executed or verified."
            )
            st.code(proposal.sql, language="sql")

            st.warning(
                "Review the metric, filters, joins, and assumptions. "
                "Clicking the button below approves this exact SQL "
                "for execution through the restricted executor."
            )

            if st.button(
                "Approve and execute SQL",
                key="execute_sql",
            ):
                st.session_state["ai_result"] = None
                st.session_state["ai_summary"] = None
                st.session_state["ai_error"] = None

                try:
                    with st.spinner("Executing the reviewed SQL..."):
                        result = (
                            query_executor.execute_read_only_query(
                                proposal.sql
                            )
                        )

                    st.session_state["ai_result"] = result

                except (
                    SQLValidationError,
                    query_executor.QueryExecutionError,
                ) as error:
                    st.session_state["ai_error"] = str(error)

                except FileNotFoundError:
                    st.session_state["ai_error"] = (
                        "The configured database was not found. "
                        "Check DATABASE_PATH."
                    )

                except Exception:
                    st.session_state["ai_error"] = (
                        "The query could not complete. "
                        "No new result is available."
                    )

    result = st.session_state["ai_result"]

    if result is not None:
        st.subheader("2. Inspect the query result")

        st.dataframe(
            result["data"],
            use_container_width=True,
            hide_index=True,
        )

        if not result["truncated"]:
            figure = build_chart(result["data"])

            if figure is not None:
                st.plotly_chart(figure, use_container_width=True)
                st.caption(
                    "Chart is generated from the result table above."
                )

        st.caption(
            f"Returned rows: {result['returned_rows']} | "
            f"Truncated: {result['truncated']}"
        )

        if result["truncated"]:
            st.warning(
                "The displayed rows are incomplete. Narrow the "
                "question or request an aggregate result. "
                "AI summarization is disabled for this result."
            )

        elif result["data"].empty:
            st.info(
                "No matching rows were returned. "
                "No AI summary is needed."
            )

        elif result["data"].isna().to_numpy().all():
            st.info(
                "Only missing or undefined values were returned. "
                "These must not be interpreted automatically as zero."
            )

        else:
            st.subheader("3. Request a result-grounded summary")

            st.caption(
                "This uses the stored result above. "
                "It does not rerun the SQL."
            )

            if st.button(
                "Generate AI summary",
                key="generate_summary",
            ):
                st.session_state["ai_summary"] = None
                st.session_state["ai_error"] = None

                try:
                    with st.spinner("Summarizing the result..."):
                        summary = insight_generator.generate_insight(
                            st.session_state[
                                "ai_proposal_question"
                            ],
                            result,
                        )

                    st.session_state["ai_summary"] = summary

                except (
                    insight_generator.InsightGenerationError,
                    ValueError,
                ):
                    st.session_state["ai_error"] = (
                        "The AI summary could not be generated. "
                        "The query result remains available. "
                        "Check Gemini configuration and connectivity."
                    )

                except Exception:
                    st.session_state["ai_error"] = (
                        "The summary service failed. "
                        "The query result remains available."
                    )

    if st.session_state["ai_error"]:
        st.error(st.session_state["ai_error"])

    if st.session_state["ai_summary"]:
        st.subheader("AI summary")
        st.text(st.session_state["ai_summary"])
        st.caption(
            "Check AI-generated statements against the result table."
        )


if __name__ == "__main__":
    main()