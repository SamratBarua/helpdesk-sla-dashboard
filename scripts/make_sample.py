"""Generate fictional help desk tickets for the sample dashboard.

Run: python scripts/make_sample.py   (deterministic: same output every time)
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(7)
CATEGORIES = {
    "Password / Account Lockout": ["Locked out after password change", "Password expired, cannot sign in", "MFA prompt not arriving"],
    "Access Request": ["Need access to shared drive", "Request access to reporting tool", "Add user to distribution list"],
    "Hardware": ["Laptop will not power on", "Second monitor not detected", "Docking station not charging"],
    "Software": ["Spreadsheet app crashes on open", "Install PDF editor", "VPN client error 809"],
    "Network": ["Wi-Fi drops in conference room", "Slow connection on floor 3", "Cannot reach intranet site"],
    "Printing": ["Printer offline", "Scan to email not working", "Print jobs stuck in queue"],
}
WEIGHTS = [30, 22, 12, 18, 9, 9]
PRIORITY = [("P1", 3, 2.5), ("P2", 15, 6), ("P3", 52, 18), ("P4", 30, 50)]  # (name, weight, typical hours)
CHANNELS = ["Portal", "Email", "Phone", "Chat"]
AGENTS = ["Agent A", "Agent B", "Agent C", "Agent D"]
START, END = datetime(2026, 9, 7, 8, 0), datetime(2026, 11, 27, 17, 0)


def main():
    rows = []
    span = (END - START).total_seconds()
    for i in range(1, 421):
        created = START + timedelta(seconds=random.random() * span)
        created = created.replace(hour=random.randint(7, 17), second=0, microsecond=0)
        cat = random.choices(list(CATEGORIES), WEIGHTS)[0]
        pri, _, typical = random.choices(PRIORITY, [p[1] for p in PRIORITY])[0]
        channel = random.choices(CHANNELS, [45, 25, 18, 12])[0]
        # Quick fixes on a live channel are solved on first contact.
        fcr = channel in ("Phone", "Chat") and cat in ("Password / Account Lockout", "Access Request", "Printing") and random.random() < 0.7
        hours = random.uniform(0.1, 0.9) if fcr else random.lognormvariate(0, 0.7) * typical
        resolved = created + timedelta(hours=hours)
        is_open = resolved > END or random.random() < 0.04
        rows.append({
            "ticket_id": f"INC{100000 + i}",
            "created": created.strftime("%Y-%m-%d %H:%M"),
            "resolved": "" if is_open else resolved.strftime("%Y-%m-%d %H:%M"),
            "priority": pri,
            "category": cat,
            "channel": channel,
            "assigned_to": random.choice(AGENTS),
            "first_contact_resolution": "" if is_open else ("Yes" if fcr else "No"),
            "summary": random.choice(CATEGORIES[cat]),
        })
    rows.sort(key=lambda r: r["created"])
    out = Path(__file__).resolve().parent.parent / "sample_data" / "tickets.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"Wrote {len(rows)} tickets to {out}")


if __name__ == "__main__":
    main()
