"""Build the hosted agent image in ACR and register a new agent version (Waypoints 1 and 4).

    uv run --locked python camps/camp-1/scripts/deploy_agent.py --registry <acr-name>
    uv run --locked python camps/camp-1/scripts/deploy_agent.py --registry <acr-name> --variant fixed

Needs: Azure CLI login, an Azure Container Registry you can push to, and the
Foundry Project Manager role on the project. The project's managed identity also needs
AcrPull on the registry (see the Camp 1 page).
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import time
from pathlib import Path

from _common import AGENT_NAME, ROOT, load_env, need, project_client


def build_image(registry: str, tag: str) -> str:
    az = shutil.which("az")
    if not az:
        sys.exit("Azure CLI (az) not found. Install it, then run: az login")
    image = f"{registry}.azurecr.io/{AGENT_NAME}:{tag}"
    cmd = [az, "acr", "build", "--registry", registry, "--image", f"{AGENT_NAME}:{tag}",
           "--platform", "linux/amd64", "--file",
           str(Path("camps") / "camp-1" / "agent-definition" / "Dockerfile"), str(ROOT)]
    print("Building image in ACR (no local Docker needed)...")
    if subprocess.run(cmd, cwd=ROOT).returncode != 0:
        sys.exit(
            "Image build failed. Check the registry name and your permissions.\n"
            "If the log says 'when specifying push, at least one credential is required', the registry\n"
            "did not give the build task a push login, usually a missing data-plane push role (Owner is not enough). Assign yourself:\n"
            "  - Container Registry Repository Writer, if the mode is AbacRepositoryPermissions\n"
            "  - AcrPush, if the mode is LegacyRegistryPermissions\n"
            f"Check the mode: az acr show -n {registry} --query roleAssignmentMode\n"
            "Role changes can take a few minutes; run az login again before retrying.\n"
            "Also confirm you are signed in to the right subscription: az account show"
        )
    return image


def check_agent_name(project) -> None:
    """Fail before the build if the name belongs to something that is not a hosted agent."""
    from azure.core.exceptions import ResourceNotFoundError

    try:
        existing = project.agents.get(agent_name=AGENT_NAME)
    except ResourceNotFoundError:
        print(f"Agent name '{AGENT_NAME}' is unused in this project. Creating it.")
        return
    latest = ((existing.as_dict().get("versions") or {}).get("latest") or {}).get("definition") or {}
    kind = latest.get("kind")
    if kind == "hosted":
        print(f"Agent '{AGENT_NAME}' already exists as a hosted agent. This deploy adds a new version to it.")
        return
    sys.exit(
        f"The name '{AGENT_NAME}' is already used by a {kind or 'non-hosted'} agent in this project.\n"
        "A hosted agent needs its own name. Change AGENT_NAME in camps/camp-1/scripts/_common.py "
        "(letters, digits and hyphens only), or delete the other agent in the Foundry portal."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    parser.add_argument("--registry", required=True, help="Azure Container Registry name (no .azurecr.io)")
    parser.add_argument("--variant", choices=["baseline", "fixed"], default="baseline")
    args = parser.parse_args()

    load_env()
    from azure.ai.projects.models import (
        AgentEndpointProtocol,
        ContainerConfiguration,
        HostedAgentDefinition,
        ProtocolVersionRecord,
    )

    tag = f"{args.variant}-{int(time.time())}"
    project = project_client()
    check_agent_name(project)
    image = build_image(args.registry, tag)
    agent = project.agents.create_version(
        agent_name=AGENT_NAME,
        definition=HostedAgentDefinition(
            protocol_versions=[ProtocolVersionRecord(protocol=AgentEndpointProtocol.RESPONSES, version="2.0.0")],
            cpu="1",
            memory="2Gi",
            container_configuration=ContainerConfiguration(image=image),
            environment_variables={
                "MODEL_DEPLOYMENT_NAME": need("MODEL_DEPLOYMENT_NAME"),
                "INSTRUCTIONS_VARIANT": args.variant,
                "PYTHONNOUSERSITE": "1",
            },
        ),
    )
    print(f"Created {agent.name} version {agent.version} ({args.variant}). Waiting for it to become active...")

    for _ in range(60):
        info = project.agents.get_version(agent_name=AGENT_NAME, agent_version=agent.version)
        status = getattr(info, "status", None)
        print(f"  status: {status}")
        if str(status).lower().endswith("active"):
            print("Agent is active.")
            return
        if str(status).lower().endswith("failed"):
            sys.exit("Version failed to provision. Check the image and ACR pull role.")
        time.sleep(10)
    sys.exit("Timed out waiting for the version to become active.")


if __name__ == "__main__":
    main()
