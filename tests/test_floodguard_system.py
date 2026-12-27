"""FloodGuard Ghana system tests (Part A).

Save as tests/test_floodguard_system.py and run from the project folder:
    python -m pytest tests/test_floodguard_system.py -v -s > test_results.log 2>&1
A temporary database is used; your real floodguard.db is not touched.
"""
import os
import sqlite3
import sys

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import alerts  # noqa: E402
import auth  # noqa: E402
import db_update  # noqa: E402
from risk import classify, risk_score  # noqa: E402


@pytest.fixture
def db(tmp_path, monkeypatch):
    connection = sqlite3.connect(tmp_path / "test.db")
    connection.row_factory = sqlite3.Row
    monkeypatch.setattr(db_update, "get_connection", lambda: connection)
    db_update.initialise_database()
    yield connection
    connection.close()


def test_tc01_worked_example_score():
    assert risk_score(80, 70, 60, 90) == pytest.approx(75.0)


def test_tc02_worked_example_category():
    assert classify(75.0) == "Critical"


@pytest.mark.parametrize("bad", [-1, 101, "high", None])
def test_tc08_invalid_indicator_rejected(bad):
    with pytest.raises((ValueError, TypeError)):
        risk_score(bad, 50, 50, 50)


def test_tc09_range_limits_and_thresholds():
    assert risk_score(0, 0, 0, 0) == pytest.approx(0)
    assert risk_score(100, 100, 100, 100) == pytest.approx(100)
    previous = None
    for score in range(101):  # prints where each category begins
        level = classify(score)
        if level != previous:
            print(f"\n{level} starts at {score}")
            previous = level


def test_tc07_register_then_login(db):
    auth.register_resident("resident1", "Test-Only-Pass-1", "Test Resident")
    user = auth.authenticate("resident1", "Test-Only-Pass-1")
    assert user is not None and user["role"] == "resident"
    assert user["password_hash"] != "Test-Only-Pass-1"


def test_tc05_wrong_password_rejected(db):
    auth.register_resident("resident2", "Test-Only-Pass-2", "Test Resident")
    assert auth.authenticate("resident2", "not-the-password") is None


@pytest.mark.parametrize("name,password", [("ab", "long-enough-1"), ("abc", "short")])
def test_tc14_weak_registration_rejected(db, name, password):
    with pytest.raises(ValueError):
        auth.register_resident(name, password, "Test Resident")


def test_tc13_injection_text_is_stored_as_data(db):
    assert auth.authenticate("admin' OR '1'='1", "x") is None
    text = "x'); DROP TABLE reports; --"
    report_id = db_update.save_report("Deduako", "Blocked drain", text)
    row = db.execute("SELECT description FROM reports WHERE id = ?", (report_id,)).fetchone()
    assert row["description"] == text


def test_tc11_alert_content():
    alert = alerts.build_alert_from_assessment(75.0, "Critical", "Deduako")
    assert alert["severity"] == "Critical" and "Deduako" in alert["message"]
    with pytest.raises(ValueError):
        alerts.build_alert_from_assessment(10, "Unknown", "Deduako")