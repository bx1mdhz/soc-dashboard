"""Tests for SOC Dashboard v1. Uses only the built-in demo seed data."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

import db as dbmod  # noqa: E402


@pytest.fixture
def seeded(tmp_path):
    db_path = tmp_path / "soc.db"
    n = dbmod.seed_demo(path=db_path)
    assert n > 0
    return db_path


def test_seed_is_idempotent(seeded):
    assert dbmod.seed_demo(path=seeded) == 0
    assert dbmod.get_summary(path=seeded)["assets"] == 8


def test_summary_counts(seeded):
    s = dbmod.get_summary(path=seeded)
    assert s["assets"] == 8
    assert s["users"] == 6
    assert s["users_no_mfa"] == 2
    assert s["vulns_open"] == 9
    assert s["vulns_high"] == 4
    assert s["patches_pending"] == 5
    assert s["patches_overdue"] == 2
    assert s["backups_failed"] == 1
    assert s["alerts_open"] == 8
    assert s["alerts_high"] == 4
    assert s["alerts_by_severity"]["HIGH"] == 4
    assert s["vulns_by_severity"]["HIGH"] == 4


def test_list_vulnerabilities_sorted_high_first(seeded):
    vulns = dbmod.list_vulnerabilities(path=seeded)
    assert len(vulns) == 9
    assert vulns[0]["severity"] == "HIGH"
    assert vulns[0]["asset_name"]  # joined asset name present


def test_list_patches_overdue_visible(seeded):
    patches = dbmod.list_patches(status="pending", path=seeded)
    assert len(patches) == 5
    assert all(p["status"] == "pending" for p in patches)


def test_patch_status_change(seeded):
    assert dbmod.set_patch_status(1, "applied", path=seeded) == 1
    assert dbmod.get_summary(path=seeded)["patches_pending"] == 4
    with pytest.raises(ValueError):
        dbmod.set_patch_status(1, "done", path=seeded)


def test_vuln_status_change(seeded):
    assert dbmod.set_vuln_status(1, "patched", path=seeded) == 1
    assert dbmod.get_summary(path=seeded)["vulns_open"] == 8
    with pytest.raises(ValueError):
        dbmod.set_vuln_status(1, "fixed", path=seeded)


def test_alert_status_change(seeded):
    assert dbmod.set_alert_status(1, "resolved", path=seeded) == 1
    assert dbmod.get_summary(path=seeded)["alerts_open"] == 7
    with pytest.raises(ValueError):
        dbmod.set_alert_status(1, "closed", path=seeded)


def test_import_mini_siem_json(seeded):
    alerts = [
        {"type": "brute_force", "severity": "HIGH",
         "title": "Possible brute force from 198.51.100.99",
         "detail": "5 failed logins", "source": "mini-siem",
         "ip": "198.51.100.99", "first_seen": "2026-12-07 10:15:02"},
        {"type": "usb_device", "severity": "MEDIUM",
         "title": "USB device connected", "detail": "DataTraveler",
         "source": "mini-siem", "first_seen": "2026-12-08 13:32:00"},
    ]
    assert dbmod.import_alerts(alerts, path=seeded) == 2
    # Re-importing the same alerts inserts nothing.
    assert dbmod.import_alerts(alerts, path=seeded) == 0
    assert dbmod.get_summary(path=seeded)["alerts_open"] == 10


def test_import_accepts_wrapped_json(seeded):
    import soc_tool
    data = {"alerts": [{"type": "failed_login", "severity": "LOW",
                        "title": "Failed login for user 'x'",
                        "first_seen": "2026-12-07 09:00:00"}]}
    assert dbmod.import_alerts(data["alerts"], path=seeded) == 1


def test_daily_summary_markdown(seeded):
    s = dbmod.get_summary(path=seeded)
    md = dbmod.render_daily_summary_markdown(
        s, dbmod.list_alerts(status=None, path=seeded),
        dbmod.list_vulnerabilities(status="open", path=seeded),
        dbmod.list_patches(status="pending", path=seeded),
        dbmod.list_backups(path=seeded))
    assert "# Daily SOC Summary" in md
    assert "SMBv1" in md
    assert "Elementor" in md
    assert "file-server-01" in md
    assert "Recommended actions today" in md


def test_flask_dashboard_and_summary(tmp_path, monkeypatch):
    import app as appmod
    db_path = tmp_path / "web.db"
    monkeypatch.setattr(dbmod, "DB_PATH", db_path)
    appmod.app.config["TESTING"] = True
    client = appmod.app.test_client()
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"SOC Dashboard" in resp.data
    assert b"SMBv1" in resp.data
    assert b"Atlas IT Services" in resp.data
    resp = client.get("/summary")
    assert resp.status_code == 200
    assert b"Daily SOC Summary" in resp.data
    resp = client.get("/summary.md")
    assert resp.status_code == 200
    assert b"Daily SOC Summary" in resp.data
    # Import via the web form.
    payload = json.dumps([{"type": "brute_force", "severity": "HIGH",
                           "title": "Web import test alert",
                           "first_seen": "2026-12-08 11:00:00"}])
    resp = client.post("/import", data={"alerts_json": payload})
    assert resp.status_code == 200
    assert b"Imported 1 new alerts" in resp.data
    # Invalid JSON is handled, not a 500.
    resp = client.post("/import", data={"alerts_json": "{not json"})
    assert resp.status_code == 200
    assert b"Invalid JSON" in resp.data


def test_cli_summary_and_report(tmp_path, monkeypatch, capsys):
    import soc_tool
    db_path = tmp_path / "cli.db"
    monkeypatch.setattr(dbmod, "DB_PATH", db_path)
    soc_tool.main(["summary"])
    out = capsys.readouterr().out
    assert "Daily summary" in out
    assert "Open alerts: 8" in out
    soc_tool.main(["report"])
    out = capsys.readouterr().out
    assert "# Daily SOC Summary" in out
