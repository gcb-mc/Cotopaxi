# Python, SDK compatibility, and dependency maintenance

Compatibility checked **2026-12-15**. The repository uses a uv workspace with one committed `uv.lock`, not separate mutable pip environments for docs, scripts, and deployment.

## Repository inventory

The original paths were stdlib `venv`/pip setup in `scripts/setup_foundry.py`, separate Foundry/docs requirements files, a separately packaged Python agent, a pip-based `agent-definition/Dockerfile`, an ACR build in `scripts/camp1/deploy_agent.py`, and one GitHub Actions documentation workflow. No devcontainer, `azure.yaml`, Bicep/Terraform deployment, or existing lint/type-check/test configuration was present. Provisioning remains in the existing Azure CLI setup script; this migration does not introduce another deployment framework. Camp 1's optional Path B has readers generate their own local `azure.yaml` with `azd ai agent init`; none is committed.

## Selected versions and rationale

| Component | Selected version | Evidence and rationale |
|---|---|---|
| Python | **3.12** (`>=3.12,<3.13`) | Retains the existing CI/container minor version. Locked sync and offline tests passed on CPython 3.12.13 x64. No downgrade to the earlier 3.11 troubleshooting environment is required. |
| uv | **0.11.19** | Verified installed version; pinned in CI, Docker and bootstrap instructions. The manifest declares this as the minimum so dependency-update services can use a newer uv; their lock changes must still pass the pinned CI toolchain. |
| `azure-ai-projects` | **2.12.0** | Preserves the installed SDK generation. Microsoft Learn documents Python 3.10+ and the v1 project data plane for this 2.x client. |
| `openai` | **3.66.0** | Preserves the installed version. Projects 2.12.0 requires OpenAI >=3.0.0; offline mocked Responses requests passed with this exact pair. |
| `azure-identity` | **1.27.1** | Preserves existing Azure CLI guest-tenant and hosted managed-identity authentication. |
| `azure-ai-agentserver-responses` | **2.4.0** | The documented Responses host, three-argument async handler and `TextResponse` match the existing implementation; exercised by offline agent tests. |
| `httpx` | **0.29.0** | Explicit runtime dependency: the selected OpenAI telemetry plugin imports it, but the minimal upstream dependency set did not install it. The agent-only check exposed this missing dependency, hidden in the full development environment. |
| `azure-ai-evaluation` | **1.18.12** | Preserves the installed evaluation package; its import is checked offline. Actual cloud evaluation is not exercised by these tests. |
| `azure-monitor-opentelemetry` | **1.8.12** | Preserves the installed telemetry distribution. The hosted protocol library still owns its exporter; no duplicate exporter is added. |
| `azure-monitor-query` | **2.0.0** | Preserves the installed Log Analytics SDK and dashboard imports. |
| OpenTelemetry API / SDK | **1.45.3** | Matches the existing environment and locked telemetry dependencies. |
| Docs | MkDocs 1.6.1, mkdocs-shadcn 0.10.7, pymdown-extensions 10.21, Pygments 2.19.2 | Same versions as before, now in their own `.github/docs/site` project and lock. The site build needs none of the Azure SDK stack, so an SDK resolution problem cannot block it, and a docs-only update cannot move SDK versions. |

`camps/camp-1/agent-definition/pyproject.toml` is the separately packaged `bank-assistant` workspace member. The root is a non-packaged workshop project that depends on it and adds evaluation/monitoring utilities; pytest is its default dependency group. `uv sync --locked` installs the complete local/CI lab environment; the image installs only the agent member from the **same lock**, with the same resolved runtime versions. Platform-specific wheels and OS-only dependencies can differ.

`.github/docs/site/` is a second, independent project with its own `uv.lock` (excluded from the root workspace) holding only the site tooling. Docs commands use `--project .github/docs/site` and its own environment.

