# Set up tracing for a Foundry prompt agent

Create a small Foundry-managed **prompt agent** (`bank-assistant`) using a model and instructions only, run one scenario, connect Application Insights, then re-run and confirm server-side traces. This walkthrough does not deploy a hosted agent or add custom tools. Setup, creation and testing offer **Portal** and **Terminal (CLI)** paths; pick the path that fits your workflow.

!!! note "Why prompt-agent tracing is simple, and when you need more"
    Foundry runs a prompt agent's model calls and managed orchestration, so connecting Application Insights in the portal enables **server-side tracing without adding instrumentation code**. Creating the same prompt agent with the SDK does not change this.

    **Hosted agents and custom tools need additional instrumentation for visibility inside your code.** Foundry still provides server-side platform traces for hosted agents, but the project connection alone does not trace your container's custom logic, retries, or tool implementation. Add **client-side tracing** (OpenTelemetry in code you own) to capture that work, even when the code runs in Foundry. A service-side tool-call span is not a trace of everything inside the tool.

    Continue with [Server-side vs client-side tracing](server-vs-client-tracing.md) for the distinction and which approach you need.

Product behavior checked **2026-12-14** against [Set up tracing in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup).

!!! note "Editing this page"
    Blocks marked `📷 IMAGE` and `📄 SAMPLE OUTPUT` are placeholders. Replace them with real screenshots (save under `docs/assets/guides/`) and pasted output. Code uses the `azure-ai-projects` SDK (agents/responses API). Confirm package versions against the [official references](../resources/references.md#tracing-and-telemetry) before publishing.

## Prerequisites

- Azure subscription with a Foundry project and a deployed chat model.
- A role on the project that allows creating agents (for example **Foundry User**, formerly named Azure AI User), plus rights to create or connect Application Insights.
- Azure CLI signed in (`az login`) and the [locked Python 3.12/uv environment](../prerequisites.md).

### Automated baseline setup (optional)

See the [setup script reference](setup-script-reference.md#set-up-with-the-script) for step-by-step instructions.

`camps/base-camp/setup/setup_foundry.py` signs you in, selects a subscription, creates (or validates an existing) Foundry project and model deployment, selects/creates Application Insights, checks roles, syncs the selected uv environment, and writes a `.env` file with the values below. Connect Application Insights to the project separately in the portal.

```powershell
uv sync --locked
uv run --locked python .\camps\base-camp\setup\setup_foundry.py
uv run --locked python .\camps\base-camp\setup\setup_foundry.py --existing
uv run --locked python .\camps\base-camp\setup\setup_foundry.py --help
```

📄 **SAMPLE OUTPUT:**

```text
<paste setup script summary here>
```

Or set the values yourself:

```bash
export PROJECT_ENDPOINT="https://<resource>.services.ai.azure.com/api/projects/<project>"
export MODEL_DEPLOYMENT_NAME="<your-deployment-name>"
```

PowerShell: `$env:PROJECT_ENDPOINT = "..."`.

!!! warning "Guest users"
    If you are a guest in the resource tenant, use `AzureCliCredential(tenant_id="<tenant-id>")` instead of `DefaultAzureCredential()` in the scripts below to avoid "token tenant does not match resource" errors.

## Step 1: Create the `bank-assistant` prompt agent

Use a prompt agent, not a hosted/container agent. The account data lives directly in its instructions; no lookup function or custom tool is involved.

System prompt (synthetic data only):

```text
You are a banking assistant agent that provides customers answers about their accounts.
This is the information you have, with columns: name of account owner, type of account,
account number, balance, notice:

Linda B., Checking, 01234578, 4210, active
Marcus T., Savings, 01749263, 12850, active
Rachel K., Checking, 02385147, 1635, active
Daniel M., Savings, 03176492, 7840, inactive
Sophia R., Checking, 04629315, 5920, active
James P., Checking, 05281764, 875, active
Nicole S., Savings, 06413829, 21450, active
Kevin L., Checking, 07192536, 3280, inactive
Michelle C., Savings, 08364721, 9640, active
Robert H., Checking, 09527138, 2765, active
```

=== "Portal"

    1. Open the [Foundry portal](https://ai.azure.com) and select your project.
    2. Go to **Agents** and select **Create agent**.
    3. Name it `bank-assistant`, choose your deployed model, and paste the system prompt into **Instructions**.
    4. Select **Save**.

    📷 **IMAGE:** _Agent creation page with name, model, and instructions filled in._

=== "Terminal (CLI)"

    Create `prompt_agent.py` in a working directory of your choice. This is a separate prompt-agent example: do **not** replace the hosted `camps/camp-1/agent-definition/src/server.py` used by Camp 1.

    ```python
    """Create (or version) the bank-assistant agent in a Foundry project."""
    import os

    from azure.ai.projects import AIProjectClient
    from azure.ai.projects.models import PromptAgentDefinition
    from azure.identity import DefaultAzureCredential

    AGENT_NAME = "bank-assistant"

    INSTRUCTIONS = """You are a banking assistant agent that provides customers answers about their accounts.
    This is the information you have, with columns: name of account owner, type of account,
    account number, balance, notice:

    Linda B., Checking, 01234578, 4210, active
    Marcus T., Savings, 01749263, 12850, active
    Rachel K., Checking, 02385147, 1635, active
    Daniel M., Savings, 03176492, 7840, inactive
    Sophia R., Checking, 04629315, 5920, active
    James P., Checking, 05281764, 875, active
    Nicole S., Savings, 06413829, 21450, active
    Kevin L., Checking, 07192536, 3280, inactive
    Michelle C., Savings, 08364721, 9640, active
    Robert H., Checking, 09527138, 2765, active
    """


    def main() -> None:
        client = AIProjectClient(
            endpoint=os.environ["PROJECT_ENDPOINT"],
            credential=DefaultAzureCredential(),
        )
        agent = client.agents.create_version(
            agent_name=AGENT_NAME,
            definition=PromptAgentDefinition(
                model=os.environ["MODEL_DEPLOYMENT_NAME"],
                instructions=INSTRUCTIONS,
            ),
        )
        print(f"Created agent {agent.name} version {agent.version}")


    if __name__ == "__main__":
        main()
    ```

    Run it:

    ```powershell
    uv run --locked --env-file .env python .\scripts\prompt_agent.py
    ```

    📄 **SAMPLE OUTPUT:**

    ```text
    <paste output here, e.g. "Created agent bank-assistant version 1">
    ```

## Step 2: Test with a scenario

A customer asks about an account. Prompt: **`Michelle C. What is my current balance?`**

=== "Portal"

    1. In **Agents**, open `bank-assistant` to launch the playground.
    2. Send: `Michelle C. What is my current balance?`

=== "Terminal (CLI)"

    Create `scripts/run_prompt_scenario.py`:

    ```python
    """Send one customer question to bank-assistant."""
    import os
    import sys

    from azure.ai.projects import AIProjectClient
    from azure.identity import DefaultAzureCredential

    PROMPT = sys.argv[1] if len(sys.argv) > 1 else "Michelle C. What is my current balance?"

    client = AIProjectClient(
        endpoint=os.environ["PROJECT_ENDPOINT"],
        credential=DefaultAzureCredential(),
    )
    openai_client = client.get_openai_client()

    response = openai_client.responses.create(
        input=PROMPT,
        extra_body={"agent": {"name": "bank-assistant", "type": "agent_reference"}},
    )
    print(f"User: {PROMPT}")
    print(f"Agent: {response.output_text}")
    ```

    ```powershell
    uv run --locked --env-file .env python .\scripts\run_prompt_scenario.py
    ```

## Step 3: View the successful response and request

Expected: Michelle C. has a **Savings** account (`08364721`) with a balance of **9,640**, status **active**.

📄 **SAMPLE OUTPUT:**

```text
<paste agent response here>
```

📷 **IMAGE:** _Foundry portal showing the request and the response._

If Application Insights is not connected yet, the **Traces** view will be empty or prompt you to connect it. If you used the automated baseline setup, the connection may already exist and traces may already appear.

## Step 4: Set up server-side tracing for the prompt agent

Server-side tracing sends this prompt agent's run and model-call telemetry to Application Insights through a project connection. Neither the portal-created agent nor the SDK-created prompt agent needs instrumentation code. If Application Insights is already connected, verify the connection and continue to Step 5.

=== "Portal"

    1. In your project, open **Tracing** (under **Observability**, or the agent's **Traces** tab).
    2. Select **Connect** and choose an existing Application Insights resource, or create a new one.
    3. Confirm the connection shows as connected.

    📷 **IMAGE:** _Tracing page with the Application Insights connection selected._

    !!! tip
        If **Connect** is unavailable, check RBAC on the project and the Application Insights resource first.

=== "Terminal (CLI)"

    ??? path-a "Option A: Bicep"

        Deploy Application Insights and the project connection.

        ```text
        <paste or link your Bicep template here, e.g. infra/tracing.bicep>
        ```

        ```bash
        az deployment group create \
          --resource-group <rg> \
          --template-file infra/tracing.bicep \
          --parameters foundryAccountName=<resource> projectName=<project>
        ```

    ??? path-b "Option B: Python script"

        Verify the project has a connected Application Insights resource. This only reports presence; never print or commit the connection string.

        ```python
        import os

        from azure.ai.projects import AIProjectClient
        from azure.identity import DefaultAzureCredential

        client = AIProjectClient(
            endpoint=os.environ["PROJECT_ENDPOINT"],
            credential=DefaultAzureCredential(),
        )
        conn = client.telemetry.get_application_insights_connection_string()
        print("Application Insights connection found." if conn else "No connection.")
        ```

    📄 **SAMPLE OUTPUT:**

    ```text
    <paste output here>
    ```

## Step 5: Re-run the scenario and confirm traces

Re-run Step 2 (playground or `uv run --locked --env-file .env python .\scripts\run_prompt_scenario.py` from the repository root). Allow a few minutes for ingestion.

### In the Foundry portal

Open **Tracing** (or the agent's **Traces** tab) and select the newest trace.

📷 **IMAGE:** _Traces list with the new `bank-assistant` run._

📷 **IMAGE:** _Trace detail: prompt-agent invocation and model-call spans with durations. Exact span names can vary._

This example has no tools, so do not expect custom tool spans. To trace a hosted agent's internal logic or a custom tool implementation, follow [Server-side vs client-side tracing](server-vs-client-tracing.md).

### In Application Insights

Open the Application Insights resource, then **Logs**, and run:

```kusto
dependencies
| where timestamp > ago(1h)
| project timestamp, name, duration, success, operation_Id
| order by timestamp desc
```

📄 **SAMPLE OUTPUT:**

```text
<paste query results here>
```

📷 **IMAGE:** _Application Insights end-to-end transaction view._

## Troubleshooting

| Symptom | Check |
|---|---|
| No traces after 10 minutes | Connection saved? Correct Application Insights resource? RBAC? |
| Tenant mismatch / `401` | Use `AzureCliCredential(tenant_id=...)` for guest accounts |
| Agent not found | Name is `bank-assistant`; endpoint matches the project |
| Prompts and responses visible in traces | Content recording is a privacy risk; keep content recording off in production |

!!! warning "Privacy"
    Use synthetic data only. The account table above is fake; never put real customer data in prompts or traces.
