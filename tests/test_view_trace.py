import json
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from azure.core.exceptions import ClientAuthenticationError, HttpResponseError
from azure.core.credentials import AccessToken
from azure.core.pipeline.transport import HttpResponse, HttpTransport
from azure.monitor.query import LogsQueryStatus

import view_trace


RESOURCE = "/subscriptions/synthetic/resourceGroups/rg/providers/Microsoft.Insights/components/demo"
TRACE_ID = "a" * 32


def result(rows, status=LogsQueryStatus.SUCCESS):
    columns = list(rows[0]) if rows else []
    table = SimpleNamespace(columns=columns, rows=[[row.get(key) for key in columns] for row in rows])
    return SimpleNamespace(status=status, tables=[table])


def missing(table):
    return HttpResponseError(message=f"Failed to resolve table or column expression named '{table}'")


def run_main(monkeypatch, client, args=()):
    monkeypatch.setenv("APPINSIGHTS_RESOURCE_ID", RESOURCE)
    monkeypatch.setattr(view_trace, "load_env", lambda: None)
    monkeypatch.setattr(view_trace, "credential", lambda: "synthetic credential")
    monkeypatch.setattr(view_trace, "LogsQueryClient", lambda credential: client)
    monkeypatch.setattr(sys, "argv", ["view_trace.py", *args])
    view_trace.main()


def test_latest_tool_trace_includes_full_correlated_records(monkeypatch, capsys):
    calls = []
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)

    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            calls.append((resource_id, kql, timespan))
            if "selected_operation" in kql:
                return result([{"selected_operation": TRACE_ID}])
            assert f'OperationId == "{TRACE_ID}"' in kql
            if kql.startswith("AppDependencies"):
                return result([{"TimeGenerated": start + timedelta(seconds=2), "OperationId": TRACE_ID,
                                "Id": "span", "ParentId": "parent", "Properties": {"tool.result": "synthetic"}}])
            if kql.startswith("AppRequests"):
                return result([{"TimeGenerated": start, "OperationId": TRACE_ID, "Name": "synthetic request"}])
            return result([{"TimeGenerated": start + timedelta(seconds=1), "OperationId": TRACE_ID,
                            "Message": "synthetic log"}])

    run_main(monkeypatch, Client())
    output = capsys.readouterr()
    payload = json.loads(output.out)
    assert "may not match last_response.json" in output.err
    assert payload["operation_id"] == TRACE_ID
    assert [row["table"] for row in payload["records"]] == ["AppRequests", "AppTraces", "AppDependencies"]
    assert payload["records"][-1]["record"]["ParentId"] == "parent"
    assert payload["records"][-1]["record"]["Properties"] == {"tool.result": "synthetic"}
    assert all(resource_id == RESOURCE and timespan == timedelta(days=1) for resource_id, _, timespan in calls)
    assert 'Name == "tool.lookup_account"' in calls[0][1]
    assert len(calls) == 4


def test_explicit_id_works_with_application_insights_schema_and_missing_trace_table(monkeypatch, capsys):
    calls = []

    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            calls.append(kql)
            if kql.startswith("AppDependencies"):
                raise missing("AppDependencies")
            if kql.startswith("traces"):
                raise missing("traces")
            assert f'operation_Id == "{TRACE_ID}"' in kql
            return result([{"operation_Id": TRACE_ID, "timestamp": "2026-01-01T00:00:00Z"}])

    run_main(monkeypatch, Client(), ["--operation-id", TRACE_ID.upper()])
    output = capsys.readouterr()
    assert json.loads(output.out)["operation_id"] == TRACE_ID
    assert "traces is unavailable" in output.err
    assert "may not match" not in output.err
    assert len(calls) == 4


@pytest.mark.parametrize("value", ["not-an-id", "0" * 32, 'a" | take 1 //'])
def test_rejects_invalid_operation_ids(value):
    with pytest.raises(view_trace.argparse.ArgumentTypeError):
        view_trace.operation_id(value)


def test_empty_latest_trace_explains_wait_and_connection(monkeypatch):
    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            return result([])

    with pytest.raises(SystemExit, match="Wait for ingestion and retry"):
        run_main(monkeypatch, Client())


