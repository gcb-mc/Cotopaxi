"""Print raw Log Analytics trace records for a Base Camp invocation."""

from __future__ import annotations

import argparse
import json
import re
import sys

from _common import load_env
from build_dashboard import query


def operation_id(value: str) -> str:
    if not re.fullmatch(r"[0-9a-fA-F]{32}", value) or int(value, 16) == 0:
        raise argparse.ArgumentTypeError("operation ID must be a nonzero 32-digit hexadecimal trace ID")
    return value.lower()


def trace_query(trace_id: str | None) -> str:
    if trace_id:
        selection = f'let selected_operation = "{trace_id}";'
    else:
        selection = """
let selected_operation = toscalar(
    AppDependencies
    | where TimeGenerated > ago(1d) and Name == "tool.lookup_account"
    | where isnotempty(OperationId)
    | top 1 by TimeGenerated desc
    | project OperationId
);
"""
    return f"""
{selection}
union withsource=SourceTable AppRequests, AppDependencies
| where TimeGenerated > ago(1d) and OperationId == selected_operation
| order by TimeGenerated asc
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace-id", required=True, help="Log Analytics workspace ID")
    parser.add_argument("--operation-id", type=operation_id, help="Trace ID from the Foundry trace view")
    args = parser.parse_args()
    load_env()

    if not args.operation_id:
        print(
            "Showing the latest tool trace in this workspace; it may belong to another run. "
            "Use --operation-id to select a specific trace.",
            file=sys.stderr,
        )
    rows = query(args.workspace_id, trace_query(args.operation_id))
    if not rows:
        raise SystemExit(
            "No matching trace found in the last 24 hours. Wait for ingestion, check the workspace "
            "and trace ID, or confirm that the invocation called tool.lookup_account."
        )
    print(json.dumps(rows, indent=2, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()
