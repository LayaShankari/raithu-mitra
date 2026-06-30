"""
src/alerts/rule_engine.py
--------------------------
Fully offline, rule-based alert engine. No model calls — pure date/field
logic over the records already in SQLite. Designed to run instantly on
every app load.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Optional

# Tunable thresholds (days)
IRRIGATION_GAP_DAYS = 10
HARVEST_WINDOW_DAYS = 120  # typical days-to-harvest fallback if crop unknown
INACTIVITY_DAYS = 14

CROP_HARVEST_DAYS = {
    "cotton": 160,
    "paddy": 120,
    "rice": 120,
    "maize": 100,
    "groundnut": 110,
    "chilli": 150,
    "turmeric": 240,
    "soybean": 100,
}

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


@dataclass
class Alert:
    title: str
    message: str
    severity: str  # "high" | "medium" | "low"
    crop: Optional[str] = None


def _parse_date(value: str) -> Optional[date]:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    return None


def _days_since(d: date, today: date) -> int:
    return (today - d).days


def check_irrigation_gap(records: list[dict], today: date) -> list[Alert]:
    alerts = []
    by_crop: dict[str, list[date]] = {}
    for r in records:
        if r.get("record_type") != "irrigation":
            continue
        d = _parse_date(r.get("date", ""))
        if not d:
            continue
        crop = (r.get("crop") or "Unknown").strip()
        by_crop.setdefault(crop, []).append(d)

    for crop, dates in by_crop.items():
        last = max(dates)
        gap = _days_since(last, today)
        if gap >= IRRIGATION_GAP_DAYS:
            alerts.append(
                Alert(
                    title=f"Irrigation overdue — {crop}",
                    message=f"No irrigation logged for {crop} in the last {gap} days.",
                    severity="high" if gap >= IRRIGATION_GAP_DAYS * 1.5 else "medium",
                    crop=crop,
                )
            )
    return alerts


def check_harvest_window(records: list[dict], today: date) -> list[Alert]:
    alerts = []
    for r in records:
        if r.get("record_type") != "sowing":
            continue
        sow_date = _parse_date(r.get("date", ""))
        if not sow_date:
            continue
        crop = (r.get("crop") or "Unknown").strip()
        expected_days = CROP_HARVEST_DAYS.get(crop.lower(), HARVEST_WINDOW_DAYS)
        days_elapsed = _days_since(sow_date, today)
        days_remaining = expected_days - days_elapsed

        if -10 <= days_remaining <= 10:
            alerts.append(
                Alert(
                    title=f"Harvest window — {crop}",
                    message=f"{crop} sown on {sow_date} is expected to be ready around now "
                    f"({abs(days_remaining)} days {'remaining' if days_remaining >= 0 else 'overdue'}).",
                    severity="medium",
                    crop=crop,
                )
            )
    return alerts


def check_inactivity(records: list[dict], today: date) -> list[Alert]:
    dates = [d for r in records if (d := _parse_date(r.get("date", "")))]
    if not dates:
        return [
            Alert(
                title="No records yet",
                message="Start by adding a photo, bill, or voice note of your farm activity.",
                severity="low",
            )
        ]

    last_activity = max(dates)
    gap = _days_since(last_activity, today)
    if gap >= INACTIVITY_DAYS:
        return [
            Alert(
                title="No recent activity",
                message=f"No new records added in {gap} days. Keep your farm log up to date.",
                severity="medium",
            )
        ]
    return []


def generate_alerts(records: list[dict], today: Optional[date] = None) -> list[Alert]:
    """Run all rules and return alerts sorted by severity (high first)."""
    today = today or date.today()
    alerts: list[Alert] = []
    alerts += check_irrigation_gap(records, today)
    alerts += check_harvest_window(records, today)
    alerts += check_inactivity(records, today)
    alerts.sort(key=lambda a: SEVERITY_ORDER.get(a.severity, 3))
    return alerts
