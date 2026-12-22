# Contributing

Label all generated or authored data synthetic; never submit production telemetry, identifiers, customer data, prompts, credentials, or screenshots from private environments.

Build and check the site with the commands in the README. Check keyboard navigation, narrow layouts, and internal anchors. Cite current official Microsoft documentation for product behavior and date availability-sensitive guidance. Do not copy third-party prose, brand assets, or analytics settings.

## Maintain the site and Windows examples

Use the [Windows-support agent](.github/agents/windows-support.agent.md) for
multi-file Windows maintenance. The repository skills cover
[page banners](.github/skills/page-banners/SKILL.md),
[path choices](.github/skills/path-choices/SKILL.md),
[Windows documentation](.github/skills/windows-docs/SKILL.md), and
[Windows scripting](.github/skills/windows-scripts/SKILL.md).
Keep the shared Python implementation; do not generate shell wrappers.

The initial banner pages are Home, Prerequisites, and Camp 1. Preserve the
Home hero, page titles, heading anchors, top navigation, and footer. Use OS
tabs only for differing syntax and keep existing Foundry portal / Terminal
choices intact.
Use the Prerequisites collapsible bars for alternative paths and methods
across all workshop pages and camps. The site checker enforces this pattern;
see the path-choices skill for standalone and nested examples.

Windows validation is local; the current workflow runs on Linux. From the
repository root in PowerShell, run `uv run --locked pytest` in the selected lab
environment and the safe `uv run --locked python .\camps\base-camp\setup\setup_foundry.py --help`
check. Before docs commands, clear a lab environment override:

```powershell
Remove-Item Env:UV_PROJECT_ENVIRONMENT -ErrorAction SilentlyContinue
uv run --locked --project .github/docs/site mkdocs build --strict
if ($LASTEXITCODE -ne 0) { throw "Site build failed" }
uv run --locked --project .github/docs/site python .\.github\docs\scripts\check_site.py
if ($LASTEXITCODE -ne 0) { throw "Site checker failed" }
```

Restore the lab environment setting before returning to lab work in the same
terminal. Preview at `/Cotopaxi/` and check changed tabs, keyboard focus, and
narrow/desktop layouts. Do not run interactive setup or Azure deployment,
invocation, regression, or dashboard operations merely to check documentation.
Report actual checks and errors; local Windows checks do not prove execution
on macOS/Linux. Follow the repository's privacy preflight and separate push/PR
and merge approvals; a successful preview is not permission to publish.