def test_empty_explicit_operation_explains_retry(monkeypatch):
    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            return result([])

    with pytest.raises(SystemExit, match="No records found"):
        run_main(monkeypatch, Client(), ["--operation-id", TRACE_ID])


def test_operation_without_trace_logs_still_shows_spans(monkeypatch, capsys):
    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            if kql.startswith("AppTraces"):
                return result([])
            return result([{"TimeGenerated": "2026-01-01T00:00:00Z", "OperationId": TRACE_ID}])

    run_main(monkeypatch, Client(), ["--operation-id", TRACE_ID])
    assert {row["table"] for row in json.loads(capsys.readouterr().out)["records"]} == {
        "AppDependencies", "AppRequests",
    }


def test_partial_results_are_not_reported_as_complete(monkeypatch):
    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            return result([], LogsQueryStatus.PARTIAL)

    with pytest.raises(SystemExit, match="partial results"):
        run_main(monkeypatch, Client())


@pytest.mark.parametrize("resource", ["", "/subscriptions/not-an-app-insights-resource"])
def test_missing_or_invalid_resource_id_fails_before_client_creation(monkeypatch, resource):
    monkeypatch.setenv("APPINSIGHTS_RESOURCE_ID", resource)
    monkeypatch.setattr(view_trace, "load_env", lambda: None)
    monkeypatch.setattr(sys, "argv", ["view_trace.py"])
    monkeypatch.setattr(view_trace, "LogsQueryClient", lambda *_: pytest.fail("unexpected query"))
    with pytest.raises(SystemExit, match="APPINSIGHTS_RESOURCE_ID is missing or invalid"):
        view_trace.main()


def test_forbidden_query_reports_permissions_without_falling_back(monkeypatch):
    calls = []
    error = HttpResponseError(message="Forbidden")
    error.status_code = 403

    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            calls.append(kql)
            raise error

    with pytest.raises(SystemExit, match="denied access"):
        run_main(monkeypatch, Client())
    assert len(calls) == 1


def test_authentication_failure_has_actionable_message(monkeypatch):
    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            raise ClientAuthenticationError(message="synthetic authentication failure")

    with pytest.raises(SystemExit, match="Run az login"):
        run_main(monkeypatch, Client())


def test_missing_column_is_not_mistaken_for_a_missing_table(monkeypatch):
    calls = []

    class Client:
        def query_resource(self, resource_id, kql, *, timespan):
            calls.append(kql)
            raise HttpResponseError(
                message="AppDependencies: Failed to resolve table or column expression named 'TimeGenerated'"
            )

    with pytest.raises(SystemExit, match="Azure Monitor query failed"):
        run_main(monkeypatch, Client())
    assert len(calls) == 1


def test_installed_sdk_queries_resource_scope_and_decodes_rows():
    requests = []

    class Credential:
        def get_token(self, *args, **kwargs):
            return AccessToken("synthetic-offline-token", 4102444800)

    class Response(HttpResponse):
        def __init__(self, request):
            super().__init__(request, None)
            self.status_code = 200
            self.headers = {"Content-Type": "application/json"}
            self.content_type = "application/json"

        def body(self):
            return json.dumps({"tables": [{
                "name": "PrimaryResult",
                "columns": [{"name": "OperationId", "type": "string"}],
                "rows": [[TRACE_ID]],
            }]}).encode()

        def json(self):
            return json.loads(self.body())

    class Transport(HttpTransport):
        def __enter__(self):
            return self

        def __exit__(self, *args):
            self.close()

        def open(self):
            pass

        def close(self):
            pass

        def send(self, request, **kwargs):
            requests.append(request)
            return Response(request)

    client = view_trace.LogsQueryClient(Credential(), transport=Transport())
    assert view_trace.query(client, RESOURCE, "AppDependencies | take 1") == [{"OperationId": TRACE_ID}]
    assert RESOURCE.lower() in requests[0].url.lower()
    assert "AppDependencies | take 1" in str(requests[0].body)
