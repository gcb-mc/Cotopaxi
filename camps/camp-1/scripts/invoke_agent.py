"""Send a scenario to the deployed hosted agent and print the reply (Waypoints 1, 3 and 5).

    uv run --locked python camps/camp-1/scripts/invoke_agent.py "User: Michelle C. What is my current balance?"
    uv run --locked python camps/camp-1/scripts/invoke_agent.py --scenario inactive

Prints the reply and saves it to outputs/last_reply.json, plus the full response
to outputs/last_response.json.
"""

from __future__ import annotations

import argparse
import json

from _common import AGENT_NAME, ROOT, load_env, need, project_client

SCENARIOS = {
    "balance": "User: Michelle C. What is my current balance?",
    "inactive": "User: Daniel M. What is my current balance?",
}


def invoke(prompt: str):
    client = project_client(allow_preview=True).get_openai_client(agent_name=AGENT_NAME)
    return client.responses.create(model=need("MODEL_DEPLOYMENT_NAME"), input=prompt)


def ask(prompt: str) -> str:
    return invoke(prompt).output_text


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("prompt", nargs="?")
    parser.add_argument("--scenario", choices=SCENARIOS)
    args = parser.parse_args()
    prompt = args.prompt or SCENARIOS.get(args.scenario or "balance")

    load_env()
    response = invoke(prompt)
    reply = response.output_text
    raw_response = response.model_dump_json(indent=2)
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "last_reply.json").write_text(json.dumps({"prompt": prompt, "reply": reply}, indent=2), encoding="utf-8")
    (out / "last_response.json").write_text(raw_response, encoding="utf-8")
    print(f"Prompt: {prompt}\nReply:  {reply}")


if __name__ == "__main__":
    main()
