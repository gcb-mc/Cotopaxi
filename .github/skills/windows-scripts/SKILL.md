---
name: windows-scripts
description: Fix Windows compatibility in Cotopaxi shared Python entry points or genuinely necessary PowerShell integration. Use for path, executable discovery, subprocess, encoding, or native exit-code issues; do not generate duplicate shell wrappers.
---

# Cotopaxi Windows scripting

Keep one Python implementation wherever possible. Read repository instructions,
the affected entry point, its shared helpers, and tests before editing.
`camps/base-camp/setup/setup_foundry.py` and `camps/camp-1/scripts/` are the actual local tools;
this repository does not require Bash/PowerShell pairs or azd lifecycle hooks.

## Diagnose and implement

1. Reproduce the smallest safe failure or add an offline failing regression
   test. Distinguish path formatting, process discovery, encoding, and actual
   service failures. Do not use a live Azure call as a diagnostic shortcut.
2. Prefer `pathlib.Path`, explicit repository-root resolution, argument lists
   for subprocesses, and executable discovery through `shutil.which`.
   Preserve the root working directory needed by camp1 sibling imports.
3. Extend the existing shared code rather than adding `.ps1` wrappers around
   Python. Preserve flags, outputs, error behavior, `.env` loading, and
   guest-tenant-aware `AzureCliCredential`.
4. If a truly Windows-only integration needs PowerShell, use
   [powershell-patterns.md](references/powershell-patterns.md). Do not add
   hooks, script pairs, or unrelated features without an explicit requirement.
5. Honor Python 3.12, locked uv sync, custom environment selection, the separate
   docs project, and the documented Windows ARM64 x64 interpreter. Do not
   delete environments, enable unsupported source builds, downgrade Python,
   use ad hoc pip upgrades, or regenerate locks to bypass failures.

## Protect workshop behavior and data

- Keep the `bank-assistant-hosted01` baseline/fixed contrast, synthetic records,
  scenarios, and regression predicates aligned. The baseline intentionally
  omits the inactive-account instruction.
- Preserve the root Docker-context allowlist and Linux hosted-agent target;
  Windows development does not imply a Windows container.
- Never print credentials or commit local configuration, outputs, environments,
  or plans. Use synthetic values in tests and examples.
- Setup can register providers, grant roles, and create resources. Deployment,
  invocation, regression, and dashboard scripts also use Azure. Do not execute
  them as routine verification.

## Verify

Run focused existing pytest cases or add a small regression test for the fixed
behavior, then run `uv run --locked pytest` in the selected lab environment.
Use mocks for Azure and subprocess side effects. Inspect an entry point before
using `--help`; `setup_foundry.py --help` is covered by the existing workflow.

For changed docs, use `windows-docs`, build the separate docs project strictly,
and run `.github/docs/scripts/check_site.py`. Report what ran on Windows and what was only
reviewed; never claim cross-platform execution from source inspection alone.