The previous unbounded requirements files have been removed rather than maintained as a second dependency source. Python 3.11 and native Windows ARM64 are not supported targets for this lock; use x64 Python 3.12 on Windows ARM64 as described in [setup script reference](guides/setup-script-reference.md#windows-arm64-pandas-or-aiohttp-build-errors). An existing environment is not a mechanism for changing Python architecture.

## APIs and preview boundaries

| Actual path | Classification and control |
|---|---|
| `AIProjectClient`, `.deployments.list()`, `.agents.create_version()`, `.agents.get_version()` | Existing 2.x project/agent management calls; retained, not migrated to the older 1.x/Assistants API. Offline tests validate the hosted definition's existing protocol payload. Live service acceptance still needs Azure validation. |
| `.get_openai_client()` and `.responses.create()` | Existing project/model Responses flow. The hosted server uses this path with no blanket preview opt-in. |
| `.get_openai_client(agent_name=...)` | Microsoft Learn labels agent-endpoint targeting as requiring `allow_preview=True`. `invoke_agent.ask()` explicitly opts in through `project_client(allow_preview=True)`; other shared-client callers default to `False`. This is the narrow compatibility correction needed for the documented contract, not an API-generation migration. |
| Hosted Responses runtime | Existing `ResponsesAgentServerHost`, `CreateResponse`, `ResponseContext`, and `TextResponse`; four-iteration tool loop and baseline/fixed instructions remain unchanged. |
| Management-plane resource provisioning | Existing Azure CLI/REST API version `2025-06-01`, unchanged. Do not confuse it with the project data-plane version or Responses protocol version `2.0.0`. |
| `.beta` operations and custom evaluation preview headers | No application calls use `.beta`, nor add `Foundry-Features: Evaluations=V1Preview`. Do not enable them globally to make an unrelated error disappear. |

A stable SDK can contain preview APIs. The lock also includes upstream-required beta telemetry dependencies, including the Azure Monitor exporter, Azure Core OpenTelemetry tracing, OpenTelemetry instrumentation/semantic conventions, and GenAI instrumentation utilities. They are retained because the selected stable telemetry/runtime packages require them, not because a global prerelease upgrade was enabled. Review changes to these packages and their service behavior explicitly. There is no blanket `--pre` installation in setup or deployment.

The two Camp 1 string assertions are still live regression checks, not replacements for Foundry evaluators. Prompt-agent examples remain a separate guide; they must not overwrite the hosted server.

## Registry and lockfile policy

The selected default index is `https://packagefeedproxy.microsoft.io/pypi/simple/`. This was explicitly selected during migration because direct `files.pythonhosted.org` artifact requests failed TLS negotiation in the authoring environment, while the Microsoft proxy was reachable. It is an external registry dependency, not an Azure application endpoint or a secret store.

Use the same index configuration in local development, CI and Docker. The lock contains stable HTTPS proxy/artifact URLs and hashes, not expiring SAS query strings, usernames, passwords, machine-specific paths, or credentials. An offline test checks artifact URL safety. Do not substitute signed download links into a lockfile or disable TLS validation. If a target network cannot reach this index or its artifact hosts, installation must fail visibly; a registry migration needs its own regenerated/reviewed lock and validation.

Commit each project's manifest and lock together: `pyproject.toml`, `camps/camp-1/agent-definition/pyproject.toml`, `.python-version` and `uv.lock` for the labs; `.github/docs/site/pyproject.toml` and `.github/docs/site/uv.lock` for the site. Keep environments, caches, `.env`, plans and secrets out of Git and build contexts. Never edit resolved versions or hashes in a lockfile by hand.

**Switching to pypi.org.** The proxy is the only index reachable from the authoring environment. GitHub-hosted runners resolved it successfully in CI, but for outside contributors `https://pypi.org/simple` is the better default. On a machine that can reach PyPI and `files.pythonhosted.org`, remove the `[[tool.uv.index]]` block from both `pyproject.toml` files, then run `uv lock` and `uv lock --project .github/docs/site`. Review that no package versions changed, run the full validation below, and commit manifests and locks together. Until then, `uv lock --check` in CI continues to match the committed proxy-based locks.

## Maintaining dependencies

Install the pinned uv release and follow [local setup](prerequisites.md). Run from the repository root:

```powershell
uv lock --check
uv sync --locked
uv run --locked pytest
uv lock --check --project .github/docs/site
uv sync --locked --project .github/docs/site
uv run --locked --project .github/docs/site mkdocs build --strict
uv run --locked --project .github/docs/site python .\.github\docs\scripts\check_site.py
```

The labs and docs use separate environments, so clear `UV_PROJECT_ENVIRONMENT` (or set it to `.github\docs\site\.venv`) before the docs commands; otherwise uv would sync the docs project into the lab environment.

`--locked` checks that the manifest and lock agree and refuses to change the lock. `--frozen` skips this consistency check; this repository uses `--locked` in CI and Docker too. If a future deployment uses `--frozen`, it must first validate the exact committed lock and all workspace manifests.

To add a workshop dependency:

```powershell
uv add <package-name>
```

For docs tooling, use `uv add --project .github/docs/site <package-name>`; for development tools, `uv add --dev <package-name>`. For a hosted runtime dependency, use `uv add --package bank-assistant <package-name>`. Review the manifest and lock together; do not install directly into the environment with pip.

For a selected transitive update within the manifests' existing constraints:

```powershell
uv lock --upgrade-package <package-name>
uv sync --locked
uv run --locked pytest
```

Direct SDK dependencies are pinned intentionally. To upgrade one, select an exact reviewed version and use `uv add --package bank-assistant "azure-ai-projects==<reviewed-version>"` (and compatible OpenAI/Identity versions where required). Read the SDK changelog first, check preview/header changes, run contract tests and the image check, and rehearse the live lab with synthetic data before promotion. Do not change Python in the same SDK-upgrade PR unless that upgrade demonstrably requires it.

Dependabot's **uv** ecosystem opens weekly manifest/lock update PRs for both the labs (`/`) and the docs site (`/.github/docs/site`); GitHub Actions and Docker updates are separately scheduled. Related Foundry SDK changes are grouped, separate from observability updates. No auto-merge is configured. Major SDK upgrades, prerelease dependencies and stable releases that change preview behavior all require human review. Python minor upgrades remain a separately reviewed runtime change; Docker Python major/minor update proposals are excluded.

There was no existing lint/type-check configuration to preserve. Pytest and the existing strict MkDocs/site checks are the offline CI checks; no new formatter or type checker is introduced.

## Hosted-agent image

Build from the **repository root**, not `camps/camp-1/agent-definition`, so the build can read the shared lock:

```powershell
docker build --platform linux/amd64 --file .\camps\camp-1\agent-definition\Dockerfile --tag cotopaxi-agent:local .
docker run --rm --env OTEL_SDK_DISABLED=true --entrypoint python cotopaxi-agent:local -c "import src.server; import opentelemetry.instrumentation.openai_v2"
```

These are also CI steps. The build runs `uv lock --check` and `uv sync --locked --package bank-assistant --no-default-groups --no-editable` on Python 3.12. It uses pinned uv and a pinned build backend. The existing Python 3.12 slim base still receives patch/OS updates; reproducibility of Python dependencies does not imply a byte-identical operating-system image.

The root `.dockerignore` is an allowlist: only workspace manifests/lock/Python pin, the Dockerfile and agent sources enter the build context. It excludes local environments, `.env`, plans, Git history and generated outputs. `deploy_agent.py` now passes this root context, Dockerfile and Linux amd64 platform to ACR. Runtime starts the installed `python -m src.server` on port 8088; it does not install or upgrade packages at startup.

## Validation and remaining limits

- Locked sync and **25 offline tests passed** on Python 3.12.13 x64: SDK/plugin imports, mocked project/model and agent-endpoint Responses requests, hosted definition serialization, explicit preview scope, real tool dispatch/loop bound, setup sync failures, subscription confirmation, Application Insights discovery without the CLI extension, Foundry User role handling, ACR command construction and lock URL safety. The agent-only, non-editable dependency subset also passed imports separately from the full development environment. A Linux amd64 dependency-resolution dry run passed; that is not Linux runtime execution.
- Azure integration is **not** part of pytest or PR checks. After explicit authorization, use the Camp 1 deploy/invoke/regression commands with synthetic data and a non-production project. They can incur charges.
- **GitHub-hosted CI passed** on the pull request that introduced this layout (PR #9): `uv lock --check`, locked sync, pytest, the Linux amd64 image build and import smoke test, and the strict docs build all succeeded on GitHub runners using the Microsoft proxy locks. This also shows runners can reach the proxy. Local Docker image execution remains **unverified**: the installed Docker CLI could not connect to `dockerDesktopLinuxEngine`. Outside contributors' network access to the proxy is still unconfirmed.
- The requested Azure SDK for Python **GitHub changelog check was blocked** by the Azure organization's SAML SSO authorization (`gh api` returned HTTP 403). The installed distribution metadata/source and Microsoft Learn were checked instead. An authorized maintainer must review the changelog before approving SDK version changes; it was not bypassed through another access path.
- No live agent inference, hosted deployment, role grant or credential-requiring evaluation was run as migration validation. An initial agent-only import initialized automatic telemetry and its exporter request timed out; no successful export was established. Subsequent validation probes explicitly disable OpenTelemetry, as do pytest and the image smoke check. Production telemetry remains enabled by the existing runtime. Import/payload tests cannot establish tenant/region availability or live service behavior.
- The runtime warns that its default local Responses storage is not crash-durable. This migration does not enable new resilience/storage features or change that behavior; assess those separately for production.

## Official sources

- [Astral uv installation](https://docs.astral.sh/uv/getting-started/installation/), [GitHub Actions](https://docs.astral.sh/uv/guides/integration/github/), [Docker](https://docs.astral.sh/uv/guides/integration/docker/).
- [Azure AI Projects 2.12.0](https://learn.microsoft.com/python/api/overview/azure/ai-projects-readme?view=azure-python) and [AIProjectClient agent-endpoint preview contract](https://learn.microsoft.com/python/api/azure-ai-projects/azure.ai.projects.aiprojectclient?view=azure-python).
- [Azure AI Agent Server Responses 2.4.0](https://learn.microsoft.com/python/api/overview/azure/ai-agentserver-responses-readme?view=azure-python).
- [Azure SDK for Python Projects changelog](https://github.com/Azure/azure-sdk-for-python/blob/main/sdk/ai/azure-ai-projects/CHANGELOG.md) (access blocked during this migration as noted above).
- [Dependabot supported ecosystems](https://docs.github.com/en/code-security/reference/supply-chain-security/supported-ecosystems-and-repositories).
