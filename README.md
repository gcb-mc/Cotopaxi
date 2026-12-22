# Cotopaxi

**Instrument. Trace. Diagnose. Evaluate. Govern.**

An independent, hands-on AI agent observability and evaluation workshop for developers and platform engineers, built around Microsoft Foundry and OpenTelemetry.

A successful request is not always a correct answer. Use synthetic banking scenarios to trace what an agent did, diagnose failures that do not raise exceptions, and validate a fix before it ships.

[Workshop site](https://gcb-mc.github.io/Cotopaxi/) · [Prerequisites](docs/prerequisites.md) · [Base Camp](docs/camps/base-camp.md) · [Camp 1](docs/camps/camp-1.md) · [Contributing](CONTRIBUTING.md)

## What you can do

| Experience | What you will work through | Azure required? |
|---|---|---|
| [Base Camp](docs/camps/base-camp.md) | Run a local agent, inspect its traces, add a tool span, and evaluate a response | Yes, for the model |
| [Camp 1](docs/camps/camp-1.md) | Deploy a container-based banking assistant, inspect model and tool traces, reproduce a missing inactive-account notice, update the instructions, and run regression checks | Yes |
| [Invisible-failure bonus lab](docs/camps/camp-1.md#bonus-lab-the-invisible-failure-30-minutes) | Compare a healthy lookup, a wrong-account response, and a guarded response using deterministic local traces | No, unless exporting telemetry |
| [Foundry prompt-agent tracing guide](docs/guides/foundry-agent-tracing.md) | Set up tracing for a prompt agent as a separate, simpler starting point | Yes |
| [Server-side vs client-side tracing](docs/guides/server-vs-client-tracing.md) | Understand where instrumentation runs and which signals each approach captures | Reading only |

**Workshop status:** Base Camp, Camp 1, their runnable examples, and the tracing guides are available. Camps 2-3 are templates, not completed labs.

## Get started

Install Git and [uv 0.11.19](https://docs.astral.sh/uv/getting-started/installation/). uv manages the workshop's Python 3.12 environment. Then clone the repository:

```text
git clone https://github.com/gcb-mc/Cotopaxi.git
cd Cotopaxi
```

Run all commands below from the repository root. Script examples use **Windows (PowerShell)**; the linked guides include **macOS / Linux** commands. For an existing checkout, preserve old environments by selecting a fresh `UV_PROJECT_ENVIRONMENT` before syncing. Windows ARM64 needs the documented [x64 Python setup](docs/guides/setup-script-reference.md#windows-arm64-pandas-or-aiohttp-build-errors).

### Try the invisible failure locally

No Azure subscription, model deployment, or sign-in is needed. The lab uses synthetic data and runs deterministically. Run one mode at a time:

```powershell
uv sync --locked
uv run --locked python .\camps\camp-1\scripts\run_failure_lab.py --mode healthy
uv run --locked python .\camps\camp-1\scripts\run_failure_lab.py --mode wrong_account
uv run --locked python .\camps\camp-1\scripts\run_failure_lab.py --mode guarded
```

Compare transport success, tool success, account matching, and the business outcome. Each run prints a trace ID and local spans. Export to Application Insights is optional and enabled only when `APPLICATIONINSIGHTS_CONNECTION_STRING` is set. See the [bonus lab walkthrough](docs/camps/camp-1.md#bonus-lab-the-invisible-failure-30-minutes) for the exercise and troubleshooting.

### Run the hosted-agent workshop

Complete [Prerequisites](docs/prerequisites.md), including Azure CLI, an Azure subscription or pre-provisioned Foundry project, and the required permissions. Then sign in and run setup:

```powershell
az login
uv run --locked python .\camps\base-camp\setup\setup_foundry.py
```

Setup installs or validates the locked lab environment, guides resource and model selection or creation, configures observability and roles, checks endpoints, and writes a local `.env`. See the [setup script reference](docs/guides/setup-script-reference.md) for existing-project options and troubleshooting.

**Azure costs:** Setup and deployment can create resources, grant roles, and incur charges. Review the selected subscription and resources before proceeding.

Start with [Base Camp](docs/camps/base-camp.md) to run and trace a local agent. For the hosted-agent exercise, continue with [Camp 1](docs/camps/camp-1.md) and choose one deployment path:

| Path | How it works |
|---|---|
| A: workshop script | Build remotely in Azure Container Registry and register a hosted agent version with `deploy_agent.py`; no local Docker is needed |
| B: Azure Developer CLI | Use the `microsoft.foundry` extension and the guide's `azd` workflow to build and deploy the same agent |

Camp 1 uses a **hosted agent**, not a portal-only prompt agent. Setup, deployment, and instruction changes require a terminal; the Foundry portal supports testing, tracing, and evaluation.

The exercise follows a baseline-to-fixed loop: invoke synthetic account scenarios, inspect model and `tool.lookup_account` spans, catch the missing inactive-account notice, redeploy fixed instructions, and rerun reply assertions. A local HTML dashboard combines Log Analytics telemetry with saved regression results to show request flow, latency, available token counts, and pass/fail evidence. The assertions are a starting quality gate, not a comprehensive safety evaluation.

## Repository map

| Path | Contents |
|---|---|
| [`camps/`](camps/) | One folder per workshop camp; Camp 1 contains its README, assets, scripts, and hosted-agent package |
| [`camps/base-camp/`](camps/base-camp/) | Shared setup, local agent, synthetic tool, trace viewer, and evaluation exercise |
| [`camps/camp-1/README.md`](camps/camp-1/README.md) | Camp 1 entry point and links to its published walkthrough |
| [`camps/camp-1/agent-definition/`](camps/camp-1/agent-definition/) | Packaged Python hosted agent, Responses-protocol server, account tool, synthetic fixtures, prompt variants, and Dockerfile |
| [`camps/base-camp/setup/setup_foundry.py`](camps/base-camp/setup/setup_foundry.py) | Interactive workshop environment and Azure setup |
| [`camps/camp-1/scripts/`](camps/camp-1/scripts/) | Role checks, deployment, invocation, regression checks, dashboard generation, and the offline failure lab |
| [`tests/`](tests/) | Offline tests for the agent, lab, setup, dashboard, SDK contracts, site checker, and lock privacy |
| [`docs/`](docs/) | Published workshop pages, tracing guides, setup reference, assets, and resources |
| [`.github/docs/site/`](.github/docs/site/) | Independently locked MkDocs build environment |
| [`.github/docs/scripts/`](.github/docs/scripts/) | MkDocs URL hook and generated-site checker |
| [`.github/docs/overrides/`](.github/docs/overrides/) | MkDocs theme templates |
| [`.github/`](.github/), [`.vscode/`](.vscode/) | Repository automation and editor recommendations |

## Local development

Python 3.12 and uv 0.11.19 are shared by local development, CI, and the hosted-agent image.

### Offline tests

```text
uv lock --check
uv sync --locked
uv run --locked pytest
```

These tests do not deploy resources or invoke live Azure services. Deployment, invocation, live regression checks, and dashboard queries are separate operations.

### Build and preview the website

The site uses MkDocs with the shadcn theme. Its environment is separate from the labs, so a docs build does not resolve the Azure SDK stack. Clear any lab environment override before running these **Windows (PowerShell)** commands:

```powershell
Remove-Item Env:UV_PROJECT_ENVIRONMENT -ErrorAction SilentlyContinue
uv lock --check --project .github/docs/site
if ($LASTEXITCODE -ne 0) { throw "Docs lock check failed" }
uv sync --locked --project .github/docs/site
if ($LASTEXITCODE -ne 0) { throw "Docs environment sync failed" }
uv run --locked --project .github/docs/site mkdocs build --strict
if ($LASTEXITCODE -ne 0) { throw "Site build failed" }
uv run --locked --project .github/docs/site python .\.github\docs\scripts\check_site.py
if ($LASTEXITCODE -ne 0) { throw "Site checker failed" }
uv run --locked --project .github/docs/site mkdocs serve --dev-addr 127.0.0.1:8000
```

Open <http://127.0.0.1:8000/Cotopaxi/>. A source checkout needs at least one Git commit because the theme reads history. Restore your lab environment override before returning to lab work in the same terminal.

The root project and `camps/camp-1/agent-definition` workspace member share `uv.lock`; `.github/docs/site` has its own lock and environment. See [SDK compatibility and dependency maintenance](docs/compatibility.md) for dependency updates, preview APIs, container builds, and reproducing CI.

Pull requests build and validate the site without deploying it. Pushes to `main` deploy through GitHub Pages Actions. See [Contributing](CONTRIBUTING.md) for site checks, cross-platform guidance, and the contribution workflow.

## Data, attribution, and license

Use synthetic data only. Do not commit `.env`, credentials, private telemetry, real customer data, or screenshots from private environments.

Inspired by [Azure-Samples/sherpa](https://github.com/Azure-Samples/sherpa); applicable Azure Samples MIT notices are retained. Original prose and visual treatment. This is an independent community workshop, not an official Microsoft offering or climbing/safety guidance. [MIT license](LICENSE).
