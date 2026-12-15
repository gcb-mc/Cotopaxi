"""Pull recent agent spans from Log Analytics and write a local HTML dashboard (Waypoints 2 and 5).

    uv run --locked python scripts/basecamp/build_dashboard.py --workspace-id <log-analytics-workspace-guid>

Opens outputs/dashboard.html. Combines span counts and latency with the regression results
from regression_check.py. Treat span and column names as a starting point: they can differ by
SDK and service version, so adjust the KQL after inspecting your own traces.
"""

from __future__ import annotations

import argparse
import html
import json
import webbrowser
from datetime import timedelta

from _common import ROOT, credential, load_env

KQL = """
AppDependencies
| where TimeGenerated > ago(1d)
| summarize spans=count(), p50_ms=percentile(DurationMs, 50), p95_ms=percentile(DurationMs, 95) by Name
| order by spans desc
"""


def fetch(workspace_id: str) -> list[dict]:
    from azure.monitor.query import LogsQueryClient, LogsQueryStatus

    response = LogsQueryClient(credential()).query_workspace(workspace_id, KQL, timespan=timedelta(days=1))
    if response.status != LogsQueryStatus.SUCCESS:
        raise SystemExit(f"Query failed or partial: {response.partial_error}")
    table = response.tables[0]
    return [dict(zip(table.columns, row)) for row in table.rows]


def table(rows: list[dict], cols: list[str]) -> str:
    if not rows:
        return "<p>No data yet. Traces can take a few minutes to arrive.</p>"
    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(r.get(c, '')))}</td>" for c in cols) + "</tr>" for r in rows
    )
    return f"<table><tr>{head}</tr>{body}</table>"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--workspace-id", required=True)
    args = parser.parse_args()
    load_env()

    spans = fetch(args.workspace_id)
    reg_path = ROOT / "outputs" / "regression_results.json"
    latest = []
    if reg_path.exists():
        history = json.loads(reg_path.read_text(encoding="utf-8"))
        latest = history[-1]["results"] if history else []
    reg_rows = [{"case": r["case"], "result": "PASS" if r["passed"] else "FAIL", "reply": r["reply"]} for r in latest]

    page = f"""<!doctype html><meta charset="utf-8"><title>Base Camp dashboard</title>
<style>body{{font-family:sans-serif;margin:2rem}}table{{border-collapse:collapse}}
td,th{{border:1px solid #ccc;padding:.4rem .8rem;text-align:left}}</style>
<h1>Base Camp agent dashboard</h1>
<h2>Spans in the last 24 hours</h2>{table(spans, ["Name", "spans", "p50_ms", "p95_ms"])}
<h2>Latest regression run</h2>{table(reg_rows, ["case", "result", "reply"])}"""
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    path = out / "dashboard.html"
    path.write_text(page, encoding="utf-8")
    print(f"Wrote {path}")
    webbrowser.open(path.as_uri())


if __name__ == "__main__":
    main()
