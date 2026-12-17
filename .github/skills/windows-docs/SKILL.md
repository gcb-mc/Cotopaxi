---
name: windows-docs
description: Maintain accurate Windows PowerShell and macOS/Linux command examples in Cotopaxi documentation, including OS tabs nested inside Foundry portal and Terminal tabs or admonitions.
---

# Cotopaxi cross-platform documentation

Read the requested page, `.github/copilot-instructions.md`, and the referenced
Python entry points. Start with `docs/prerequisites.md` and
`docs/camps/base-camp.md` as local examples. Do not copy examples from another
workshop or promise nonexistent PowerShell scripts.

## Procedure

1. Inventory affected command blocks and distinguish shell syntax from the
   cross-platform program being invoked. Preserve arguments, execution order,
   working-directory requirements, and warnings about Azure charges.
2. Keep identical commands in one block. Examples include `uv sync --locked`,
   `az account show`, and simple git commands. A block can use PowerShell
   highlighting without needing a duplicate if its syntax also works in Bash.
3. When syntax differs, use `=== "Windows (PowerShell)"` and
   `=== "macOS / Linux"`. Examples include `$env:NAME` versus `export NAME`,
   environment removal, `Set-Location` versus `cd`, and Windows script paths.
   Preserve Windows backslashes and show POSIX paths only in POSIX examples.
4. Read [tab-patterns.md](references/tab-patterns.md) for standalone and nested
   blocks. Each enclosing tab/admonition adds four spaces. Keep blank lines
   around blocks so the Markdown parser recognizes their structure.
5. Preserve existing Foundry portal / Terminal and OS tabs. Use the
   Prerequisites collapsible template for alternative paths or methods:
   `??? path-a "..."` for the first choice and `??? path-b "..."` for the
   second. Put platform and OS tabs inside the appropriate choice, not in
   place of it.
6. Document native-process exit checks when needed. Inspect `$LASTEXITCODE`
   immediately in PowerShell; Bash uses `$?`. Do not suggest that
   `$ErrorActionPreference` alone checks native command success.
   Quote placeholder arguments such as `"<your-acr-name>"`; unquoted angle
   brackets are shell operators, not valid argument placeholders.
7. Prefer the existing shared Python implementation. Runtime fixes belong to
   `windows-scripts`; visuals belong to `page-banners`.

## Environment safety

The lab workspace and `docs-site` use independent locks and environments.
Clear `UV_PROJECT_ENVIRONMENT` before docs commands; restore the lab setting
when returning to lab work in the same terminal. Preserve old environments
and the documented Windows ARM64 x64 Python setup.

Do not expose `.env` values, identifiers, private telemetry, or real account
information. All examples and authored data must be synthetic.

## Verify

Build strictly and run the generated-site checker with the docs project.
Inspect rendered nested tabs, code blocks, anchors, and keyboard navigation at
desktop and narrow widths. Test safe local Windows syntax and offline tests;
never execute setup, deploy, invoke, live regression, or dashboard operations
just to validate a documentation example. State which platforms were executed.
