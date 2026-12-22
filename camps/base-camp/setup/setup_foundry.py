"""Baseline setup for building, tracing, and evaluating Foundry agents.

Run from the repository root with uv and the locked Python 3.12 environment:

    uv run --locked python camps/base-camp/setup/setup_foundry.py
    uv run --locked python camps/base-camp/setup/setup_foundry.py --existing
    uv run --locked python camps/base-camp/setup/setup_foundry.py --help

Interactive flow: choose sign-in (continue / browser / device code), choose a
subscription, choose or create a Foundry project, choose or create a model
deployment, choose or create Application Insights. Every flag below skips its
menu, and --yes accepts defaults for automation.

Steps (each is validated before the next one runs):
  1. Local tools        Python version, uv, Azure CLI
  2. Virtual env        uv sync --locked (shared workspace lockfile)
  3. Azure sign-in      existing session, device code, or service principal
  4. Subscription       choose and select; check provider registration
  5. Foundry project    create new, or validate an existing project/model
  6. Model deployment   create (new) or confirm (existing)
  7. Observability      Application Insights for traces (optional)
  8. Role checks        verify (and try to grant) the roles each task needs
  9. Data-plane check   call the project endpoint from the venv
 10. Write .env         non-secret settings for the guide's scripts

No secrets are written to disk. A service principal secret is read only from
the AZURE_CLIENT_SECRET environment variable, never from command-line args.
"""
from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import sysconfig
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ENV_FILE = ROOT / ".env"
API_VERSION = "2025-06-01"
NAME_RE = re.compile(r"^[a-z][a-z0-9-]{1,22}[a-z0-9]$")

RESULTS: list[tuple[str, str, str]] = []


# ----------------------------------------------------------------- helpers
def say(msg: str = "") -> None:
    print(msg, flush=True)


def record(status: str, name: str, detail: str = "") -> None:
    RESULTS.append((status, name, detail))
    icon = {"PASS": "[ok]  ", "WARN": "[warn]", "FAIL": "[FAIL]", "INFO": "[..]  "}[status]
    say(f"{icon} {name}" + (f": {detail}" if detail else ""))


def fail(name: str, detail: str, fix: str = "") -> None:
    record("FAIL", name, detail)
    if fix:
        say(f"       Fix: {fix}")
    summary()
    sys.exit(1)


def ask(prompt: str, default: str | None = None, args=None) -> str:
    if args is not None and args.yes:
        if default is None:
            fail("Input needed", f"'{prompt}' has no default in --yes mode", "Pass it as a flag.")
        return default
    suffix = f" [{default}]" if default else ""
    value = input(f"{prompt}{suffix}: ").strip()
    return value or (default or "")


def choose(title: str, options: list[str], args, default: int = 0) -> int:
    """Numbered menu in the style of `az` prompts. Returns the 0-based index."""
    if args.yes:
        return default
    say(f"\n{title}")
    for i, opt in enumerate(options, 1):
        say(f"  {i}. {opt}")
    while True:
        raw = input(f"Choose 1-{len(options)} [{default + 1}]: ").strip()
        if not raw:
            return default
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return int(raw) - 1
        say("  Enter one of the numbers above.")


def confirm(prompt: str, default: bool, args) -> bool:
    if args.yes:
        return default
    value = input(f"{prompt} [{'Y/n' if default else 'y/N'}]: ").strip().lower()
    return default if not value else value.startswith("y")


def run(cmd: list[str], check: bool = False, **kw) -> subprocess.CompletedProcess:
    proc = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if check and proc.returncode:
        raise RuntimeError((proc.stderr or proc.stdout).strip())
    return proc


AZ = shutil.which("az") or shutil.which("az.cmd")
UV = shutil.which("uv")
# Role ID of "Foundry User" (formerly "Azure AI User"); the ID is stable across the rename
FOUNDRY_USER_ROLE_ID = "53ca6127-db72-4b80-b1b0-d745d6d5456d"


def az(*args: str, parse: bool = True):
    """Run an az command. Returns (ok, parsed output or error text)."""
    proc = run([AZ, *args, "--only-show-errors", *(["-o", "json"] if parse else [])])
    if proc.returncode:
        return False, (proc.stderr or proc.stdout).strip()
    out = proc.stdout.strip()
    if parse and out:
        try:
            return True, json.loads(out)
        except json.JSONDecodeError:
            pass
    return True, out


