import re

import pandas as pd
import plotly.express as px


MAX_CHART_ROWS = 20
PERIOD_PATTERN = re.compile(r"^\d{4}-\d{2}(-\d{2})?$")


def _is_period_column(series):
    values = series.dropna().astype(str)
    return not values.empty and values.map(
        lambda value: bool(PERIOD_PATTERN.match(value))
    ).all()


def build_chart(frame):
    """Return a Plotly figure for simple two-column results, else None."""
    if not isinstance(frame, pd.DataFrame):
        return None

    if frame.shape[1] != 2 or not 2 <= len(frame) <= 200:
        return None

    label_name, value_name = frame.columns
    labels, values = frame[label_name], frame[value_name]

    if not pd.api.types.is_numeric_dtype(values):
        return None

    if pd.api.types.is_numeric_dtype(labels):
        return None

    if _is_period_column(labels):
        chart_data = frame.copy()
        chart_data[label_name] = chart_data[label_name].astype(str)
        chart_data = chart_data.sort_values(label_name)
        return px.line(chart_data, x=label_name, y=value_name, markers=True)

    if len(frame) > MAX_CHART_ROWS:
        return None

    return px.bar(frame, x=label_name, y=value_name)