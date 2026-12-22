"""Run a local agent against the Foundry model and save its trace."""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path

from azure.ai.projects import AIProjectClient
from azure.identity import AzureCliCredential
from dotenv import load_dotenv
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor, SpanExporter, SpanExportResult
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from tools import TOOL_SCHEMA, get_camp_weather, get_camp_weather_traced

ROOT = Path(__file__).resolve().parents[3]
OUTPUT = ROOT / "outputs" / "base-camp"
RESOURCE_ID = re.compile(
    r"^/subscriptions/[a-z0-9-]+/resourcegroups/[a-z0-9._()-]+/providers/microsoft\.insights/components/[a-z0-9._()-]+$",
    re.IGNORECASE,
)


class CheckedExporter(SpanExporter):
    def __init__(self, exporter):
        self.exporter = exporter
        self.failed = False

    def export(self, spans):
        try:
            result = self.exporter.export(spans)
        except Exception:
            self.failed = True
            raise
        if result != SpanExportResult.SUCCESS:
            self.failed = True
        return result

    def shutdown(self):
        self.exporter.shutdown()

    def force_flush(self, timeout_millis=30000):
        return self.exporter.force_flush(timeout_millis)


def connection_string(resource_id: str) -> str:
    if not RESOURCE_ID.fullmatch(resource_id):
        raise ValueError("APPINSIGHTS_RESOURCE_ID is missing or invalid; rerun setup with Application Insights.")
    from shutil import which

    az = which("az") or which("az.cmd")
    if not az:
        raise RuntimeError("Azure CLI was not found. Install it and run az login.")
    result = subprocess.run(
        [az, "resource", "show", "--ids", resource_id, "--query", "properties.ConnectionString", "-o", "tsv"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode or not result.stdout.strip():
        raise RuntimeError("Could not read the Application Insights connection string; check az login and resource read permissions.")
    return result.stdout.strip()


def create_provider(export_azure: bool):
    provider = TracerProvider()
    memory = InMemorySpanExporter()
    provider.add_span_processor(SimpleSpanProcessor(memory))
    checked = None
    if export_azure:
        from azure.monitor.opentelemetry.exporter import AzureMonitorTraceExporter

        conn = connection_string(os.environ.get("APPINSIGHTS_RESOURCE_ID", ""))
        checked = CheckedExporter(AzureMonitorTraceExporter(connection_string=conn, disable_offline_storage=True))
        provider.add_span_processor(SimpleSpanProcessor(checked))
    return provider, memory, checked


def run_agent(client, model: str, tracer, *, use_tool: bool, instrument_tool: bool):
    question = (
        "Use get_camp_weather and tell me the condition and temperature at Base Camp."
        if use_tool else "Say hello in one short sentence."
    )
    messages = [{"role": "user", "content": question}]
    tool_calls = 0
    with tracer.start_as_current_span("base_camp.invoke") as root:
        trace_id = f"{root.get_span_context().trace_id:032x}"
        for _ in range(4):
            with tracer.start_as_current_span("model.responses.create"):
                kwargs = {"model": model, "input": messages}
                if use_tool:
                    kwargs["tools"] = [TOOL_SCHEMA]
                response = client.responses.create(**kwargs)
            calls = [item for item in response.output if item.type == "function_call"]
            if not calls:
                if use_tool and not tool_calls:
                    raise RuntimeError("The model did not call the tool. Retry or select a tool-capable model.")
                if not response.output_text:
                    raise RuntimeError("The model returned an empty response.")
                return trace_id, response.output_text, tool_calls
            if not use_tool:
                raise RuntimeError("The model returned a tool call when no tool was offered.")
            messages.extend(response.output)
            for call in calls:
                if call.name != "get_camp_weather" or json.loads(call.arguments) != {}:
                    raise ValueError("The model returned an unknown tool or invalid tool arguments.")
                output = get_camp_weather_traced(tracer) if instrument_tool else get_camp_weather()
                tool_calls += 1
                messages.append({"type": "function_call_output", "call_id": call.call_id, "output": output})
        raise RuntimeError("The agent reached the four-call limit before producing a response.")


def save_run(trace_id: str, response: str, tool_calls: int, spans) -> Path:
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / f"{trace_id}.json"
    payload = {
        "trace_id": trace_id,
        "response": response,
        "tool_calls": tool_calls,
        "spans": [
            {
                "name": span.name,
                "span_id": f"{span.context.span_id:016x}",
                "parent_id": f"{span.parent.span_id:016x}" if span.parent else None,
                "start_ns": span.start_time,
                "end_ns": span.end_time,
            }
            for span in spans
        ],
    }
    with path.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", action="store_true", help="Offer the synthetic weather tool.")
    parser.add_argument("--instrument-tool", action="store_true", help="Add a distinct tool span; requires --tool.")
    parser.add_argument("--export-azure", action="store_true", help="Export spans to setup's Application Insights.")
    args = parser.parse_args()
    if args.instrument_tool and not args.tool:
        parser.error("--instrument-tool requires --tool")
    load_dotenv(ROOT / ".env", override=True)
    endpoint = os.environ.get("PROJECT_ENDPOINT")
    model = os.environ.get("MODEL_DEPLOYMENT_NAME")
    if not endpoint or not model:
        raise SystemExit("PROJECT_ENDPOINT and MODEL_DEPLOYMENT_NAME are required; run Base Camp setup.")
    provider, memory, checked = create_provider(args.export_azure)
    try:
        project = AIProjectClient(
            endpoint=endpoint, credential=AzureCliCredential(tenant_id=os.environ.get("AZURE_TENANT_ID") or None)
        )
        with project:
            with project.get_openai_client() as client:
                trace_id, response, count = run_agent(
                    client, model, provider.get_tracer("cotopaxi.base-camp"),
                    use_tool=args.tool, instrument_tool=args.instrument_tool,
                )
        if not provider.force_flush():
            raise RuntimeError("Trace exporter did not flush successfully.")
        path = save_run(trace_id, response, count, memory.get_finished_spans())
        print(f"Response: {response}\nTool calls: {count}\nTrace ID: {trace_id}\nSaved: {path}")
        if checked and checked.failed:
            raise RuntimeError("Azure Monitor rejected one or more spans; the local trace was saved.")
        if checked:
            print("Azure export submitted; ingestion and availability are not guaranteed.")
    finally:
        provider.shutdown()


if __name__ == "__main__":
    main()
