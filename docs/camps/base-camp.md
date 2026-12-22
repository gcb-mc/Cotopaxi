# Base Camp: a local agent and its traces

Run a small agent on your computer, observe its work, add a tool span, and evaluate its response. This is the first stop before [Camp 1](camp-1.md), where you deploy a hosted agent and investigate a more involved failure.

**Local** describes where the agent code runs. Model requests still go to Microsoft Foundry and can incur Azure charges. This camp does not register or deploy an agent, build a container, or require a container registry.

## Before you begin

Complete [Prerequisites](../prerequisites.md). From the repository root, sign in and run the shared setup for Base Camp and Camp 1:

=== "Windows (PowerShell)"

    ```powershell
    az login
    uv run --locked python .\camps\base-camp\setup\setup_foundry.py
    ```

=== "macOS / Linux"

    ```bash
    az login
    uv run --locked python camps/base-camp/setup/setup_foundry.py
    ```

Select an existing or new Foundry project, a tool-capable model deployment, and Application Insights. Setup writes the project endpoint, model deployment name, tenant and Application Insights resource ID to the root `.env`. It can register providers, create resources, grant roles and incur charges even when reusing a project. It does not write the Application Insights connection string. See the [setup reference](../guides/setup-script-reference.md) for permissions and existing-project options.

Use only synthetic data. Generated responses and trace files are saved under ignored `outputs/base-camp/`; they can still contain model output, so do not share or commit them. The agent records span names, IDs and timing locally, not prompts or tool arguments. Model output itself is saved for the evaluation.

## Four waypoints

| Waypoint | Goal |
|---|---|
| 1 | Call the model locally, then add a synthetic tool |
| 2 | Inspect the saved local trace without invoking again |
| 3 | Add a tool span and inspect the new trace locally and in Azure |
| 4 | Evaluate the saved response |

## Waypoint 1: Run a local agent

The code in `camps/base-camp/scripts/agent.py` creates a project client using `PROJECT_ENDPOINT`, `MODEL_DEPLOYMENT_NAME` and the tenant-aware Azure CLI credential from setup. It makes a model call inside a local invocation span. Start with a hello:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\scripts\agent.py
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/scripts/agent.py
    ```

Now offer the model the `get_camp_weather` tool in `camps/base-camp/scripts/tools.py`. The `--tool` switch selects the code that passes its schema to the model, executes the function locally, and returns the result to the model. The weather is synthetic: **sunny, 18 C**.

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\scripts\agent.py --tool
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/scripts/agent.py --tool
    ```

The run prints the answer, tool-call count, trace ID and saved file. Copy the **tool-enabled trace ID** for the next step. A count of at least one confirms the local tool ran. If the model does not call it, the script fails instead of treating the run as successful; retry or select a model that supports function calling. The tool loop is limited to four model calls.

## Waypoint 2: View the local trace

Read the saved tool-enabled run, replacing `<trace-id>` with the ID printed above:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\scripts\view_local_trace.py "<trace-id>"
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/scripts/view_local_trace.py "<trace-id>"
    ```

The terminal shows a tree of `base_camp.invoke` and `model.responses.create` spans with durations and span IDs. Multiple model spans show the calls before and after the tool response. This command only reads the saved file: it does **not** make another model invocation or require a code change. The tool itself does not yet have a separate span.

## Waypoint 3: Add and query a tool span

Compare `get_camp_weather` and `get_camp_weather_traced` in `camps/base-camp/scripts/tools.py`. The instrumented version wraps the same function in a child span:

```python
with tracer.start_as_current_span("tool.get_camp_weather") as span:
    span.set_attribute("tool.name", "get_camp_weather")
    return get_camp_weather()
```

In `agent.py`, the tool-dispatch code selects that instrumented version when `--instrument-tool` is set. This is application-owned instrumentation, not a span that Foundry can add inside a local Python function. The earlier saved trace cannot acquire a span retroactively.

Run the instrumented version and export its spans to the Application Insights resource selected by setup:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\scripts\agent.py --tool --instrument-tool --export-azure
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/scripts/agent.py --tool --instrument-tool --export-azure
    ```

The script uses Azure CLI to look up that resource's connection string in memory; it does not print or save it. Your signed-in identity needs permission to read the resource. The exporter submits spans and flushes before exit; successful submission does not guarantee ingestion. Telemetry may be subject to sampling or ingestion delays. Sending telemetry to Azure can incur charges; never use private data in this exercise.

Copy the **new** trace ID and rerun the Waypoint 2 local viewer with it. You should now see `tool.get_camp_weather` as its own child of `base_camp.invoke`, alongside the model spans.

To query the same operation in Application Insights, use the existing Camp 1 query utility:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\camp-1\scripts\view_trace.py --operation-id "<trace-id>"
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/camp-1/scripts/view_trace.py --operation-id "<trace-id>"
    ```

The command returns correlated records as JSON. In the Azure portal, open the selected Application Insights resource, search for the trace ID in transaction search, and inspect its end-to-end operation view. Foundry's trace view may also show the operation when the project is connected to that resource; visibility and portal labels depend on current product support. Querying requires telemetry-read permissions. If no records appear, wait for ingestion and check the trace ID, resource, sampling, network, export errors, and [setup reference](../guides/setup-script-reference.md). Field and table names can differ by schema.

## Waypoint 4: Evaluate the response

Evaluate the saved tool-enabled run by its trace ID:

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\base-camp\scripts\evaluate_run.py "<trace-id>"
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/base-camp/scripts/evaluate_run.py "<trace-id>"
    ```

The deterministic checks require at least one tool call and an answer containing both `sunny` and `18`; failures return a nonzero exit code. The pinned Azure AI Evaluation SDK also calculates token-overlap F1 against the synthetic reference `sunny 18`. F1 is a descriptive score, not the pass/fail gate or a full measure of quality. Results can vary with model output; a passing check does not prove the agent is safe.

To request SDK project tracking, add `--publish` to the same command. This opt-in uploads the synthetic response and reference and may require additional project permissions and service availability. The SDK runs the evaluator locally; this is not a Foundry cloud evaluation job. It reports a project results URL only if the SDK returns one; otherwise publication is unconfirmed. The [local SDK documentation](https://learn.microsoft.com/azure/foundry-classic/how-to/develop/evaluate-sdk) currently describes the **Foundry classic** portal, so new-portal visibility is not guaranteed. Guest-tenant authentication for SDK tracking can differ from the agent's explicitly tenant-pinned CLI credential.

Product guidance checked **2026-12-22**: [Azure Monitor OpenTelemetry configuration](https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-configuration) and [local SDK evaluation](https://learn.microsoft.com/azure/foundry-classic/how-to/develop/evaluate-sdk).

## Continue to Camp 1

In [Camp 1](camp-1.md), deploy a hosted agent and use telemetry and evaluation to diagnose an invisible banking-assistant failure.