def token_claims() -> dict:
    ok, tok = az("account", "get-access-token", "--resource", "https://management.azure.com/",
                 "--query", "accessToken", "-o", "tsv", parse=False)
    if not ok:
        return {}
    try:
        payload = tok.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        return json.loads(base64.urlsafe_b64decode(payload))
    except (IndexError, ValueError):
        return {}


# ------------------------------------------------------------------ steps
def step_tools(args) -> None:
    say("\n== 1. Local tools ==")
    if sys.version_info[:2] != (3, 12):
        fail("Python", f"{sys.version.split()[0]} found; this lock targets Python 3.12",
             "Run uv sync --locked, then uv run --locked python camps/base-camp/setup/setup_foundry.py")
    record("PASS", "Python", sys.version.split()[0])
    if not UV:
        fail("uv", "Not found on PATH", "Install uv: https://docs.astral.sh/uv/getting-started/installation/")
    proc = run([UV, "--version"])
    if proc.returncode:
        fail("uv", (proc.stderr or proc.stdout).strip())
    record("PASS", "uv", proc.stdout.strip())
    if not AZ:
        fail("Azure CLI", "'az' not found on PATH",
             "Install from https://learn.microsoft.com/cli/azure/install-azure-cli, then reopen the terminal")
    ok, ver = az("version")
    record("PASS", "Azure CLI", ver.get("azure-cli", "unknown") if ok and isinstance(ver, dict) else "installed")


def step_venv(args) -> Path:
    say("\n== 2. Virtual environment and packages ==")
    venv = Path(args.venv).resolve()
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if py.exists():
        check = (
            "import sys,sysconfig; sys.exit(0 if sys.version_info[:2] == (3, 12) "
            f"and sysconfig.get_platform() == {sysconfig.get_platform()!r} else 1)"
        )
        proc = run([str(py), "-c", check])
        if proc.returncode:
            fail("Virtual environment", f"{venv} does not match Python 3.12 / {sysconfig.get_platform()}",
                 "Preserve it and select a fresh path with UV_PROJECT_ENVIRONMENT and --venv.")
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(venv)}
    cmd = [UV, "sync", "--locked", "--project", str(ROOT), "--python", sys.executable]
    if args.skip_install:
        cmd.append("--check")
    say("Checking locked environment ..." if args.skip_install else "Syncing packages from uv.lock ...")
    proc = run(cmd, cwd=ROOT, env=env)
    if proc.returncode:
        fail("Locked environment", (proc.stderr or proc.stdout).strip()[-1000:],
             "Run uv sync --locked for the same environment. For Windows ARM64 use the x64 instructions in prerequisites.")
    record("PASS", "Virtual environment", str(venv))
    check = "import azure.ai.projects, azure.identity, azure.monitor.opentelemetry, azure.monitor.query, azure.ai.evaluation, opentelemetry.sdk"
    proc = run([str(py), "-c", check])
    if proc.returncode:
        fail("Package import check", proc.stderr.strip()[-600:])
    record("PASS", "Packages locked and importable", "uv.lock")
    return py


