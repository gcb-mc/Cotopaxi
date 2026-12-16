# Cotopaxi

**Instrument. Trace. Diagnose. Evaluate. Govern.**

An independent AI agent observability and evaluation workshop for developers and platform engineers. It uses Microsoft Foundry, so you need an Azure subscription.

[Read the site](https://gcb-mc.github.io/Cotopaxi/) · [Foundry tracing guide](docs/guides/foundry-agent-tracing.md)

The workshop content is being rewritten.

## Build the website

For the tools checklist and step-by-step Windows preview instructions, see [Prerequisites & Setup](docs/prerequisites.md).

Python 3.12 and uv 0.11.19 are shared by local development, CI and the hosted-agent image. Install uv using [Astral's instructions](https://docs.astral.sh/uv/getting-started/installation/). For an existing checkout, preserve your old environments by selecting a fresh `UV_PROJECT_ENVIRONMENT` before the first sync; Windows ARM64 needs the [x64 setup](docs/guides/setup-script-reference.md#windows-arm64-pandas-or-aiohttp-build-errors).

```powershell
uv python install
uv lock --check
uv sync --locked
uv run --locked pytest
uv lock --check --project docs-site
uv sync --locked --project docs-site
uv run --locked --project docs-site mkdocs build --strict
uv run --locked --project docs-site python .\scripts\check_site.py
uv run --locked --project docs-site mkdocs serve
```

The repository has two independent locks. The root `pyproject.toml` and the `agent-definition` workspace member share `uv.lock` for the labs and hosted agent. `docs-site/pyproject.toml` has its own `docs-site/uv.lock` for the MkDocs site, so a docs build never resolves the Azure SDK stack. They use separate environments (`.venv` and `docs-site/.venv`); if you set `UV_PROJECT_ENVIRONMENT` for the labs, clear it before the docs commands. See [SDK compatibility and dependency maintenance](docs/compatibility.md) for registry policy, preview APIs, adding/updating dependencies, container builds, and reproducing CI. Live Azure scripts are not part of offline pytest.

The static site uses MkDocs and shadcn, with a project-site base path `/Cotopaxi/`. Pull requests build and validate but cannot deploy. Pushes to `main` deploy with GitHub Pages Actions and scoped deployment permissions.

The shared top banner follows the sections in `mkdocs.yml`: Prerequisites, Camps, Guides, and Resources. Each links to its section's first page. Keep Prerequisites as a one-page section; `scripts/check_site.py` checks the banner order and destinations.

The shared footer in `overrides/templates/footer.html` adds the repository's GitHub issues link to every page while retaining theme attribution. The site checker verifies that each page includes the issue footer.

The pinned theme reads Git history, so a source checkout needs at least one commit before a strict build. A small `scripts/theme_urls.py` hook normalizes the theme's raw-Markdown download URLs on Windows without suppressing strict warnings.

See [contributing](CONTRIBUTING.md).

## Base Camp bonus lab: the invisible failure

An offline lab (no Azure, synthetic data) showing that HTTP 200, a successful tool call and no exceptions do not prove the answer is right. Prerequisite: `uv sync --locked`. Run one mode at a time:

```powershell
uv run --locked python scripts\basecamp\run_failure_lab.py --mode healthy
uv run --locked python scripts\basecamp\run_failure_lab.py --mode wrong_account
uv run --locked python scripts\basecamp\run_failure_lab.py --mode guarded
```

Each run prints the trace ID and the spans. Set `APPLICATIONINSIGHTS_CONNECTION_STRING` to also export to Application Insights. The timed guide, facilitator script and troubleshooting are in [Base Camp](docs/camps/base-camp.md).

Inspired by [Azure-Samples/sherpa](https://github.com/Azure-Samples/sherpa); applicable Azure Samples MIT notices are retained. Original prose and visual treatment. Not an official Microsoft offering or climbing/safety guidance. [MIT license](LICENSE).
