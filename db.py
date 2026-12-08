#!/usr/bin/env python3
"""SQLite store + demo seed data for the SOC Dashboard.

One small company (demo): Atlas IT Services, Agadir. All data is fake demo
data so the dashboard works on first run with no real systems connected.
"""
import json
import sqlite3
from datetime import date, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "soc.db"

COMPANY_NAME = "Atlas IT Services — Agadir (DEMO)"

SCHEMA = """
CREATE TABLE IF NOT EXISTS alerts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT, severity TEXT, title TEXT, detail TEXT,
    source TEXT, ip TEXT, created_at TEXT,
    status TEXT DEFAULT 'open');
CREATE TABLE IF NOT EXISTS assets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, kind TEXT, os TEXT, owner TEXT, ip TEXT,
    criticality TEXT, last_seen TEXT);
CREATE TABLE IF NOT EXISTS vulnerabilities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER, title TEXT, severity TEXT, cve TEXT,
    status TEXT DEFAULT 'open', found_date TEXT);
CREATE TABLE IF NOT EXISTS patches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER, title TEXT, status TEXT DEFAULT 'pending',
    due_date TEXT);
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, role TEXT, mfa TEXT DEFAULT 'no', last_login TEXT);
CREATE TABLE IF NOT EXISTS backups (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id INTEGER, backup_date TEXT, status TEXT, size_gb REAL);
"""


def get_db(path=None):
    db_path = Path(path) if path else DB_PATH
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    conn.commit()
    return conn


def _today():
    return date.today().isoformat()