def step_login(args) -> dict:
    say("\n== 3. Azure sign-in ==")
    ok, acct = az("account", "show")
    wants_sp = bool(os.environ.get("AZURE_CLIENT_ID") and os.environ.get("AZURE_CLIENT_SECRET")) or args.service_principal
    if wants_sp:
        cid, secret = os.environ.get("AZURE_CLIENT_ID"), os.environ.get("AZURE_CLIENT_SECRET")
        tenant = args.tenant or os.environ.get("AZURE_TENANT_ID")
        if not (cid and secret and tenant):
            fail("Service principal", "Need AZURE_CLIENT_ID, AZURE_CLIENT_SECRET (env) and --tenant/AZURE_TENANT_ID",
                 "Set the environment variables and re-run")
        proc = run([AZ, "login", "--service-principal", "-u", cid, "-p", secret, "--tenant", tenant,
                    "--only-show-errors", "-o", "json"])
        if proc.returncode:
            fail("Service principal login", proc.stderr.strip()[-400:], "Verify the client ID, secret and tenant")
        record("PASS", "Signed in as service principal", cid)
    else:
        usable = ok and isinstance(acct, dict) and (not args.tenant or acct.get("tenantId") == args.tenant)
        options = ["Sign in with the browser", "Sign in with a device code (remote or headless terminal)"]
        if usable:
            who = acct.get("user", {}).get("name", "unknown")
            options.insert(0, f"Continue as {who} (tenant {acct.get('tenantId', '?')})")
        default = 1 if args.use_device_code and not usable else 0
        pick = choose("Azure sign-in", options, args, default)
        if usable and pick == 0:
            record("PASS", "Existing az session", who)
            return az("account", "show")[1]
        use_device = options[pick].startswith("Sign in with a device code") or args.use_device_code
        tenant = args.tenant
        if not tenant and not args.yes:
            tenant = ask("Tenant ID (leave blank for your default; needed for guest accounts)") or None
        cmd = [AZ, "login", "--only-show-errors", "-o", "json"]
        if tenant:
            cmd += ["--tenant", tenant]
        if use_device:
            cmd.append("--use-device-code")
        proc = subprocess.run(cmd)  # interactive; inherit the terminal
        if proc.returncode:
            fail("az login", "Sign-in did not complete",
                 "Retry with --use-device-code, or use a service principal via env vars")
        record("PASS", "az login completed")
    ok, acct = az("account", "show")
    if not ok:
        fail("Azure session", "Could not read the signed-in account after login")
    return acct


def step_subscription(args) -> dict:
    say("\n== 4. Subscription ==")
    ok, subs = az("account", "list", "--query", "[?state=='Enabled']")
    if not ok or not subs:
        fail("Subscriptions", "No enabled subscriptions visible to this identity",
             "Check the tenant (--tenant) or ask an admin for access")
    choice = args.subscription
    while True:
        if not choice:
            default = next((i for i, s in enumerate(subs) if s.get("isDefault")), 0)
            labels = [f"{s['name']} ({s['id']})" + ("  <- current" if s.get("isDefault") else "") for s in subs]
            choice = subs[choose("Select a subscription", labels, args, default)]["id"]
        match = next((s for s in subs if choice.lower() in (s["id"].lower(), s["name"].lower())), None)
        if not match:
            fail("Subscription", f"'{choice}' not found among enabled subscriptions", "Run: az account list -o table")
        # Nothing is changed until the choice is confirmed: az account set and provider registration come after.
        if args.subscription or confirm(f"Use subscription {match['name']} ({match['id']})?", True, args):
            break
        choice = None
    ok, msg = az("account", "set", "--subscription", match["id"], parse=False)
    if not ok:
        fail("Subscription", msg)
    record("PASS", "Subscription selected", f"{match['name']} ({match['id']})")
    for provider in ("Microsoft.CognitiveServices", "Microsoft.Insights", "Microsoft.OperationalInsights"):
        ok, state = az("provider", "show", "-n", provider, "--query", "registrationState", "-o", "tsv", parse=False)
        if ok and state == "Registered":
            record("PASS", f"Provider {provider}", "Registered")
        elif args.existing or not args.yes:
            record("WARN", f"Provider {provider}", state or "unknown")
            ok, msg = az("provider", "register", "-n", provider, "--wait", parse=False)
            if ok:
                record("PASS", f"Provider {provider}", "Registered now")
            else:
                say("       Could not register it (needs Contributor/Owner); continuing in case you only reuse resources")
        else:
            ok, msg = az("provider", "register", "-n", provider, "--wait", parse=False)
            if ok:
                record("PASS", f"Provider {provider}", "Registered now")
            else:
                fail(f"Provider {provider}", msg,
                     "Needs Contributor/Owner on the subscription to register resource providers")
    return match


def principal(claims: dict, account: dict) -> tuple[str, str]:
    oid = claims.get("oid", "")
    is_sp = account.get("user", {}).get("type") == "servicePrincipal"
    return oid, "ServicePrincipal" if is_sp else "User"


