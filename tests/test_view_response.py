import json
import sys

import pytest

import invoke_agent
import view_response


def test_invocation_saves_reply_and_full_response_for_viewer(monkeypatch, tmp_path, capsys):
    class Response:
        output_text = "Synthetic reply"

        def model_dump_json(self, *, indent):
            return json.dumps({"id": "resp_synthetic", "output": ["Synthetic reply"]}, indent=indent)

    calls = []
    monkeypatch.setattr(invoke_agent, "ROOT", tmp_path)
    monkeypatch.setattr(invoke_agent, "load_env", lambda: None)
    monkeypatch.setattr(invoke_agent, "invoke", lambda prompt: calls.append(prompt) or Response())
    monkeypatch.setattr(sys, "argv", ["invoke_agent.py", "--scenario", "balance"])
    invoke_agent.main()

    prompt = invoke_agent.SCENARIOS["balance"]
    assert calls == [prompt]
    assert json.loads((tmp_path / "outputs" / "last_reply.json").read_text(encoding="utf-8")) == {
        "prompt": prompt, "reply": "Synthetic reply",
    }
    assert "Synthetic reply" in capsys.readouterr().out

    monkeypatch.setattr(view_response, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["view_response.py"])
    view_response.main()
    assert json.loads(capsys.readouterr().out) == {"id": "resp_synthetic", "output": ["Synthetic reply"]}
    assert calls == [prompt]


def test_viewer_explains_when_old_invocations_have_no_saved_response(monkeypatch, tmp_path):
    monkeypatch.setattr(view_response, "ROOT", tmp_path)
    monkeypatch.setattr(sys, "argv", ["view_response.py"])

    with pytest.raises(SystemExit, match="Run invoke_agent.py"):
        view_response.main()