def seed_demo(path=None):
    """Insert demo data on first run. Returns number of rows inserted (0 if already seeded)."""
    conn = get_db(path)
    if conn.execute("SELECT COUNT(*) FROM assets").fetchone()[0]:
        conn.close()
        return 0
    today = date.today()
    d = lambda days: (today + timedelta(days=days)).isoformat()

    assets = [
        ("web-server-01", "server", "Ubuntu 22.04", "Kadim", "192.168.1.10", "high", d(0)),
        ("file-server-01", "server", "Ubuntu 22.04", "Kadim", "192.168.1.11", "high", d(0)),
        ("pos-01", "workstation", "Windows 11", "Salma", "192.168.1.20", "medium", d(0)),
        ("pos-02", "workstation", "Windows 11", "Youssef", "192.168.1.21", "medium", d(-1)),
        ("laptop-kadim", "laptop", "Kali Linux", "Kadim", "192.168.1.30", "medium", d(0)),
        ("laptop-salma", "laptop", "Windows 11", "Salma", "192.168.1.31", "low", d(-2)),
        ("printer-shop", "printer", "HP Firmware", "—", "192.168.1.40", "low", d(0)),
        ("router-main", "network", "RouterOS 7", "Kadim", "192.168.1.1", "high", d(0)),
    ]
    conn.executemany(
        "INSERT INTO assets (name, kind, os, owner, ip, criticality, last_seen)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)", assets)

    vulns = [
        (1, "WordPress Elementor stored XSS", "HIGH", "CVE-2026-109883", "open", d(-12)),
        (1, "WordPress version exposed", "MEDIUM", "—", "open", d(-12)),
        (1, "Missing security headers", "MEDIUM", "—", "open", d(-12)),
        (2, "SMBv1 still enabled", "HIGH", "—", "open", d(-20)),
        (2, "Outdated OpenSSL", "MEDIUM", "CVE-2025-12345", "open", d(-20)),
        (3, "Windows update 3 months behind", "HIGH", "—", "open", d(-30)),
        (4, "Adobe Reader outdated", "LOW", "—", "open", d(-5)),
        (5, "SSH password login allowed", "MEDIUM", "—", "open", d(-8)),
        (7, "Printer web admin uses default password", "HIGH", "—", "open", d(-15)),
        (8, "Router admin panel reachable from LAN only — ok", "LOW", "—", "patched", d(-40)),
    ]
    conn.executemany(
        "INSERT INTO vulnerabilities (asset_id, title, severity, cve, status, found_date)"
        " VALUES (?, ?, ?, ?, ?, ?)", vulns)

    patches = [
        (1, "Elementor 3.24.3 → 4.4.2", "pending", d(-2)),   # overdue
        (2, "Disable SMBv1", "pending", d(3)),
        (3, "Windows cumulative update KB5060001", "pending", d(-5)),  # overdue
        (5, "Switch SSH to key-only login", "pending", d(7)),
        (7, "Change printer admin password", "pending", d(1)),
        (1, "WordPress 6.7.12 → 6.8", "applied", d(-10)),
    ]
    conn.executemany(
        "INSERT INTO patches (asset_id, title, status, due_date)"
        " VALUES (?, ?, ?, ?)", patches)

    users = [
        ("Kadim Mohamed", "admin", "yes", d(0)),
        ("Salma Bennis", "cashier", "yes", d(0)),
        ("Youssef Idrissi", "cashier", "no", d(-1)),
        ("Omar El Fassi", "technician", "no", d(-3)),
        ("Sara Ait Ali", "accountant", "yes", d(-1)),
        ("Hassan Moumen", "manager", "yes", d(0)),
    ]
    conn.executemany(
        "INSERT INTO users (name, role, mfa, last_login) VALUES (?, ?, ?, ?)",
        users)

    backups = [
        (1, d(0), "ok", 12.4),
        (2, d(0), "ok", 48.1),
        (1, d(-1), "ok", 12.3),
        (2, d(-1), "failed", 0.0),
        (1, d(-2), "ok", 12.2),
        (2, d(-2), "ok", 47.9),
        (3, d(0), "ok", 8.7),
    ]
    conn.executemany(
        "INSERT INTO backups (asset_id, backup_date, status, size_gb)"
        " VALUES (?, ?, ?, ?)", backups)

    alerts = [
        ("brute_force", "HIGH", "Possible brute force from 203.0.113.45",
         "5 failed SSH logins in 10 minutes", "mini-siem", "203.0.113.45", d(0)),
        ("new_admin", "HIGH", "New admin user: 'backup_admin'",
         "User added to the sudo group", "mini-siem", None, d(0)),
        ("usb_device", "MEDIUM", "USB device connected",
         "USB device connected: DataTraveler 3.0", "mini-siem", None, d(-1)),
        ("failed_login", "LOW", "Failed login for user 'admin'",
         "Failed SSH login", "mini-siem", "198.51.100.23", d(-1)),
        ("patch_overdue", "MEDIUM", "Patch overdue: Elementor 3.24.3 → 4.4.2",
         "Due 2 days ago on web-server-01", "soc-dashboard", None, d(0)),
        ("backup_failed", "HIGH", "Backup failed on file-server-01",
         "Nightly backup failed, 0 GB written", "soc-dashboard", None, d(-1)),
        ("no_mfa", "MEDIUM", "User without MFA: Youssef Idrissi",
         "Cashier account has no multi-factor authentication", "soc-dashboard", None, d(-2)),
        ("vulnerability", "HIGH", "HIGH vulnerability open: SMBv1 still enabled",
         "file-server-01 exposes SMBv1", "soc-dashboard", None, d(-2)),
    ]
    conn.executemany(
        "INSERT INTO alerts (type, severity, title, detail, source, ip, created_at)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)", alerts)

    conn.commit()
    total = (len(assets) + len(vulns) + len(patches) + len(users)
             + len(backups) + len(alerts))
    conn.close()
    return total


def _rows(conn, query, params=()):
    cols = [d[0] for d in conn.execute(query, params).description]
    return [dict(zip(cols, r)) for r in conn.execute(query, params).fetchall()]


