# PowerShell patterns for Cotopaxi

Use these only when PowerShell is necessary. Python remains the shared
implementation; these are not instructions to create wrapper scripts.

## Paths, errors, and native tools

For a future script located directly in `scripts`, resolve its location rather
than assuming the caller's working directory:

```powershell
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$checker = Join-Path $root '.github\docs\scripts\check_site.py'
Push-Location $root
try {
    uv run --locked --project .github/docs/site python $checker
    if ($LASTEXITCODE -ne 0) {
        throw "Site checker failed with exit code $LASTEXITCODE"
    }
}
finally {
    Pop-Location
}
```

Clear a lab `UV_PROJECT_ENVIRONMENT` override before using the docs project.
PowerShell variables passed as arguments preserve spaces in paths; do not
build a command string and evaluate it. `$ErrorActionPreference` handles
PowerShell errors, but native programs also need immediate exit-code checks.

## Environment values

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".venv-uv"
```

Before switching to the docs project:

```powershell
Remove-Item Env:UV_PROJECT_ENVIRONMENT -ErrorAction SilentlyContinue
```

Restore the lab environment selection before returning to lab commands in the
same terminal. Do not change global environment settings for a one-off check.

## Synthetic JSON and encoding

```powershell
$example = @{ scenario = 'inactive'; synthetic = $true }
$json = $example | ConvertTo-Json -Depth 4
$parsed = $json | ConvertFrom-Json
```

Use an explicit depth for nested JSON. Use `ConvertFrom-Json` and
`ConvertTo-Json` rather than adding jq as a dependency.

For temporary UTF-8 output, use `[IO.Path]::GetTempFileName()` to allocate a
file and `[IO.File]::WriteAllText($path, $json, [Text.UTF8Encoding]::new($false))`
for consistent UTF-8 without a BOM across PowerShell versions. Clean up only
the exact file you allocated in a `finally` block. Never write secrets to a
temporary file or recursively delete an environment during cleanup.

Use `curl.exe` when relying on curl flags; `curl` can resolve to a PowerShell
alias. `Select-String` handles text searches. Prefer short commands to fragile
backtick continuations, and never invoke commands assembled from untrusted
input.
