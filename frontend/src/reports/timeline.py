"""
src/reports/timeline.py
-------------------------
Farm activity timeline from sowing to harvest, built from all record
types (sowing, irrigation, expense, yield) for a given crop or season.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px

from src.theme import style_chart

ACTIVITY_COLORS = {
    "sowing": "#558B2F",
    "irrigation": "#0288D1",
    "expense": "#F57C00",
    "yield": "#6A1B9A",
}


def _timeline_dataframe(records: list[dict], crop: str | None = None) -> pd.DataFrame:
    if not records:
        return pd.DataFrame(columns=["date", "record_type", "crop", "label"])

    df = pd.DataFrame(records)
    for col in ["date", "record_type", "crop", "item", "notes"]:
        if col not in df.columns:
            df[col] = None

    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"])
    df["crop"] = df["crop"].fillna("Unknown")

    if crop and crop != "All crops":
        df = df[df["crop"] == crop]

    df["label"] = df.apply(
        lambda r: (
            f"{r['record_type'].title() if r['record_type'] else 'Event'}"
            f"{' — ' + str(r['item']) if r.get('item') else ''}"
        ),
        axis=1,
    )
    return df.sort_values("date")[["date", "record_type", "crop", "label"]]


def available_crops(records: list[dict]) -> list[str]:
    crops = sorted({str(r.get("crop")) for r in records if r.get("crop")})
    return ["All crops"] + crops


def timeline_table(records: list[dict], crop: str | None = None) -> pd.DataFrame:
    return _timeline_dataframe(records, crop)


def timeline_chart(records: list[dict], crop: str | None = None):
    df = _timeline_dataframe(records, crop)
    if df.empty:
        return style_chart(px.scatter(title="No timeline data yet"))

    fig = px.scatter(
        df,
        x="date",
        y="record_type",
        color="record_type",
        hover_data=["label", "crop"],
        color_discrete_map=ACTIVITY_COLORS,
        title=f"Farm Timeline{' — ' + crop if crop and crop != 'All crops' else ''}",
    )
    fig.update_traces(marker=dict(size=14, symbol="diamond"))
    fig.update_layout(yaxis_title="", xaxis_title="Date", showlegend=True)
    return style_chart(fig)
