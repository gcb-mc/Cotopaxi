import subprocess
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import deploy_agent
import setup_foundry


def test_setup_uses_repository_root_from_base_camp():
    root = Path(__file__).resolve().parents[1]
    assert Path(setup_foundry.__file__).resolve() == root / "camps" / "base-camp" / "setup" / "setup_foundry.py"
    assert setup_foundry.ROOT == root
    assert setup_foundry.ENV_FILE == root / ".env"


def _agent_details(kind):
    versions = {"latest": {"definition": {"kind": kind}}} if kind else {}
    return SimpleNamespace(as_dict=lambda: {"name": deploy_agent.AGENT_NAME, "versions": versions})


def test_agent_name_check_allows_unused_and_hosted_names(capsys):
    from azure.core.exceptions import ResourceNotFoundError

    missing = Mock(side_effect=ResourceNotFoundError("not found"))
    deploy_agent.check_agent_name(SimpleNamespace(agents=SimpleNamespace(get=missing)))
    assert "unused" in capsys.readouterr().out
    hosted = Mock(return_value=_agent_details("hosted"))
    deploy_agent.check_agent_name(SimpleNamespace(agents=SimpleNamespace(get=hosted)))
    assert "adds a new version" in capsys.readouterr().out
    assert hosted.call_args.kwargs == {"agent_name": "bank-assistant-hosted01"}


def test_agent_name_check_stops_before_build_for_prompt_agent():
    prompt = Mock(return_value=_agent_details("prompt"))
    with pytest.raises(SystemExit) as exc:
        deploy_agent.check_agent_name(SimpleNamespace(agents=SimpleNamespace(get=prompt)))
    assert "already used by a prompt agent" in str(exc.value)


@pytest.mark.parametrize("skip_install", [False, True])
def test_setup_syncs_selected_environment_from_lock(monkeypatch, tmp_path, skip_install):
    run = Mock(return_value=subprocess.CompletedProcess([], 0, stdout="", stderr=""))
    monkeypatch.setattr(setup_foundry, "UV", "uv")
    monkeypatch.setattr(setup_foundry, "run", run)
    env_path = tmp_path / ".venv-test"
    py = setup_foundry.step_venv(SimpleNamespace(venv=str(env_path), skip_install=skip_install))
    command = run.call_args_list[0].args[0]
    assert command[:3] == ["uv", "sync", "--locked"]
    assert ("--check" in command) is skip_install
    assert run.call_args_list[0].kwargs["env"]["UV_PROJECT_ENVIRONMENT"] == str(env_path.resolve())
    assert run.call_args_list[0].kwargs["cwd"] == setup_foundry.ROOT
    assert run.call_args_list[1].args[0][0] == str(py)


def test_setup_refuses_to_replace_incompatible_existing_environment(monkeypatch, tmp_path):
    env_path = tmp_path / ".venv-existing"
    executable = env_path / ("Scripts/python.exe" if setup_foundry.os.name == "nt" else "bin/python")
    executable.parent.mkdir(parents=True)
    executable.touch()
    run = Mock(return_value=subprocess.CompletedProcess([], 1, stdout="", stderr=""))
    monkeypatch.setattr(setup_foundry, "run", run)
    with pytest.raises(SystemExit):
        setup_foundry.step_venv(SimpleNamespace(venv=str(env_path), skip_install=False))
    assert run.call_count == 1
    assert executable.exists()


def test_setup_stops_on_stale_lock_or_unsynchronized_environment(monkeypatch, tmp_path):
    run = Mock(return_value=subprocess.CompletedProcess([], 1, stdout="", stderr="Lock mismatch"))
    monkeypatch.setattr(setup_foundry, "UV", "uv")
    monkeypatch.setattr(setup_foundry, "run", run)
    with pytest.raises(SystemExit):
        setup_foundry.step_venv(SimpleNamespace(venv=str(tmp_path / ".venv-test"), skip_install=True))
    assert run.call_count == 1


