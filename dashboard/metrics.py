"""Help desk metrics. Pure functions over a list of ticket dicts."""
from __future__ import annotations

import csv
from collections import Counter, OrderedDict
from datetime import datetime, timedelta

# Resolution targets in hours, by priority.
SLA_HOURS = {"P1": 4, "P2": 8, "P3": 24, "P4": 72}
AGE_BUCKETS = [("< 1 day", 24), ("1-3 days", 72), ("3-7 days", 168), ("7+ days", None)]
TIME_FMT = "%Y-%m-%d %H:%M"


def parse_time(value: str):
    value = (value or "").strip()
    return datetime.strptime(value, TIME_FMT) if value else None


def load_tickets(path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        tickets = list(csv.DictReader(f))
    for t in tickets:
        t["created"] = parse_time(t["created"])
        t["resolved"] = parse_time(t.get("resolved", ""))
    return tickets


def resolution_hours(ticket) -> float | None:
    if not ticket["resolved"]:
        return None
    return (ticket["resolved"] - ticket["created"]).total_seconds() / 3600


def sla_met(ticket, as_of: datetime) -> bool | None:
    """True/False for resolved tickets; for open ones, False once already past target, else None."""
    target = SLA_HOURS[ticket["priority"]]
    hours = resolution_hours(ticket)
    if hours is not None:
        return hours <= target
    open_hours = (as_of - ticket["created"]).total_seconds() / 3600
    return False if open_hours > target else None


def pct(part: int, whole: int) -> float:
    return round(100 * part / whole, 1) if whole else 0.0


def summary(tickets, as_of: datetime) -> dict:
    resolved = [t for t in tickets if t["resolved"]]
    hours = [resolution_hours(t) for t in resolved]
    judged = [r for r in (sla_met(t, as_of) for t in tickets) if r is not None]
    fcr = [t for t in resolved if t.get("first_contact_resolution", "").lower() == "yes"]
    return {
        "total": len(tickets),
        "open": len(tickets) - len(resolved),
        "resolved": len(resolved),
        "avg_resolution_hours": round(sum(hours) / len(hours), 1) if hours else 0.0,
        "median_resolution_hours": round(sorted(hours)[len(hours) // 2], 1) if hours else 0.0,
        "sla_met_pct": pct(sum(judged), len(judged)),
        "breaches": len(judged) - sum(judged),
        "first_contact_resolution_pct": pct(len(fcr), len(resolved)),
    }


def volume_by(tickets, field: str) -> OrderedDict:
    counts = Counter(t[field] for t in tickets)
    return OrderedDict(counts.most_common())


def sla_by_priority(tickets, as_of: datetime) -> OrderedDict:
    out = OrderedDict()
    for p in SLA_HOURS:
        judged = [r for r in (sla_met(t, as_of) for t in tickets if t["priority"] == p) if r is not None]
        out[p] = {"met_pct": pct(sum(judged), len(judged)), "judged": len(judged), "target_hours": SLA_HOURS[p]}
    return out


def backlog_by_age(tickets, as_of: datetime) -> OrderedDict:
    out = OrderedDict((label, 0) for label, _ in AGE_BUCKETS)
    for t in tickets:
        if t["resolved"]:
            continue
        age = (as_of - t["created"]).total_seconds() / 3600
        for label, limit in AGE_BUCKETS:
            if limit is None or age < limit:
                out[label] += 1
                break
    return out


def weekly_flow(tickets) -> OrderedDict:
    """Tickets created and resolved per week (weeks start Monday)."""
    def week(d: datetime) -> str:
        return (d - timedelta(days=d.weekday())).strftime("%Y-%m-%d")

    weeks = OrderedDict()
    created = Counter(week(t["created"]) for t in tickets)
    resolved = Counter(week(t["resolved"]) for t in tickets if t["resolved"])
    for w in sorted(set(created) | set(resolved)):
        weeks[w] = {"created": created[w], "resolved": resolved[w]}
    return weeks


def oldest_open(tickets, as_of: datetime, n: int = 5) -> list[dict]:
    rows = []
    for t in tickets:
        if t["resolved"]:
            continue
        age_h = (as_of - t["created"]).total_seconds() / 3600
        rows.append({**t, "age_hours": round(age_h, 1), "over_sla": age_h > SLA_HOURS[t["priority"]]})
    return sorted(rows, key=lambda r: -r["age_hours"])[:n]
