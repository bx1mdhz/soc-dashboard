#!/usr/bin/env python3
"""SOC Dashboard — command-line interface (defensive only, demo data)."""
import argparse
import json
import sys
from pathlib import Path

import db as dbmod


def cmd_seed(_args):
    n = dbmod.seed_demo()
    print(f"Seeded {n} demo rows." if n else "Already seeded — nothing to do.")


def cmd_summary(_args):
    dbmod.seed_demo()
    s = dbmod.get_summary()
    print(f"Daily summary — {s['company']} — {s['date']}")
    print(f"Assets: {s['assets']} | Users: {s['users']} "
          f"({s['users_no_mfa']} without MFA)")
    print(f"Open alerts: {s['alerts_open']} ({s['alerts_high']} HIGH, "
          f"{s['alerts_today']} today)")
    print(f"Open vulnerabilities: {s['vulns_open']} ({s['vulns_high']} HIGH)")
    print(f"Patches pending: {s['patches_pending']} "
          f"({s['patches_overdue']} overdue)")
    print(f"Failed backups: {s['backups_failed']}")


def cmd_import(args):
    data = json.loads(Path(args.file).read_text(encoding="utf-8"))
    alerts = data if isinstance(data, list) else data.get("alerts", [])
    n = dbmod.import_alerts(alerts)
    print(f"Imported {n} new alerts from {args.file}.")


def cmd_report(args):
    dbmod.seed_demo()
    s = dbmod.get_summary()
    md = dbmod.render_daily_summary_markdown(
        s, dbmod.list_alerts(status=None),
        dbmod.list_vulnerabilities(status="open"),
        dbmod.list_patches(status="pending"),
        dbmod.list_backups())
    if args.output:
        Path(args.output).write_text(md, encoding="utf-8")
        print(f"Report written to {args.output}")
    else:
        print(md)


def main(argv=None):
    parser = argparse.ArgumentParser(description="SOC Dashboard for one company")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("seed", help="Seed demo data (first run only)")
    p.set_defaults(func=cmd_seed)
    p = sub.add_parser("summary", help="Print the daily summary")
    p.set_defaults(func=cmd_summary)
    p = sub.add_parser("import", help="Import alerts from a mini-siem JSON file")
    p.add_argument("file")
    p.set_defaults(func=cmd_import)
    p = sub.add_parser("report", help="Markdown daily summary report")
    p.add_argument("--output")
    p.set_defaults(func=cmd_report)

    args = parser.parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
