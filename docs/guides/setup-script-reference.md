# Setup script reference

Use **uv** to install the locked Python environment, then run one Azure setup script. The script creates or validates the Foundry project and model deployment, selects or creates Application Insights, checks roles, and writes local configuration. Connect Application Insights to the project in the Foundry portal if it is not already connected. Deploy the hosted agent from a terminal, then use the portal to test, trace and evaluate it.

Start with [Prerequisites](../prerequisites.md) to install and verify the tools. This page covers the detailed setup-script workflow, options and troubleshooting.

## What you need

- An Azure subscription where you can create resources, or an existing Foundry project with the necessary data-plane permissions.
- Read access to the connected Application Insights/Log Analytics workspace for traces.
- Permission to create role assignments if setup needs to grant missing roles; Contributor alone does not grant that permission.
- Synthetic data only. Never use real customer data.

!!! tip "Ask your admin"
    If your tenant restricts resource creation, ask for a pre-provisioned Foundry project, deployed chat model, connected Application Insights, and the required project/telemetry roles. Hosted-agent deployment also needs registry access (Path A) or the Azure Developer CLI (Path B), and additional roles described in [Camp 1](../camps/camp-1.md#prerequisites). Reusing resources does not make the setup script read-only: it can register providers and attempt role assignments.

## Set up with the script

### 1. Install the tools

| Tool | Verify |
|---|---|
| [Git](https://git-scm.com/downloads) | `git --version` |
| [uv](https://docs.astral.sh/uv/getting-started/installation/), version **0.11.19** | `uv --version` |
| [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) | `az version` |
| [VS Code](https://code.visualstudio.com/) (recommended) | Open an integrated PowerShell terminal |

uv manages **Python 3.12**, matching `.python-version`, CI and the container. A separate system Python installation is not required. Do not select the newest Python automatically. See [SDK compatibility and dependency maintenance](../compatibility.md) for the verified versions and preview boundaries.

Install the pinned uv release using Astral's official installer:

=== "Windows (PowerShell)"

    ```powershell
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/0.11.19/install.ps1 | iex"
    ```

=== "macOS / Linux"

    ```bash
    curl -LsSf https://astral.sh/uv/0.11.19/install.sh | sh
    ```

Inspect the installer first if required by your organization. Reopen your terminal after installation.

### 2. Get the repository

=== "Windows (PowerShell)"

    ```powershell
    git clone https://github.com/gcb-mc/Cotopaxi.git
    Set-Location Cotopaxi
    ```

=== "macOS / Linux"

    ```bash
    git clone https://github.com/gcb-mc/Cotopaxi.git
    cd Cotopaxi
    ```

Skip cloning if you already have the checkout. Run all following commands from its root, containing `pyproject.toml`, `uv.lock`, and `scripts`.

**Migrating an existing checkout:** preserve your old virtual environments. Before syncing, select an unused environment path; repeat this setting in each new terminal, and select the same interpreter in VS Code:

=== "Windows (PowerShell)"

    ```powershell
    $env:UV_PROJECT_ENVIRONMENT = ".venv-uv"
    ```

=== "macOS / Linux"

    ```bash
    export UV_PROJECT_ENVIRONMENT=.venv-uv
    ```

A clean checkout can use uv's default `.venv`. Activating an unrelated environment is unnecessary; `uv run` selects the project environment.

### 3. Recreate the locked environment

On Windows ARM64, follow the [x64 interpreter instructions](#windows-arm64-pandas-or-aiohttp-build-errors) before this step.

```powershell
uv python install
uv lock --check
uv sync --locked
uv run --locked python -c "import sys, sysconfig; print(sys.version); print(sysconfig.get_platform())"
```

The shared workspace installs the local tools, hosted-agent package, and offline tests. The documentation site has its own `.github/docs/site` environment and lock (see "Preview this site locally" below). Do not run ad hoc package upgrades or regenerate `uv.lock` to bypass a failed sync.

The repository uses the explicitly selected public Microsoft package-feed proxy for all uv installs. Network access to that index and its artifact endpoints is required; no credentials belong in the manifest or lockfile. See [registry and lockfile policy](../compatibility.md#registry-and-lockfile-policy).

### 4. Run the setup script

First inspect the options without touching Azure:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\setup\setup_foundry.py --help
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/setup/setup_foundry.py --help
    ```

Then start interactive setup:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\setup\setup_foundry.py
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/setup/setup_foundry.py
    ```

At each menu choose an existing item or deliberately create a new one. **Creating resources can incur charges.**

To select an existing project explicitly:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\setup\setup_foundry.py --existing --project-endpoint "https://<account>.services.ai.azure.com/api/projects/<project>"
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/setup/setup_foundry.py --existing --project-endpoint "https://<account>.services.ai.azure.com/api/projects/<project>"
    ```

Select the existing model deployment at the menu. `--model` names a model to deploy; `--deployment` names the deployment. Do not confuse the two.

| Option | Use when |
|---|---|
| `--tenant <tenant-id>` | You are a guest in the resource tenant |
| `--subscription <name-or-id>` | Skip the subscription selection |
| `--use-device-code` | Browser sign-in is unavailable |
| `--service-principal` | Credentials are supplied through environment variables; never pass a secret on the command line |
| `--app-insights <resource-id>` | Reuse a specific Application Insights resource |
| `--skip-app-insights` | You will select/create and connect it yourself |
| `--venv <path>` | Override the target environment; defaults to `UV_PROJECT_ENVIRONMENT`, otherwise `.venv` |
| `--skip-install` | Check that the selected environment already matches the lock, without installing |
| `--yes` | Accept defaults without interactive menus; avoid for a first run |

### 5. Follow the prompts and verify

Setup checks local Python/uv/Azure CLI, runs `uv sync --locked`, verifies SDK imports, signs in, selects a subscription, creates/validates the project and model, selects/creates Application Insights, checks roles, validates the endpoint, and writes `.env`.

Review every `[warn]` and `[FAIL]`. New role assignments may take time to propagate. Confirm the Application Insights **project connection** separately in the portal; creating/selecting a resource is not the same as connecting it.

After you choose a subscription, setup asks **`Use subscription <name> (<id>)? [Y/n]`**. Answer `n` to pick again. Nothing changes until you confirm: `az account set` and provider registration come after that prompt. Passing `--subscription` or `--yes` skips the prompt. If you notice a wrong choice later, see [I chose the wrong subscription](#i-chose-the-wrong-subscription).

Immediately after setup, check its exit code before running another command:

=== "Windows (PowerShell)"

    ```powershell
    $LASTEXITCODE
    ```

=== "macOS / Linux"

    ```bash
    echo $?
    ```

Expect `0`. Verify local dependencies without calling Azure:

```powershell
uv run --locked pytest
uv sync --locked --check
```

To inspect dependency compatibility directly, target the selected interpreter explicitly. For the migration environment:

=== "Windows (PowerShell)"

    ```powershell
    uv pip check --python .\.venv-uv\Scripts\python.exe
    ```

=== "macOS / Linux"

    ```bash
    uv pip check --python .venv-uv/bin/python
    ```

In VS Code, use **Python: Select Interpreter** and choose the project environment (`.venv` or your custom path). Activation is optional. Continue with [Camp 1](../camps/camp-1.md) or the separate [prompt-agent tracing guide](foundry-agent-tracing.md).

### Troubleshooting

| Symptom | What to check |
|---|---|
| `uv` or `az` not found | Install it and reopen the terminal |
| uv version too old | Install the documented version used by CI and Docker |
| Lockfile needs updating | Pull the matching manifest and lockfile; maintainers update them together, never as an installation workaround |
| Locked environment check fails with `--skip-install` | Run `uv sync --locked` for the same `UV_PROJECT_ENVIRONMENT` |
| Artifact download/TLS failure | Check access to the configured registry and artifact hosts; use approved certificate/proxy configuration, never disable TLS verification |
| Provider registration or role assignment fails | Ask an administrator for the required permissions |
| Quota or capacity error | Try a supported region/capacity or request quota |
| Tenant mismatch / `401` | Use `--tenant` for the resource tenant |
| `pandas`, Meson, `pgcc`, or `aiohttp` compilation error | Check Python architecture; follow the Q&A below |
| Wrong subscription selected | See [I chose the wrong subscription](#i-chose-the-wrong-subscription) |
| Existing Application Insights not listed | Setup lists resources in the selected subscription using core `az resource list`. Confirm the subscription with `az account show`, and that you have Reader on the resource group. A `[warn]` in step 7 shows the underlying error. You can also pass `--app-insights "<resource-id>"` |
| Role check names `Azure AI User` | Roles were renamed (Azure AI User is now **Foundry User**, same role ID). Setup accepts both names |

#### I chose the wrong subscription

**Question:** I picked the wrong subscription while running setup. Do I have to start over?

**Answer:** No. Setup has no "back" option after the confirmation prompt, but you can rerun it; the early steps are quick.

- **At the confirmation prompt:** answer `n` and pick again. Nothing has changed yet.
- **Before a project or resources are created:** press `Ctrl+C` and rerun with the right subscription. Choosing a subscription ran `az account set`, which changes your Azure CLI default subscription globally, and registered three resource providers on it. Registration is harmless; leave it.

    === "Windows (PowerShell)"

        ```powershell
        uv run --locked python .\camps\base-camp\setup\setup_foundry.py --skip-install --subscription "<name-or-id>"
        ```

    === "macOS / Linux"

        ```bash
        uv run --locked python camps/base-camp/setup/setup_foundry.py --skip-install --subscription "<name-or-id>"
        ```

    Add `--venv <path>` if you use a non-default environment. On the sign-in menu, choose "Continue as ..." to reuse your session.
- **After setup created a project, resource group or model deployment in the wrong subscription:** those resources still exist and can incur charges. Setup never deletes anything. Review them in the Azure portal and delete them yourself, then rerun with `--subscription`. When it asks whether to overwrite `.env`, answer yes on the run that used the right subscription.
- **If a project already exists in the right subscription:** reuse it with `--existing --subscription "<name-or-id>" --project-endpoint "https://<account>.services.ai.azure.com/api/projects/<project>"`.

To check where you ended up, run `az account show -o table` and compare it with `AZURE_SUBSCRIPTION_ID` and `PROJECT_ENDPOINT` in `.env`.

#### Windows ARM64: pandas or aiohttp build errors

**Question:** I used Python 3.12, but setup failed with `metadata-generation-failed` for pandas, missing `pgcc`, a Meson error, or `Cannot open include file: 'longintrepr.h'` while building aiohttp. How do I continue?

**Answer:** The previous pip-based setup could fall back to source builds. Python version **and architecture** determine which wheels are compatible. Native Windows ARM64 cannot use Windows x64 wheels. Switching only the Python minor version or installing a compiler is not the general fix.

The uv migration retains Python **3.12**, uses a tested **x64** interpreter on Windows ARM64, and refuses source builds for pandas, NumPy and aiohttp. The earlier Python 3.11 workaround is not the runtime for this lockfile.

Use an unused environment path to preserve your existing `.venv`, `.venv312`, and `.venv311`:

```powershell
uv python install cpython-3.12-windows-x86_64-none
$env:UV_PYTHON = "cpython-3.12-windows-x86_64-none"
$env:UV_PROJECT_ENVIRONMENT = ".venv-uv"
uv sync --locked
uv run --locked python -c "import sys, sysconfig; print(sys.version); print(sysconfig.get_platform())"
uv run --locked pytest
uv pip check --python .\.venv-uv\Scripts\python.exe
```

Expect Python `3.12.x`, `win-amd64`, passing offline tests, and `All installed packages are compatible`. Repeat both environment-variable settings in new terminals. Then resume:

```powershell
uv run --locked python .\camps\base-camp\setup\setup_foundry.py --venv .venv-uv --skip-install
```

This continues into Azure sign-in/resource selection. The skip option checks the synchronized environment rather than silently accepting missing packages. Select `.venv-uv\Scripts\python.exe` in VS Code. No existing environment needs to be deleted.

## Preview this site locally (authors only)

The docs project has a separate environment and lock from the labs. Clear a
lab environment override before syncing or running docs commands:

=== "Windows (PowerShell)"

    ```powershell
    Remove-Item Env:UV_PROJECT_ENVIRONMENT -ErrorAction SilentlyContinue
    uv sync --locked --project .github/docs/site
    if ($LASTEXITCODE -ne 0) { throw "Docs environment sync failed" }
    uv run --locked --project .github/docs/site mkdocs build --strict
    if ($LASTEXITCODE -ne 0) { throw "Site build failed" }
    uv run --locked --project .github/docs/site python .\.github\docs\scripts\check_site.py
    if ($LASTEXITCODE -ne 0) { throw "Site checker failed" }
    uv run --locked --project .github/docs/site mkdocs serve --dev-addr 127.0.0.1:8000
    ```

=== "macOS / Linux"

    ```bash
    unset UV_PROJECT_ENVIRONMENT
    uv sync --locked --project .github/docs/site &&
    uv run --locked --project .github/docs/site mkdocs build --strict &&
    uv run --locked --project .github/docs/site python .github/docs/scripts/check_site.py &&
    uv run --locked --project .github/docs/site mkdocs serve --dev-addr 127.0.0.1:8000
    ```

Use a Git clone (the theme reads history), then open [http://127.0.0.1:8000/Cotopaxi/](http://127.0.0.1:8000/Cotopaxi/). See [dependency maintenance](../compatibility.md#maintaining-dependencies) to add/update packages or reproduce CI.

Restore the lab environment setting before returning to lab work in the same
terminal. Stop the preview with `Ctrl+C` when finished.
