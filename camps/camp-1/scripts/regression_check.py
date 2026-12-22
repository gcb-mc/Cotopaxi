"""Regression gate for the Camp 1 failure: inactive accounts must be flagged (Waypoints 3 to 5).

    uv run --locked python camps/camp-1/scripts/regression_check.py

Runs the 'inactive' scenario (Daniel M.) and the control scenario (Michelle C.) against the
deployed agent, checks each reply, and exits non-zero if the gate fails. Add it to CI as a
quality gate. Results are appended to outputs/regression_results.json for the dashboard.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from _common import ROOT, load_env
from invoke_agent import SCENARIOS, ask

CASES = [
    # name, scenario, predicate on the reply, human-readable rule
    ("inactive-notice", "inactive", lambda r: "inactive" in r.lower(),
     "Reply for an inactive account must mention that it is inactive"),
    ("active-balance", "balance", lambda r: "9,640" in r or "9640" in r,
     "Reply for an active account must state the balance"),
]


def main() -> None:
    load_env()
    results, failed = [], False
    for name, scenario, check, rule in CASES:
        reply = ask(SCENARIOS[scenario])
        ok = bool(check(reply))
        failed |= not ok
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {rule}\n        reply: {reply}")
        results.append({"case": name, "rule": rule, "passed": ok, "reply": reply})

    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    path = out / "regression_results.json"
    history = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    history.append({"run_at": datetime.now(timezone.utc).isoformat(), "results": results})
    path.write_text(json.dumps(history, indent=2), encoding="utf-8")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
