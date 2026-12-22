# Cotopaxi repository instructions

## Architecture

Cotopaxi is an independent Microsoft Foundry observability and evaluation
workshop, organized around instrument -> trace -> diagnose -> evaluate ->
govern. Workshop prose and runnable examples must describe the same workflow.

- The website is Markdown in `docs/`, built with MkDocs and the pinned shadcn
  theme. `.github/docs/site/` contains its independent build environment; `.github/docs/scripts/`
  and `.github/docs/overrides/` contain site-only helpers and theme templates. GitHub
  Pages serves it under `/Cotopaxi/`, not the domain root.
- `camps/` contains one directory per camp. Keep each camp's README, scripts,
  assets, setup, and runtime code in its own folder; shared project metadata
  stays at the repository root.
- `camps/camp-1/agent-definition/` is a separately packaged Python hosted agent, not a
  portal-only prompt agent. Its Docker image runs `python -m src.server` on
  port 8088. The Responses-protocol handler calls a Foundry model, dispatches
  `lookup_account` against synthetic records, and bounds the tool loop to four
  iterations.
- `camps/camp-1/scripts/` drives the exercise: build an image remotely in ACR and
  register a hosted agent version, invoke scenarios, run reply assertions,
  then combine regression history with Log Analytics telemetry in a dashboard.
  Run these as scripts from the repository root; they use sibling imports.
- `camps/base-camp/setup/setup_foundry.py` orchestrates local dependencies, Azure login,
  resource/model selection or creation, observability, roles, endpoint checks,
  and root `.env` generation. It is not merely a dependency installer.

## Agents, skills, and Pages maintenance

Use the repository-local guidance for the requested task:

| Task | Guidance |
|---|---|
| Windows usability across setup, scripts and docs | `.github/agents/windows-support.agent.md` |
| Page-content banners and the Home hero | `.github/skills/page-banners/SKILL.md` |
| Alternative paths, methods, or options in any page or camp | `.github/skills/path-choices/SKILL.md` |
| Shell-specific command examples and nested OS tabs | `.github/skills/windows-docs/SKILL.md` |
| Shared Python Windows fixes or necessary PowerShell integration | `.github/skills/windows-scripts/SKILL.md` |

Load the matching skill before its work. Use the Windows agent for multi-file
Windows maintenance or when explicitly requested; simple changes can follow
the skill directly. Keep Python as the shared implementation instead of
generating PowerShell wrappers or assuming Bash counterparts exist.

For Pages changes, inspect the affected docs and runnable examples, update only
the requested content/styles, build strictly and run the site checker, then
check local Windows syntax and UI behavior before the Git workflow below.
Never use live Azure operations as routine validation.

Page-content banners are separate from top navigation. Home uses the distinct
`.expedition-home` hero; Prerequisites and Camp 1 use `.expedition-page`.
Do not extend the rollout without a request. Preserve the theme-rendered page
title, heading anchors, and TOC rather than adding an H1 inside a banner.

## Visual style

The palette is teal and rust, with Fluent typography (Segoe UI and Cascadia
system fonts, no remote fonts) and a small corner radius. The variables live
at the top of `docs/stylesheets/cotopaxi.css`; use them instead of raw hex.
Do not reintroduce blue or other Fluent brand colors.

| Variable | Value | Use |
|---|---|---|
| `--cotopaxi-teal` | `#163b3b` | Banner background |
| `--cotopaxi-rust` | `#9c3d20` | Accent on light backgrounds |
| `--cotopaxi-rust-bright` | `#d45d2f` | Focus outlines, active tab |
| `--cotopaxi-cream` | `#fff9ee` | Text on teal |
| `--cotopaxi-sand` | `#ffe0ad` | Links on teal |
| `--cotopaxi-stone` | `#8a9696` | Neutral borders |
| `--cotopaxi-coral` | `#fc9a84` | Home story band (matches its illustration) |

The Home hero and story band use the artwork in `docs/assets/home-hero.png` and
`docs/assets/home-camp.png`; keep the hero always light, as the artwork assumes.

Tables are plain Markdown and wrap to the page width with no horizontal
scrolling, including inline code. `docs/stylesheets/cotopaxi.css` overrides the
theme's `nowrap` cells for every `article table`; do not add per-table wrapper
classes or fixed column widths.

The theme accent in `mkdocs.yml` stays `oklch(55% 0.17 35)` (rust).

