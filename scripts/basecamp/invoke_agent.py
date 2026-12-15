"""Send a scenario to the deployed hosted agent and print the reply (Waypoints 1, 3 and 5).

    uv run --locked python scripts/basecamp/invoke_agent.py "User: Michelle C. What is my current balance?"
    uv run --locked python scripts/basecamp/invoke_agent.py --scenario inactive

Prints the reply and saves it to outputs/last_reply.json for the regression check.
"""

from __future__ import annotations

import argparse
import json

from _common import AGENT_NAME, ROOT, load_env, need, project_client

SCENARIOS = {
    "balance": "User: Michelle C. What is my current balance?",
    "inactive": "User: Daniel M. What is my current balance?",
}


def ask(prompt: str) -> str:
    client = project_client(allow_preview=True).get_openai_client(agent_name=AGENT_NAME)
    response = client.responses.create(model=need("MODEL_DEPLOYMENT_NAME"), input=prompt)
    return response.output_text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("prompt", nargs="?")
    parser.add_argument("--scenario", choices=SCENARIOS)
    args = parser.parse_args()
    prompt = args.prompt or SCENARIOS.get(args.scenario or "balance")

    load_env()
    reply = ask(prompt)
    print(f"Prompt: {prompt}\nReply:  {reply}")

    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "last_reply.json").write_text(json.dumps({"prompt": prompt, "reply": reply}, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
