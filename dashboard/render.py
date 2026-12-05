"""Render metrics into one self-contained HTML file with inline SVG charts (no JavaScript, no CDN)."""
from __future__ import annotations

from html import escape

PALETTE = ["#2f6b4f", "#3d7ea6", "#c27c2c", "#8a5a9e", "#b3261e", "#5b6474"]


def bar_chart(data: dict, width=460, bar_h=26, unit="", max_value=None, color=PALETTE[0]) -> str:
    label_w, gap = 150, 8
    height = len(data) * (bar_h + gap) + gap
    top = max_value or max(data.values(), default=1) or 1
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" width="100%">']
    for i, (label, value) in enumerate(data.items()):
        y = gap + i * (bar_h + gap)
        w = (width - label_w - 60) * (value / top)
        parts.append(f'<text x="{label_w - 8}" y="{y + bar_h * 0.68}" text-anchor="end" class="lbl">{escape(str(label))}</text>')
        parts.append(f'<rect x="{label_w}" y="{y}" width="{w:.1f}" height="{bar_h}" rx="4" fill="{color}"/>')
        parts.append(f'<text x="{label_w + w + 6:.1f}" y="{y + bar_h * 0.68}" class="val">{value:g}{unit}</text>')
    parts.append("</svg>")
    return "".join(parts)


def line_chart(series: dict[str, list[int]], labels: list[str], width=640, height=240) -> str:
    pad_l, pad_b, pad_t, pad_r = 36, 34, 14, 14
    top = max((v for s in series.values() for v in s), default=1) or 1
    n = max(len(labels) - 1, 1)
    x = lambda i: pad_l + i * (width - pad_l - pad_r) / n
    y = lambda v: pad_t + (height - pad_t - pad_b) * (1 - v / top)
    parts = [f'<svg viewBox="0 0 {width} {height}" role="img" width="100%">']
    for frac in (0, 0.5, 1):
        v = round(top * frac)
        parts.append(f'<line x1="{pad_l}" x2="{width - pad_r}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/>')
        parts.append(f'<text x="{pad_l - 6}" y="{y(v) + 4:.1f}" text-anchor="end" class="axis">{v}</text>')
    step = max(1, len(labels) // 6)
    for i, lab in enumerate(labels):
        if i % step == 0:
            parts.append(f'<text x="{x(i):.1f}" y="{height - 10}" text-anchor="middle" class="axis">{escape(lab[5:])}</text>')
    for (name, values), color in zip(series.items(), PALETTE[1:]):
        pts = " ".join(f"{x(i):.1f},{y(v):.1f}" for i, v in enumerate(values))
        parts.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="2.5"/>')
    parts.append("</svg>")
    legend = "".join(
        f'<span class="key"><i style="background:{c}"></i>{escape(name)}</span>'
        for name, c in zip(series, PALETTE[1:])
    )
    return "".join(parts) + f'<div class="legend">{legend}</div>'


CSS = """
:root{--bg:#f6f7f9;--panel:#fff;--text:#1d2330;--muted:#5b6474;--line:#e2e5ea;--accent:#2f6b4f;--bad:#b3261e}
*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--text)}
header{background:var(--accent);color:#fff;padding:20px 28px}header h1{margin:0;font-size:1.4rem}header p{margin:2px 0 0;opacity:.85}
main{max-width:1100px;margin:0 auto;padding:22px 20px 40px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px}
.kpi span{display:block;color:var(--muted);font-size:.85rem}.kpi b{font-size:1.6rem}
.grid2{display:grid;grid-template-columns:repeat(auto-fit,minmax(420px,1fr));gap:16px;margin-top:16px}
.panel{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:6px 18px 14px;margin-top:16px}
h2{font-size:1rem;margin:12px 0 6px}.note{color:var(--muted);font-size:.85rem;margin:0 0 6px}
svg text{font-size:12px;fill:var(--text)}svg .val{font-weight:600}svg .axis{fill:var(--muted);font-size:11px}svg .grid{stroke:var(--line)}
.legend{display:flex;gap:16px;font-size:.85rem;color:var(--muted)}.key i{display:inline-block;width:12px;height:3px;margin-right:6px;vertical-align:middle}
table{width:100%;border-collapse:collapse}th,td{text-align:left;padding:7px 10px;border-bottom:1px solid var(--line)}
th{font-size:.78rem;text-transform:uppercase;color:var(--muted)}.bad{color:var(--bad);font-weight:600}
footer{text-align:center;color:var(--muted);font-size:.85rem;padding-bottom:20px}
"""


def render(m: dict) -> str:
    s = m["summary"]
    kpis = [
        ("Tickets", s["total"]), ("Open now", s["open"]),
        ("SLA met", f'{s["sla_met_pct"]}%'), ("SLA breaches", s["breaches"]),
        ("Avg resolution", f'{s["avg_resolution_hours"]} h'), ("First-contact resolution", f'{s["first_contact_resolution_pct"]}%'),
    ]
    kpi_html = "".join(f'<div class="kpi"><span>{escape(k)}</span><b>{escape(str(v))}</b></div>' for k, v in kpis)
    sla = {f'{p} (target {d["target_hours"]}h)': d["met_pct"] for p, d in m["sla_by_priority"].items()}
    weeks = list(m["weekly"].keys())
    flow = line_chart(
        {"Created": [w["created"] for w in m["weekly"].values()], "Resolved": [w["resolved"] for w in m["weekly"].values()]},
        weeks,
    )
    rows = "".join(
        f'<tr><td>{escape(t["ticket_id"])}</td><td>{escape(t["priority"])}</td><td>{escape(t["category"])}</td>'
        f'<td>{escape(t["summary"])}</td><td class="{"bad" if t["over_sla"] else ""}">{t["age_hours"]} h</td></tr>'
        for t in m["oldest_open"]
    )
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(m["title"])}</title><style>{CSS}</style></head>
<body>
<header><h1>{escape(m["title"])}</h1><p>As of {escape(m["as_of"])} &middot; {s["total"]} tickets</p></header>
<main>
<section class="kpis">{kpi_html}</section>
<section class="panel"><h2>Weekly flow</h2><p class="note">When Created (blue) runs above Resolved (orange), the backlog is growing.</p>{flow}</section>
<div class="grid2">
<section class="panel"><h2>SLA met by priority</h2><p class="note">Share of tickets resolved within target. Open tickets already past target count as missed.</p>{bar_chart(sla, unit="%", max_value=100)}</section>
<section class="panel"><h2>Tickets by category</h2>{bar_chart(m["by_category"], color=PALETTE[1])}</section>
<section class="panel"><h2>Open backlog by age</h2>{bar_chart(m["backlog_age"], color=PALETTE[2])}</section>
<section class="panel"><h2>Tickets by channel</h2>{bar_chart(m["by_channel"], color=PALETTE[3])}</section>
</div>
<section class="panel"><h2>Oldest open tickets</h2>
<table><thead><tr><th>Ticket</th><th>Priority</th><th>Category</th><th>Summary</th><th>Age</th></tr></thead><tbody>{rows}</tbody></table></section>
</main>
<footer>Generated by helpdesk-sla-dashboard. Sample data is fictional.</footer>
</body></html>
"""
