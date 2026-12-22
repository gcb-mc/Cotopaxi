"""Run the "invisible failure" lab offline (no Azure needed) and print the trace it produced.

    uv run --locked python camps/camp-1/scripts/run_failure_lab.py --mode healthy
    uv run --locked python camps/camp-1/scripts/run_failure_lab.py --mode wrong_account
    uv run --locked python camps/camp-1/scripts/run_failure_lab.py --mode guarded

To also send the spans to Application Insights, set APPLICATIONINSIGHTS_CONNECTION_STRING first.
All data is synthetic. Set LAB_DEBUG_CAPTURE=1 to add the synthetic balance to the tool span.
"""

from __future__ import annotations

import argparse
import os

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from src.account_lab import MODES, run_scenario

SIGNALS = ("gen_ai.tool.name", "lab.requested_account_suffix", "lab.returned_account_suffix",
           "lab.tool_execution_status", "lab.account_match", "lab.validation_result",
           "lab.business_validation_failed", "lab.balance_presented", "lab.business_outcome")


def setup_tracing() -> tuple[InMemorySpanExporter, bool]:
    memory = InMemorySpanExporter()
    exporting = bool(os.environ.get("APPLICATIONINSIGHTS_CONNECTION_STRING"))
    if exporting:
        from azure.monitor.opentelemetry import configure_azure_monitor

        configure_azure_monitor()
        provider = trace.get_tracer_provider()
    else:
        provider = TracerProvider()
        trace.set_tracer_provider(provider)
    provider.add_span_processor(SimpleSpanProcessor(memory))
    return memory, exporting


def print_trace(memory: InMemorySpanExporter) -> None:
    for span in sorted(memory.get_finished_spans(), key=lambda s: (s.start_time, s.parent is not None)):  # clock ties on Windows
        depth = 0 if span.parent is None else 1
        print(f"{'  ' * depth}{span.name}  [{(span.end_time - span.start_time) / 1e6:.1f} ms]")
        for key in SIGNALS:
            if key in span.attributes:
                print(f"{'  ' * (depth + 2)}{key} = {span.attributes[key]}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--mode", choices=MODES, required=True)
    args = parser.parse_args()

    memory, exporting = setup_tracing()
    result = run_scenario(args.mode)

    print(f"Scenario:          {result.mode}")
    print(f"Customer question: {result.question}")
    print(f"Agent response:    {result.response}")
    print(f"HTTP status:       {result.http_status}   (transport success)")
    print(f"Tool status:       {result.tool_status}   (tool execution success)")
    print(f"Validation:        {result.validation_result}")
    print(f"Requested/returned account suffix: {result.requested_suffix} / {result.returned_suffix}")
    print(f"Business outcome:  {result.business_outcome}")
    print(f"Request ID:        {result.request_id}")
    print(f"Trace ID:          {result.trace_id}\n")
    print_trace(memory)
    if exporting:
        print(f"\nIn Application Insights, open Transaction search and filter on operation_Id = {result.trace_id}")
        print("(or the Foundry portal: your project > Observability > Traces, and search for the trace ID).")
    else:
        print("\nOffline run: the trace above is local. Set APPLICATIONINSIGHTS_CONNECTION_STRING to export it.")


if __name__ == "__main__":
    main()
