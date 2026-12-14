# Prerequisites

Choose **one** way to run the workshop. Both end with the same things: a Foundry project, a deployed model, Application Insights for traces, and the roles needed to build agents, view traces, and evaluate them.

| | Option A: Foundry portal | Option B: Azure CLI / VS Code |
|---|---|---|
| Best for | Point-and-click, no local tools | Repeatable, scripted setup |
| Local tools | Browser only | Python 3.10+, Azure CLI, VS Code (recommended) |
| Setup | Manual, in the portal | One script, `scripts/setup_foundry.py`, with validation between steps |
| Guide steps | Use the **Portal** tabs | Use the **Terminal (CLI)** tabs |

## What you need either way

- An Azure subscription where you can create resources (**Contributor** or **Owner**), or an existing Foundry project where you have **Azure AI User**.
- Permission to read Application Insights (for example **Log Analytics Reader**) to view traces.
- Synthetic data only. Never use real customer data.

## Option A: Foundry portal

1. Sign in to the [Foundry portal](https://ai.azure.com) with your work account.
2. Create a project (or select an existing one): **Create new** and choose a name, subscription, resource group and region.
3. Open **Models + endpoints** (or **Model catalog**), choose a chat model, and select **Deploy**. Note the deployment name.
4. Confirm access: in the Azure portal, open the Foundry resource, then **Access control (IAM)** and **Check access** for yourself. You need **Azure AI User** or higher.
5. Create or pick an Application Insights resource in the Azure portal. You connect it to the project in the [tracing guide](guides/foundry-agent-tracing.md).

📷 **IMAGE:** _Foundry portal project overview showing the project endpoint._

Then continue with the [tracing guide](guides/foundry-agent-tracing.md) and follow the **Portal** tabs.

## Option B: Azure CLI / VS Code

The setup script installs your Python packages into a local `.venv`, signs you in, creates or validates the Foundry project and model, and checks roles. Each step is validated before the next runs, and a failure stops with a suggested fix.

### 1. Install the tools

| Tool | Verify |
|---|---|
| [Git](https://git-scm.com/downloads) | `git --version` |
| [Python 3.10+](https://www.python.org/downloads/) | `python --version` (on Windows, `py -3 --version`) |
| [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli) | `az version` |
| [VS Code](https://code.visualstudio.com/) (recommended) | Open the integrated terminal with **Ctrl+`** |

Reopen your terminal after installing.

### 2. Get the repository

```bash
git clone https://github.com/gcb-mc/Cotopaxi.git
cd Cotopaxi
```

Run every following command from this folder (the one containing `scripts/` and `requirements-foundry.txt`).

### 3. Run the setup script

Pick the case that matches you. The default run is interactive: like `az`, it shows numbered menus and you type a number at each one.

=== "Create new resources"

    ```bash
    python scripts/setup_foundry.py
    ```

    At each menu choose **Create a new ...** (Foundry project, model deployment, Application Insights). The script then asks for a base name, resource group, region and model.

=== "Use an existing project and model"

    ```bash
    python scripts/setup_foundry.py
    ```

    At each menu pick the existing item from the list the script finds in your subscription. To skip the menus, pass the values as flags:

    ```bash
    python scripts/setup_foundry.py --existing \
      --project-endpoint "https://<account>.services.ai.azure.com/api/projects/<project>" \
      --model <deployment-name>
    ```

    Copy the endpoint from the Foundry portal project **Overview**. PowerShell: use a backtick `` ` `` instead of `\` for line continuation, or put it on one line.

Useful options (run `python scripts/setup_foundry.py --help` for all):

| Option | Use when |
|---|---|
| `--tenant <tenant-id>` | You are a guest in the resource's tenant |
| `--use-device-code` | Browser sign-in is not possible (remote or headless terminal) |
| `--subscription <name-or-id>` | Skip the subscription prompt |
| `--service-principal` | Sign in with `AZURE_CLIENT_ID`, `AZURE_CLIENT_SECRET` and `--tenant` from environment variables; never put the secret on the command line |
| `--skip-app-insights` | You will create Application Insights yourself |
| `--yes` | Non-interactive; accept defaults |

### 4. Follow the prompts

The script runs these steps and prints `[ok]`, `[warn]` or `[FAIL]` for each check:

1. **Local tools:** Python version and Azure CLI.
2. **Virtual environment:** creates `.venv` and installs `requirements-foundry.txt`, then confirms the packages import.
3. **Azure sign-in:** choose to continue with your current `az` session, sign in with the browser, or use a device code.
4. **Subscription:** choose one from the list; required resource providers are registered if needed.
5. **Foundry project:** choose an existing project from the list, or create a new one.
6. **Model deployment:** choose an existing deployment, or deploy a new model.
7. **Application Insights:** choose an existing resource, create one for traces, or skip.
8. **Role checks:** verifies **Azure AI User** on the Foundry resource and read access to Application Insights, and tries to grant them if missing.
9. **Endpoint check:** calls the project from the venv and confirms your model is visible.
10. **`.env`:** writes endpoint and model settings (no secrets).

📄 **SAMPLE OUTPUT:**

```text
<paste the setup script summary here>
```

New role assignments can take a few minutes to take effect; the script waits and retries.

### 5. Activate the environment and open VS Code

=== "Windows (PowerShell)"

    ```powershell
    .\.venv\Scripts\Activate.ps1
    code .
    ```

    If activation is blocked, skip it and run tools as `.\.venv\Scripts\python`.

=== "macOS / Linux"

    ```bash
    source .venv/bin/activate
    code .
    ```

In VS Code, run **Python: Select Interpreter** and choose the `.venv` interpreter.

Continue with the [tracing guide](guides/foundry-agent-tracing.md) and follow the **Terminal (CLI)** tabs. The guide's scripts read `PROJECT_ENDPOINT` and `MODEL_DEPLOYMENT_NAME` from the environment; load them from `.env` or export them.

### Troubleshooting

| Symptom | What to check |
|---|---|
| `az` not found | Install the Azure CLI and reopen the terminal |
| Provider registration fails | You need Contributor or Owner on the subscription |
| Resource name already taken | Re-run with `--name <other>`; names are globally unique |
| Quota or capacity error on deploy | Lower `--capacity`, try another `--location`, or request quota in the portal |
| Role could not be granted | Ask an Owner to assign **Azure AI User** on the Foundry resource (and **Log Analytics Reader** on Application Insights) |
| Tenant mismatch or `401` | Re-run with `--tenant <tenant-id>` (guest accounts) |
| Endpoint check keeps failing | Wait a few minutes for role propagation, then re-run |
| Package install fails with `metadata-generation-failed` on `pandas` (or `pgcc`/`meson` errors) | Your Python version has no prebuilt `pandas` wheel, so pip tries to compile it. Install the wheel directly with `.venv\Scripts\python -m pip install --only-binary=:all: pandas`, then re-run the script. If that finds no wheel, delete `.venv` and re-run with Python 3.11 or 3.12 (`py -3.12 scripts\setup_foundry.py`) |

#### Library, package, or dependency errors: switch to Python 3.12

Many install errors come from a Python version that is too new for some packages. Use Python 3.12.

**1. Check what's installed**

```powershell
python --version
py -0p
```

If `python --version` already shows **3.12.x**, run the setup script again:

```powershell
python scripts\setup_foundry.py
```

**2. Otherwise, install Python 3.12**

```powershell
winget install Python.Python.3.12
```

Open a **new PowerShell terminal**, then verify:

```powershell
py -3.12 --version
```

**3. Create a fresh 3.12 environment**

From the repository folder, use a different name to preserve your existing environment:

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
```

Reinstall the required dependencies in this new environment, then run the setup script:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements-foundry.txt
python scripts\setup_foundry.py
```

!!! note
    An existing virtual environment cannot be switched to a different Python version. You must create a new one.
## Preview this site locally (authors only)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-docs.txt
.\.venv\Scripts\python -m mkdocs serve --dev-addr 127.0.0.1:8000
```

Use a Git clone (the theme reads Git history), then open [http://127.0.0.1:8000/Cotopaxi/](http://127.0.0.1:8000/Cotopaxi/).