def has_role(oid: str, scope: str, names: set[str]) -> set[str]:
    ok, rows = az("role", "assignment", "list", "--assignee", oid, "--scope", scope,
                  "--include-inherited", "--query", "[].roleDefinitionName")
    return names & set(rows) if ok and isinstance(rows, list) else set()


def linked_workspace_id(appinsights_id: str) -> str:
    ok, component = az("resource", "show", "--ids", appinsights_id)
    if not ok or not isinstance(component, dict):
        return ""
    properties = component.get("properties")
    if not isinstance(properties, dict):
        return ""
    workspace_id = next((value for key, value in properties.items()
                         if key.lower() == "workspaceresourceid" and isinstance(value, str)), "")
    workspace_id = workspace_id.strip()
    if "/providers/microsoft.operationalinsights/workspaces/" not in workspace_id.lower():
        return ""
    return workspace_id


def step_project(args, sub: dict, account: dict) -> dict:
    say("\n== 5. Foundry project ==")
    sid = sub["id"]
    claims = token_claims()
    oid, ptype = principal(claims, account)
    cfg = {"subscription": sid, "tenant": sub["tenantId"], "oid": oid, "ptype": ptype}

    if not oid:
        record("WARN", "Signed-in identity", "Could not read object ID; role checks will be limited")

    if not args.existing and not args.name and not args.yes:
        ok, accts = az("cognitiveservices", "account", "list", "--query",
                       "[?kind=='AIServices'].{name:name,rg:resourceGroup,loc:location,id:id}")
        found_projects = []
        for a in (accts if ok and isinstance(accts, list) else []):
            ok, names = az("rest", "--method", "get", "--url",
                           f"https://management.azure.com{a['id']}/projects?api-version={API_VERSION}",
                           "--query", "value[].name")
            for n in (names if ok and isinstance(names, list) else []):
                found_projects.append((a, n.split("/")[-1]))
        if found_projects:
            labels = [f"{a['name']} / {p}  ({a['rg']}, {a['loc']})" for a, p in found_projects]
            pick = choose("Foundry project", labels + ["Create a new Foundry project"], args, len(labels))
            if pick < len(found_projects):
                a, p = found_projects[pick]
                args.existing = True
                args.project_endpoint = f"https://{a['name']}.services.ai.azure.com/api/projects/{p}"
        else:
            say("\nNo Foundry projects found in this subscription; a new one will be created.")

    if args.existing:
        endpoint = args.project_endpoint or ask(
            "Existing project endpoint (https://<account>.services.ai.azure.com/api/projects/<project>)", args=args)
        m = re.match(r"https://([^./]+)\.services\.ai\.azure\.com/api/projects/([^/?#]+)", endpoint or "")
        if not m:
            fail("Project endpoint", f"'{endpoint}' is not a Foundry project endpoint",
                 "Copy it from the Foundry portal: project Overview > Endpoints")
        cfg["account"], cfg["project"], cfg["endpoint"] = m.group(1), m.group(2), endpoint.rstrip("/")
        ok, found = az("cognitiveservices", "account", "list", "--query",
                       f"[?name=='{cfg['account']}'].{{id:id,rg:resourceGroup,loc:location}}")
        if not ok or not found:
            fail("Foundry resource", f"Account '{cfg['account']}' not found in this subscription",
                 "Select the subscription that contains it (--subscription)")
        cfg["rg"], cfg["location"], cfg["account_id"] = found[0]["rg"], found[0]["loc"], found[0]["id"]
        record("PASS", "Existing Foundry resource", f"{cfg['account']} / {cfg['project']} ({cfg['rg']})")
        return cfg

    # new project
    name = args.name or ask("Base name for new resources (lowercase, 3-24 chars)", "cotopaxi-foundry", args)
    if not NAME_RE.match(name):
        fail("Name", f"'{name}' invalid", "Use lowercase letters, digits and hyphens; start with a letter")
    cfg["rg"] = args.resource_group or ask("Resource group", f"rg-{name}", args)
    cfg["location"] = args.location or ask("Azure region (must support your model)", "eastus2", args)
    cfg["account"] = f"{name}-ai"
    cfg["project"] = f"{name}-project"

    ok, msg = az("group", "create", "-n", cfg["rg"], "-l", cfg["location"], "--query", "name", "-o", "tsv", parse=False)
    if not ok:
        fail("Resource group", msg, "You need Contributor (or Owner) on the subscription to create resource groups")
    record("PASS", "Resource group", cfg["rg"])

    base = f"https://management.azure.com/subscriptions/{sid}/resourceGroups/{cfg['rg']}/providers/Microsoft.CognitiveServices/accounts/{cfg['account']}"
    acct_body = {"location": cfg["location"], "kind": "AIServices", "sku": {"name": "S0"},
                 "identity": {"type": "SystemAssigned"},
                 "properties": {"allowProjectManagement": True, "customSubDomainName": cfg["account"]}}
    proj_body = {"location": cfg["location"], "identity": {"type": "SystemAssigned"},
                 "properties": {"displayName": cfg["project"], "description": "Cotopaxi tracing guide"}}
    for label, url, body in (("Foundry resource", base, acct_body),
                             ("Foundry project", f"{base}/projects/{cfg['project']}", proj_body)):
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(body, f)
        ok, msg = az("rest", "--method", "put", "--url", f"{url}?api-version={API_VERSION}",
                     "--body", f"@{f.name}", parse=False)
        os.unlink(f.name)
        if not ok:
            hint = "Name may be taken globally; try --name <other>" if "already" in msg.lower() or "exist" in msg.lower() \
                else "Needs Contributor on the resource group (and Microsoft.CognitiveServices registered)"
            fail(label, msg[-500:], hint)
        record("PASS", f"{label} requested", cfg["account"] if label == "Foundry resource" else cfg["project"])

    say("Waiting for provisioning ...")
    import time
    for _ in range(40):
        ok, state = az("rest", "--method", "get", "--url", f"{base}/projects/{cfg['project']}?api-version={API_VERSION}",
                       "--query", "properties.provisioningState", "-o", "tsv", parse=False)
        if ok and state == "Succeeded":
            break
        if ok and state in ("Failed", "Canceled"):
            fail("Provisioning", f"Project state: {state}", "Check the Activity log in the Azure portal")
        time.sleep(15)
    else:
        fail("Provisioning", "Timed out after 10 minutes", "Check the resource in the Azure portal, then re-run with --existing")
    cfg["account_id"] = base.replace("https://management.azure.com", "")
    cfg["endpoint"] = f"https://{cfg['account']}.services.ai.azure.com/api/projects/{cfg['project']}"
    record("PASS", "Foundry project ready", cfg["endpoint"])
    return cfg