def test_subscription_choice_can_be_reselected_before_anything_changes(monkeypatch):
    subs = [{"id": "sub-a", "name": "Wrong", "isDefault": True}, {"id": "sub-b", "name": "Right"}]
    calls = []

    def fake_az(*args, **kwargs):
        calls.append(args)
        if args[:2] == ("account", "list"):
            return True, subs
        if args[:2] == ("provider", "show"):
            return True, "Registered"
        return True, ""

    picks, answers = iter([0, 1]), iter([False, True])
    monkeypatch.setattr(setup_foundry, "az", fake_az)
    monkeypatch.setattr(setup_foundry, "choose", lambda *a, **k: next(picks))
    monkeypatch.setattr(setup_foundry, "confirm", lambda *a, **k: next(answers))
    args = SimpleNamespace(subscription=None, yes=False, existing=False)
    assert setup_foundry.step_subscription(args)["id"] == "sub-b"
    assert [c for c in calls if c[:2] == ("account", "set")] == [("account", "set", "--subscription", "sub-b")]


def test_subscription_flag_skips_confirmation(monkeypatch):
    subs = [{"id": "sub-a", "name": "Only"}]
    monkeypatch.setattr(setup_foundry, "az", lambda *a, **k: (True, subs if a[:2] == ("account", "list") else "Registered"))
    monkeypatch.setattr(setup_foundry, "confirm", Mock(side_effect=AssertionError("must not prompt")))
    args = SimpleNamespace(subscription="Only", yes=False, existing=False)
    assert setup_foundry.step_subscription(args)["id"] == "sub-a"


def test_app_insights_found_without_cli_extension(monkeypatch):
    found = [{"name": "other", "rg": "rg-b", "loc": "eastus", "id": "/other"},
             {"name": "mine", "rg": "RG-A", "loc": "eastus", "id": "/mine"}]
    shown = {"id": "/mine", "name": "mine"}
    labels = {}

    def fake_az(*a, **k):
        if a[:2] == ("extension", "add"):
            return False, "download blocked"
        if a[:2] == ("resource", "list"):
            return True, list(found)
        if a[:2] == ("resource", "show"):
            return True, shown
        raise AssertionError(f"extension command used: {a}")

    def fake_choose(prompt, options, args, count):
        labels["options"] = options
        return 0

    monkeypatch.setattr(setup_foundry, "az", fake_az)
    monkeypatch.setattr(setup_foundry, "choose", fake_choose)
    cfg = {"rg": "rg-a", "account": "acct", "location": "eastus"}
    args = SimpleNamespace(skip_app_insights=False, app_insights=None, yes=False)
    setup_foundry.step_observability(args, cfg)
    assert labels["options"][0].startswith("mine")
    assert cfg["appinsights_id"] == "/mine"


def test_roles_accept_old_or_new_foundry_user_name_and_grant_by_id(monkeypatch):
    monkeypatch.setattr(setup_foundry, "record", Mock())
    cfg = {"oid": "me", "ptype": "User", "account_id": "/acct", "subscription": "s", "appinsights_id": ""}

    monkeypatch.setattr(setup_foundry, "has_role", lambda oid, scope, names: names & {"Azure AI User"})
    setup_foundry.step_roles(SimpleNamespace(), cfg, {})
    assert setup_foundry.record.call_args_list[0].args[0] == "PASS"

    calls = []
    monkeypatch.setattr(setup_foundry, "has_role", lambda oid, scope, names: set())
    monkeypatch.setattr(setup_foundry, "az", lambda *a, **k: (calls.append(a), (True, ""))[1])
    setup_foundry.step_roles(SimpleNamespace(), cfg, {})
    assert setup_foundry.FOUNDRY_USER_ROLE_ID in calls[0]


