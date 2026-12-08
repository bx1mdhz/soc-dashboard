# SOC Dashboard v1

One dashboard for one small company: alerts, assets, vulnerabilities,
patches pending, users (and MFA), and backups — all in SQLite, with a
daily summary view and a Markdown daily summary report. Charts are plain
HTML/CSS bars, so the dashboard works fully offline.

> ⚠️ **Legal warning — read this first.**
> Demo data only, for one fictional small company (Atlas IT Services,
> Agadir). Only monitor systems **you own** or have **written permission**
> to monitor. Defensive tool only — no exploit code, no attack features.

## What it shows

| Section | Content (demo data) |
|---|---|
| Alerts | 8 seeded alerts (brute force, new admin, USB, failed backup…) + imports from Mini SIEM |
| Assets | 8 assets: servers, workstations, laptops, printer, router |
| Vulnerabilities | 9 open (4 HIGH, incl. SMBv1 and Elementor XSS) |
| Patches pending | 5 (2 overdue) |
| Users | 6 users, 2 without MFA |
| Backups | 7 recent backups, 1 failed |

## Run it

```bash
cd soc-dashboard
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python app.py
# Open http://127.0.0.1:3131
```

Demo data is seeded automatically on first run. From the dashboard you can
resolve alerts, mark patches applied, mark vulnerabilities patched, filter
alerts by severity, and import Mini SIEM alerts by pasting their JSON.

## CLI

```bash
python soc_tool.py seed        # seed demo data (safe to re-run)
python soc_tool.py summary     # print the daily summary
python soc_tool.py report --output daily-summary.md
python soc_tool.py import alerts.json   # mini-siem style JSON list
```

## Files

| File | What it does |
|---|---|
| `app.py` | Flask web UI (dashboard, daily summary, import, status changes) |
| `soc_tool.py` | Command-line interface |
| `db.py` | SQLite schema + demo seed + queries + Markdown summary |
| `templates/`, `static/` | Web UI (offline-friendly CSS-bar charts) |
| `tests/test_soc.py` | Unit tests (pytest) |

## Test it

```bash
pip install pytest
pytest -q
```

## License

MIT — Mohamed Kadim, 2026. Defensive use only.

---

![Signature — KADIM Mohamed](static/signature.svg)

**BY: KADIM Mohamed**