def get_summary(path=None):
    """Daily summary numbers for the dashboard."""
    conn = get_db(path)
    today = _today()
    s = {
        "company": COMPANY_NAME,
        "date": today,
        "assets": conn.execute("SELECT COUNT(*) FROM assets").fetchone()[0],
        "alerts_open": conn.execute(
            "SELECT COUNT(*) FROM alerts WHERE status='open'").fetchone()[0],
        "alerts_high": conn.execute(
            "SELECT COUNT(*) FROM alerts WHERE status='open' AND severity='HIGH'").fetchone()[0],
        "alerts_today": conn.execute(
            "SELECT COUNT(*) FROM alerts WHERE created_at=?", (today,)).fetchone()[0],
        "vulns_open": conn.execute(
            "SELECT COUNT(*) FROM vulnerabilities WHERE status='open'").fetchone()[0],
        "vulns_high": conn.execute(
            "SELECT COUNT(*) FROM vulnerabilities WHERE status='open' AND severity='HIGH'").fetchone()[0],
        "patches_pending": conn.execute(
            "SELECT COUNT(*) FROM patches WHERE status='pending'").fetchone()[0],
        "patches_overdue": conn.execute(
            "SELECT COUNT(*) FROM patches WHERE status='pending' AND due_date<?",
            (today,)).fetchone()[0],
        "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
        "users_no_mfa": conn.execute(
            "SELECT COUNT(*) FROM users WHERE mfa='no'").fetchone()[0],
        "backups_failed": conn.execute(
            "SELECT COUNT(*) FROM backups WHERE status='failed'").fetchone()[0],
        "alerts_by_severity": dict(conn.execute(
            "SELECT severity, COUNT(*) FROM alerts WHERE status='open' GROUP BY severity").fetchall()),
        "vulns_by_severity": dict(conn.execute(
            "SELECT severity, COUNT(*) FROM vulnerabilities WHERE status='open' GROUP BY severity").fetchall()),
    }
    conn.close()
    return s


def list_alerts(severity=None, status="open", path=None):
    conn = get_db(path)
    q = "SELECT * FROM alerts WHERE 1=1"
    params = []
    if severity:
        q += " AND severity=?"
        params.append(severity)
    if status:
        q += " AND status=?"
        params.append(status)
    q += " ORDER BY created_at DESC, id DESC"
    rows = _rows(conn, q, params)
    conn.close()
    return rows


def list_assets(path=None):
    conn = get_db(path)
    rows = _rows(conn, "SELECT * FROM assets ORDER BY criticality DESC, name")
    conn.close()
    return rows


def list_vulnerabilities(status="open", path=None):
    conn = get_db(path)
    q = ("SELECT v.*, a.name AS asset_name FROM vulnerabilities v"
         " LEFT JOIN assets a ON a.id = v.asset_id WHERE 1=1")
    params = []
    if status:
        q += " AND v.status=?"
        params.append(status)
    q += " ORDER BY CASE v.severity WHEN 'HIGH' THEN 1 WHEN 'MEDIUM' THEN 2 ELSE 3 END, v.found_date"
    rows = _rows(conn, q, params)
    conn.close()
    return rows


def list_patches(status=None, path=None):
    conn = get_db(path)
    q = ("SELECT p.*, a.name AS asset_name FROM patches p"
         " LEFT JOIN assets a ON a.id = p.asset_id WHERE 1=1")
    params = []
    if status:
        q += " AND p.status=?"
        params.append(status)
    q += " ORDER BY p.due_date"
    rows = _rows(conn, q, params)
    conn.close()
    return rows


def list_users(path=None):
    conn = get_db(path)
    rows = _rows(conn, "SELECT * FROM users ORDER BY name")
    conn.close()
    return rows


def list_backups(path=None, limit=10):
    conn = get_db(path)
    rows = _rows(conn,
                 "SELECT b.*, a.name AS asset_name FROM backups b"
                 " LEFT JOIN assets a ON a.id = b.asset_id"
                 " ORDER BY b.backup_date DESC, b.id DESC LIMIT ?", (limit,))
    conn.close()
    return rows


