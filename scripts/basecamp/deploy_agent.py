"""Build the hosted agent image in ACR and register a new agent version (Waypoints 1 and 4).

    uv run --locked python scripts/basecamp/deploy_agent.py --registry <acr-name>
    uv run --locked python scripts/basecamp/deploy_agent.py --registry <acr-name> --variant fixed

Needs: Azure CLI login, an Azure Container Registry you can push to, and the
Foundry Project Manager role on the project. The project's managed identity also needs
AcrPull on the registry (see the Base Camp page).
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
           "--platform", "linux/amd64", "--file", str(Path("agent-definition") / "Dockerfile"), str(ROOT)]
    print("Building image in ACR (no local Docker needed)...")
    if subprocess.run(cmd, cwd=ROOT).returncode != 0:
        sys.exit("Image build failed. Check the registry name and your permissions.")
    return image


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
    image = build_image(args.registry, tag)
    project = project_client()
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