Use `Windows (PowerShell)` and `macOS / Linux` tabs only where syntax differs,
including inside existing terminal tabs. Keep identical commands single.
Across workshop pages and camps, use the collapsible choices in Prerequisites
as the template for alternative paths or methods: `??? path-a "..."` for the
first choice and `??? path-b "..."` for the second. Preserve Foundry portal /
Terminal and OS tabs, nesting them inside a choice when needed.
Follow `.github/skills/path-choices/SKILL.md`; the site checker enforces
collapsible Path/Method/Option declarations across `docs/`.
Keep `pymdownx.tabbed` in standard mode: the pinned shadcn theme does not style
alternate markup. Preserve the focusable radio controls and label focus outline.
PowerShell automation must check native-process `$LASTEXITCODE` immediately;
`$ErrorActionPreference = 'Stop'` alone is not a native exit-code guard.

## Git and upload privacy preflight

Before executing any Git command, check that local plans and Python virtual
environments cannot be included. Read-only Git commands needed to perform this
preflight are the only exception to the check-before-command requirement.

- Never track, stage, commit, push, or upload `plan.md` (at any depth), session
  plans, or any files inside local virtual environments. This includes `.venv/`,
  `.venv312/`, all other `.venv*` directories, and environments at custom paths
  selected through `--venv` or `VIRTUAL_ENV`. Keep session plans outside the repo.
- Inspect the tracked/indexed paths with `git ls-files --cached` and the staged
  change list with `git diff --cached --name-only`. Check actual paths, not just
  `.gitignore`: ignore rules do not protect files already tracked or force-added.
  Confirm ignore coverage for plans and every local environment inside the repo.
- If any protected path is tracked or staged, stop before other Git commands.
  Report the paths and obtain approval for remediation; preserve local files.
  Never force-add protected files or silently rewrite history.
- Before a push or PR, also inspect every outgoing commit for protected paths,
  including files deleted in a later commit. A clean current tree is not proof
  that outgoing history is safe. If the outgoing range cannot be established,
  stop rather than upload unverified history.
- Apply the same exclusion to GitHub API/CLI uploads, PR bodies/comments,
  attachments, release assets, Actions artifacts, and other publishing paths.
  Do not paste plan contents or package local environments for upload.
- Stage intended files explicitly instead of using broad `git add .` commands.
  Repeat the preflight after staging and immediately before committing or
  publishing. These instructions require agent checks; they are not a Git hook.

## GitHub workflow with two approval gates

Follow this sequence for every change. Never push or merge without the explicit
approval for that step, and never commit directly to `main`.

1. **Update `main` and create a feature branch.** Fast-forward local `main`
   from `origin/main`, then branch from it (start from approved code).
2. **Edit locally.** Make changes on the feature branch, run the tests,
   inspect the diff, and fix issues.
3. **Commit locally.** Run the privacy preflight first. Nothing is uploaded yet.
4. **Approval 1: push?** Ask the user before publishing. Only after they
   authorize it, push the feature branch and create the PR. GitHub Actions runs
   the tests; review the changes and the check results.
5. **Approval 2: merge?** Ask the user before the PR enters `main`. Only after
   they authorize it, merge the PR, sync local `main`, and delete the completed
   feature branch.

A request such as "create PR" authorizes step 4 only; merging needs its own
approval. Keep code and docs changes in separate commits or PRs when asked.

## Commands and validation

Run commands from the repository root. These examples use Windows PowerShell.
Python 3.12 and uv 0.11.19 are shared by local development, CI and containers.
The root `pyproject.toml` and `camps/camp-1/agent-definition` workspace member share `uv.lock`
(labs and hosted agent). The MkDocs site has its own `.github/docs/site/pyproject.toml`
and `.github/docs/site/uv.lock`, in a separate environment; clear `UV_PROJECT_ENVIRONMENT`
before docs commands. Do not install or upgrade packages with pip, hand-edit a
lock, or regenerate one to bypass a failed locked sync. See `docs/compatibility.md`
for SDK/preview policy.

Website setup, build, validation and preview:

```powershell
uv lock --check --project .github/docs/site
uv sync --locked --project .github/docs/site
uv run --locked --project .github/docs/site mkdocs build --strict
uv run --locked --project .github/docs/site python .\.github\docs\scripts\check_site.py
uv run --locked --project .github/docs/site mkdocs serve --dev-addr 127.0.0.1:8000
```

Lab environment and offline tests:

```powershell
uv lock --check
uv sync --locked
uv run --locked pytest
```

