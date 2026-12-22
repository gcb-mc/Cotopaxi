"""Print server-side telemetry for a recent Base Camp operation as JSON."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

from azure.core.exceptions import AzureError, ClientAuthenticationError, HttpResponseError
from azure.monitor.query import LogsQueryClient, LogsQueryStatus

from _common import credential, load_env

RESOURCE_ID = re.compile(
    r"^/subscriptions/[^/]+/resourcegroups/[^/]+/providers/microsoft\.insights/components/[^/]+$",
    re.IGNORECASE,
)
SCHEMAS = (
    {"dependencies": "AppDependencies", "requests": "AppRequests", "traces": "AppTraces",
     "time": "TimeGenerated", "operation": "OperationId", "name": "Name"},
    {"dependencies": "dependencies", "requests": "requests", "traces": "traces",
     "time": "timestamp", "operation": "operation_Id", "name": "name"},
)


def operation_id(value: str) -> str:
    if not re.fullmatch(r"[0-9a-fA-F]{32}", value) or int(value, 16) == 0:
        raise argparse.ArgumentTypeError("operation ID must be a nonzero 32-digit hexadecimal trace ID")
    return value.lower()


def query(client: LogsQueryClient, resource_id: str, kql: str) -> list[dict]:
    result = client.query_resource(resource_id, kql, timespan=timedelta(days=1))
    if result.status != LogsQueryStatus.SUCCESS:
        raise SystemExit("The Azure Monitor query returned partial results; no trace was displayed.")
    return [dict(zip(table.columns, row)) for table in result.tables for row in table.rows]


def missing_table(exc: HttpResponseError, table: str) -> bool:
    message = str(exc).lower()
    return bool(re.search(
        r"failed to resolve table (?:or column )?expression named\s+['\"]"
        + re.escape(table.lower()) + r"['\"]",
        message,
    ))


def sort_time(item: dict) -> tuple[bool, str]:
    record = item["record"]
    value = record.get("TimeGenerated", record.get("timestamp"))
    if isinstance(value, datetime):
        value = value.astimezone(timezone.utc).isoformat()
    return value is None, str(value or "")


def read_trace(client: LogsQueryClient, resource_id: str, requested: str | None) -> tuple[str, list[dict]]:
    for schema in SCHEMAS:
        dependency_table = schema["dependencies"]
        if requested:
            selected = requested
            kql = (
                f'{dependency_table} | where {schema["time"]} > ago(1d) '
                f'and {schema["operation"]} == "{selected}"'
            )
        else:
            kql = (
                f'{dependency_table} | where {schema["time"]} > ago(1d) '
                f'and {schema["name"]} == "tool.lookup_account" '
                f'and isnotempty({schema["operation"]}) '
                f'| top 1 by {schema["time"]} desc '
                f'| project selected_operation = {schema["operation"]}'
            )
        try:
            dependencies = query(client, resource_id, kql)
        except HttpResponseError as exc:
            if missing_table(exc, dependency_table):
                if schema is SCHEMAS[0]:
                    continue
                raise SystemExit("Could not find a supported Application Insights telemetry schema.") from exc
            raise
        break

    if not requested:
        if not dependencies:
            raise SystemExit(
                "No recent tool.lookup_account trace found. Wait for ingestion and retry; "
                "check the project connection, configured Application Insights resource, and sampling."
            )
        try:
            selected = operation_id(str(dependencies[0].get("selected_operation", "")))
        except argparse.ArgumentTypeError as exc:
            raise SystemExit(f"Azure Monitor returned an invalid operation ID: {exc}") from exc
        dependencies = query(
            client, resource_id,
            f'{dependency_table} | where {schema["time"]} > ago(1d) '
            f'and {schema["operation"]} == "{selected}"',
        )

    records = [{"table": dependency_table, "record": row} for row in dependencies]
    for table in (schema["requests"], schema["traces"]):
        kql = (
            f'{table} | where {schema["time"]} > ago(1d) '
            f'and {schema["operation"]} == "{selected}"'
        )
        try:
            rows = query(client, resource_id, kql)
        except HttpResponseError as exc:
            if not missing_table(exc, table):
                raise
            print(f"Warning: {table} is unavailable; those records are omitted.", file=sys.stderr)
            continue
        records.extend({"table": table, "record": row} for row in rows)
    if not records:
        raise SystemExit(
            "No records found for this operation in the last 24 hours. Wait for ingestion and retry; "
            "check the trace ID and configured Application Insights resource."
        )
    return selected, sorted(records, key=sort_time)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--operation-id", type=operation_id, help="Select a specific 32-digit trace ID")
    args = parser.parse_args()
    load_env()
    resource_id = os.environ.get("APPINSIGHTS_RESOURCE_ID", "").strip()
    if not RESOURCE_ID.fullmatch(resource_id):
        raise SystemExit(
            "APPINSIGHTS_RESOURCE_ID is missing or invalid in .env. Set it to the full resource ID "
            "of the Application Insights resource connected to your Foundry project."
        )
    if not args.operation_id:
        print(
            "Showing the latest tool trace in this Application Insights resource; it may belong "
            "to another invocation and may not match last_response.json. Use --operation-id "
            "to select a known trace.",
            file=sys.stderr,
        )
    try:
        selected, records = read_trace(LogsQueryClient(credential()), resource_id, args.operation_id)
    except ClientAuthenticationError as exc:
        raise SystemExit("Azure authentication failed. Run az login and check AZURE_TENANT_ID in .env.") from exc
    except HttpResponseError as exc:
        if exc.status_code in (401, 403):
            raise SystemExit(
                "Azure Monitor denied access. Check your Azure login and log-query permissions "
                "on the Application Insights resource."
            ) from exc
        if exc.status_code == 404:
            raise SystemExit("Application Insights resource not found. Check APPINSIGHTS_RESOURCE_ID in .env.") from exc
        raise SystemExit(
            "Azure Monitor query failed. Check the configured resource, schema, connection, and Azure permissions."
        ) from exc
    except AzureError as exc:
        raise SystemExit("Azure Monitor could not be reached or authenticated. Check az login and network access.") from exc
    print(json.dumps({"operation_id": selected, "records": records}, indent=2, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()
