"""Hosted agent 'bank-assistant-hosted01' using the Responses protocol.

The protocol library bundles OpenTelemetry and exports to Application Insights when the
platform injects APPLICATIONINSIGHTS_CONNECTION_STRING, so no telemetry setup is needed here.
"""

from __future__ import annotations

import asyncio
import json
import os

from azure.ai.agentserver.responses import (
    CreateResponse,
    ResponseContext,
    ResponsesAgentServerHost,
    TextResponse,
)
from azure.ai.projects import AIProjectClient
from azure.identity import DefaultAzureCredential
from opentelemetry import trace

from .accounts import TOOL_SCHEMA, lookup_account
from .instructions import VARIANTS

MODEL = os.environ.get("MODEL_DEPLOYMENT_NAME", "gpt-4.1")
INSTRUCTIONS = VARIANTS[os.environ.get("INSTRUCTIONS_VARIANT", "baseline")]

app = ResponsesAgentServerHost()
tracer = trace.get_tracer("bank-assistant")
_openai = None


def _client():
    global _openai
    if _openai is None:
        project = AIProjectClient(
            endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
            credential=DefaultAzureCredential(),
        )
        _openai = project.get_openai_client()
    return _openai


def _run_tool(call) -> str:
    """Run the lookup tool inside its own span so it shows up in the trace."""
    args = json.loads(call.arguments)
    with tracer.start_as_current_span("tool.lookup_account") as span:
        span.set_attribute("tool.name", call.name)
        span.set_attribute("tool.arguments", json.dumps(args))
        result = lookup_account(args.get("owner_name", ""))
        span.set_attribute("tool.found", "error" not in result)
        output = json.dumps(result)
        span.set_attribute("tool.result", output)
        return output


@app.response_handler
async def handler(request: CreateResponse, context: ResponseContext, _cancellation_signal):
    user_input = await context.get_input_text() or ""
    client = _client()
    messages = [{"role": "user", "content": user_input}]

    for _ in range(4):  # bounded tool loop
        response = await asyncio.to_thread(
            client.responses.create,
            model=MODEL,
            instructions=INSTRUCTIONS,
            input=messages,
            tools=[TOOL_SCHEMA],
        )
        calls = [item for item in response.output if item.type == "function_call"]
        if not calls:
            return TextResponse(context, request, text=response.output_text)
        messages += list(response.output)
        for call in calls:
            messages.append(
                {"type": "function_call_output", "call_id": call.call_id, "output": _run_tool(call)}
            )

    return TextResponse(context, request, text="Sorry, I could not complete that request.")


if __name__ == "__main__":
    app.run()