def step_model(args, cfg: dict) -> None:
    say("\n== 6. Model deployment ==")
    ok, deps = az("cognitiveservices", "account", "deployment", "list", "-g", cfg["rg"], "-n", cfg["account"],
                  "--query", "[].{n:name,m:properties.model.name,v:properties.model.version}")
    if not ok:
        fail("Deployment list", deps, "Needs Reader on the Foundry resource")
    existing = {d["n"] for d in deps}
    if deps and not (args.model or args.deployment) and not args.yes:
        labels = [f"{d['n']}  ({d['m']} {d['v']})" for d in deps]
        pick = choose("Model deployment", labels + ["Deploy a new model"], args, 0)
        if pick < len(deps):
            cfg["model"] = deps[pick]["n"]
            record("PASS", "Using existing deployment", cfg["model"])
            return
    model = args.model or ask("Model name to deploy (e.g. gpt-4.1)", "gpt-4.1", args)
    cfg["model"] = args.deployment or ask("Deployment name", model, args)
    if cfg["model"] in existing:
        record("PASS", "Model deployment exists", cfg["model"])
        return
    if args.existing and (args.yes or args.model or args.deployment) and not confirm(f"Deployment '{cfg['model']}' not found. Create it?", False, args):
        fail("Model deployment", f"'{cfg['model']}' not found",
             "Existing deployments: " + (", ".join(sorted(existing)) or "none"))
    version = args.model_version or ask("Model version", "2025-04-14", args)
    sku = args.sku
    capacity = str(args.capacity)
    ok, msg = az("cognitiveservices", "account", "deployment", "create", "-g", cfg["rg"], "-n", cfg["account"],
                 "--deployment-name", cfg["model"], "--model-name", model, "--model-version", version,
                 "--model-format", "OpenAI", "--sku-name", sku, "--sku-capacity", capacity, parse=False)
    if not ok:
        hint = ("Quota exhausted: lower --capacity, change --location, or request quota in the Foundry portal"
                if "quota" in msg.lower() or "capacity" in msg.lower()
                else "Check the model name/version is available in this region and --sku (try Standard)")
        fail("Model deployment", msg[-500:], hint)
    record("PASS", "Model deployed", f"{model} {version} as '{cfg['model']}' ({sku}, capacity {capacity})")


