"""Evaluate one saved synthetic Base Camp response."""

import argparse
import json
import os
import re

from azure.ai.evaluation import F1ScoreEvaluator, evaluate
from dotenv import load_dotenv

from agent import OUTPUT, ROOT
from view_local_trace import trace_id_arg

GROUND_TRUTH = "sunny 18"


def evaluate_run(payload):
    response = payload["response"]
    tool_ok = payload["tool_calls"] > 0
    answer_ok = bool(re.search(r"\bsunny\b", response, re.IGNORECASE) and re.search(r"\b18\b", response))
    result = F1ScoreEvaluator()(response=response, ground_truth=GROUND_TRUTH)
    return tool_ok, answer_ok, result["f1_score"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace_id", type=trace_id_arg)
    parser.add_argument("--publish", action="store_true", help="Request optional Foundry project result tracking.")
    args = parser.parse_args()
    try:
        payload = json.loads((OUTPUT / f"{args.trace_id}.json").read_text(encoding="utf-8"))
        if payload["trace_id"] != args.trace_id:
            raise ValueError("The file contains a different trace ID.")
        tool_ok, answer_ok, f1 = evaluate_run(payload)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise SystemExit(f"Cannot evaluate run: {exc}") from exc
    print(f"Tool used: {'PASS' if tool_ok else 'FAIL'}")
    print(f"Sunny and 18 in answer: {'PASS' if answer_ok else 'FAIL'}")
    print(f"Azure AI Evaluation SDK F1 score: {f1:.3f} (reference: {GROUND_TRUTH})")
    if args.publish:
        load_dotenv(ROOT / ".env", override=True)
        endpoint = os.environ.get("PROJECT_ENDPOINT")
        if not endpoint:
            raise SystemExit("PROJECT_ENDPOINT is required for publication; run Base Camp setup.")
        data_path = OUTPUT / f"{args.trace_id}-evaluation.jsonl"
        data_path.write_text(
            json.dumps({"response": payload["response"], "ground_truth": GROUND_TRUTH}) + "\n",
            encoding="utf-8",
        )
        result = evaluate(
            data=str(data_path),
            evaluators={"f1": F1ScoreEvaluator()},
            azure_ai_project=endpoint,
            evaluation_name="cotopaxi-base-camp",
            fail_on_evaluator_errors=True,
        )
        url = result.get("studio_url")
        if not url:
            raise SystemExit("The SDK did not return a project results URL; publication is not confirmed.")
        print(f"SDK project results URL: {url}")
    if not (tool_ok and answer_ok):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
