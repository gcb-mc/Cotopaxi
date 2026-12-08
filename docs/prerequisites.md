# Prerequisites & Setup

## This workshop

Set up your local workspace before [Base Camp](camps/base-camp.md). Basic familiarity with HTTP, Python concepts, and tabular data is helpful; writing or running Python is not required to complete the exercises.

**Local lab means working with supplied synthetic evidence and editable worksheets.** There is no local agent, model server, Azure deployment, or live evaluator to start. Every required result is supplied. The optional local website below serves the curriculum, not an agent API.

The scenario follows Loma Bank's fictional account-assistance agent. You will inspect account-fee answers and privacy/authorization boundaries, not connect a bank account. Never supply real account numbers, balances, banking credentials, or transaction data.

Choose a path:

- **Participants:** complete [local workspace setup](#local-workspace-setup). A browser and text editor are enough.
- **Website authors or anyone wanting a local preview:** also complete [optional website authoring](#optional-website-authoring).

## Required tools

| Tool or access | Participant exercises | Local website preview | Install or verify |
|---|---|---|---|
| Current web browser | Required | Required | Open the [workshop home](index.md) and follow a camp link |
| Text editor | Required | Required | Any plain-text editor works; [VS Code](https://code.visualstudio.com/) is recommended |
| Writable local folder | Required | Required | Create and save a text file; no administrator access is needed for the exercises |
| Spreadsheet or calculator | Optional | Optional | Useful for CSV arithmetic; a text editor and calculator are sufficient |
| Git | Not required when using downloads | Required for the documented preview setup | [Install Git](https://git-scm.com/downloads), then run `git --version` |
| Python with `venv` and `pip` | Not required | Required; Python 3.12 is the CI reference | [Install Python](https://www.python.org/downloads/), then run `py -3.12 --version` on Windows |
| Internet connection | Needed to obtain materials; exercises can then be completed offline | Needed for the initial clone and dependency installation | Download everything before disconnecting |

**Not required:** an Azure account or subscription, Azure CLI, Azure Developer CLI (`azd`), Docker, `uv`, Functions Core Tools, a model API key, or a Copilot subscription. Do not install cloud tooling or sign into Azure for this edition.

VS Code's built-in Markdown preview is enough for worksheets. The [Python extension](https://marketplace.visualstudio.com/items?itemName=ms-python.python) is optional for website authors; no extension is required for the exercises.

## Local workspace setup

### 1. Download the workshop materials

Choose either option while connected to the internet:

- **No command line:** open the [GitHub repository](https://github.com/gcb-mc/Cotopaxi), select **Code > Download ZIP**, and extract it to a writable folder. This provides the curriculum source, evidence, and worksheets together.
- **Individual files:** use the browser's save-link action on every file in the [evidence inventory](evidence/index.md#download-inventory) and download all four [worksheet templates](worksheets/index.md). Also keep local copies of the camp instructions if you will disconnect.

A source ZIP contains Markdown instructions, not a prebuilt HTML website. Read them in your editor's Markdown preview, or use a Git clone and the [local preview setup](#optional-website-authoring). Saving only the published homepage does not save all camps and downloads.

### 2. Create your working copies

1. Create a separate folder for your answers, outside the downloaded repository or source folder.
2. Copy the four templates from the downloaded worksheet folder into your answers folder. Name the copies `camp1.txt`, `camp2.txt`, `camp3.txt`, and `camp4.txt`.
3. Keep the original evidence and templates unchanged so you can check your work against them later.
4. Open a worksheet in your editor, add a practice note, save it, and reopen it to confirm that edits persist.

The `.txt` worksheets contain Markdown. You may rename your answer copies to `.md` for Markdown preview; leave the repository templates as `.txt` so the website keeps them downloadable.

### 3. Check that the evidence opens correctly

1. Open [manifest.json](evidence/manifest.json) as text and find the synthetic provenance and pack version.
2. Open [traces.csv](evidence/traces.csv). Confirm that you can see a header and nine data rows.
3. Open [query-results.json](evidence/query-results.json) as text. It contains supplied results, not a connection to Azure.
4. Open [investigation.kql](evidence/investigation.kql) as text. Read the example queries; you do not need to execute them.

Read CSV as UTF-8 with a header. In a spreadsheet, import trace/span IDs as **text** to avoid numeric conversion or loss of leading zeros. Read JSON as structured teaching evidence, not live service output.

### 4. Confirm you can work offline

If offline participation is planned, temporarily disconnect after downloading. Confirm that your local camp instructions, evidence, and worksheet copies all open. External reference links still need internet access, but no exercise requires calling those services.

## What each camp needs

All camps use the same browser/editor setup. A spreadsheet or calculator remains optional.

| Stop | Local material to have ready | Your output |
|---|---|---|
| [Base Camp](camps/base-camp.md) | [Manifest and evidence definitions](evidence/index.md), four worksheet copies | Shared scenario, evidence vocabulary, and a reviewer |
| [Camp 1: Observe](camps/camp1-tracing/index.md) | [traces.csv](evidence/traces.csv), [Camp 1 template](worksheets/camp1.txt) | Trace tree and operational finding |
| [Camp 2: Investigate](camps/camp2-operations/index.md) | [operations.csv](evidence/operations.csv), [investigation.kql](evidence/investigation.kql), [query-results.json](evidence/query-results.json), [agent-investigation.txt](evidence/agent-investigation.txt), Camp 1 finding, [Camp 2 template](worksheets/camp2.txt) | Investigation comparison, dashboard design, alert, and runbook |
| [Camp 3: Evaluate](camps/camp3-evaluation/index.md) | [dataset.csv](evidence/dataset.csv), [evaluation-config.json](evidence/evaluation-config.json), [evaluation-baseline.csv](evidence/evaluation-baseline.csv), [Camp 3 template](worksheets/camp3.txt) | Evaluation analysis and improvement recommendation |
| [Camp 4: Decide](camps/camp4-release/index.md) | Camp 3 evidence, [evaluation-candidate.csv](evidence/evaluation-candidate.csv), [release.json](evidence/release.json), [Camp 4 template](worksheets/camp4.txt) | Release decision and regression case |

Use the [completed examples](facilitator/completed-examples.md) for review after attempting each exercise, not as a substitute for your own evidence analysis.

## Optional website authoring

These **Windows PowerShell** steps run the curriculum on your own computer. They are optional for participants. Use an organization-approved installation method for [Git](https://git-scm.com/downloads/), [Python 3.12](https://www.python.org/downloads/), and optionally [VS Code](https://code.visualstudio.com/). Reopen PowerShell after installation.

### 1. Verify the tools

```powershell
git --version
py -3.12 --version
```

Both commands should print a version. If you already have a suitable Python interpreter but no `py` launcher, use its executable path in the environment-creation command below.

### 2. Clone the source

From a writable parent folder:

```powershell
git clone https://github.com/gcb-mc/Cotopaxi.git
Set-Location Cotopaxi
```

If you already have a clone, open PowerShell in its root instead; do not clone inside it. Use a Git checkout rather than the downloaded ZIP for this path: the pinned theme reads Git history, and a strict build needs at least one commit.

### 3. Create an isolated environment and install dependencies

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-docs.txt
```

Wait for each command to succeed before continuing. This installs the pinned documentation dependencies, including MkDocs and the theme. The explicit environment interpreter avoids activation and PowerShell execution-policy changes. No global package installation is needed.

### 4. Validate and build

Run each command from the repository root, stopping to resolve any error:

```powershell
.\.venv\Scripts\python scripts\validate.py
.\.venv\Scripts\python -m mkdocs build --strict
.\.venv\Scripts\python scripts\check_site.py
```

The fixture validator should report `PASS`, the strict build should complete without warnings, and the site checker should report `PASS` for HTML links, anchors, assets, and byte-exact downloads. The checker also verifies the shared top-banner order and destinations. These checks validate documentation and authored evidence, not a live agent or evaluation pipeline.

### 5. Start and open the local preview

```powershell
.\.venv\Scripts\python -m mkdocs serve --dev-addr 127.0.0.1:8000
```

Keep that terminal open and visit [the local workshop](http://127.0.0.1:8000/Cotopaxi/). The server binds to your own computer, not your network. At desktop width, check **Prerequisites**, **The Journey**, **Field Kit**, and **Resources** in the top banner. Narrow layouts use **Menu**.

Open a nested camp page and follow **Prerequisites** back to this page. Save a documentation edit to see the preview rebuild. Stop the server with **Ctrl+C** in its terminal when finished.

After the initial clone and dependency installation, this workflow uses local files and does not provision infrastructure or call an AI service. The [repository README](https://github.com/gcb-mc/Cotopaxi#build-the-website) also lists the authoring commands.

## Troubleshooting

| Problem | What to check |
|---|---|
| `git`, `py`, or Python is not found | Reopen PowerShell after installation. Use `py -3.12 --version` to check the requested interpreter; use an installed interpreter's full path if the launcher is unavailable |
| `No module named mkdocs` | Install from `requirements-docs.txt` using the environment's Python, then use that same interpreter for every command |
| PowerShell blocks environment activation | Activation is unnecessary; run `.\.venv\Scripts\python` directly as shown above |
| A requirements or script file cannot be found | Run commands from the repository root, which contains `mkdocs.yml` and `requirements-docs.txt` |
| Strict build fails because Git history is missing | Use a repository clone with its Git history, not an extracted source ZIP |
| Port 8000 is already in use | Keep the other process running; start this preview with `--dev-addr 127.0.0.1:8001` and open `http://127.0.0.1:8001/Cotopaxi/` |
| A worksheet opens in the browser instead of downloading | Use save-link, then open the saved `.txt` file in your editor |
| CSV columns or IDs look wrong | Import as UTF-8, choose comma as the delimiter, and keep ID columns as text; compare with the untouched original |
| A build or validation check fails | Read the reported file/link error and resolve it before continuing; do not bypass strict checks |

## Ready for Base Camp

- You can open the instructions and all evidence needed for your next camp.
- You can edit and save your own worksheet copies without changing the source evidence.
- You understand that the evidence and results are synthetic, not live telemetry or model output.
- If using local preview, the build and site checks pass and nested navigation works.
- You have a reviewer for each camp output.

Keep all worksheets synthetic. Do not paste credentials, live prompts, personal information, or private logs into workshop artifacts.

[Continue to Base Camp](camps/base-camp.md) or [open the field kit](evidence/index.md).

## Future live labs only

Do **not** create these resources for this edition. Future labs would need an Azure subscription and budget, a supported Foundry project/hosted-agent environment, available model deployment and quota, Python tooling, and Application Insights with a Log Analytics workspace. Resource creation and agent/model use require separately scoped permissions; a reader role is not deployment authorization.

For querying traces, current [Foundry guidance](https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup) specifies Log Analytics Reader on the connected Application Insights resource and Privileged Monitoring Data Reader for protected underlying tables. Administrators must verify effective resource/table access and organization policy. Use managed identity or approved Entra authentication for future ingestion and tools; never put tokens in worksheets.

Observability Agent requires Azure Copilot access, supported regions and telemetry read access. [Camp 2](camps/camp2-operations/index.md#availability-and-access) separates on-demand use from autonomous operations. Hosting, model inference, telemetry ingestion/retention, queries, and evaluations can incur charges. Agree on budgets, data residency, retention, and deletion before any live implementation.
