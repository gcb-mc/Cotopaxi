import json
import sys
from datetime import datetime, timezone

import pytest

import build_dashboard
import view_trace


def test_latest_trace_prints_raw_rows_and_warns_about_shared_workspace(monkeypatch, capsys):
    rows = [{
        "TimeGenerated": datetime(2026, 1, 1, tzinfo=timezone.utc),
        "SourceTable": "AppDependencies",
        "OperationId": "a" * 32,
        "Properties": {"tool.result": "synthetic result"},
    }]
    calls = []
    monkeypatch.setattr(view_trace, "load_env", lambda: None)
    monkeypatch.setattr(view_trace, "query", lambda workspace, kql: calls.append((workspace, kql)) or rows)
    monkeypatch.setattr(sys, "argv", ["view_trace.py", "--workspace-id", "workspace"])

    view_trace.main()

    output = capsys.readouterr()
    assert "another run" in output.err
    result = json.loads(output.out)
    assert result[0]["Properties"] == {"tool.result": "synthetic result"}
    assert result[0]["TimeGenerated"] == "2026-01-01 00:00:00+00:00"
    assert calls[0][0] == "workspace"
    assert 'Name == "tool.lookup_account"' in calls[0][1]
    assert "union withsource=SourceTable AppRequests, AppDependencies" in calls[0][1]


def test_known_trace_id_filters_exact_operation(monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(view_trace, "load_env", lambda: None)
    monkeypatch.setattr(view_trace, "query", lambda workspace, kql: calls.append(kql) or [{"Name": "synthetic"}])
    monkeypatch.setattr(sys, "argv", ["view_trace.py", "--workspace-id", "workspace", "--operation-id", "AB" * 16])

    view_trace.main()

    assert f'let selected_operation = "{"ab" * 16}";' in calls[0]
    assert "another run" not in capsys.readouterr().err


@pytest.mark.parametrize("value", ["not-a-trace", "0" * 32, 'a" | take 1 //'])
def test_invalid_operation_ids_are_rejected(value):
    with pytest.raises(view_trace.argparse.ArgumentTypeError):
        view_trace.operation_id(value)


def test_missing_trace_explains_ingestion_delay(monkeypatch):
    monkeypatch.setattr(view_trace, "load_env", lambda: None)
    monkeypatch.setattr(view_trace, "query", lambda workspace, kql: [])
    monkeypatch.setattr(sys, "argv", ["view_trace.py", "--workspace-id", "workspace"])

    with pytest.raises(SystemExit, match="Wait for ingestion"):
        view_trace.main()


def test_query_returns_empty_when_success_has_no_tables(monkeypatch):
    from azure.monitor.query import LogsQueryStatus

    class Client:
        def __init__(self, credential):
            pass

        def query_workspace(self, workspace_id, kql, *, timespan):
            return type("Response", (), {"status": LogsQueryStatus.SUCCESS, "tables": []})()

    monkeypatch.setattr("azure.monitor.query.LogsQueryClient", Client)
    monkeypatch.setattr(build_dashboard, "credential", lambda: None)
    assert build_dashboard.query("workspace", "synthetic query") == []
