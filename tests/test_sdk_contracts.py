import importlib
import json

import httpx
import pytest
from azure.ai.projects import AIProjectClient
from azure.ai.projects.models import (
    AgentEndpointProtocol,
    ContainerConfiguration,
    HostedAgentDefinition,
    ProtocolVersionRecord,
)
from azure.core.credentials import AccessToken

import _common
import invoke_agent


class SyntheticCredential:
    def get_token(self, *args, **kwargs):
        return AccessToken("synthetic-offline-token", 4102444800)


@pytest.mark.parametrize("agent_name", [None, "bank_assistant"])
def test_responses_round_trip_without_azure(agent_name):
    requests = []

    def respond(request):
        requests.append(request)
        return httpx.Response(200, json={
            "id": "resp_synthetic", "object": "response", "created_at": 0,
            "status": "completed", "model": "synthetic-model",
            "output": [{
                "type": "message", "id": "msg_synthetic", "role": "assistant", "status": "completed",
                "content": [{"type": "output_text", "text": "Synthetic reply", "annotations": []}],
            }],
        })

    with AIProjectClient(
        endpoint="https://synthetic.services.ai.azure.com/api/projects/workshop",
        credential=SyntheticCredential(),
        allow_preview=agent_name is not None,
    ) as project:
        with project.get_openai_client(
            agent_name=agent_name,
            http_client=httpx.Client(transport=httpx.MockTransport(respond)),
        ) as client:
            response = client.responses.create(model="synthetic-model", input="Synthetic request")
    assert response.output_text == "Synthetic reply"
    assert json.loads(response.model_dump_json())["id"] == "resp_synthetic"
    assert len(requests) == 1
    expected = "/agents/bank_assistant/endpoint/protocols/openai/responses" if agent_name else "/openai/v1/responses"
    assert requests[0].url.path.endswith(expected)
    assert json.loads(requests[0].content)["model"] == "synthetic-model"


def test_hosted_agent_definition_serializes_existing_protocol():
    definition = HostedAgentDefinition(
        protocol_versions=[ProtocolVersionRecord(protocol=AgentEndpointProtocol.RESPONSES, version="2.0.0")],
        cpu="1", memory="2Gi",
        container_configuration=ContainerConfiguration(image="synthetic.invalid/agent:baseline"),
        environment_variables={"INSTRUCTIONS_VARIANT": "baseline"},
    ).as_dict()
    assert definition["kind"] == "hosted"
    assert definition["container_configuration"]["image"] == "synthetic.invalid/agent:baseline"
    assert definition["protocol_versions"] == [{"protocol": "responses", "version": "2.0.0"}]


def test_project_client_defaults_to_ga_and_invocation_opts_into_preview(monkeypatch):
    calls = []

    class Project:
        def __init__(self, **kwargs):
            calls.append(kwargs)

        def get_openai_client(self, **kwargs):
            assert kwargs == {"agent_name": "bank-assistant-hosted01"}
            return self

        @property
        def responses(self):
            return self

        def create(self, **kwargs):
            assert kwargs == {"model": "synthetic-model", "input": "Synthetic prompt"}
            return type("Response", (), {"output_text": "Synthetic reply"})()

    monkeypatch.setattr("azure.ai.projects.AIProjectClient", Project)
    monkeypatch.setattr(_common, "credential", SyntheticCredential)
    monkeypatch.setenv("PROJECT_ENDPOINT", "https://synthetic.invalid/api/projects/workshop")
    monkeypatch.setenv("MODEL_DEPLOYMENT_NAME", "synthetic-model")
    _common.project_client()
    assert calls[-1]["allow_preview"] is False
    assert invoke_agent.ask("Synthetic prompt") == "Synthetic reply"
    assert calls[-1]["allow_preview"] is True


@pytest.mark.parametrize("module", [
    "azure.ai.evaluation", "azure.identity", "azure.monitor.opentelemetry",
    "azure.monitor.query", "opentelemetry.sdk", "azure.ai.agentserver.responses",
    "opentelemetry.instrumentation.openai_v2",
])
def test_setup_sdk_imports(module):
    importlib.import_module(module)
