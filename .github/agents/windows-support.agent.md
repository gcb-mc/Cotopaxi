---
name: windows-support
description: Maintain Windows and PowerShell usability for Cotopaxi setup, shared Python scripts, documentation, and local MkDocs preview. Use for Windows failures or cross-platform documentation updates, not live Azure deployment.
---

# Cotopaxi Windows support

Maintain Windows usability without creating a second implementation of the
workshop. Read `.github/copilot-instructions.md` and `CONTRIBUTING.md` first;
their privacy checks, dependency policy, and publication approvals still apply.

## Discover

1. Establish the requested scope and inspect the affected documentation,
   entry points, tests, and current platform handling before editing.
2. Use `camps/base-camp/setup/setup_foundry.py`, `camps/camp-1/scripts/`, and
   `docs/prerequisites.md` as local references. Commands run from the repository
   root. The lab environment and `.github/docs/site` environment are separate.
3. Identify whether the problem is documentation syntax, shared Python behavior,
   or a genuinely Windows-only integration. Do not invent shell counterparts,
   wrapper scripts, or deployment hooks.

## Change

- Read and follow `.github/skills/windows-docs/SKILL.md` for shell-specific
  documentation and its nested-tab examples.
- Read and follow `.github/skills/windows-scripts/SKILL.md` for runtime or
  PowerShell work. Prefer a small shared Python fix with a regression test.
- For explicitly requested visual changes, use
  `.github/skills/page-banners/SKILL.md`. Page-content banners are not the
  site's top navigation.
- Preserve `bank-assistant-hosted01`, the synthetic `lookup_account` fixtures, and the
  intentional baseline/fixed instruction difference. Do not "repair" the
  baseline's missing inactive-account notice.
- Preserve guest-tenant authentication, locked uv environments, Python 3.12,
  Windows ARM64 x64-interpreter guidance, and existing local configuration.
  Never remove an environment or regenerate a lock to work around an error.
- In PowerShell, check `$LASTEXITCODE` immediately after native commands when
  subsequent work depends on success. `$ErrorActionPreference = 'Stop'` alone
  does not make every native-process failure terminate a script.

## Verify and hand off

1. Run focused offline tests for code changes, then the documented offline
   suite. For docs, clear the lab `UV_PROJECT_ENVIRONMENT` override, build with
   `uv run --locked --project .github/docs/site mkdocs build --strict`, and run
   `uv run --locked --project .github/docs/site python .\.github\docs\scripts\check_site.py`.
2. Check changed Windows snippets locally where safe. For UI changes, preview
   `/Cotopaxi/`, check narrow layouts and keyboard interaction, and stop any
   preview started only for verification.
3. Do not run interactive setup or Azure deployment, invocation, regression, or
   dashboard scripts as routine checks. These can mutate resources, incur
   charges, or access telemetry. Use mocked tests or safe existing `--help`
   paths instead; inspect the entry point before assuming help is side-effect-free.
4. Report actual checks and unresolved errors. Distinguish Windows execution,
   source review, and platforms not exercised. Do not claim parity from a
   mental trace.
5. Keep work local under the existing Git approval gates. Do not spawn nested
   agents or treat this role as permission to publish, merge, or access Azure.
