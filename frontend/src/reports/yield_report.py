"""
src/reports/yield_report.py
------------------------------
Yield, income, and net profit summary per crop/season.
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px

from src.reports.expense_report import crop_wise_summary
from src.theme import style_chart


def _yield_dataframe(records: list[dict]) -> pd.DataFrame:
    yield_records = [r for r in records if str(r.get("record_type", "")).lower() == "yield"]
    if not yield_records:
        return pd.DataFrame(columns=["date", "crop", "quantity", "unit", "income"])
    df = pd.DataFrame(yield_records)
    for col in ["date", "crop", "quantity", "unit", "income", "amount", "total_income"]:
        if col not in df.columns:
            df[col] = None
    df["income"] = df["income"].where(df["income"].notna(), df["total_income"])
    df["income"] = df["income"].where(df["income"].notna(), df["amount"])
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(0.0)
    df["income"] = pd.to_numeric(df["income"], errors="coerce").fillna(0.0)
    df["crop"] = df["crop"].fillna("Unknown")
    return df[["date", "crop", "quantity", "unit", "income"]]


def yield_summary(records: list[dict]) -> pd.DataFrame:
    df = _yield_dataframe(records)
    if df.empty:
        return df
    summary = df.groupby("crop", as_index=False).agg(
        total_quantity=("quantity", "sum"),
        total_income=("income", "sum"),
    )
    return summary


def net_profit_summary(records: list[dict]) -> pd.DataFrame:
    """Income minus expense, per crop."""
    income_df = yield_summary(records)
    expense_df = crop_wise_summary(records)

    if income_df.empty and expense_df.empty:
        return pd.DataFrame(columns=["Crop", "Income (Rs)", "Expense (Rs)", "Net Profit (Rs)"])

    income_df = income_df.rename(columns={"crop": "Crop", "total_income": "Income (Rs)"})
    income_df = (
        income_df[["Crop", "Income (Rs)"]]
        if not income_df.empty
        else pd.DataFrame(columns=["Crop", "Income (Rs)"])
    )

    expense_df = (
        expense_df.rename(columns={"Total Spent (Rs)": "Expense (Rs)"})
        if not expense_df.empty
        else pd.DataFrame(columns=["Crop", "Expense (Rs)"])
    )

    merged = pd.merge(income_df, expense_df, on="Crop", how="outer").fillna(0.0)
    merged["Net Profit (Rs)"] = merged["Income (Rs)"] - merged["Expense (Rs)"]
    return merged.sort_values("Net Profit (Rs)", ascending=False)


def profit_chart(records: list[dict]):
    df = net_profit_summary(records)
    if df.empty:
        return style_chart(px.bar(title="No yield/expense data yet"))
    fig = px.bar(
        df.melt(id_vars="Crop", value_vars=["Income (Rs)", "Expense (Rs)", "Net Profit (Rs)"]),
        x="Crop",
        y="value",
        color="variable",
        barmode="group",
        title="Income vs Expense vs Net Profit (by crop)",
    )
    fig.update_layout(yaxis_title="Amount (₹)", legend_title="")
    return style_chart(fig)
