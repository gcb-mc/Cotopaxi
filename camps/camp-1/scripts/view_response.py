"""Print the full response saved by the last successful agent invocation."""

from __future__ import annotations

import argparse

from _common import ROOT


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    path = ROOT / "outputs" / "last_response.json"
    if not path.is_file():
        raise SystemExit("No saved response found. Run invoke_agent.py from Waypoint 1.2 first.")
    print(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