def import_alerts(alerts, path=None):
    """Import alerts in mini-siem JSON format (list of dicts with
    type/severity/title/detail/source/ip). Returns number inserted."""
    conn = get_db(path)
    n = 0
    for a in alerts:
        cur = conn.execute(
            "SELECT id FROM alerts WHERE type=? AND title=? AND created_at=?",
            (a.get("type"), a.get("title"),
             a.get("first_seen", _today())[:10]))
        if cur.fetchone():
            continue
        conn.execute(
            "INSERT INTO alerts (type, severity, title, detail, source, ip, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?, ?)",
            (a.get("type"), a.get("severity", "LOW"), a.get("title"),
             a.get("detail", ""), a.get("source", "import"),
             a.get("ip"), a.get("first_seen", _today())[:10]))
        n += 1
    conn.commit()
    conn.close()
    return n


def set_alert_status(alert_id, status, path=None):
    if status not in ("open", "investigating", "resolved"):
        raise ValueError(f"Unknown status: {status}")
    conn = get_db(path)
    cur = conn.execute("UPDATE alerts SET status=? WHERE id=?",
                       (status, alert_id))
    conn.commit()
    conn.close()
    return cur.rowcount


def set_patch_status(patch_id, status, path=None):
    if status not in ("pending", "applied"):
        raise ValueError(f"Unknown patch status: {status}")
    conn = get_db(path)
    cur = conn.execute("UPDATE patches SET status=? WHERE id=?",
                       (status, patch_id))
    conn.commit()
    conn.close()
    return cur.rowcount


def set_vuln_status(vuln_id, status, path=None):
    if status not in ("open", "patched"):
        raise ValueError(f"Unknown vulnerability status: {status}")
    conn = get_db(path)
    cur = conn.execute("UPDATE vulnerabilities SET status=? WHERE id=?",
                       (status, vuln_id))
    conn.commit()
    conn.close()
    return cur.rowcount


def render_daily_summary_markdown(summary, alerts, vulns, patches, backups):
    lines = [f"# Daily SOC Summary — {summary['company']}", "",
             f"- **Date:** {summary['date']}",
             f"- **Assets:** {summary['assets']}",
             f"- **Open alerts:** {summary['alerts_open']} "
             f"({summary['alerts_high']} HIGH, {summary['alerts_today']} today)",
             f"- **Open vulnerabilities:** {summary['vulns_open']} "
             f"({summary['vulns_high']} HIGH)",
             f"- **Patches pending:** {summary['patches_pending']} "
             f"({summary['patches_overdue']} overdue)",
             f"- **Users without MFA:** {summary['users_no_mfa']} / {summary['users']}",
             f"- **Failed backups:** {summary['backups_failed']}", "",
             "## Open HIGH alerts", ""]
    for a in alerts:
        if a["severity"] == "HIGH":
            lines.append(f"- {a['title']} ({a['created_at']})")
    if not any(a["severity"] == "HIGH" for a in alerts):
        lines.append("- None. Good day.")
    lines += ["", "## Open HIGH vulnerabilities", ""]
    for v in vulns:
        if v["severity"] == "HIGH":
            lines.append(f"- {v['title']} — {v.get('asset_name', '')} ({v['cve']})")
    lines += ["", "## Overdue patches", ""]
    for p in patches:
        if p["status"] == "pending" and p["due_date"] < summary["date"]:
            lines.append(f"- {p['title']} — {p.get('asset_name', '')} (due {p['due_date']})")
    lines += ["", "## Failed backups", ""]
    for b in backups:
        if b["status"] == "failed":
            lines.append(f"- {b.get('asset_name', '')} on {b['backup_date']}")
    if not any(b["status"] == "failed" for b in backups):
        lines.append("- None.")
    lines += ["", "## Recommended actions today", "",
              "1. Fix HIGH vulnerabilities and overdue patches first.",
              "2. Investigate every open HIGH alert.",
              "3. Re-run failed backups and check users without MFA."]
    return "\n".join(lines) + "\n"
