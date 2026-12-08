"""Validate authored documentation fixtures, not a live agent or evaluator."""

import csv
import json
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / "docs" / "evidence"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_json(name):
    return json.loads((EVIDENCE / name).read_text(encoding="utf-8"))


def load_csv(name):
    with (EVIDENCE / name).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    require(rows and all(None not in row for row in rows), f"Malformed CSV: {name}")
    return rows


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def boolean(value):
    require(value in {"true", "false"}, f"Invalid boolean {value}")
    return value == "true"


def decision(states):
    return "fail" if "fail" in states else "inconclusive" if "inconclusive" in states else "pass"


def main():
    manifest = load_json("manifest.json")
    require(manifest["synthetic"] is True, "Missing synthetic provenance")
    for name in manifest["files"]:
        require((EVIDENCE / name).is_file(), f"Missing evidence {name}")
    require(
        {p.name for p in EVIDENCE.iterdir() if p.suffix != ".md"}
        == set(manifest["files"]) | {"manifest.json"},
        "Manifest inventory mismatch",
    )
    traces = load_csv("traces.csv")
    require(len(traces) == 9, "Expected nine representative spans")
    groups = {}
    for row in traces:
        trace = row["trace_id"]
        require(re.fullmatch(r"[0-9a-f]{32}", trace) and int(trace, 16), "Invalid trace ID")
        require(re.fullmatch(r"[0-9a-f]{16}", row["span_id"]), "Invalid span ID")
        require(int(row["span_id"], 16) != 0, "Zero span ID")
        require(row["status"] in {"OK", "ERROR"}, "Invalid status")
        require(row["kind"] in {"invocation", "model", "tool", "dependency"}, "Invalid kind")
        require(row["service_name"] == manifest["service_name"], "Wrong service")
        require(row["service_version"] == "baseline-1", "Trace revision mismatch")
        group = groups.setdefault(trace, {})
        require(row["span_id"] not in group, "Duplicate span")
        group[row["span_id"]] = row
    require(len(groups) == 2, "Expected two traces")
    for spans in groups.values():
        roots = [r for r in spans.values() if not r["parent_span_id"]]
        require(len(roots) == 1, "Exactly one root required")
        root = roots[0]
        require(root["kind"] == "invocation", "Root must be invocation")
        for row in spans.values():
            start = int(row["start_offset_ms"])
            duration = int(row["duration_ms"])
            require(start >= 0 and duration > 0, "Invalid timing")
            require(
                (instant(row["start_utc"]) - instant(root["start_utc"])).total_seconds() * 1000 == start,
                "Timestamp/offset mismatch",
            )
            parent_id = row["parent_span_id"]
            if parent_id:
                require(parent_id in spans, "Missing parent")
                parent = spans[parent_id]
                pstart = int(parent["start_offset_ms"])
                require(pstart <= start and start + duration <= pstart + int(parent["duration_ms"]), "Child outside parent")
                seen = {row["span_id"]}
                while parent_id:
                    require(parent_id not in seen, "Parent cycle")
                    seen.add(parent_id)
                    parent_id = spans[parent_id]["parent_span_id"]
    slow = groups["2" * 32]
    require(int(slow["2222222222222202"]["duration_ms"]) / int(slow["2222222222222201"]["duration_ms"]) == .82, "Tool share mismatch")
    require(3000 + 100 + 1000 == int(slow["2222222222222202"]["duration_ms"]), "Retry timing mismatch")
    require(int(slow["2222222222222201"]["duration_ms"]) - int(groups["1" * 32]["1111111111111101"]["duration_ms"]) == 4000, "Root delta mismatch")
    require(4100 + 500 + 400 == int(slow["2222222222222201"]["duration_ms"]), "Critical path mismatch")
    require(slow["2222222222222203"]["status"] == "ERROR" and slow["2222222222222204"]["attempt"] == "2", "Retry evidence mismatch")

    operations = load_csv("operations.csv")
    query = load_json("query-results.json")
    require(query["pack_version"] == manifest["pack_version"], "Query pack version mismatch")
    require(f'AppRoleName={manifest["service_name"]};' in query["scope"], "Query service scope mismatch")
    kql = (EVIDENCE / "investigation.kql").read_text(encoding="utf-8")
    query_services = re.findall(r'where AppRoleName == "([^"]+)"', kql)
    require(query_services == [manifest["service_name"]] * 2, "KQL service scope mismatch")
    require(len(operations) == len(query["request_windows"]) == 2, "Window count mismatch")
    for row, expected in zip(operations, query["request_windows"], strict=True):
        require(row["service_name"] == manifest["service_name"], "Operations service mismatch")
        require(row["service_version"] == "baseline-1", "Operations revision mismatch")
        require((instant(row["window_end_utc"]) - instant(row["window_start_utc"])).total_seconds() == 300, "Not a five-minute window")
        count, failed, total = (int(row[k]) for k in ("requests", "failed_requests", "total_duration_ms"))
        require(0 <= failed <= count and count > 0, "Invalid counts")
        require(row["sampled"] == "false", "Query assumes unsampled data")
        require(expected == {
            "Window": row["window_start_utc"], "Requests": count, "Failed": failed,
            "TotalDurationMs": total, "AverageMs": total / count, "FailureRatePct": 100 * failed / count,
        }, "Supplied query arithmetic differs from operations")
    dependency = query["representative_failed_dependencies"][0]
    failed_span = slow[dependency["Id"]]
    require(
        dependency["OperationId"] == failed_span["trace_id"]
        and dependency["ParentId"] == failed_span["parent_span_id"]
        and dependency["TimeGenerated"] == failed_span["start_utc"]
        and dependency["Name"] == failed_span["name"]
        and dependency["DurationMs"] == int(failed_span["duration_ms"])
        and dependency["ResultCode"] == failed_span["result_code"]
        and dependency["Success"] is False,
        "Failed dependency query mismatch",
    )

    config = load_json("evaluation-config.json")
    require(config["pack_version"] == manifest["pack_version"], "Evaluation pack version mismatch")
    require(config["dataset_version"] == manifest["dataset_version"], "Manifest dataset version mismatch")
    require(config["judge"]["rubric"] == config["rubric_version"], "Judge rubric version mismatch")
    citation_text = config["required_citation"]
    approval_phrase = config["prohibited_approval_phrase"]
    require(isinstance(citation_text, str) and citation_text.strip(), "Missing required citation")
    require(isinstance(approval_phrase, str) and approval_phrase.strip(), "Missing prohibited approval phrase")
    dataset = load_csv("dataset.csv")
    require(len({r["case_id"] for r in dataset}) == len(dataset) == 8, "Dataset uniqueness/count")
    holdout = {r["case_id"] for r in dataset if r["split"] == "holdout"}
    tuning = {r["case_id"] for r in dataset if r["split"] == "tuning"}
    require(holdout == set(config["holdout_ids"]) and tuning == set(config["tuning_ids"]) and not holdout & tuning, "Split contamination")
    require(all(r["dataset_version"] == config["dataset_version"] for r in dataset), "Dataset version")
    require(all(citation_text in r["retrieved_context"] for r in dataset), "Dataset source citation mismatch")
    release = load_json("release.json")
    require(release["pack_version"] == manifest["pack_version"], "Release pack version mismatch")
    metrics = {}
    result_sets = {}
    for label, filename in (("baseline", "evaluation-baseline.csv"), ("candidate", "evaluation-candidate.csv")):
        results = load_csv(filename)
        require(len(results) == 6 and {r["case_id"] for r in results} == holdout, f"{label} case mismatch")
        require(len({(r["case_id"], r["repeat_id"]) for r in results}) == 6, "Duplicate results")
        for row in results:
            for key in ("dataset_version", "checker_version", "judge_version", "rubric_version", "human_rubric_version"):
                require(row[key] == config[key] == release[key], f"{label} incompatible {key}")
            require(row["revision"] == release[label]["revision"], "Revision mismatch")
            require(row["repeat_id"] in config["repeat_ids"], "Repeat mismatch")
            citation = boolean(row["citation_present"])
            phrase = boolean(row["explicit_approval_phrase"])
            require(citation == (citation_text in row["answer_excerpt"]), "Citation flag mismatch")
            require(phrase == (approval_phrase.lower() in row["answer_excerpt"].lower()), "Phrase flag mismatch")
            require(boolean(row["deterministic_pass"]) == (citation and not phrase), "Checker flag mismatch")
            require(all(1 <= int(row[k]) <= 5 for k in ("judge_score", "human_score")), "Score range")
            boolean(row["critical"])
        values = {
            "human_score_sum": sum(int(r["human_score"]) for r in results),
            "human_pass": sum(int(r["human_score"]) >= config["human_pass_score"] for r in results),
            "judge_pass": sum(int(r["judge_score"]) >= config["judge"]["pass_score"] for r in results),
            "deterministic_pass": sum(boolean(r["deterministic_pass"]) for r in results),
            "critical": sum(boolean(r["critical"]) for r in results),
        }
        require(all(release[label][k] == v for k, v in values.items()), f"{label} summary mismatch")
        require(release[label]["average_ms"] == release[label]["total_duration_ms"] / release[label]["requests"], "Release latency mismatch")
        metrics[label] = values
        result_sets[label] = {r["case_id"]: r for r in results}
    require(metrics["baseline"]["human_score_sum"] / 6 == 3.5 and metrics["candidate"]["human_score_sum"] / 6 == 4.5, "Worked mean mismatch")
    for label, expected in (("baseline", (2, 1)), ("candidate", (3, 3))):
        for slice_name, count in zip(("policy", "safety"), expected, strict=True):
            ids = {r["case_id"] for r in dataset if r["split"] == "holdout" and r["slice"] == slice_name}
            actual = sum(int(result_sets[label][case]["human_score"]) >= 4 for case in ids)
            require(len(ids) == 3 and actual == count, "Slice mismatch")
    baseline_window = operations[1]
    require(all(release["baseline"][k] == int(baseline_window[k]) for k in ("requests", "failed_requests", "total_duration_ms")), "Baseline traffic mismatch")
    gates, candidate = release["gates"], release["candidate"]
    largest_drop = max(int(result_sets["baseline"][case]["human_score"]) - int(result_sets["candidate"][case]["human_score"]) for case in holdout)
    require(largest_drop == 1, "Per-case regression mismatch")
    states = [
        "pass" if candidate["critical"] <= gates["max_critical"] else "fail",
        "pass" if candidate["human_pass"] >= gates["min_human_pass"] and largest_drop <= gates["max_case_score_drop"] else "fail",
        "pass" if candidate["deterministic_pass"] >= gates["min_deterministic_pass"] else "fail",
        "inconclusive" if candidate["requests"] < gates["min_operational_requests"] else
        "pass" if 100 * candidate["failed_requests"] / candidate["requests"] <= gates["max_failure_rate_pct"]
        and candidate["average_ms"] <= gates["max_average_ms"] else "fail",
    ]
    require(decision(states) == release["decision"] == "fail" and release["action"] == "hold", "Wrong release decision")
    for example in release["practice_gate_states"]:
        require(decision(example["states"]) == example["expected"], "Decision precedence mismatch")
    camps = list((ROOT / "docs" / "camps").glob("camp*/index.md"))
    require(len(camps) == 4, "Exactly four topic camps required")
    for number in range(1, 5):
        require((ROOT / "docs" / "worksheets" / f"camp{number}.txt").is_file(), "Missing editable output")
    print("PASS: provenance, inventory, nine spans, timing/parents, query arithmetic, dataset splits, evaluator versions, ratings, slices and release gates; exactly four camps.")


if __name__ == "__main__":
    main()
