"""
tests/test_offline.py
-----------------------
Smoke test that verifies the frontend pipeline makes ZERO outbound
network connections. Run alongside the hackathon's `tcpdump`/Wi-Fi-off
demo as an automated guarantee.

We monkeypatch socket.socket.connect to raise, so any accidental network
call anywhere in the import/call chain fails the test loudly instead of
silently calling out.
"""

import socket
import sys
from pathlib import Path

import pytest

FRONTEND_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FRONTEND_ROOT))

from src.pipeline import run_audio_pipeline, run_image_pipeline  # noqa: E402
from src.alerts.rule_engine import generate_alerts  # noqa: E402
from src.reports.expense_report import expense_breakdown_chart  # noqa: E402


class NetworkAccessError(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    def _blocked_connect(*args, **kwargs):
        raise NetworkAccessError("Outbound network access attempted during offline test!")

    monkeypatch.setattr(socket.socket, "connect", _blocked_connect)
    yield


def test_image_pipeline_runs_fully_offline():
    result = run_image_pipeline("fake_offline_image.png")
    assert result.success is True


def test_audio_pipeline_runs_fully_offline():
    result = run_audio_pipeline("fake_offline_audio.wav", lang="te")
    assert result.success is True


def test_alerts_are_computed_offline():
    sample_records = [
        {"record_type": "sowing", "crop": "Cotton", "date": "2026-01-01"},
        {"record_type": "irrigation", "crop": "Cotton", "date": "2026-05-01"},
    ]
    alerts = generate_alerts(sample_records)
    assert isinstance(alerts, list)


def test_reports_render_offline():
    sample_records = [
        {
            "record_type": "expense",
            "crop": "Cotton",
            "item": "Urea",
            "amount": 700,
            "date": "2026-06-01",
        },
    ]
    fig = expense_breakdown_chart(sample_records)
    assert fig is not None
