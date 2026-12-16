import build_dashboard


def _span(kind, name, ms, **props):
    return {"Kind": kind, "Name": name, "DurationMs": ms, "Properties": props}


SYNTHETIC_TRACE = [
    _span("request", "POST /responses", 2400),
    _span("dependency", "chat gpt-4.1", 900, **{"gen_ai.usage.input_tokens": 310, "gen_ai.usage.output_tokens": 24}),
    _span(
        "dependency", "tool.lookup_account", 5,
        **{"tool.arguments": '{"owner_name": "Synthetic Owner"}', "tool.result": '{"balance_usd": 10}', "tool.found": "true"},
    ),
    _span("dependency", "chat gpt-4.1", 1100, **{"gen_ai.usage.input_tokens": 380, "gen_ai.usage.output_tokens": 61}),
    _span("dependency", "GET unrelated-http-call", 20),
]


def test_trace_steps_follow_request_model_tool_model_response_order():
    steps = build_dashboard.trace_steps(SYNTHETIC_TRACE)

    assert [s["kind"] for s in steps] == ["request", "model", "tool", "model", "response"]
    assert steps[1]["tokens_in"] == 310 and steps[3]["tokens_out"] == 61
    assert steps[2]["arguments"] == '{"owner_name": "Synthetic Owner"}'
    assert steps[-1]["ms"] == 2400


def test_render_trace_shows_latency_tokens_and_tool_details_and_escapes_html():
    rows = [dict(r) for r in SYNTHETIC_TRACE]
    rows[2]["Properties"] = {**rows[2]["Properties"], "tool.result": "<script>alert(1)</script>"}

    page = build_dashboard.render_trace(build_dashboard.trace_steps(rows))

    assert "tool.lookup_account" in page and "2,400 ms" in page
    assert "Tokens in: <b>310</b>" in page
    assert "&lt;script&gt;" in page and "<script>" not in page


def test_render_trace_without_tool_call_explains_what_to_do():
    assert "No trace with a tool call yet" in build_dashboard.render_trace(build_dashboard.trace_steps([]))
