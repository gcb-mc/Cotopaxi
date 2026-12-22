"""Display a previously saved Base Camp trace without invoking the agent."""

import argparse
import json
import re

from agent import OUTPUT


def trace_id_arg(value):
    if not re.fullmatch(r"[0-9a-f]{32}", value) or int(value, 16) == 0:
        raise argparse.ArgumentTypeError("trace ID must be 32 lowercase hexadecimal characters")
    return value


def show_trace(payload):
    spans = payload["spans"]
    by_id = {span["span_id"]: span for span in spans}
    if len(by_id) != len(spans) or not spans:
        raise ValueError("Trace contains missing or duplicate spans.")
    children = {}
    for span in spans:
        parent = span["parent_id"]
        if parent is not None and parent not in by_id:
            raise ValueError("Trace contains a missing parent.")
        children.setdefault(parent, []).append(span)
    visited = set()

    def render(parent, depth):
        for span in sorted(children.get(parent, []), key=lambda s: s["start_ns"]):
            if span["span_id"] in visited:
                raise ValueError("Trace contains a cycle.")
            visited.add(span["span_id"])
            duration = (span["end_ns"] - span["start_ns"]) / 1e6
            print(f"{'  ' * depth}{span['name']}  {duration:.1f} ms  span={span['span_id']}")
            render(span["span_id"], depth + 1)

    print(f"Trace ID: {payload['trace_id']}")
    render(None, 0)
    if len(visited) != len(spans):
        raise ValueError("Trace has unreachable spans.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_id", type=trace_id_arg)
    args = parser.parse_args()
    try:
        payload = json.loads((OUTPUT / f"{args.trace_id}.json").read_text(encoding="utf-8"))
        if payload["trace_id"] != args.trace_id:
            raise ValueError("The file contains a different trace ID.")
        show_trace(payload)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"Cannot read local trace: {exc}") from exc


if __name__ == "__main__":
    main()