Open `http://127.0.0.1:8000/Cotopaxi/`. A source checkout needs at least one Git
commit because the theme reads history. Build before running the site checker;
it checks generated `site/` HTML, links, anchors, assets, banner and footer.
For UI changes also check keyboard navigation and narrow layouts, as required
by `CONTRIBUTING.md`.

`.github/workflows/docs.yml` runs the strict build and site checker on pull
requests and pushes to `main`. Only non-PR runs on `main` deploy GitHub Pages.

With Foundry dependencies installed, `.env` configured, Azure CLI signed in,
and `bank-assistant-hosted01` deployed:

```powershell
# One scenario (prints and saves the reply; does not assert correctness).
uv run --locked python .\camps\camp-1\scripts\invoke_agent.py --scenario inactive
# Both regression assertions; nonzero exit on failure.
uv run --locked python .\camps\camp-1\scripts\regression_check.py
# One existing regression assertion.
uv run --locked python -c "import sys; sys.path.insert(0, r'camps\camp-1\scripts'); import regression_check as gate; gate.CASES = [case for case in gate.CASES if case[0] == 'inactive-notice']; gate.main()"
```

These are live Azure calls, not offline tests. Regression runs append their
selected results to `outputs/regression_results.json`; the dashboard reads
the latest run. A single-assertion run therefore produces a partial dashboard
result. Invocation overwrites `outputs/last_reply.json`.

## Cross-file conventions

- Keep navigation and `.github/docs/scripts/check_site.py` synchronized. The current top
  banner order is Prerequisites, Camps, Guides, Resources; each points to its
  section's first page. Prerequisites stays a one-page section. The checker
  encodes the labels and destinations explicitly.
- Use relative documentation links compatible with `/Cotopaxi/`.
  `.github/docs/scripts/theme_urls.py` normalizes shadcn raw-Markdown URLs on Windows;
  retain this hook rather than suppressing strict-build warnings.
- `.github/docs/overrides/templates/footer.html` supplies the issue link on every page and
  retains theme attribution. Footer text and destination are checked.
- Camp 1 deliberately contrasts `baseline` and `fixed` instructions.
  `INSTRUCTIONS_VARIANT` selects the prompt at container startup, and
  `deploy_agent.py --variant fixed` creates a new image and agent version.
  Preserve the baseline's missing inactive-account instruction: diagnosing it
  is the lesson. Keep account fixtures, prompt variants, invocation scenarios,
  regression predicates and `docs/camps/camp-1.md` consistent.
- Local scripts share root `.env` loading, `AGENT_NAME` and project-client
  construction through `_common.py`. They use
  `AzureCliCredential(tenant_id=AZURE_TENANT_ID)` for guest-tenant support.
  Local configuration uses `PROJECT_ENDPOINT`; the hosted server instead
  reads `FOUNDRY_PROJECT_ENDPOINT` and uses `DefaultAzureCredential`.
  Both use `MODEL_DEPLOYMENT_NAME`. Agent invocation uses
  `get_openai_client(agent_name=...).responses.create(...)` with an explicit
  `allow_preview=True` only for this documented agent-endpoint path.
- The hosted protocol library handles telemetry export when Foundry injects
  `APPLICATIONINSIGHTS_CONNECTION_STRING`. The custom `tool.lookup_account`
  OpenTelemetry span records application-owned work. Preserve the distinction
  between platform tracing and custom instrumentation; avoid duplicate
  exporters. Dashboard KQL is a starting point whose schema must be checked
  against actual SDK/service traces.
- Setup uses `uv sync --locked` and honors `UV_PROJECT_ENVIRONMENT` or `--venv`.
  `--skip-install` checks lock synchronization rather than bypassing validation.
  Preserve old environments: use a fresh `.venv-uv` path when migrating. Windows
  ARM64 needs the documented x64 Python 3.12 interpreter for the full SDK stack.
  Do not silently downgrade Python or enable source builds to bypass wheel errors.
  Do not run setup or deployment as routine validation: they can create
  resources, register providers, grant roles and incur Azure charges.
- ACR/Docker builds use the repository root and `camps/camp-1/agent-definition/Dockerfile`
  so they can consume the shared lock. Keep the root `.dockerignore` allowlist;
  never upload environments, local configuration or session plans as build context.
- Follow `CONTRIBUTING.md`: label authored/generated data synthetic, never
  contribute private telemetry, identifiers, customer data, prompts,
  credentials or screenshots. Cite current official Microsoft documentation
  for product behavior and date availability-sensitive guidance. Preserve
  attribution and applicable MIT notices; do not copy third-party prose,
  brand assets or analytics settings.