def _agent_role_calls(monkeypatch, assigned_scopes):
    account = "/subscriptions/s/resourceGroups/rg/providers/Microsoft.CognitiveServices/accounts/acct"
    project = f"{account}/projects/proj"
    calls = []

    def fake_az(*args, **kwargs):
        calls.append(args)
        if args[:3] == ("role", "assignment", "list"):
            scope = args[args.index("--scope") + 1]
            assert "--include-inherited" in args
            roles = assigned_scopes.get(scope, [])
            if scope == project:
                roles = roles + assigned_scopes.get(account, [])
            return True, roles
        if args[:3] == ("role", "assignment", "create"):
            return False, "permission denied"
        raise AssertionError(f"Unexpected Azure CLI call: {args}")

    monkeypatch.setattr(setup_foundry, "az", fake_az)
    monkeypatch.setattr(setup_foundry, "record", Mock())
    cfg = {"oid": "me", "ptype": "User", "account_id": account, "project": "proj", "subscription": "s",
           "appinsights_id": ""}
    setup_foundry.step_roles(SimpleNamespace(), cfg, {})
    result = [call.args for call in setup_foundry.record.call_args_list if call.args[1] == "Build/run agents"][-1]
    return account, project, calls, result


@pytest.mark.parametrize("assigned_at", ["project", "account"])
def test_roles_accept_project_scoped_or_inherited_agent_access_without_granting(monkeypatch, assigned_at):
    account = "/subscriptions/s/resourceGroups/rg/providers/Microsoft.CognitiveServices/accounts/acct"
    scope = f"{account}/projects/proj" if assigned_at == "project" else account
    _, _, calls, result = _agent_role_calls(monkeypatch, {scope: ["Foundry User"]})
    assert result[0] == "PASS"
    assert not any(call[:3] == ("role", "assignment", "create") for call in calls)


def test_roles_report_project_scoped_guidance_when_agent_access_is_missing(monkeypatch):
    _, project, calls, result = _agent_role_calls(monkeypatch, {})
    grants = [call for call in calls if call[:3] == ("role", "assignment", "create")]
    assert len(grants) == 1
    assert grants[0][grants[0].index("--scope") + 1] == project
    assert setup_foundry.FOUNDRY_USER_ROLE_ID in grants[0]
    assert result[0] == "FAIL"
    assert "'Foundry User' on proj" in result[2]


def test_roles_recognize_inherited_trace_access_at_linked_workspace(monkeypatch):
    appinsights_id = "/subscriptions/s/resourceGroups/rg/providers/Microsoft.Insights/components/app"
    workspace_id = "/subscriptions/s/resourceGroups/rg/providers/Microsoft.OperationalInsights/workspaces/logs"
    workspace_queries = []

    def fake_az(*args, **kwargs):
        if args[:2] == ("resource", "show"):
            return True, {"properties": {"WorkspaceResourceId": workspace_id}}
        if args[:3] == ("role", "assignment", "list"):
            scope = args[args.index("--scope") + 1]
            if scope == workspace_id:
                workspace_queries.append(args)
                return True, ["Log Analytics Reader"]
            return True, []
        if args[:3] == ("role", "assignment", "create"):
            return True, ""
        raise AssertionError(f"Unexpected Azure CLI call: {args}")

    monkeypatch.setattr(setup_foundry, "az", fake_az)
    monkeypatch.setattr(setup_foundry, "record", Mock())
    cfg = {"oid": "me", "ptype": "User", "account_id": "/account", "subscription": "s",
           "appinsights_id": appinsights_id}

    setup_foundry.step_roles(SimpleNamespace(), cfg, {})

    assert len(workspace_queries) == 1
    assert "--include-inherited" in workspace_queries[0]
    trace_result = next(call.args for call in setup_foundry.record.call_args_list
                        if call.args[1] == "View traces")
    assert trace_result[:2] == ("PASS", "View traces")


