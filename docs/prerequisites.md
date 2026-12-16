# Prerequisites

<div class="expedition expedition-page" markdown>
<p class="eyebrow">Before you climb</p>

The tools and accounts you need before starting any camp. Install three command-line tools, sign in to Azure, and verify everything in one short check.
</div>

## Azure subscription

You need an Azure subscription where you can create resources, or an existing Foundry project with the necessary permissions. No subscription? [Create a free Azure account](https://azure.microsoft.com/free/).

Use synthetic data only. Never use real customer data.

!!! tip "Ask your admin"
    If your tenant restricts resource creation, ask for a pre-provisioned Foundry project, a deployed chat model, connected Application Insights, and the project and telemetry roles listed in [Base Camp](camps/base-camp.md#prerequisites).

## Install & verify

| Tool | Docs |
|---|---|
| Git | [Download](https://git-scm.com/downloads) |
| uv, version **0.11.19** | [Installation](https://docs.astral.sh/uv/getting-started/installation/) |
| Azure CLI | [Install guide](https://learn.microsoft.com/cli/azure/install-azure-cli) |
| VS Code (recommended) | [Download](https://code.visualstudio.com/) |

uv installs and manages **Python 3.12**, so a separate Python installation is not required.

=== "Windows (PowerShell)"

    ```powershell
    # Git
    winget install Git.Git

    # Azure CLI
    winget install Microsoft.AzureCLI

    # uv (pinned version)
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.11.19/install.ps1 | iex"
    ```

=== "macOS / Linux"

    ```bash
    # Git
    brew install git

    # Azure CLI (on Linux, see the install guide linked above)
    brew install azure-cli

    # uv (pinned version)
    curl -LsSf https://astral.sh/uv/0.11.19/install.sh | sh
    ```

Reopen your terminal after installing.

**Authenticate and verify everything:**

```
az login
az account show
git --version
uv --version
az version
```

Expect your subscription from `az account show` and a version from each tool. `uv --version` should report 0.11.19.

## What each camp needs

| Requirement | Base Camp | Camp 1 | Camp 2 | Camp 3 | Camp 4 |
|---|:---:|:---:|:---:|:---:|:---:|
| Azure subscription | ✓ | | | | |
| Git | ✓ | | | | |
| uv (manages Python 3.12) | ✓ | | | | |
| Azure CLI, signed in | ✓ | | | | |
| Foundry project with a deployed model | ✓ | | | | |
| Application Insights connected to the project | ✓ | | | | |
| Azure Container Registry and hosted-agent roles | ✓ | | | | |

Columns for later camps stay empty until those camps are written.

## Next step

Continue with [Base Camp](camps/base-camp.md). Its setup runs `scripts/setup_foundry.py`, which creates or validates the Foundry project, model and Application Insights. For the full workflow, options and fixes, see the [setup script reference](guides/setup-script-reference.md).

## Troubleshooting

| Symptom | What to check |
|---|---|
| `uv` or `az` not found | Reopen the terminal after installing |
| uv version differs from 0.11.19 | Install the pinned version above; CI and Docker use it |
| Tenant mismatch or `401` | Sign in to the resource tenant with `az login --tenant <tenant-id>` |
| Wrong subscription selected | Run `az account set --subscription "<name-or-id>"`, then `az account show` |
| Anything else | See the [setup script reference](guides/setup-script-reference.md#troubleshooting) |
