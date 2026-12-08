# Cotopaxi

**Observe. Investigate. Evaluate. Decide.**

An independent, offline-first AI agent observability and evaluation workshop for developers, platform engineers, and technical facilitators.

[Read the curriculum](https://gcb-mc.github.io/Cotopaxi/) · [Start at Base Camp](docs/camps/base-camp.md) · [Download the field kit](docs/evidence/index.md)

| Route | Outcome |
|---|---|
| Base Camp (orientation) | Shared terminology and evidence conventions |
| Camp 1: Instrument and Trace AI Agents | Trace evidence worksheet and operational finding |
| Camp 2: Dashboards, Alerts, and Runbooks | Manual/agent comparison, alert specification, runbook |
| Camp 3: Evaluate Agent Quality | Evaluation analysis and improvement recommendation |
| Camp 4: Regression, Release, and Continuous Evaluation | Release decision and new regression case |
| Summit (synthesis) | Review existing outputs; no additional session |

**Curriculum first, runnable labs later.** All activities use clearly labeled synthetic evidence for one fictional returns-policy agent. No Azure account, model calls, deployment, or agent implementation is needed. The future architecture is a **Python agent hosted in Foundry**, connected to Application Insights, not a local agent. No application IaC or live evaluation automation is included.

## Build the website

Python 3.12 is the CI reference:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-docs.txt
.\.venv\Scripts\python scripts\validate.py
.\.venv\Scripts\python -m mkdocs build --strict
.\.venv\Scripts\python scripts\check_site.py
.\.venv\Scripts\python -m mkdocs serve
```

The static site uses MkDocs and shadcn, with a project-site base path `/Cotopaxi/`. Pull requests build and validate but cannot deploy. Pushes to `main` deploy with GitHub Pages Actions and scoped deployment permissions.

The pinned theme reads Git history, so a source checkout needs at least one commit before a strict build. A small `scripts/theme_urls.py` hook normalizes the theme's raw-Markdown download URLs on Windows without suppressing strict warnings.

See [coverage](docs/resources/coverage.md), [facilitation](docs/facilitator/index.md), [contributing](CONTRIBUTING.md), and [roadmap](docs/resources/roadmap.md).

Inspired by [Azure-Samples/sherpa](https://github.com/Azure-Samples/sherpa); applicable Azure Samples MIT notices are retained. Original scenario, prose, evidence, and visual treatment. Not an official Microsoft offering or climbing/safety guidance. [MIT license](LICENSE).
