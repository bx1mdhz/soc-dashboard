#!/usr/bin/env python3
"""SOC Dashboard v1 — Flask web UI for one small company.

Defensive / legal only. Demo data for one fictional small company.
Import alerts from Mini SIEM (JSON) to keep the dashboard live.
"""
import json

from flask import Flask, redirect, render_template, request, url_for

import db as dbmod

app = Flask(__name__)
app.secret_key = "soc-dashboard-local-only-change-me"


@app.before_request
def _ensure_seed():
    dbmod.seed_demo()


@app.route("/", methods=["GET"])
def index():
    severity = request.args.get("severity") or None
    summary = dbmod.get_summary()
    return render_template(
        "index.html", summary=summary,
        alerts=dbmod.list_alerts(severity=severity),
        assets=dbmod.list_assets(),
        vulns=dbmod.list_vulnerabilities(),
        patches=dbmod.list_patches(status="pending"),
        users=dbmod.list_users(),
        backups=dbmod.list_backups(),
        severity=severity or "", message=None)


@app.route("/summary", methods=["GET"])
def summary_view():
    summary = dbmod.get_summary()
    return render_template(
        "summary.html", summary=summary,
        alerts=dbmod.list_alerts(status=None),
        vulns=dbmod.list_vulnerabilities(status="open"),
        patches=dbmod.list_patches(status="pending"),
        backups=dbmod.list_backups())


@app.route("/summary.md", methods=["GET"])
def summary_md():
    summary = dbmod.get_summary()
    md = dbmod.render_daily_summary_markdown(
        summary, dbmod.list_alerts(status=None),
        dbmod.list_vulnerabilities(status="open"),
        dbmod.list_patches(status="pending"),
        dbmod.list_backups())
    return md, 200, {
        "Content-Type": "text/markdown; charset=utf-8",
        "Content-Disposition": "attachment; filename=soc-daily-summary.md",
    }


@app.route("/import", methods=["POST"])
def import_alerts():
    text = request.form.get("alerts_json", "").strip()
    message = None
    if not text:
        message = "Paste mini-siem alerts JSON first."
    else:
        try:
            data = json.loads(text)
            alerts = data if isinstance(data, list) else data.get("alerts", [])
            n = dbmod.import_alerts(alerts)
            message = f"Imported {n} new alerts."
        except (ValueError, AttributeError) as exc:
            message = f"Invalid JSON: {exc}"
    summary = dbmod.get_summary()
    return render_template(
        "index.html", summary=summary, alerts=dbmod.list_alerts(),
        assets=dbmod.list_assets(), vulns=dbmod.list_vulnerabilities(),
        patches=dbmod.list_patches(status="pending"),
        users=dbmod.list_users(), backups=dbmod.list_backups(),
        severity="", message=message)


@app.route("/alert/<int:alert_id>/status", methods=["POST"])
def alert_status(alert_id):
    try:
        dbmod.set_alert_status(alert_id, request.form.get("status", "open"))
    except ValueError as exc:
        return str(exc), 400
    return redirect(url_for("index"))


@app.route("/patch/<int:patch_id>/status", methods=["POST"])
def patch_status(patch_id):
    try:
        dbmod.set_patch_status(patch_id, request.form.get("status", "pending"))
    except ValueError as exc:
        return str(exc), 400
    return redirect(url_for("index"))


@app.route("/vuln/<int:vuln_id>/status", methods=["POST"])
def vuln_status(vuln_id):
    try:
        dbmod.set_vuln_status(vuln_id, request.form.get("status", "open"))
    except ValueError as exc:
        return str(exc), 400
    return redirect(url_for("index"))


if __name__ == "__main__":
    print("SOC Dashboard v1 — http://127.0.0.1:3131")
    print("Defensive use only: demo data for one small company.")
    app.run(host="127.0.0.1", port=3131, debug=False)