def test_roles_do_not_accept_component_only_trace_access(monkeypatch):
    appinsights_id = "/subscriptions/s/resourceGroups/rg/providers/Microsoft.Insights/components/app"
    workspace_id = "/subscriptions/s/resourceGroups/rg/providers/Microsoft.OperationalInsights/workspaces/logs"
    assignments = []
    grants = []

    def fake_az(*args, **kwargs):
        if args[:2] == ("resource", "show"):
            return True, {"properties": {"workspaceresourceid": workspace_id}}
        if args[:3] == ("role", "assignment", "list"):
            scope = args[args.index("--scope") + 1]
            assignments.append(scope)
            return (True, ["Log Analytics Reader"]) if scope == appinsights_id else (True, [])
        if args[:3] == ("role", "assignment", "create"):
            grants.append(args)
            return False, "permission denied"
        raise AssertionError(f"Unexpected Azure CLI call: {args}")

    monkeypatch.setattr(setup_foundry, "az", fake_az)
    monkeypatch.setattr(setup_foundry, "record", Mock())
    cfg = {"oid": "me", "ptype": "User", "account_id": "/account", "subscription": "s",
           "appinsights_id": appinsights_id}

    setup_foundry.step_roles(SimpleNamespace(), cfg, {})

    assert workspace_id in assignments
    assert appinsights_id not in assignments
    trace_grants = [args for args in grants
                    if args[args.index("--role") + 1] == "Log Analytics Reader"]
    assert len(trace_grants) == 1
    assert trace_grants[0][trace_grants[0].index("--scope") + 1] == workspace_id
    trace_result = next(call.args for call in setup_foundry.record.call_args_list
                        if call.args[1] == "View traces")
    assert trace_result[0] == "FAIL"
    assert "Log Analytics Reader" in trace_result[2]
    assert workspace_id in trace_result[2]


@pytest.mark.parametrize("lookup_result", [(False, "not found"), (True, {"properties": {}})])
def test_roles_report_unresolved_linked_workspace_without_granting(monkeypatch, lookup_result):
    grants = []

    def fake_az(*args, **kwargs):
        if args[:2] == ("resource", "show"):
            return lookup_result
        if args[:3] == ("role", "assignment", "list"):
            return True, []
        if args[:3] == ("role", "assignment", "create"):
            grants.append(args)
            return True, ""
        raise AssertionError(f"Unexpected Azure CLI call: {args}")

    monkeypatch.setattr(setup_foundry, "az", fake_az)
    monkeypatch.setattr(setup_foundry, "record", Mock())
    cfg = {"oid": "me", "ptype": "User", "account_id": "/account", "subscription": "s",
           "appinsights_id": "/app"}

    setup_foundry.step_roles(SimpleNamespace(), cfg, {})

    trace_result = next(call.args for call in setup_foundry.record.call_args_list
                        if call.args[1] == "View traces")
    assert trace_result[0] == "WARN"
    assert "verify Application Insights is connected" in trace_result[2]
    assert not any(args[args.index("--role") + 1] == "Log Analytics Reader" for args in grants)


def test_roles_report_missing_application_insights(monkeypatch):
    monkeypatch.setattr(setup_foundry, "has_role", lambda *args: {"Foundry User"})
    monkeypatch.setattr(setup_foundry, "record", Mock())
    cfg = {"oid": "me", "ptype": "User", "account_id": "/account", "subscription": "s",
           "appinsights_id": ""}

    setup_foundry.step_roles(SimpleNamespace(), cfg, {})

    trace_result = next(call.args for call in setup_foundry.record.call_args_list
                        if call.args[1] == "View traces")
    assert trace_result[0] == "WARN"
    assert "connect one to a Log Analytics workspace" in trace_result[2]


def test_acr_build_uses_workspace_context_and_linux_platform(monkeypatch):
    run = Mock(return_value=SimpleNamespace(returncode=0))
    monkeypatch.setattr(deploy_agent.shutil, "which", lambda name: "az")
    monkeypatch.setattr(deploy_agent.subprocess, "run", run)
    assert deploy_agent.build_image("synthetic", "baseline") == "synthetic.azurecr.io/bank-assistant-hosted01:baseline"
    command = run.call_args.args[0]
    assert command[-1] == str(deploy_agent.ROOT)
    assert command[command.index("--file") + 1] == str(
        Path("camps") / "camp-1" / "agent-definition" / "Dockerfile"
    )
    assert command[command.index("--platform") + 1] == "linux/amd64"
    assert run.call_args.kwargs["cwd"] == deploy_agent.ROOT
