# Prerequisites

<div class="expedition expedition-page" markdown>
<p class="eyebrow">Before you climb</p>

The tools and accounts you need before starting any camp. Install the command-line tools, sign in to Azure, and verify everything in one short check.
</div>

!!! note "Recommended background"
    This workshop is beginner-friendly overall, but assumes some familiarity with Azure AI services. It focuses on agent observability and best practices in Microsoft Foundry, rather than teaching Foundry from scratch.

    New to Foundry? Start with the [Microsoft Foundry Agent Service workshop](https://microsoft-foundry.github.io/foundry-agent-service-workshop/) or the [Microsoft Foundry documentation](https://learn.microsoft.com/azure/foundry/).

## Azure subscription

You need an Azure subscription where you can create resources, or an existing Foundry project with the necessary permissions. No subscription? [Create a free Azure account](https://azure.microsoft.com/free/).

Use synthetic data only. Never use real customer data.

!!! tip "Ask your admin"
    If your tenant restricts resource creation, ask for a pre-provisioned Foundry project, a deployed chat model, connected Application Insights, and the project and telemetry roles listed in [Camp 1](camps/camp-1.md#prerequisites).

## Install & verify

| Tool | Why | Docs |
|---|---|---|
| Git | Clone the workshop repo | [Download](https://git-scm.com/downloads) |
| uv, version **0.11.19** | Installs and manages **Python 3.12**, so no separate Python is needed | [Installation](https://docs.astral.sh/uv/getting-started/installation/) |
| Azure CLI | Sign in and run setup | [Install guide](https://learn.microsoft.com/cli/azure/install-azure-cli) |
| Azure Developer CLI (azd), 1.37.0 or later | Optional for Base Camp; deploy the Camp 1 hosted agent with Path B below | [Install guide](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd) |
| VS Code (recommended) | Editor and Copilot | [Download](https://code.visualstudio.com/) |

=== "Windows (PowerShell)"

    ```powershell
    winget install Git.Git
    winget install Microsoft.AzureCLI
    winget install Microsoft.Azd
    winget install Microsoft.VisualStudioCode
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.11.19/install.ps1 | iex"
    ```

=== "macOS / Linux"

    ```bash
    # On Linux, install Azure CLI and azd from the guides linked above
    brew install git azure-cli azd
    brew install --cask visual-studio-code
    curl -LsSf https://astral.sh/uv/0.11.19/install.sh | sh
    ```

Reopen your terminal after installing, then sign in and verify everything:

```
az login
az account show
git --version
uv --version
az version
azd version
```

Expect your subscription from `az account show` and a version from each installed tool. `uv --version` should report 0.11.19; if using Camp 1 Path B, `azd version` should report 1.37.0 or later.

## Choose how to deploy the hosted agent

Base Camp runs locally and does not need a registry or `azd`. For Camp 1, pick **one** way to deploy its hosted agent and do only that path's extra setup below. Camp 1 shows the commands for both.

| | Path A: workshop script | Path B: `azd up` |
|---|---|---|
| How it deploys | `deploy_agent.py` builds the image in Azure Container Registry, then creates the agent version | The Azure Developer CLI builds the image, creates the registry for the project, grants it pull access and creates the agent version |
| Extra setup | A registry you can push to, and its name | The `microsoft.foundry` azd extension |
| Registry to manage | Yes | No |
| Pick it when | You want the fewest new tools, or must use a registry you already have | You'd rather not create or manage a registry |

Both use the Foundry project from setup. Details: [Deploy a hosted agent](https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent) and [Quickstart: Deploy your own code as a hosted agent](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-deploy-own-code).

??? path-a "Path A: get a registry name"

    The deploy script takes the registry name as `--registry "<your-acr-name>"`. It's the name of an Azure Container Registry you can push to, without `.azurecr.io`. List the registries you already have:

    ```
    az acr list --query "[].{name:name, group:resourceGroup}" -o table
    ```

    If you don't have one, create it. The name must be globally unique, 5 to 50 characters, lowercase letters and numbers only. Use the CLI or the Azure portal:

    === "Azure CLI"

        ```
        az acr create --name "<globally-unique-name>" --resource-group "<your-resource-group>" --sku Basic
        ```

    === "Azure portal"

        1. Sign in to the [Azure portal](https://portal.azure.com) and select **Create a resource** > **Containers** > **Container Registry** > **Create**.
        2. Choose the same subscription and resource group as your Foundry project, enter a globally unique **Registry name**, and set **Pricing plan** to **Basic**.
        3. Select **Review + create**, then **Create**.

        See [Quickstart: Create a registry in the Azure portal](https://learn.microsoft.com/azure/container-registry/container-registry-get-started-portal).

    Write the name down. Camp 1 uses it in place of `<your-acr-name>`.

    **Check how the registry authorizes roles, then grant yourself the push role.** Owner alone can't push images. The role depends on the registry's permissions mode, and the mode can differ between registries (and can be changed), so check it:

    ```
    az acr show -n "<your-acr-name>" --query roleAssignmentMode -o tsv
    ```

    | Result | Role to grant yourself on the registry |
    |---|---|
    | `AbacRepositoryPermissions` | **Container Registry Repository Writer** |
    | `LegacyRegistryPermissions` | **AcrPush** |

    ```powershell
    $scope = az acr show -n "<your-acr-name>" --query id -o tsv
    $me = az ad signed-in-user show --query id -o tsv
    az role assignment create --assignee $me --role "<role from the table>" --scope $scope
    ```

    You can also add it in the portal under the registry's **Access control (IAM)** > **Add role assignment**. It can take a few minutes to apply; run `az login` again afterwards.

    The project's managed identity also needs the **AcrPull** role on this registry (same **Access control (IAM)** page). If the registry is in a different subscription from your Foundry project, run `az account set --subscription "<registry-subscription>"` before deploying. [Camp 1](camps/camp-1.md#prerequisites) details all roles required beyond the ones listed on this page.

??? path-b "Path B: add the Foundry extension"

    azd is already installed above. Add the extension and sign in:

    ```
    azd ext install microsoft.foundry
    azd auth login
    ```

## What each camp needs

| Requirement | Base Camp | Camp 1 | Camp 2 | Camp 3 | Camp 4 |
|---|:---:|:---:|:---:|:---:|:---:|
| Azure subscription | ✓ | ✓ | | | |
| Git | ✓ | ✓ | | | |
| uv (manages Python 3.12) | ✓ | ✓ | | | |
| Azure CLI, signed in | ✓ | ✓ | | | |
| Foundry project with a deployed model | ✓ | ✓ | | | |
| Application Insights | Waypoint 3 | ✓ | | | |
| Azure Container Registry you can push to, and its name | | Path A only | | | |
| Azure Developer CLI 1.37.0 or later | | Path B only | | | |
| `microsoft.foundry` azd extension | | Path B only | | | |
| Hosted-agent roles | | ✓ | | | |

Columns for later camps stay empty until those camps are written.

## Next step

Continue with [Base Camp](camps/base-camp.md). It uses the same `camps/camp-1/setup/setup_foundry.py` as Camp 1 to create or validate the Foundry project, model and Application Insights. For the full workflow, options and fixes, see the [setup script reference](guides/setup-script-reference.md).

## Troubleshooting

| Symptom | What to check |
|---|---|
| `uv` or `az` not found | Reopen the terminal after installing |
| `azd ai agent init` fails (Path B) | Run `azd version` to confirm 1.37.0 or later, then reinstall the extension with `azd ext install microsoft.foundry`. Camp 1 runs this command in step 1.1 |
| uv version differs from 0.11.19 | Install the pinned version above; CI and Docker use it |
| Tenant mismatch or `401` | Sign in to the resource tenant with `az login --tenant <tenant-id>` |
| Wrong subscription selected | Run `az account set --subscription "<name-or-id>"`, then `az account show`. If a script still uses an old value, check for a stale `AZURE_SUBSCRIPTION_ID` in your shell (`Get-ChildItem Env:AZURE_*`) and remove it with `Remove-Item Env:AZURE_SUBSCRIPTION_ID` |
| Anything else | See the [setup script reference](guides/setup-script-reference.md#troubleshooting) |
