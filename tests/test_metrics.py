import tempfile
import unittest
from datetime import datetime
from pathlib import Path

from dashboard import metrics as M
from dashboard.__main__ import build, main
from dashboard.render import render

T = lambda s: datetime.strptime(s, M.TIME_FMT)
AS_OF = T("2026-11-10 12:00")


def ticket(tid, created, resolved, priority="P3", category="Hardware", channel="Portal", fcr="No"):
    return {"ticket_id": tid, "created": T(created), "resolved": T(resolved) if resolved else None,
            "priority": priority, "category": category, "channel": channel,
            "first_contact_resolution": fcr, "summary": "test", "assigned_to": "Agent A"}


TICKETS = [
    ticket("1", "2026-11-09 09:00", "2026-11-09 11:00", "P1", fcr="Yes"),   # 2h, P1 met
    ticket("2", "2026-11-09 09:00", "2026-11-09 19:00", "P1"),              # 10h, P1 missed
    ticket("3", "2026-11-02 09:00", "2026-11-03 08:00", "P3", "Software"),  # 23h, met
    ticket("4", "2026-11-10 10:00", None, "P2"),                            # open 2h, still within 8h
    ticket("5", "2026-11-01 12:00", None, "P4", "Software"),                # open 9 days, missed
]


class MetricTests(unittest.TestCase):
    def test_sla_met(self):
        self.assertTrue(M.sla_met(TICKETS[0], AS_OF))
        self.assertFalse(M.sla_met(TICKETS[1], AS_OF))
        self.assertIsNone(M.sla_met(TICKETS[3], AS_OF))   # open, not yet late
        self.assertFalse(M.sla_met(TICKETS[4], AS_OF))   # open and already late

    def test_summary(self):
        s = M.summary(TICKETS, AS_OF)
        self.assertEqual((s["total"], s["open"], s["resolved"]), (5, 2, 3))
        self.assertEqual(s["breaches"], 2)
        self.assertEqual(s["sla_met_pct"], 50.0)     # 2 of 4 judged
        self.assertEqual(s["avg_resolution_hours"], 11.7)
        self.assertEqual(s["first_contact_resolution_pct"], 33.3)

    def test_backlog_and_oldest(self):
        self.assertEqual(list(M.backlog_by_age(TICKETS, AS_OF).values()), [1, 0, 0, 1])
        oldest = M.oldest_open(TICKETS, AS_OF)
        self.assertEqual([t["ticket_id"] for t in oldest], ["5", "4"])
        self.assertTrue(oldest[0]["over_sla"])

    def test_volume_and_weekly(self):
        self.assertEqual(M.volume_by(TICKETS, "category")["Hardware"], 3)
        weekly = M.weekly_flow(TICKETS)
        self.assertEqual(weekly["2026-11-09"], {"created": 3, "resolved": 2})

    def test_render_is_self_contained(self):
        html = render(build(TICKETS, AS_OF, "Test <Desk>"))
        self.assertIn("Test &lt;Desk&gt;", html)
        self.assertIn("<svg", html)
        self.assertNotIn("<script", html)

    def test_cli_on_sample(self):
        root = Path(__file__).resolve().parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "sub" / "d.html"
            self.assertEqual(main([str(root / "sample_data" / "tickets.csv"), "--out", str(out)]), 0)
            self.assertIn("SLA met by priority", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