def step_observability(args, cfg: dict) -> None:
    say("\n== 7. Observability (Application Insights) ==")
    cfg["appinsights_id"] = ""
    if args.skip_app_insights:
        record("INFO", "Application Insights", "skipped (--skip-app-insights)")
        return
    ok, err = az("extension", "add", "--name", "application-insights", "--yes", parse=False)
    if not ok:
        record("WARN", "az application-insights extension", f"Not installed ({err[-200:]}); "
               "listing uses core commands, but creating a new resource needs it")
    if not args.app_insights and not args.yes:
        # Core resource listing needs no extension, so a missing extension cannot hide existing resources.
        ok, existing_ai = az("resource", "list", "--resource-type", "microsoft.insights/components",
                             "--query", "[].{name:name,rg:resourceGroup,loc:location,id:id}")
        if not ok:
            record("WARN", "Application Insights list", f"Could not list resources ({str(existing_ai)[-200:]})")
        existing_ai = existing_ai if ok and isinstance(existing_ai, list) else []
        existing_ai.sort(key=lambda a: (a["rg"].lower() != cfg["rg"].lower(), a["name"].lower()))
        labels = [f"{a['name']}  ({a['rg']}, {a['loc']})" for a in existing_ai]
        pick = choose("Application Insights for traces", labels + ["Create a new Application Insights resource",
                                                                   "Skip for now"], args, len(labels))
        if pick == len(labels) + 1:
            record("INFO", "Application Insights", "skipped by choice")
            return
        if pick < len(labels):
            args.app_insights = existing_ai[pick]["id"]
    if args.app_insights:
        ok, ai = az("resource", "show", "--ids", args.app_insights)
        if not ok:
            ok, ai = az("resource", "show", "-g", cfg["rg"], "-n", args.app_insights,
                        "--resource-type", "microsoft.insights/components")
        if not ok:
            fail("Application Insights", f"Could not read the resource you specified ({str(ai)[-200:]})",
                 "Pass the full resource ID, or check you are in the right subscription")
        cfg["appinsights_id"] = ai["id"]
        record("PASS", "Existing Application Insights", ai["name"])
        return
    name = f"{cfg['account']}-appi"
    ok, ai = az("monitor", "app-insights", "component", "create", "-a", name, "-g", cfg["rg"], "-l", cfg["location"],
                "--kind", "web", "--application-type", "web")
    if not ok:
        record("WARN", "Application Insights", f"Could not create ({str(ai)[-200:]}); create/connect it in the portal")
        return
    cfg["appinsights_id"] = ai["id"]
    record("PASS", "Application Insights created", name)
    record("INFO", "Next", "Connect it to the project (Foundry portal > Tracing), as described in the guide")


