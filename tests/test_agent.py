import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import pytest
from src import server
from src.accounts import lookup_account


@pytest.mark.parametrize("owner,notice", [("Daniel M.", "inactive"), ("Michelle C.", "active")])
def test_handler_preserves_tool_round_trip(monkeypatch, owner, notice):
    call = SimpleNamespace(
        type="function_call", name="lookup_account",
        arguments=json.dumps({"owner_name": owner}), call_id="synthetic-call",
    )
    create = Mock(side_effect=[
        SimpleNamespace(output=[call]),
        SimpleNamespace(output=[], output_text="Synthetic final response"),
    ])
    monkeypatch.setattr(server, "_client", lambda: SimpleNamespace(responses=SimpleNamespace(create=create)))
    monkeypatch.setattr(server, "TextResponse", lambda context, request, *, text: text)
    context = SimpleNamespace(get_input_text=AsyncMock(return_value=f"User: {owner} What is my balance?"))
    result = asyncio.run(server.handler(object(), context, asyncio.Event()))
    assert result == "Synthetic final response"
    tool_output = create.call_args_list[1].kwargs["input"][-1]
    assert tool_output["type"] == "function_call_output"
    assert tool_output["call_id"] == "synthetic-call"
    assert json.loads(tool_output["output"]) == lookup_account(owner)
    assert json.loads(tool_output["output"])["notice"] == notice
    assert create.call_count == 2
    assert create.call_args.kwargs["instructions"] == server.INSTRUCTIONS


def test_handler_keeps_tool_loop_bounded(monkeypatch):
    call = SimpleNamespace(type="function_call", name="lookup_account",
                           arguments='{"owner_name":"Daniel M."}', call_id="synthetic-call")
    create = Mock(return_value=SimpleNamespace(output=[call]))
    monkeypatch.setattr(server, "_client", lambda: SimpleNamespace(responses=SimpleNamespace(create=create)))
    monkeypatch.setattr(server, "TextResponse", lambda context, request, *, text: text)
    context = SimpleNamespace(get_input_text=AsyncMock(return_value="Synthetic request"))
    result = asyncio.run(server.handler(object(), context, asyncio.Event()))
    assert result == "Sorry, I could not complete that request."
    assert create.call_count == 4
