"""Base Camp lab: an agent answer can be wrong even when every operational signal is green.

Everything here is synthetic and runs offline. The retrieval bug is injected deterministically and
the answer is composed by plain code, so no model call happens and none is traced. Only account
suffixes (last four digits) ever reach telemetry; full numbers stay inside the fixture.

    healthy        retrieval returns the requested account
    wrong_account  retrieval "succeeds" but returns a neighbouring account; nothing checks it
    guarded        same bug, but application validation blocks the answer before it is composed
"""

from __future__ import annotations

import os
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable

from opentelemetry import trace
from opentelemetry.trace import Status, StatusCode

from .accounts import ACCOUNTS

MODES = ("healthy", "wrong_account", "guarded")
QUESTION = "What is the balance of my checking account ending in 4578?"
SAFE_MESSAGE = "I couldn't verify the account information, so I can't provide a balance right now."

CUSTOMER_ID = "customer-demo-01"
AUTHORIZED_SUFFIXES = {CUSTOMER_ID: {"4578"}}

# Linda B.'s existing synthetic account ends in 4578; 5678 is its injected-bug neighbour.
_NEIGHBOUR = {
    "owner": "Pat Q.",
    "account_type": "Checking",
    "account_number": "01235678",
    "balance_usd": 1250,
    "notice": "active",
}
FIXTURE = {
    "4578": ACCOUNTS["linda b."],
    "5678": _NEIGHBOUR,
}

# Opt-in, synthetic-only: adds the retrieved balance to the tool span for classroom debugging.
DEBUG_ENV = "LAB_DEBUG_CAPTURE"


@dataclass
class LabResult:
    mode: str
    question: str
    response: str
    http_status: int
    tool_status: str
    validation_result: str
    balance_presented: bool
    requested_suffix: str
    returned_suffix: str
    trace_id: str
    request_id: str
    duration_ms: float
    business_outcome: str
    downstream_inputs: list = field(default_factory=list)


def requested_suffix(question: str) -> str:
    match = re.search(r"ending in (\d{4})", question)
    return match.group(1) if match else ""


def retrieve_account(requested: str, mode: str) -> dict:
    """Custom retrieval tool. In wrong_account/guarded mode it returns the neighbour, without error."""
    suffix = requested if mode == "healthy" else "5678"
    return {"status": "success", "record": FIXTURE[suffix], "suffix": suffix}


def validate_account_context(customer_id: str, requested: str, returned: str) -> str:
    """Application logic, not a tracing feature: identity must match the request and the caller."""
    if requested not in AUTHORIZED_SUFFIXES.get(customer_id, set()):
        return "unauthorized"
    return "match" if returned == requested else "mismatch"


def compose_answer(record: dict) -> str:
    """Stand-in for the model call: deterministic, so the lesson never depends on model wording."""
    return f"Your checking account balance is ${record['balance_usd']:,}."


def run_scenario(
    mode: str,
    question: str = QUESTION,
    *,
    tracer: trace.Tracer | None = None,
    responder: Callable[[dict], str] = compose_answer,
) -> LabResult:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    tracer = tracer or trace.get_tracer("account-lab")
    request_id = uuid.uuid4().hex[:12]
    requested = requested_suffix(question)
    started = time.perf_counter()
    downstream: list = []

    with tracer.start_as_current_span("invoke_agent") as root:
        root.set_attribute("gen_ai.operation.name", "invoke_agent")
        root.set_attribute("gen_ai.agent.name", "bank-assistant-lab")
        root.set_attribute("lab.scenario", mode)
        root.set_attribute("lab.request_id", request_id)

        with tracer.start_as_current_span("retrieve_account") as tool:
            tool.set_attribute("gen_ai.operation.name", "execute_tool")
            tool.set_attribute("gen_ai.tool.name", "retrieve_account")
            tool.set_attribute("lab.requested_account_suffix", requested)
            result = retrieve_account(requested, mode)
            returned = result["suffix"]
            tool.set_attribute("lab.returned_account_suffix", returned)
            tool.set_attribute("lab.tool_execution_status", result["status"])
            tool.set_attribute("lab.account_match", returned == requested)
            if os.environ.get(DEBUG_ENV) == "1":
                tool.set_attribute("lab.debug.balance_usd", result["record"]["balance_usd"])

        validation = "not_run"
        if mode == "guarded":
            with tracer.start_as_current_span("validate_account_context") as check:
                validation = validate_account_context(CUSTOMER_ID, requested, returned)
                check.set_attribute("lab.validation_result", validation)
                if validation != "match":
                    check.set_attribute("lab.business_validation_failed", True)
                    check.set_status(Status(StatusCode.ERROR, f"account validation: {validation}"))

        if validation in ("mismatch", "unauthorized"):
            with tracer.start_as_current_span("safe_response") as out:
                out.set_attribute("lab.balance_presented", False)
                response, presented = SAFE_MESSAGE, False
        else:
            with tracer.start_as_current_span("compose_answer") as out:
                out.set_attribute("lab.llm_used", False)
                out.set_attribute("lab.balance_presented", True)
                downstream.append(result["record"])
                response, presented = responder(result["record"]), True

        if not presented:
            outcome = "blocked"
        elif returned == requested:
            outcome = "correct"
        else:
            outcome = "unsafe_wrong_account"
        root.set_attribute("http.response.status_code", 200)
        root.set_attribute("lab.balance_presented", presented)
        root.set_attribute("lab.business_outcome", outcome)
        trace_id = format(root.get_span_context().trace_id, "032x")

    return LabResult(
        mode=mode, question=question, response=response, http_status=200,
        tool_status=result["status"], validation_result=validation, balance_presented=presented,
        requested_suffix=requested, returned_suffix=returned, trace_id=trace_id,
        request_id=request_id, duration_ms=(time.perf_counter() - started) * 1000,
        business_outcome=outcome, downstream_inputs=downstream,
    )
