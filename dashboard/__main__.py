"""Command line: python -m dashboard TICKETS.csv --out dashboard.html [--as-of "YYYY-MM-DD HH:MM"]"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

from . import metrics as M
from .render import render


def build(tickets, as_of: datetime, title: str) -> dict:
    return {
        "title": title,
        "as_of": as_of.strftime(M.TIME_FMT),
        "summary": M.summary(tickets, as_of),
        "sla_by_priority": M.sla_by_priority(tickets, as_of),
        "by_category": M.volume_by(tickets, "category"),
        "by_channel": M.volume_by(tickets, "channel"),
        "backlog_age": M.backlog_by_age(tickets, as_of),
        "weekly": M.weekly_flow(tickets),
        "oldest_open": M.oldest_open(tickets, as_of),
    }


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="dashboard", description="Build an IT help desk SLA dashboard from a ticket CSV.")
    p.add_argument("tickets")
    p.add_argument("--out", default="dashboard.html")
    p.add_argument("--as-of", help='report time, "YYYY-MM-DD HH:MM" (default: latest timestamp in the data)')
    p.add_argument("--title", default="IT Help Desk SLA Dashboard")
    p.add_argument("--json", help="also write the metrics as JSON to this path")
    a = p.parse_args(argv)

    tickets = M.load_tickets(a.tickets)
    if a.as_of:
        as_of = M.parse_time(a.as_of)
    else:
        stamps = [t["created"] for t in tickets] + [t["resolved"] for t in tickets if t["resolved"]]
        as_of = max(stamps)
    m = build(tickets, as_of, a.title)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(render(m))
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in m.items() if k != "oldest_open"}, f, indent=2)
    s = m["summary"]
    print(f"{s['total']} tickets, {s['open']} open, SLA met {s['sla_met_pct']}%. Wrote {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
