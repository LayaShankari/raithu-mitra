"""
src/reports/expense_report.py
-------------------------------
Crop-wise expense breakdown + PDF export. Pure offline (Plotly + PyMuPDF
for any PDF rendering needs, reportlab-free — we build a simple PDF
using PyMuPDF's drawing API since it's already a project dependency).
"""

from __future__ import annotations

import io
from collections import defaultdict
from datetime import date
from typing import Optional

import pandas as pd
import plotly.express as px

from src.theme import style_chart


def _to_dataframe(records: list[dict]) -> pd.DataFrame:
    expense_records = [r for r in records if str(r.get("record_type", "")).lower() == "expense"]
    if not expense_records:
        return pd.DataFrame(columns=["date", "crop", "item", "amount"])
    df = pd.DataFrame(expense_records)
    for col in ["date", "crop", "item", "amount", "expense"]:
        if col not in df.columns:
            df[col] = None
    df["amount"] = df["amount"].where(df["amount"].notna(), df["expense"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce").fillna(0.0)
    df["crop"] = df["crop"].fillna("Unknown")
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    return df[["date", "crop", "item", "amount"]]


def crop_wise_summary(records: list[dict]) -> pd.DataFrame:
    df = _to_dataframe(records)
    if df.empty:
        return df
    summary = df.groupby("crop", as_index=False)["amount"].sum().sort_values(
        "amount", ascending=False
    )
    summary.columns = ["Crop", "Total Spent (Rs)"]
    return summary


def expense_breakdown_chart(records: list[dict]):
    """Returns a Plotly figure: crop-wise expense breakdown (bar chart)."""
    summary = crop_wise_summary(records)
    if summary.empty:
        fig = px.bar(title="No expense records yet")
        return style_chart(fig)
    fig = px.bar(
        summary, x="Crop", y="Total Spent (Rs)",
        title="Crop-wise Expense Breakdown",
        color="Crop", text="Total Spent (Rs)",
    )
    fig.update_traces(texttemplate="₹%{text:,.0f}", textposition="outside")
    fig.update_layout(showlegend=False, yaxis_title="Amount (₹)")
    return style_chart(fig)


def expense_trend_chart(records: list[dict]):
    """Returns a Plotly figure: expenses over time."""
    df = _to_dataframe(records)
    if df.empty or df["date"].isna().all():
        fig = px.line(title="No expense records yet")
        return style_chart(fig)
    df = df.dropna(subset=["date"]).sort_values("date")
    daily = df.groupby([df["date"].dt.date, "crop"], as_index=False)["amount"].sum()
    daily.columns = ["date", "crop", "amount"]
    fig = px.line(daily, x="date", y="amount", color="crop", markers=True,
                  title="Expenses Over Time")
    fig.update_layout(yaxis_title="Amount (₹)", xaxis_title="Date")
    return style_chart(fig)


def total_expense(records: list[dict]) -> float:
    df = _to_dataframe(records)
    return float(df["amount"].sum()) if not df.empty else 0.0


def expense_items_table(records: list[dict]) -> pd.DataFrame:
    """Return one visible row per saved expense item for the Expense tab."""
    df = _to_dataframe(records)
    if df.empty:
        return pd.DataFrame(columns=["Date", "Crop", "Item", "Amount (Rs)"])

    df = df.sort_values("date", ascending=False)
    df["date"] = df["date"].dt.date.astype("string").fillna("")
    df["item"] = df["item"].fillna("Unknown item")
    table = df.rename(
        columns={
            "date": "Date",
            "crop": "Crop",
            "item": "Item",
            "amount": "Amount (Rs)",
        }
    )
    return table[["Date", "Crop", "Item", "Amount (Rs)"]]


def export_expense_pdf(records: list[dict], farmer_name: str = "Farmer") -> bytes:
    """Build a simple offline PDF expense report using PyMuPDF."""
    import fitz  # PyMuPDF

    summary = crop_wise_summary(records)
    df = _to_dataframe(records).dropna(subset=["date"]).sort_values("date")
    total = total_expense(records)

    doc = fitz.open()
    page = doc.new_page()
    y = 50
    page.insert_text((50, y), "Raithu Mitra — Expense Report", fontsize=18)
    y += 25
    page.insert_text((50, y), f"Farmer: {farmer_name}", fontsize=11)
    y += 18
    page.insert_text((50, y), f"Generated: {date.today().isoformat()}", fontsize=11)
    y += 30
    page.insert_text((50, y), f"Total Expense: Rs {total:,.2f}", fontsize=13)
    y += 30

    page.insert_text((50, y), "Crop-wise Summary", fontsize=14)
    y += 20
    for _, row in summary.iterrows():
        page.insert_text((60, y), f"{row['Crop']}: Rs {row['Total Spent (Rs)']:,.2f}", fontsize=11)
        y += 16
        if y > 750:
            page = doc.new_page()
            y = 50

    y += 20
    page.insert_text((50, y), "Detailed Records", fontsize=14)
    y += 20
    for _, row in df.iterrows():
        line = f"{row['date'].date()} | {row['crop']} | {row['item']} | Rs {row['amount']:,.2f}"
        page.insert_text((60, y), line, fontsize=10)
        y += 14
        if y > 750:
            page = doc.new_page()
            y = 50

    buf = io.BytesIO()
    doc.save(buf)
    doc.close()
    return buf.getvalue()
