"""Optional, read-only check of the Azure roles Camp 1 needs.

    uv run --locked python camps/camp-1/scripts/check_roles.py                       # setup roles only
    uv run --locked python camps/camp-1/scripts/check_roles.py --path a --registry <acr-name>
    uv run --locked python camps/camp-1/scripts/check_roles.py --path b

Reads .env (written by camps/base-camp/setup/setup_foundry.py) and lists role assignments with Azure CLI.
It never creates or changes anything. Role changes can take a few minutes to appear.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys

from _common import load_env, need

# Roles were renamed (Azure AI User -> Foundry User, etc.); IDs are unchanged and some tenants still show old names.
OWNERS = {"Owner", "Foundry Owner", "Azure AI Owner", "Foundry Account Owner", "Azure AI Account Owner"}
MANAGERS = OWNERS | {"Foundry Project Manager", "Azure AI Project Manager"}
USERS = MANAGERS | {"Foundry User", "Azure AI User"}
TRACE_READERS = {"Log Analytics Reader", "Log Analytics Contributor", "Monitoring Reader", "Monitoring Contributor",
                 "Reader", "Contributor", "Owner"}
ACR_TASKS = {"Container Registry Tasks Contributor", "Contributor", "Owner"}
ACR_PUSH = {"AbacRepositoryPermissions": {"Container Registry Repository Writer"},
            "LegacyRegistryPermissions": {"AcrPush"}}

results: list[tuple[str, str, str]] = []
AZ = shutil.which("az")


def az(*args: str):
    proc = subprocess.run([AZ, *args, "-o", "json"], capture_output=True, text=True)
    if proc.returncode != 0:
        az.last_error = (proc.stderr.strip().splitlines() or ["unknown error"])[-1][:300]
        return None
    az.last_error = ""
    try:
        return json.loads(proc.stdout) if proc.stdout.strip() else None
    except json.JSONDecodeError:
        return None


az.last_error = ""


def record(status: str, label: str, detail: str) -> None:
    results.append((status, label, detail))
    print(f"[{status:<4}] {label}: {detail}")


def check(label: str, oid: str, scope: str, accepted: set[str], hint: str) -> None:
    rows = az("role", "assignment", "list", "--assignee", oid, "--scope", scope, "--include-inherited",
              "--query", "[].roleDefinitionName")
    if not isinstance(rows, list):
        # A failed lookup is not the same as a missing role
        record("WARN", label, f"Could not list role assignments at {scope.split('/providers/')[-1]}: {az.last_error}")
        return
    found = set(rows) & accepted
    if found:
        record("PASS", label, "via " + ", ".join(sorted(found)))
    else:
        record("FAIL", label, f"{hint} (you hold here: {', '.join(sorted(set(rows))) or 'nothing'})")


def identity() -> str:
    account = az("account", "show") or {}
    name = account.get("user", {}).get("name", "")
    if account.get("user", {}).get("type") == "servicePrincipal":
        sp = az("ad", "sp", "show", "--id", name)
        return sp["id"] if sp else ""
    me = az("ad", "signed-in-user", "show")
    return me["id"] if me else ""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--path", choices=["a", "b"], help="Also check the hosted-agent deployment path")
    parser.add_argument("--registry", help="Azure Container Registry name (Path A, no .azurecr.io)")
    args = parser.parse_args()
    if not AZ:
        sys.exit("Azure CLI (az) not found. Install it, then run: az login")
    load_env()
    if args.path == "a" and not args.registry:
        sys.exit("Path A needs --registry <acr-name>.")

    sub, rg = need("AZURE_SUBSCRIPTION_ID"), need("AZURE_RESOURCE_GROUP")
    account, project = need("FOUNDRY_ACCOUNT"), need("FOUNDRY_PROJECT")
    account_id = (f"/subscriptions/{sub}/resourceGroups/{rg}/providers/Microsoft.CognitiveServices/accounts/{account}")
    project_id = f"{account_id}/projects/{project}"

    current = (az("account", "show") or {}).get("id")
    if current != sub:
        record("INFO", "Subscriptions", f".env (Foundry project) uses {sub}; az is on {current}. "
               "Project checks use the .env subscription; registry checks use the registry's own")
    oid = identity()
    if not oid:
        sys.exit("Could not read your identity. Run: az login")

    print("\nSetup and Camp 1 roles")
    check("Invoke and test the agent (Foundry User)", oid, project_id, USERS,
          "Ask an Owner to assign Foundry User on the Foundry project or resource")
    check("Deploy a hosted agent (Foundry Project Manager)", oid, project_id, MANAGERS,
          "Ask an Owner to assign Foundry Project Manager on the Foundry project")
    ai_id = os.environ.get("APPINSIGHTS_RESOURCE_ID")
    if ai_id:
        check("View traces (Log Analytics Reader)", oid, ai_id, TRACE_READERS,
              "Ask an Owner to assign Log Analytics Reader on the Application Insights resource")
    else:
        record("INFO", "View traces", "APPINSIGHTS_RESOURCE_ID is empty in .env; connect Application Insights first")

    if args.path == "a":
        print("\nPath A (ACR build and push)")
        reg = az("acr", "show", "-n", args.registry)
        if not reg:
            record("FAIL", "Registry", f"Could not read '{args.registry}' in the current az subscription: {az.last_error}")
        else:
            mode = az("acr", "show", "-n", args.registry, "--query", "roleAssignmentMode")
            if mode in ACR_PUSH:
                push = ACR_PUSH[mode]
                record("INFO", "Registry permissions mode", mode)
            else:
                push = ACR_PUSH["AbacRepositoryPermissions"] | ACR_PUSH["LegacyRegistryPermissions"]
                record("WARN", "Registry permissions mode", "Could not read it; accepting either push role")
            check("Run az acr build (Tasks Contributor, Contributor or Owner)", oid, reg["id"], ACR_TASKS,
                  "Assign Container Registry Tasks Contributor on the registry")
            check(f"Push the image ({' or '.join(sorted(push))})", oid, reg["id"], push,
                  f"Assign {' or '.join(sorted(push))} on the registry; Owner alone is not enough")
            mi = az("resource", "show", "--ids", project_id, "--query", "identity.principalId")
            if mi:
                pull = {"AcrPull", "Container Registry Repository Reader"}
                check("Project managed identity can pull (AcrPull)", mi, reg["id"], pull,
                      "Assign AcrPull (or Container Registry Repository Reader in ABAC mode) to the project's "
                      "managed identity on the registry")
            else:
                record("WARN", "Project managed identity",
                       f"Could not read it ({az.last_error or 'no identity returned'}). Check AcrPull in the portal "
                       "under the registry's Access control (IAM)")
    elif args.path == "b":
        print("\nPath B (azd up)")
        azd = shutil.which("azd")
        if not azd:
            record("FAIL", "azd", "Not installed. See the Prerequisites page")
        else:
            ext = subprocess.run([azd, "extension", "list"], capture_output=True, text=True)
            ok = ext.returncode == 0 and "microsoft.foundry" in ext.stdout
            record("PASS" if ok else "FAIL", "azd Foundry extension",
                   "installed" if ok else "Run: azd extension install microsoft.foundry")
            auth = subprocess.run([azd, "auth", "login", "--check-status"], capture_output=True, text=True)
            record("PASS" if auth.returncode == 0 else "FAIL", "azd sign-in",
                   "signed in" if auth.returncode == 0 else "Run: azd auth login")
        record("INFO", "Registry roles", "azd builds in the project registry and grants pull access for you")

    failed = [r for r in results if r[0] == "FAIL"]
    print(f"\n{sum(r[0] == 'PASS' for r in results)} passed, {len(failed)} to fix.")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
