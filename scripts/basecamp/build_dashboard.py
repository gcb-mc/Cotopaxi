"""Pull recent agent spans from Log Analytics and write a local HTML dashboard (Waypoints 2 and 5).

    uv run --locked python scripts/basecamp/build_dashboard.py --workspace-id <log-analytics-workspace-guid>

Opens outputs/dashboard.html with one visual of the latest request (agent request -> model call ->
tool.lookup_account -> model call -> response) showing latency, tokens and the tool arguments and
result, then span counts and the regression results from regression_check.py. Treat span and
attribute names as a starting point: they can differ by SDK and service version, so adjust the KQL
and the attribute names below after inspecting your own traces.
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

TOOL_SPAN = "tool.lookup_account"

# Every span of the most recent request that called the tool, oldest first.
KQL_TRACE = f"""
let recent_operation = AppDependencies
| where TimeGenerated > ago(1d) and Name == "{TOOL_SPAN}"
| top 1 by TimeGenerated desc
| project OperationId;
union
  (AppRequests | project TimeGenerated, OperationId, Kind="request", Name, DurationMs, Properties),
  (AppDependencies | project TimeGenerated, OperationId, Kind="dependency", Name, DurationMs, Properties)
| where OperationId in (recent_operation)
| order by TimeGenerated asc
| project TimeGenerated, Kind, Name, DurationMs, Properties
"""

# Attribute names differ by SDK version; the first one present wins.
INPUT_TOKENS = ("gen_ai.usage.input_tokens", "gen_ai.usage.prompt_tokens")
OUTPUT_TOKENS = ("gen_ai.usage.output_tokens", "gen_ai.usage.completion_tokens")


def query(workspace_id: str, kql: str) -> list[dict]:
    from azure.monitor.query import LogsQueryClient, LogsQueryStatus

    response = LogsQueryClient(credential()).query_workspace(workspace_id, kql, timespan=timedelta(days=1))
    if response.status != LogsQueryStatus.SUCCESS:
        raise SystemExit(f"Query failed or partial: {response.partial_error}")
    if not response.tables:
        return []
    table = response.tables[0]
    return [dict(zip(table.columns, row)) for row in table.rows]


def fetch(workspace_id: str) -> list[dict]:
    return query(workspace_id, KQL)


def _props(row: dict) -> dict:
    props = row.get("Properties") or {}
    if isinstance(props, str):
        try:
            props = json.loads(props)
        except ValueError:
            props = {}
    return props if isinstance(props, dict) else {}


def _first(props: dict, keys: tuple[str, ...]):
    return next((props[k] for k in keys if props.get(k) not in (None, "")), None)


def trace_steps(rows: list[dict]) -> list[dict]:
    """Turn the spans of one request into ordered steps: request, model and tool calls, response."""
    steps: list[dict] = []
    request_ms = None
    for row in rows:
        props = _props(row)
        name = str(row.get("Name", ""))
        duration = row.get("DurationMs")
        if row.get("Kind") == "request":
            request_ms = duration
            steps.append({"kind": "request", "title": "Agent request", "span": name, "ms": duration})
        elif name == TOOL_SPAN:
            steps.append({
                "kind": "tool", "title": "Tool", "span": name, "ms": duration,
                "arguments": props.get("tool.arguments"), "result": props.get("tool.result"),
                "found": props.get("tool.found"),
            })
        elif any(k.startswith("gen_ai.") for k in props) or any(w in name.lower() for w in ("chat", "responses")):
            steps.append({
                "kind": "model", "title": "Model call", "span": name, "ms": duration,
                "tokens_in": _first(props, INPUT_TOKENS), "tokens_out": _first(props, OUTPUT_TOKENS),
            })
    if steps:
        steps.append({"kind": "response", "title": "Response", "span": "returned to the user", "ms": request_ms})
    return steps


def _fmt_ms(value) -> str:
    return "n/a" if value is None else f"{float(value):,.0f} ms"


def render_trace(steps: list[dict]) -> str:
    if not steps:
        return "<p>No trace with a tool call yet. Run the agent from Waypoint 1 and wait a few minutes.</p>"
    longest = max((float(s["ms"]) for s in steps if s.get("ms") is not None and s["kind"] != "response"), default=0)
    cards = []
    for step in steps:
        ms = step.get("ms")
        width = 0 if not longest or ms is None or step["kind"] == "response" else max(4, round(100 * float(ms) / longest))
        lines = [f"<div class='lat'>Latency: <b>{_fmt_ms(ms)}</b></div>"]
        if step["kind"] != "response":
            lines.append(f"<div class='bar'><i style='width:{width}%'></i></div>")
        if step["kind"] == "model":
            lines.append(
                f"<div>Tokens in: <b>{html.escape(str(step.get('tokens_in') or 'n/a'))}</b>"
                f" / out: <b>{html.escape(str(step.get('tokens_out') or 'n/a'))}</b></div>"
            )
        if step["kind"] == "tool":
            lines.append(f"<div>Arguments: <code>{html.escape(str(step.get('arguments') or 'not recorded'))}</code></div>")
            lines.append(f"<div>Result: <code>{html.escape(str(step.get('result') or 'not recorded'))}</code></div>")
            lines.append(f"<div>tool.found: <b>{html.escape(str(step.get('found')))}</b></div>")
        cards.append(
            f"<div class='card {step['kind']}'><h3>{html.escape(step['title'])}</h3>"
            f"<div class='span'>{html.escape(step['span'])}</div>{''.join(lines)}</div>"
        )
    return "<div class='flow'>" + "<div class='arrow'>&rarr;</div>".join(cards) + "</div>"


def table(rows: list[dict], cols: list[str]) -> str:
    if not rows:
        return "<p>No data yet. Traces can take a few minutes to arrive.</p>"
    head = "".join(f"<th>{html.escape(c)}</th>" for c in cols)
    body = "".join(
        "<tr>" + "".join(f"<td>{html.escape(str(r.get(c, '')))}</td>" for c in cols) + "</tr>" for r in rows
    )
    return f"<table><tr>{head}</tr>{body}</table>"


STYLE = """body{font-family:sans-serif;margin:2rem}table{border-collapse:collapse}
td,th{border:1px solid #ccc;padding:.4rem .8rem;text-align:left}
.flow{display:flex;flex-wrap:wrap;align-items:stretch;gap:.5rem}
.arrow{align-self:center;font-size:1.5rem;color:#8a9696}
.card{border:1px solid #8a9696;border-radius:.5rem;padding:.6rem .9rem;min-width:11rem;max-width:18rem;background:#fff;overflow-wrap:anywhere}
.card h3{margin:0 0 .2rem}.span{font-family:monospace;font-size:.85rem;color:#555;margin-bottom:.4rem}
.card.tool{border:2px solid #9c3d20;background:#fff6e8}.card.model{background:#eef6f6}.card.response{background:#f3f3f3}
.bar{height:.5rem;background:#e5e5e5;border-radius:.25rem;margin:.2rem 0 .4rem}.bar i{display:block;height:100%;background:#163b3b;border-radius:.25rem}
code{font-size:.8rem}"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--workspace-id", required=True)
    args = parser.parse_args()
    load_env()

    spans = fetch(args.workspace_id)
    steps = trace_steps(query(args.workspace_id, KQL_TRACE))
    reg_path = ROOT / "outputs" / "regression_results.json"
    latest = []
    if reg_path.exists():
        history = json.loads(reg_path.read_text(encoding="utf-8"))
        latest = history[-1]["results"] if history else []
    reg_rows = [{"case": r["case"], "result": "PASS" if r["passed"] else "FAIL", "reply": r["reply"]} for r in latest]

    page = f"""<!doctype html><meta charset="utf-8"><title>Base Camp dashboard</title>
<style>{STYLE}</style>
<h1>Base Camp agent dashboard</h1>
<h2>Latest request: agent request &rarr; model call &rarr; tool &rarr; model call &rarr; response</h2>{render_trace(steps)}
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
