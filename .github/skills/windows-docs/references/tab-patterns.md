# Cotopaxi tab patterns

`mkdocs.yml` enables the standard `pymdownx.tabbed` markup supported by the
pinned shadcn theme. Do not enable `alternate_style`: its different markup does
not match the theme's tab selectors. These examples use existing Cotopaxi
commands; they do not require new scripts or extensions.

## Environment selection

````markdown
=== "Windows (PowerShell)"

    ```powershell
    $env:UV_PROJECT_ENVIRONMENT = ".venv-uv"
    ```

=== "macOS / Linux"

    ```bash
    export UV_PROJECT_ENVIRONMENT=.venv-uv
    ```
````

## OS tabs inside an existing terminal tab

````markdown
=== "Foundry portal"

    Inspect the hosted agent in the playground.

=== "Terminal / VS Code"

    === "Windows (PowerShell)"

        ```powershell
        uv run --locked python .\camps\camp-1\scripts\invoke_agent.py --scenario balance
        ```

    === "macOS / Linux"

        ```bash
        uv run --locked python camps/camp-1/scripts/invoke_agent.py --scenario balance
        ```
````

This invocation is a live Azure call, not a local verification command.

## OS tabs inside an admonition

````markdown
!!! tip "Switch to the docs environment"

    === "Windows (PowerShell)"

        ```powershell
        Remove-Item Env:UV_PROJECT_ENVIRONMENT -ErrorAction SilentlyContinue
        ```

    === "macOS / Linux"

        ```bash
        unset UV_PROJECT_ENVIRONMENT
        ```
````

Commands shared by both shells stay outside these tabs:

```text
uv run --locked --project .github/docs/site mkdocs build --strict
```

## Immediate exit-code inspection

After a native command, do not insert another native command before checking:

````markdown
=== "Windows (PowerShell)"

    ```powershell
    $LASTEXITCODE
    ```

=== "macOS / Linux"

    ```bash
    echo $?
    ```
````

For automated PowerShell sequences, use a terminating check such as
`if ($LASTEXITCODE -ne 0) { throw "Site build failed" }` immediately after the
command. An interactive printed status is not a guard for later commands.
