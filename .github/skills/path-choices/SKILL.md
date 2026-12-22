---
name: path-choices
description: Use when adding, editing, or reviewing alternative paths, methods, or options in Cotopaxi workshop pages and camps. Match the Prerequisites collapsible bars while preserving portal, terminal, and OS tabs.
---

# Cotopaxi path choices

Use `docs/prerequisites.md` as the visual template for alternative approaches
throughout the repository's workshop pages and camps. Read the affected page,
`.github/copilot-instructions.md`, and any referenced commands before editing.

## Required pattern

- Use closed-by-default `??? path-a "..."` and `??? path-b "..."` details for
  the first and second alternatives. Retain the existing Path, Method, or
  Option labels and descriptive titles.
- Reuse the shared `path-a` and `path-b` styles in
  `docs/stylesheets/cotopaxi.css`; do not copy styles or invent page-specific
  wrappers, colors, or JavaScript.
- Keep Foundry portal / Terminal and Windows (PowerShell) / macOS / Linux
  choices as tabs. These select a platform or shell, not a workflow path.
- Paths may contain OS tabs or sit inside a Terminal tab. Each nesting level
  adds four spaces. Keep blank lines around details, tabs, and code fences.
- Put each path's instructions and warnings inside its details. Keep shared
  context and output outside both choices. Preserve commands, YAML
  indentation, anchors, safety notices, and placeholder status.
- Summary tables and prose may reference paths without becoming collapsibles.
  Do not convert sequential steps or explanatory dropdowns into path choices.

## Template inside a terminal tab

````markdown
=== "Foundry portal"

    Follow the existing portal instructions.

=== "Terminal / VS Code"

    ??? path-a "Path A: workshop script"

        === "Windows (PowerShell)"

            ```powershell
            uv run --locked python .\camps\camp-1\scripts\deploy_agent.py --registry "<your-acr-name>"
            ```

        === "macOS / Linux"

            ```bash
            uv run --locked python camps/camp-1/scripts/deploy_agent.py --registry "<your-acr-name>"
            ```

    ??? path-b "Path B: azd up"

        Follow the existing azd setup and deployment steps.
````

For standalone choices, remove the outer terminal tab and four leading
spaces from both details blocks. Camp 1 Waypoint 2 demonstrates this.
Load `.github/skills/windows-docs/SKILL.md` when shell examples are involved.

## Verification

Build the site strictly and run `.github/docs/scripts/check_site.py` using the `.github/docs/site`
environment. The checker rejects Path/Method/Option declarations that do not
use these collapsibles, ignoring examples inside fenced code.

At desktop and narrow widths, verify that both choices start closed, open
independently, and match Prerequisites. Test Enter/Space on their summaries,
portal/terminal switching, nested OS tabs, code blocks, and warnings. Never
run setup, deployment, or other live Azure commands to validate presentation.