def step_roles(args, cfg: dict, claims: dict) -> None:
    say("\n== 8. Role checks ==")
    oid, ptype = cfg["oid"], cfg["ptype"]
    if not oid:
        record("WARN", "Roles", "Skipped (identity object ID unavailable)")
        return
    # Check at the selected project: inherited assignments from the account, resource group
    # and subscription still count, and project-only assignments are recognized.
    scope = f"{cfg['account_id']}/projects/{cfg['project']}" if cfg.get("project") else cfg["account_id"]
    admin = {"Owner", "Contributor", "User Access Administrator", "Role Based Access Control Administrator"}
    # Create/run agents in the project
    # Roles were renamed (Azure AI User -> Foundry User, etc.); IDs are unchanged, and some tenants still show old names
    agent_roles = {"Foundry User", "Foundry Project Manager", "Foundry Account Owner", "Foundry Owner",
                   "Azure AI User", "Azure AI Project Manager", "Azure AI Account Owner", "Azure AI Owner",
                   "Owner", "Contributor"}
    found = has_role(oid, scope, agent_roles)
    if found & (agent_roles - {"Contributor"}):
        record("PASS", "Build/run agents", f"via {', '.join(sorted(found))}")
    else:
        record("WARN", "Build/run agents", f"No Foundry User (or higher) at {scope.split('/')[-1]} or an inherited parent scope; attempting to grant")
        ok, msg = az("role", "assignment", "create", "--assignee-object-id", oid, "--assignee-principal-type", ptype,
                     "--role", FOUNDRY_USER_ROLE_ID, "--scope", scope, parse=False)
        if ok:
            record("PASS", "Granted Foundry User", scope.split("/")[-1])
        else:
            record("FAIL", "Build/run agents",
                   "Could not grant Foundry User. Ask an Owner to assign 'Foundry User' on "
                   f"{scope.split('/')[-1]} to {oid}")
    # View traces: dashboard queries use the linked Log Analytics workspace
    if cfg.get("appinsights_id"):
        trace_roles = {"Log Analytics Reader", "Monitoring Reader", "Reader", "Contributor", "Owner",
                       "Log Analytics Contributor", "Monitoring Contributor"}
        workspace_id = linked_workspace_id(cfg["appinsights_id"])
        if not workspace_id:
            record("WARN", "View traces",
                   "Could not resolve the linked Log Analytics workspace; verify Application Insights is "
                   "connected to a workspace and that you can read its resource properties")
        else:
            found = has_role(oid, workspace_id, trace_roles)
            if found:
                record("PASS", "View traces", f"via {', '.join(sorted(found))}")
            else:
                ok, msg = az("role", "assignment", "create", "--assignee-object-id", oid,
                             "--assignee-principal-type", ptype, "--role", "Log Analytics Reader",
                             "--scope", workspace_id, parse=False)
                record("PASS" if ok else "FAIL", "View traces",
                       "Granted Log Analytics Reader at the linked workspace" if ok else
                       f"No read access to linked workspace; ask an Owner or User Access Administrator to "
                       f"assign 'Log Analytics Reader' at {workspace_id} or an inherited parent scope")
    else:
        record("WARN", "View traces",
               "No Application Insights resource; connect one to a Log Analytics workspace and rerun setup "
               "to verify dashboard query permissions")
    # Evaluate: evaluations run through the project with the same data-plane role
    record("INFO", "Evaluate", "Uses the project identity; Foundry User is sufficient to run cloud evaluations")
    if not found and not has_role(oid, f"/subscriptions/{cfg['subscription']}", admin):
        record("INFO", "Admin rights", "No Owner/Contributor detected; creating resources would have required them")


def step_dataplane(args, cfg: dict, py: Path) -> None:
    say("\n== 9. Data-plane validation (from the venv) ==")
    if args.skip_install and not py.exists():
        record("INFO", "Data-plane check", "skipped")
        return
    code = (
        "import os,sys\n"
        "from azure.identity import AzureCliCredential\n"
        "from azure.ai.projects import AIProjectClient\n"
        "c=AIProjectClient(endpoint=os.environ['E'],credential=AzureCliCredential(tenant_id=os.environ['T']))\n"
        "names=[d.name for d in c.deployments.list()]\n"
        "print('\\n'.join(names))\n"
    )
    env = {**os.environ, "E": cfg["endpoint"], "T": cfg["tenant"]}
    import time
    last = ""
    for attempt in range(6):  # role assignments can take a few minutes to propagate
        proc = run([str(py), "-c", code], env=env)
        if proc.returncode == 0:
            names = proc.stdout.split()
            if cfg["model"] in names:
                record("PASS", "Endpoint reachable; model visible", cfg["model"])
            else:
                record("WARN", "Endpoint reachable", f"'{cfg['model']}' not listed (found: {', '.join(names) or 'none'})")
            return
        last = (proc.stderr or proc.stdout).strip().splitlines()[-1] if (proc.stderr or proc.stdout).strip() else ""
        if "401" in last or "403" in last or "PermissionDenied" in last:
            say(f"  waiting for role propagation ({attempt + 1}/6) ...")
            time.sleep(30)
            continue
        break
    hint = ("Missing 'Foundry User' on the Foundry resource, or the token tenant differs from the resource tenant"
            if any(x in last for x in ("401", "403", "Permission", "tenant")) else "See the error above")
    record("FAIL", "Data-plane call", last[-300:])
    say(f"       Fix: {hint}")


