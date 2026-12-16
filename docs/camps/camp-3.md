# Camp 3: Template

<div class="expedition expedition-page" markdown>
<p class="eyebrow">Template camp</p>

Placeholder for Camp 3. Replace this summary with one or two sentences on what learners accomplish and the risk this camp addresses.
</div>

This page is a template. Copy its structure when you write the camp, and delete any section you do not need.

**instrument → trace → diagnose → evaluate → govern**

State which part of the loop this camp covers.

## Camp details

| | |
|---|---|
| Tech stack | <!-- TODO: fill in --> |
| Agent type | <!-- TODO: fill in --> |
| Primary risk | <!-- TODO: fill in --> |
| Data | Synthetic data only |

## Prerequisites

<!-- TODO: list required roles, tools, and the completed previous camp. -->

Complete [Camp 2](camp-2.md) first.

## Waypoint 1: Title

Describe the goal in one sentence.

### 1.1 Step title

Use OS tabs only where syntax differs.

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\scripts\<camp>\<script>.py
    if ($LASTEXITCODE -ne 0) { throw "Step failed" }
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python scripts/<camp>/<script>.py
    ```

### 1.2 Step with portal and code paths

=== "Foundry portal"

    Describe the portal steps.

=== "Terminal / VS Code"

    === "Windows (PowerShell)"

        ```powershell
        # TODO: command
        ```

    === "macOS / Linux"

        ```bash
        # TODO: command
        ```

!!! note
    Add callouts for assumptions or where a step needs code.

## Camp 3 recap

| What you validated | Outcome |
|---|---|
| Evidence | <!-- TODO: fill in --> |
| Risk | <!-- TODO: fill in --> |
| Fix | <!-- TODO: fill in --> |
| Validation method | <!-- TODO: fill in --> |

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| <!-- TODO --> | <!-- TODO --> |

!!! warning "Privacy"
    Use synthetic data only. Never include private telemetry, identifiers, customer data, prompts, or credentials.

## Next steps

<!-- TODO: link the next camp or guide when it is ready. -->
