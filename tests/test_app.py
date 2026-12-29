"""Smoke test: the dashboard renders without errors (uses sample data if no CSVs)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_app_runs():
    at = AppTest.from_file(APP, default_timeout=60).run()
    assert not at.exception
    assert at.title[0].value == "Cocoa Desk"
    assert len(at.metric) >= 5