def step_env(args, cfg: dict) -> None:
    say("\n== 10. Writing .env ==")
    lines = [
        "# Generated by camps/base-camp/setup/setup_foundry.py. Contains no secrets; do not commit.",
        f"AZURE_SUBSCRIPTION_ID={cfg['subscription']}",
        f"AZURE_TENANT_ID={cfg['tenant']}",
        f"AZURE_RESOURCE_GROUP={cfg['rg']}",
        f"FOUNDRY_ACCOUNT={cfg['account']}",
        f"FOUNDRY_PROJECT={cfg['project']}",
        f"PROJECT_ENDPOINT={cfg['endpoint']}",
        f"MODEL_DEPLOYMENT_NAME={cfg['model']}",
        f"APPINSIGHTS_RESOURCE_ID={cfg.get('appinsights_id', '')}",
    ]
    if ENV_FILE.exists() and not confirm(f"{ENV_FILE.name} exists. Overwrite?", True, args):
        record("INFO", ".env", "left unchanged")
        return
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    record("PASS", ".env written", str(ENV_FILE))


def summary() -> None:
    say("\n== Summary ==")
    for status, name, detail in RESULTS:
        if status in ("WARN", "FAIL"):
            say(f"[{status}] {name}: {detail}")
    counts = {s: sum(1 for r in RESULTS if r[0] == s) for s in ("PASS", "WARN", "FAIL")}
    say(f"{counts['PASS']} passed, {counts['WARN']} warnings, {counts['FAIL']} failures")


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--existing", action="store_true", help="reuse an existing Foundry project and model")
    p.add_argument("--project-endpoint", help="existing project endpoint (with --existing)")
    p.add_argument("--subscription", help="subscription name or ID")
    p.add_argument("--tenant", help="Entra tenant ID (needed for guest accounts)")
    p.add_argument("--use-device-code", action="store_true", help="az login with a device code")
    p.add_argument("--service-principal", action="store_true",
                   help="sign in with AZURE_CLIENT_ID / AZURE_CLIENT_SECRET / --tenant (env vars)")
    p.add_argument("--name", help="base name for new resources")
    p.add_argument("--resource-group")
    p.add_argument("--location", help="Azure region for new resources")
    p.add_argument("--model", help="model name, e.g. gpt-4.1")
    p.add_argument("--model-version")
    p.add_argument("--deployment", help="deployment name (default: model name)")
    p.add_argument("--sku", default="GlobalStandard", help="deployment SKU (default GlobalStandard)")
    p.add_argument("--capacity", type=int, default=50, help="deployment capacity in thousands of TPM")
    p.add_argument("--app-insights", help="existing Application Insights name or resource ID")
    p.add_argument("--skip-app-insights", action="store_true")
    p.add_argument("--venv", default=os.environ.get("UV_PROJECT_ENVIRONMENT", str(ROOT / ".venv")),
                   help="uv environment path (defaults to UV_PROJECT_ENVIRONMENT or .venv)")
    p.add_argument("--skip-install", action="store_true", help="check the locked environment without installing")
    p.add_argument("--yes", "-y", action="store_true", help="non-interactive; accept defaults")
    args = p.parse_args()

    step_tools(args)
    py = step_venv(args)
    account = step_login(args)
    sub = step_subscription(args)
    account = az("account", "show")[1] or account
    cfg = step_project(args, sub, account)
    step_model(args, cfg)
    step_observability(args, cfg)
    step_roles(args, cfg, {})
    step_dataplane(args, cfg, py)
    step_env(args, cfg)
    summary()
    say("\nNext: use uv run --locked for the workshop scripts and continue with the tracing guide.")
    return 1 if any(r[0] == "FAIL" for r in RESULTS) else 0


if __name__ == "__main__":
    sys.exit(main())
