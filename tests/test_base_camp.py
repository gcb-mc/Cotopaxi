import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExportResult
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "camps" / "base-camp" / "scripts"))
import agent as base_agent
import evaluate_run
import view_local_trace


@pytest.fixture(autouse=True)
def enable_test_tracing(monkeypatch):
    monkeypatch.delenv("OTEL_SDK_DISABLED", raising=False)


def execute(responses, *, instrument=False):
    class Client:
        def __init__(self):
            self.responses = self

        def create(self, **kwargs):
            return next(responses)

    memory = InMemorySpanExporter()
    provider = TracerProvider()
    provider.add_span_processor(SimpleSpanProcessor(memory))
    result = base_agent.run_agent(
        Client(), "synthetic", provider.get_tracer("test"), use_tool=True, instrument_tool=instrument
    )
    return result, memory.get_finished_spans()


def tool_call():
    return SimpleNamespace(type="function_call", name="get_camp_weather", arguments="{}", call_id="call-1")


def test_tool_span_is_distinct_and_parented_to_invocation(tmp_path, monkeypatch, capsys):
    responses = iter([
        SimpleNamespace(output=[tool_call()]),
        SimpleNamespace(output=[], output_text="Sunny and 18 C."),
    ])
    (trace_id, response, count), spans = execute(responses, instrument=True)
    root = next(span for span in spans if span.name == "base_camp.invoke")
    tool = next(span for span in spans if span.name == "tool.get_camp_weather")
    assert tool.parent.span_id == root.context.span_id
    assert count == 1
    monkeypatch.setattr(base_agent, "OUTPUT", tmp_path)
    path = base_agent.save_run(trace_id, response, count, spans)
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert all("attributes" not in span for span in payload["spans"])
    view_local_trace.show_trace(payload)
    assert "  tool.get_camp_weather" in capsys.readouterr().out
    assert evaluate_run.evaluate_run(payload)[:2] == (True, True)


def test_baseline_has_no_tool_span():
    responses = iter([
        SimpleNamespace(output=[tool_call()]),
        SimpleNamespace(output=[], output_text="Sunny and 18 C."),
    ])
    _, spans = execute(responses)
    assert not any(span.name == "tool.get_camp_weather" for span in spans)


def test_model_must_call_tool_and_loop_is_bounded():
    with pytest.raises(RuntimeError, match="did not call"):
        execute(iter([SimpleNamespace(output=[], output_text="Sunny and 18 C.")]))
    with pytest.raises(RuntimeError, match="four-call limit"):
        execute(iter([SimpleNamespace(output=[tool_call()])] * 4))


def test_invalid_tool_is_rejected():
    call = tool_call()
    call.arguments = '{"unwanted": true}'
    with pytest.raises(ValueError, match="invalid tool"):
        execute(iter([SimpleNamespace(output=[call])]))


def test_saved_trace_reader_rejects_bad_hierarchy():
    with pytest.raises(ValueError, match="missing parent"):
        view_local_trace.show_trace({"trace_id": "a" * 32, "spans": [
            {"span_id": "1", "parent_id": "missing", "start_ns": 1, "end_ns": 2, "name": "tool"}
        ]})


def test_evaluation_detects_missing_tool_or_wrong_answer():
    assert evaluate_run.evaluate_run({"response": "Sunny and 18 C.", "tool_calls": 0})[:2] == (False, True)
    assert evaluate_run.evaluate_run({"response": "Rainy and 5 C.", "tool_calls": 1})[:2] == (True, False)


def test_connection_lookup_rejects_unsafe_resource_ids():
    with pytest.raises(ValueError, match="invalid"):
        base_agent.connection_string("/subscriptions/x/resourcegroups/y/providers/microsoft.insights/components/a&whoami")


def test_connection_lookup_does_not_expose_connection_string(monkeypatch, capsys):
    import shutil

    resource = "/subscriptions/test/resourcegroups/group/providers/microsoft.insights/components/app"
    monkeypatch.setattr(shutil, "which", lambda name: "az")
    monkeypatch.setattr(base_agent.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(
        returncode=0, stdout="synthetic-connection-string\n", stderr=""
    ))
    assert base_agent.connection_string(resource) == "synthetic-connection-string"
    assert "synthetic-connection-string" not in capsys.readouterr().out


def test_connection_lookup_failure_is_explicit(monkeypatch):
    import shutil

    resource = "/subscriptions/test/resourcegroups/group/providers/microsoft.insights/components/app"
    monkeypatch.setattr(shutil, "which", lambda name: "az")
    monkeypatch.setattr(base_agent.subprocess, "run", lambda *args, **kwargs: SimpleNamespace(
        returncode=1, stdout="", stderr="private diagnostics"
    ))
    with pytest.raises(RuntimeError, match="permissions"):
        base_agent.connection_string(resource)


def test_trace_viewer_only_reads_saved_run(monkeypatch, tmp_path, capsys):
    trace_id = "a" * 32
    (tmp_path / f"{trace_id}.json").write_text(json.dumps({
        "trace_id": trace_id,
        "spans": [{"span_id": "1", "parent_id": None, "start_ns": 1, "end_ns": 2, "name": "root"}],
    }), encoding="utf-8")
    monkeypatch.setattr(view_local_trace, "OUTPUT", tmp_path)
    monkeypatch.setattr(base_agent, "AIProjectClient", lambda **kwargs: pytest.fail("unexpected model client"))
    monkeypatch.setattr(sys, "argv", ["view_local_trace.py", trace_id])
    view_local_trace.main()
    assert "root" in capsys.readouterr().out


def test_publication_requires_sdk_results_url(monkeypatch, tmp_path):
    trace_id = "a" * 32
    (tmp_path / f"{trace_id}.json").write_text(json.dumps({
        "trace_id": trace_id, "tool_calls": 1, "response": "Sunny and 18 C."
    }), encoding="utf-8")
    monkeypatch.setattr(evaluate_run, "OUTPUT", tmp_path)
    monkeypatch.setattr(evaluate_run, "load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("PROJECT_ENDPOINT", "https://example.invalid/project")
    monkeypatch.setattr(evaluate_run, "evaluate", lambda **kwargs: {})
    monkeypatch.setattr(sys, "argv", ["evaluate_run.py", trace_id, "--publish"])
    with pytest.raises(SystemExit, match="publication is not confirmed"):
        evaluate_run.main()


def test_export_failure_is_recorded():
    class Exporter:
        def export(self, spans):
            return SpanExportResult.FAILURE

    checked = base_agent.CheckedExporter(Exporter())
    assert checked.export([]) == SpanExportResult.FAILURE
    assert checked.failed


def test_export_exception_is_recorded_and_propagated():
    class Exporter:
        def export(self, spans):
            raise RuntimeError("export failed")

    checked = base_agent.CheckedExporter(Exporter())
    with pytest.raises(RuntimeError, match="export failed"):
        checked.export([])
    assert checked.failed
