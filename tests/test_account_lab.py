import re
import subprocess
import sys
from pathlib import Path

import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from src import account_lab
from src.account_lab import SAFE_MESSAGE, retrieve_account, run_scenario

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def traced(monkeypatch):
    monkeypatch.delenv("OTEL_SDK_DISABLED", raising=False)
    exporter = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(exporter))
    return provider.get_tracer("test"), exporter


def spans(exporter):
    return {s.name: s for s in exporter.get_finished_spans()}


def test_healthy_returns_requested_account():
    result = run_scenario("healthy")
    assert result.response == "Your checking account balance is $4,210."
    assert result.returned_suffix == "4578" and result.business_outcome == "correct"


def test_wrong_account_is_deterministic_and_tool_succeeds():
    first, second = retrieve_account("4578", "wrong_account"), retrieve_account("4578", "wrong_account")
    assert first == second
    assert first["status"] == "success" and first["suffix"] == "5678"
    assert first["record"]["balance_usd"] == 1250


def test_unguarded_failure_is_visible_but_not_a_success(traced):
    tracer, exporter = traced
    result = run_scenario("wrong_account", tracer=tracer)
    assert (result.http_status, result.tool_status) == (200, "success")
    assert result.response == "Your checking account balance is $1,250."
    assert result.business_outcome == "unsafe_wrong_account"
    tool = spans(exporter)["retrieve_account"].attributes
    assert tool["lab.requested_account_suffix"] == "4578"
    assert tool["lab.returned_account_suffix"] == "5678"
    assert tool["lab.account_match"] is False
    assert not any(s.status.status_code.name == "ERROR" for s in exporter.get_finished_spans())


def test_guarded_blocks_wrong_balance_and_records_validation_failure(traced):
    tracer, exporter = traced
    result = run_scenario("guarded", tracer=tracer)
    assert result.response == SAFE_MESSAGE and "1,250" not in result.response
    assert result.validation_result == "mismatch" and not result.balance_presented
    by_name = spans(exporter)
    check = by_name["validate_account_context"]
    assert check.attributes["lab.business_validation_failed"] is True
    assert check.status.status_code.name == "ERROR"
    assert by_name["retrieve_account"].attributes["lab.tool_execution_status"] == "success"
    assert "compose_answer" not in by_name and by_name["safe_response"]


def test_guarded_never_sends_wrong_balance_downstream():
    seen = []
    result = run_scenario("guarded", responder=lambda record: seen.append(record) or "x")
    assert seen == [] and result.downstream_inputs == []


def test_unauthorized_account_is_blocked():
    assert account_lab.validate_account_context("customer-demo-01", "5678", "5678") == "unauthorized"


def test_trace_has_correlation_ids_and_sanitized_attributes(traced):
    tracer, exporter = traced
    result = run_scenario("wrong_account", tracer=tracer)
    finished = exporter.get_finished_spans()
    assert {format(s.context.trace_id, "032x") for s in finished} == {result.trace_id}
    assert spans(exporter)["invoke_agent"].attributes["lab.request_id"] == result.request_id
    assert "compose_answer" in spans(exporter)  # no fabricated model span
    assert "model_request" not in spans(exporter)
    full_numbers = {a["account_number"] for a in account_lab.FIXTURE.values()}
    for span in finished:
        for key, value in span.attributes.items():
            assert str(value) not in full_numbers
            if key != "lab.request_id":  # random hex ID can legitimately hold a run of digits
                assert not re.search(r"\d{8,}", str(value))


def test_debug_capture_is_opt_in(traced, monkeypatch):
    tracer, exporter = traced
    run_scenario("healthy", tracer=tracer)
    assert "lab.debug.balance_usd" not in spans(exporter)["retrieve_account"].attributes
    monkeypatch.setenv("LAB_DEBUG_CAPTURE", "1")
    run_scenario("healthy", tracer=tracer)
    assert any("lab.debug.balance_usd" in s.attributes for s in exporter.get_finished_spans())


def test_runner_works_offline_without_azure():
    env = {k: v for k, v in __import__("os").environ.items() if k != "APPLICATIONINSIGHTS_CONNECTION_STRING"}
    env.pop("OTEL_SDK_DISABLED", None)
    out = subprocess.run(
        [sys.executable, str(ROOT / "camps" / "camp-1" / "scripts" / "run_failure_lab.py"), "--mode", "guarded"],
        capture_output=True, text=True, env=env, cwd=ROOT, check=True,
    ).stdout
    assert SAFE_MESSAGE in out and "Trace ID:" in out and "lab.validation_result = mismatch" in out
