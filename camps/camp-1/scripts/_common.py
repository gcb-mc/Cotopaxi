"""Shared helpers for the Camp 1 scripts: load .env, build credential and project client."""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AGENT_NAME = "bank-assistant-hosted01"  # letters, digits and hyphens only; must not collide with the prompt agent "bank-assistant"


def load_env() -> None:
    from dotenv import load_dotenv

    # .env is what setup_foundry.py wrote for this project; it must beat stale shell variables
    load_dotenv(ROOT / ".env", override=True)


def need(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        sys.exit(f"Missing {name}. Run camps/base-camp/setup/setup_foundry.py first (it writes .env).")
    return value


def credential():
    """Use the Azure CLI login; pin the tenant so guest accounts get the right token."""
    from azure.identity import AzureCliCredential

    return AzureCliCredential(tenant_id=os.environ.get("AZURE_TENANT_ID") or None)


def project_client(*, allow_preview: bool = False):
    from azure.ai.projects import AIProjectClient

    return AIProjectClient(endpoint=need("PROJECT_ENDPOINT"), credential=credential(), allow_preview=allow_preview)
