import pandas as pd

from src.visualizer import build_chart


def test_category_totals_make_bar_chart():
    frame = pd.DataFrame(
        {"category": ["A", "B", "C"], "revenue": [30.0, 20.0, 10.0]}
    )
    assert build_chart(frame).data[0].type == "bar"


def test_monthly_values_make_line_chart():
    frame = pd.DataFrame(
        {"month": ["2025-02", "2025-01"], "orders": [5, 3]}
    )
    figure = build_chart(frame)
    assert figure.data[0].type == "scatter"
    assert list(figure.data[0].x) == ["2025-01", "2025-02"]


def test_single_value_has_no_chart():
    assert build_chart(pd.DataFrame({"total": [10.5]})) is None


def test_too_many_categories_has_no_chart():
    frame = pd.DataFrame(
        {"name": [f"n{i}" for i in range(25)], "value": range(25)}
    )
    assert build_chart(frame) is None


def test_non_numeric_value_has_no_chart():
    frame = pd.DataFrame({"a": ["x", "y"], "b": ["p", "q"]})
    assert build_chart(frame) is None


def test_non_dataframe_has_no_chart():
    assert build_chart(None) is None