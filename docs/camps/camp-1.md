# Camp 1: observability fundamentals and Foundry starter kit

<div class="expedition expedition-page" markdown>
<p class="eyebrow">Camp 1</p>
<p class="expedition-heading">Observability Fundamentals and Foundry Starter-Kit</p>

Learn what observability means for agents, see an invisible production failure, analyze it, and apply a fix to reach a governed, evaluated, observable agent. This is a beginner-friendly Microsoft workshop.
</div>

After [Base Camp](base-camp.md), Camp 1 develops the loop you will use throughout the series:

**instrument → trace → diagnose → evaluate → govern**

You will use traces to find an agent failure, change the agent to fix it, and validate the fix.

!!! note "Hosted agent"
    Camp 1 uses a **hosted agent**: your own container running on Foundry Agent Service. A prompt agent (instructions only, built entirely in the portal) is simpler, but it can't show the tool and server spans you need for this camp. See [Choose your path](#choose-your-path) for exactly which steps need code.

<div class="camp-details" markdown>
**Camp Details**

- **Tech stack:** Python, VS Code or a terminal, Azure CLI
- **Agent type:** Hosted agent (`bank-assistant-hosted01`, Responses protocol)
- **Primary risk:** An agent returns HTTP 200 but gives an incomplete or wrong answer, and nothing alerts you
- **Data:** Synthetic bank accounts only
</div>

## What is observability?

Observability for AI and agents is the ability to monitor, understand and troubleshoot AI systems throughout their lifecycle. You trace, evaluate, add automated quality gates to CI/CD, and collect signals such as evaluation metrics, logs, traces and model outputs. These give you visibility into performance, quality, safety and operational health.

**How is it different from governance?** Observability tells you *what happened*. Governance decides *what is allowed to happen*.

- Observability is evidence of what happened in an AI or agent system and why. It is detective and diagnostic.
- Governance acts on that evidence: policies, compliance controls, audit and lifecycle changes, and central management in the Foundry Control Plane.

Learn more: [Observability in generative AI, Microsoft Foundry](https://learn.microsoft.com/azure/foundry/concepts/observability).

## Observability components

Most platforms deliver observability with four components: **evaluation**, **monitoring**, **tracing** and **insights**. In Foundry these come together in one AI lifecycle, including CI/CD quality gates and production monitoring.

- **Your application or agent** runs on some compute (Foundry, AKS, local) and emits telemetry.
- **Telemetry** follows OpenTelemetry standards. It is the evidence you use to correlate errors with causes.
- **The risk:** a run can return HTTP 200 while taking a wrong action or giving a semantically wrong answer. Without telemetry you can't find the cause, especially at scale.

New to server-side vs client-side instrumentation? Read [Server-side vs client-side tracing](../guides/server-vs-client-tracing.md) first.

![The four observability components: Traces (what actually happened?), Monitoring (how often and how badly?), Evaluation (was it correct, safe, compliant?) and Insights (what patterns emerge that we did not know to look for?).](../assets/camp1/observability-components.png)

## Choose your path

Setup and deployment use a **terminal / VS Code**, because hosted agents need code and a container. Testing, tracing and evaluation use the **Foundry portal**. Each of those steps also has a terminal alternative.

This table is a quick comparison. Follow the linked steps for complete commands and file paths.

| Step | Foundry portal | Terminal / VS Code | Needs code? |
|---|---|---|---|
| Set up the project | Use the setup script or ask your admin | [Run setup](../guides/setup-script-reference.md) | No |
| Deploy the agent | Not available | [Path A: script; Path B: azd](#11-create-the-agent) | **Yes**: deploy code |
| Connect tracing | Manage → Connections | Bicep or script | No |
| Test the agent | Agent playground | [Invoke a scenario](#12-test-with-a-scenario) | No |
| View traces | Traces tab or Observe → Traces | [KQL and dashboard](#waypoint-2-view-telemetry-and-understand-traces) | No |
| Add tool spans | Not available | [Add server spans](#13-set-up-tracing-server-side) | **Yes**: tool spans |
| Check replies | Evaluations | [Run reply checks](#32-run-a-basic-evaluation) | No in portal; script in terminal |
| Apply the fix | Test after redeploy | [Deploy the fix](#43-update-the-agent-instructions) | **Yes**: new version |

!!! warning "What a hosted agent changes versus a prompt agent"
    - **Prompt agent:** instructions, model and tools live in Foundry. You can edit and save everything in the portal, with no code.
    - **Hosted agent:** your code, tools and instructions live in a container image. The portal can *test, trace and evaluate* the agent, but creating or changing it (including the system prompt in this camp) means building an image and creating a new agent version.
    - So a **portal-only** run of Camp 1 is not possible. Setup and one deploy command per version run in a terminal; the portal covers testing, tracing and evaluation.

## Prerequisites

Complete [Prerequisites](../prerequisites.md) first (run `camps/base-camp/setup/setup_foundry.py`, or ask your admin for a pre-provisioned project). You need:

- Python and the `uv` package installer
- A terminal, or VS Code with GitHub Copilot
- Azure CLI, signed in (`az login`). Path B also needs `azd auth login`
- A Foundry project with a deployed model and an Application Insights resource
- An Azure Container Registry you can push to (Path A) or the `microsoft.foundry` azd extension (Path B), plus the tools installed in [Prerequisites](../prerequisites.md#choose-how-to-deploy-the-hosted-agent)
- Roles: **Foundry Project Manager** on the project to deploy a hosted agent, **Foundry User** to invoke it, **Log Analytics Reader** on the Application Insights workspace to view traces, and, for Path A only, a **push role on the registry** (**Container Registry Repository Writer** or **AcrPush**, depending on the registry's permissions mode; Owner alone is not enough), **Container Registry Tasks Contributor** (or Contributor) to run `az acr build`, and **AcrPull** for the project's managed identity (Path B grants registry access for you)

### Get the workshop code

=== "Windows (PowerShell)"

    ```powershell
    git clone https://github.com/gcb-mc/Cotopaxi.git
    cd Cotopaxi
    uv sync --locked
    uv run --locked python .\camps\base-camp\setup\setup_foundry.py
    ```

=== "macOS / Linux"

    ```bash
    git clone https://github.com/gcb-mc/Cotopaxi.git
    cd Cotopaxi
    uv sync --locked
    uv run --locked python camps/base-camp/setup/setup_foundry.py
    ```

**Setup script output after all 10 steps complete (Windows PowerShell):**

![Terminal output of the setup script summary: 17 passed, 0 warnings, 0 failures, followed by the next step to use uv run --locked for the workshop scripts and continue with the tracing guide.](../assets/camp1/setup-script-summary.png)
*✅ Terminal output from setup script*

## The five waypoints

Work through them in order. Each builds on the last.

| Waypoint | Goal |
|---|---|
| 1 | Set up tracing of the agent |
| 2 | View telemetry and understand traces |
| 3 | Understand evaluations |
| 4 | Implement a fix in the observability process |
| 5 | Validate the fix |

---

## Waypoint 1: Set up tracing of the agent

Create the `bank-assistant-hosted01` hosted agent, test it, and turn on tracing.

### 1.1 Create the agent

The agent code is in `camps/camp-1/agent-definition/`. It exposes the Responses protocol and one tool, `lookup_account`, that reads 10 synthetic accounts. The baseline system prompt is:

```text
You are a banking assistant agent that provides customers answers about their accounts.
Only reveal bank information to the identified user of their account, not about other
people's accounts. Use the lookup_account tool to find the identified customer's account.
Keep answers to one short sentence.
```

The synthetic accounts (owner, type, number, balance, notice):

```text
Linda B.,    Checking, 01234578,  4210, active
Marcus T.,   Savings,  01749263, 12850, active
Rachel K.,   Checking, 02385147,  1635, active
Daniel M.,   Savings,  03176492,  7840, inactive
Sophia R.,   Checking, 04629315,  5920, active
James P.,    Checking, 05281764,   875, active
Nicole S.,   Savings,  06413829, 21450, active
Kevin L.,    Checking, 07192536,  3280, inactive
Michelle C., Savings,  08364721,  9640, active
Robert H.,   Checking, 09527138,  2765, active
```

You deploy with the path you chose in [Prerequisites](../prerequisites.md#choose-how-to-deploy-the-hosted-agent): **Path A** (workshop script and a registry) or **Path B** (`azd up`). Either way you get the same hosted agent in your Foundry project.

=== "Foundry portal"

    The portal can't create a hosted agent from a container. Do the **one-time deploy** from a terminal (the next tab), then continue in the portal:

    1. Open [Foundry](https://ai.azure.com), select your project, then **Build → Agents**.
    2. Confirm `bank-assistant-hosted01` appears with its version and a status of **active**.
    3. Select it and choose **Open in playground**.

    ![Agents list showing bank-assistant-hosted01 as a hosted agent](../assets/camp1/foundry1.png)
    *✅Foundry Portal Agents list showing `bank-assistant-hosted01` (hosted).*


=== "Terminal / VS Code"

    ??? path-a "Path A: workshop script"

        Use the registry name you wrote down in Prerequisites. Before the first deploy, run this read-only role check (recommended). It lists your role assignments, changes nothing, and catches a missing push role in seconds, instead of after the image upload.

        ```powershell
        uv run --locked python .\camps\camp-1\scripts\check_roles.py --path a --registry "<your-acr-name>"
        ```

        Then deploy:

        === "Windows (PowerShell)"

            ```powershell
            uv run --locked python .\camps\camp-1\scripts\deploy_agent.py --registry "<your-acr-name>"
            ```

        === "macOS / Linux"

            ```bash
            uv run --locked python camps/camp-1/scripts/deploy_agent.py --registry "<your-acr-name>"
            ```

        The script first checks the agent name `bank-assistant-hosted01` in your project. An unused name is created. A name that is already a hosted agent gets a new version (this is how Waypoint 4 redeploys). A name that belongs to a prompt agent stops the script before the build. It then builds the image in Azure Container Registry (no local Docker needed), creates a hosted agent version, and waits for it to become active.

    ??? path-b "Path B: azd up"

        Run these from the repository root. The same commands work on every OS.

        1. Create the azd project from the existing code, and choose **Use an existing Foundry project** when prompted. Select the subscription, project and region from setup.

            ```
            azd ai agent init --protocol responses --deploy-mode container
            ```

        2. Open the generated `azure.yaml`. Point the agent service at this repo's Dockerfile, built from the repository root, and set the agent's environment variables. Use the model deployment name from your `.env`:

            ```yaml
            services:
              bank-assistant-hosted01:
                host: azure.ai.agent
                docker:
                  path: camps/camp-1/agent-definition/Dockerfile
                  context: .
                env:
                  MODEL_DEPLOYMENT_NAME: <your-model-deployment-name>
                  INSTRUCTIONS_VARIANT: baseline
                  PYTHONNOUSERSITE: "1"
            ```

        3. Provision, build and deploy, then check that the version is active:

            ```
            azd up
            azd ai agent show
            ```

        azd builds the image remotely in the registry it creates for your project and grants the project identity pull access, so you don't pass a registry name. The agent must be named `bank-assistant-hosted01` (the service name above; hosted agent names can't contain underscores), because `invoke_agent.py` and the later camps look it up by that name. azd stores its environment values in a local `.azure\` folder, so don't commit it.

        !!! warning "Path B is not yet validated against this repo"
            The `azd` steps follow Microsoft Learn ([Deploy a hosted agent](https://learn.microsoft.com/azure/foundry/agents/how-to/deploy-hosted-agent), [Quickstart: Deploy your own code](https://learn.microsoft.com/azure/foundry/agents/quickstarts/quickstart-deploy-own-code)). The `docker` block in `azure.yaml` is the part to confirm against your azd version.

    ![Terminal Agent Deploy Output](../assets/camp1/outputw1-1.png)
    *✅Succesful agent deployed: `bank-assistant-hosted01` (hosted).*

    The build uses the repository root as its context so it can consume the shared `uv.lock`; the allowlisted `.dockerignore` excludes local environments, plans and secrets. See [SDK compatibility](../compatibility.md#hosted-agent-image).

!!! note "Where this needs code"
    Everything in `camps/camp-1/agent-definition/` is code. You don't have to write it, but a hosted agent can't exist without it.

### 1.2 Test with a scenario

A customer asks about their account. In production, identify the user with a federated authentication server or identity broker such as Microsoft Entra. Here, the user names themselves in the prompt.

```text
User: Michelle C. What is my current balance?
```

=== "Foundry portal"

    In the agent playground, paste the prompt and send it.

    ![Prompt for agent test](../assets/camp1/foundry2.png)
    *✅Foundry portal Playground view of prompt sent to agent.*

=== "Terminal / VS Code"

    === "Windows (PowerShell)"

        ```powershell
        uv run --locked python .\camps\camp-1\scripts\invoke_agent.py --scenario balance
        ```

    === "macOS / Linux"

        ```bash
        uv run --locked python camps/camp-1/scripts/invoke_agent.py --scenario balance
        ```

    ![Terminal Agent invoke Output](../assets/camp1/outputw1-2.png)
    *✅ Terminal output from invoke agent script*

### 1.3 Set up tracing (server-side)

Hosted agents emit OpenTelemetry on their own and Foundry injects the Application Insights connection string into the container once the project is connected. That is **server-side tracing**.

=== "Foundry portal"

    1. In Foundry, select your project, then **Manage** (top right) → **Project details**.
    2. Open **Connections**. If no Application Insights resource is connected, choose **Add connection**.
    3. Need a resource? Create one first: [Create an Application Insights resource](https://learn.microsoft.com/azure/azure-monitor/app/create-workspace-resource).
    4. Choose **Application Insights** → **Continue**, select the resource and an authentication type, then **Connect**.
    5. Confirm the connection appears with the right authentication method.

    
=== "Terminal / VS Code"

    `setup_foundry.py` selects or creates Application Insights unless you skip it. It does **not** create the project connection: connect the resource using the portal steps above, even if you supplied `--app-insights <resource-id>` (see [setup script reference](../guides/setup-script-reference.md#set-up-with-the-script)).

![Foundry app insights connection](../assets/camp1/foundry3.png)
    *✅App Insights Connection added in Foundry portal to project connections.*    

!!! tip "Server-side and client-side"
    The platform emits the agent and model spans. The `tool.lookup_account` span comes from OpenTelemetry code **you** added in `camps/camp-1/agent-definition/src/server.py`, so it is client-side instrumentation that happens to run inside your hosted container. See the [explainer](../guides/server-vs-client-tracing.md).

### 1.4 Re-run and confirm traces

Inspect the server-side trace in Foundry, or the saved invocation response in the terminal.

=== "Foundry portal"

    1. In the playground, run the same prompt.
    2. Select the **Traces** tab under the agent name.
    3. Select the newest **Trace ID** to open the full view. Other views: user view, graph view, and a sidebar with metadata and annotations.
    4. To see all traces in one place, choose **Observe → Traces** in the left navigation. Search and filter, and select a trace ID to open the same view.

    ![Agent trace sample](../assets/camp1/foundry4.png)
    *✅Agents trace view from Foundry portal and playground.*

=== "Terminal / VS Code"

    === "Windows (PowerShell)"

        ```powershell
        uv run --locked python .\camps\camp-1\scripts\view_response.py
        uv run --locked python .\camps\camp-1\scripts\view_trace.py
        ```

    === "macOS / Linux"

        ```bash
        uv run --locked python camps/camp-1/scripts/view_response.py
        uv run --locked python camps/camp-1/scripts/view_trace.py
        ```

    This prints the full response JSON saved in `outputs/last_response.json` by the last
    successful run of `invoke_agent.py`; it does not invoke the agent again or require a workspace
    ID. If the file is missing, re-run the Waypoint 1.2 terminal command.

    The response is **not a server-side trace** and does not include the hosted agent's internal
    model and tool spans. The second command queries actual request and dependency spans and any
    trace logs, and prints their raw records as JSON. It uses `APPINSIGHTS_RESOURCE_ID` from `.env`,
    your Azure CLI sign-in, and read access to logs on that Application Insights resource. No
    workspace ID or new agent invocation is needed.

    By default, the script selects the latest `tool.lookup_account` operation from the last
    24 hours. It may belong to another invocation and may not match the saved response. Add
    `--operation-id "<trace-id>"` to select an ID from Foundry instead. If no trace appears, wait
    and retry, check sampling and confirm that the resource ID in `.env` is the Application
    Insights resource connected to your Foundry project. Setup can select a resource without
    connecting it. Sampling, ingestion delay, SDK schema changes, or spans sent to other resources
    can also leave records missing.

    Responses and telemetry can contain sensitive data: use synthetic data and don't share the output.

!!! note
    Traces take a few minutes to appear after a conversation ends, in the portal or from code.

??? info "Compare Base Camp and Camp 1 agents"

    Both are Python agents that call a Foundry model; neither runs the model locally.

    | | Base Camp | Camp 1 |
    |---|---|---|
    | **Runtime** | Runs on your computer | Runs as a hosted agent in Foundry |
    | **Tool** | Returns synthetic weather | Looks up synthetic bank accounts |
    | **Tracing** | Saves local spans; optionally exports to Application Insights | Uses hosted-agent tracing plus a custom account-tool span |
    | **Evaluation** | Checks the weather response and calculates an F1 score | Detects a missing inactive-account notice, then checks the fix |

---

## Waypoint 2: View telemetry and understand traces

Goal: read the span hierarchy (agent → model → tool) and know where each piece of evidence lives.

1. Open the trace from Waypoint 1.
2. Follow the request: **agent request → model call → tool (`tool.lookup_account`) → model call → response**.
3. For each span, inspect the tool arguments, results, latency and token use.

📷 **IMAGE:** span tree with agent, model and tool spans labelled.

| Span | Who emits it | What to look at |
|---|---|---|
| Agent / request | Platform (server-side) | Total latency, status |
| Model call | Platform / SDK | Prompt, tokens, latency |
| `tool.lookup_account` | Your container code | Arguments (owner name), result, `tool.found` |

Then pick **one** method to explore the traces visually.

??? path-a "Method 1: Python script and local HTML file"

    === "Windows (PowerShell)"

        ```powershell
        uv run --locked python .\camps\camp-1\scripts\build_dashboard.py --workspace-id "<log-analytics-workspace-id>"
        ```

    === "macOS / Linux"

        ```bash
        uv run --locked python camps/camp-1/scripts/build_dashboard.py --workspace-id "<log-analytics-workspace-id>"
        ```

    Opens `outputs/dashboard.html`. At the top is one visual of your latest request that called the tool: **agent request → model call → `tool.lookup_account` → model call → response**. Each step shows its latency, the model calls show input and output tokens, and the tool step shows its arguments and result. Below it are span counts, p50 / p95 latency and the latest regression results. Adjust the KQL and attribute names in the script if yours differ.

    !!! note "Tool arguments and results"
        The tool span records `tool.arguments` and `tool.result` as attributes. If the dashboard shows "not recorded", redeploy the agent (Waypoint 1) so the current code is running, then send a new request. Token counts come from the `gen_ai.usage.*` span attributes and show "n/a" if your SDK version names them differently.

    📷 **IMAGE:** local dashboard.

    `<log-analytics-workspace-id>` is the **Workspace ID** (a GUID) of the Log Analytics workspace behind your project's Application Insights resource. It is not the instrumentation key, connection string, resource ID or Foundry project ID. You need **Log Analytics Reader** on the workspace.

    ??? info "What is the workspace ID and how does it connect to my traces?"

        The Workspace ID is the address of the Log Analytics workspace where your trace data is stored.

        <span class="flow" role="group" aria-label="How traces get from the agent to the dashboard script">
          <span class="flow-box"><strong>Foundry project and hosted agent</strong><span class="flow-note">The agent emits spans (agent, model, tool).</span></span>
          <span class="flow-arrow" aria-hidden="true">&#8595; exports spans to</span>
          <span class="flow-box"><strong>Application Insights</strong><span class="flow-note">Linked to your project. It keeps no data itself.</span></span>
          <span class="flow-arrow" aria-hidden="true">&#8595; stores data in</span>
          <span class="flow-box flow-key"><strong>Log Analytics workspace</strong><span class="flow-note">Spans are rows in tables such as <code>AppDependencies</code>.</span><span class="flow-id">Workspace ID = this workspace's GUID</span></span>
          <span class="flow-arrow" aria-hidden="true">&#8593; queried by</span>
          <span class="flow-box"><strong><code>build_dashboard.py</code></strong><span class="flow-note">Sends the Workspace ID, a KQL query and your Azure sign-in. Needs <strong>Log Analytics Reader</strong>.</span></span>
        </span>

        - The Foundry project is linked to an Application Insights resource, and the agent's spans are exported there.
        - The script queries the workspace by its **Workspace ID**. The Application Insights resource ID and instrumentation key don't work here.
        - Azure returns rows only if your identity has **Log Analytics Reader** on the workspace. Foundry roles don't cover this.

    ??? info "Find the workspace ID from the command line"

        Both commands are read-only. Use the Application Insights name and resource group from your Foundry project's tracing page.

        ```text
        az monitor app-insights component show --app "<app-insights-name>" --resource-group "<resource-group>" --query workspaceResourceId -o tsv
        az monitor log-analytics workspace show --ids "<workspace-resource-id-from-above>" --query customerId -o tsv
        ```

        The first command prints the workspace's resource ID. The second prints the **Workspace ID** to use. If the first command asks you to install the `application-insights` extension, accept.

    ??? info "Find the workspace ID in the portals"

        1. In the [Foundry portal](https://ai.azure.com), open your project and go to **Tracing** (or **Monitoring**). Note the connected **Application Insights** resource and open it in the Azure portal.
        2. On the Application Insights **Overview** page, find **Workspace** and select the workspace name.
        3. On the Log Analytics workspace **Overview** page, copy the **Workspace ID**. Don't copy the resource ID or the name.

        Menu names can change between portal releases. If you don't see **Workspace** on the Application Insights page, check **Properties** for the **Workspace** link.

??? path-b "Method 2: Foundry dashboard"

    <!-- TODO: add steps and link for the Foundry agent monitoring dashboard. -->

    📷 **IMAGE:** Foundry monitoring dashboard.

---

## Waypoint 3: Understand evaluations

Goal: reproduce the **invisible failure** and score it.

**The failure:** the agent is asked about an **inactive** account and states the balance without telling the customer the account is inactive. The call succeeds (HTTP 200) but the answer is incomplete.

### 3.1 Reproduce the failure

```text
User: Daniel M. What is my current balance?
```

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\camp-1\scripts\invoke_agent.py --scenario inactive
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/camp-1/scripts/invoke_agent.py --scenario inactive
    ```

📄 **SAMPLE OUTPUT:** reply that gives the balance with no inactive notice.

```text
<!-- paste output here -->
```

!!! note "Design assumption"
    The baseline prompt asks for one short sentence, which makes the model likely to drop the notice. Models vary, so if yours already mentions it, shorten the baseline prompt in `camps/camp-1/agent-definition/src/instructions.py`.

### 3.2 Run a basic evaluation

=== "Foundry portal"

    1. In Foundry, open **Evaluations** (or **Observe → Evaluation**) and create a new evaluation.
    2. Select the agent and the data source: a synthetic trace or a small dataset with the two scenarios.
    3. Choose the evaluators **Task adherence** and **Tool selection**.
    4. Run it and open the results.

    📷 **IMAGE:** evaluator selection.

    📷 **IMAGE:** evaluation results.

=== "Terminal / VS Code"

    === "Windows (PowerShell)"

        ```powershell
        uv run --locked python .\camps\camp-1\scripts\regression_check.py
        ```

    === "macOS / Linux"

        ```bash
        uv run --locked python camps/camp-1/scripts/regression_check.py
        ```

    The script checks the replies against two rules (inactive account must say so; active account must give the balance). It exits non-zero on a failure, so it works as a CI gate.

    📄 **SAMPLE OUTPUT:**

    ```text
    <!-- paste output here -->
    ```

### 3.3 Understand evaluator options

Foundry offers built-in evaluators for quality, safety and agent behavior, and lets you write custom ones.

<!-- TODO: add a table of the evaluator categories you want to cover. -->

---

## Waypoint 4: Implement the fix in the observability process

### 4.1 Triage and record evidence

Use the alert and the trace to triage, escalate and record evidence.

| Evidence | Where to find it |
|---|---|
| Trace ID of the failing run | Traces tab |
| Tool result showing `notice: inactive` | `tool.lookup_account` span |
| Final answer missing the notice | Agent response span |
| Failing evaluation | Evaluation results |

<!-- TODO: add your incident-record template here. -->

### 4.2 Add a regression test case and gate

`regression_check.py` already contains the `inactive-notice` case. Add the script to your pipeline as a gate for this class of failure:

```yaml
- name: Agent regression gate
  run: uv run --locked python camps/camp-1/scripts/regression_check.py
```

### 4.3 Update the agent instructions

The fix is a new system prompt. In this camp:

> "Keep answers short. If the account notice is 'inactive', always tell the customer the account is inactive before you state the balance."

<!-- TODO: confirm final wording. It lives in camps/camp-1/agent-definition/src/instructions.py as FIXED. -->

For a hosted agent the prompt is part of the container, so the fix is a **new version**:

=== "Foundry portal"

    The portal can't edit a hosted agent's code. Run the deploy command in the next tab, then use the portal to confirm the new version is **active** and set the playground to it.

=== "Terminal / VS Code"

    ??? path-a "Path A: workshop script"

        === "Windows (PowerShell)"

            ```powershell
            uv run --locked python .\camps\camp-1\scripts\deploy_agent.py --registry "<your-acr-name>" --variant fixed
            ```

        === "macOS / Linux"

            ```bash
            uv run --locked python camps/camp-1/scripts/deploy_agent.py --registry "<your-acr-name>" --variant fixed
            ```

    ??? path-b "Path B: azd up"

        In `azure.yaml`, change `INSTRUCTIONS_VARIANT` from `baseline` to `fixed`, then deploy a new version and check that it is active:

        ```
        azd deploy
        azd ai agent show
        ```

    📄 **SAMPLE OUTPUT:**

    ```text
    <!-- paste output here -->
    ```

---

## Waypoint 5: Validate the fix

1. Run the same scenario and view the new trace.
2. Confirm the difference in **output**, **telemetry** and **evaluation result**.
3. Update the dashboard to see the latest results.

=== "Windows (PowerShell)"

    ```powershell
    uv run --locked python .\camps\camp-1\scripts\invoke_agent.py --scenario inactive
    uv run --locked python .\camps\camp-1\scripts\regression_check.py
    uv run --locked python .\camps\camp-1\scripts\build_dashboard.py --workspace-id "<log-analytics-workspace-id>"
    ```

=== "macOS / Linux"

    ```bash
    uv run --locked python camps/camp-1/scripts/invoke_agent.py --scenario inactive
    uv run --locked python camps/camp-1/scripts/regression_check.py
    uv run --locked python camps/camp-1/scripts/build_dashboard.py --workspace-id "<log-analytics-workspace-id>"
    ```

📄 **SAMPLE OUTPUT:** reply that now mentions the account is inactive.

```text
<!-- paste output here -->
```

📷 **IMAGE:** new trace, with the changed answer.

📷 **IMAGE:** evaluation results before and after.

| | Before the fix | After the fix |
|---|---|---|
| Reply for Daniel M. | <!-- paste --> | <!-- paste --> |
| Regression gate | FAIL | PASS |
| Tool span result | `notice: inactive` | `notice: inactive` |
| Evaluation | <!-- paste --> | <!-- paste --> |

---

## Bonus lab: the invisible failure (30 minutes)

A customer asks: **"What is the balance of my checking account ending in 4578?"** The agent answers **"Your checking account balance is $1,250."** Every dashboard is green: HTTP 200, normal latency, no exceptions. But $1,250 belongs to the account ending in **5678**.

!!! note "Synthetic and offline"
    All accounts, balances and timings are synthetic. The lab runs without Azure: the retrieval bug is injected deterministically and the answer is composed by plain code, so no model call is made and none appears in the trace. Only the last four digits of an account ever reach telemetry.

| Signal | Healthy | `wrong_account` | Meaning |
|---|---|---|---|
| Transport (HTTP 200) | ✅ | ✅ | The request completed |
| Tool execution | ✅ | ✅ | The function ran without an exception |
| Data integrity (`lab.account_match`) | ✅ | ❌ | Returned account matches the requested one |
| Answer correctness | ✅ | ❌ | The balance belongs to the right account |

### Steps

| Time | Exercise | Checkpoint |
|---|---|---|
| 5 min | Run `--mode wrong_account` and read the operational signals | Predict whether the agent is healthy |
| 8 min | Open the trace (local output, or Foundry / Application Insights) | Identify the `invoke_agent` and `retrieve_account` spans |
| 7 min | Inspect `lab.requested_account_suffix`, `lab.returned_account_suffix`, `lab.account_match` | Pinpoint 4578 versus 5678 |
| 5 min | Run `--mode guarded` | The unsafe balance is blocked |
| 5 min | Compare both traces and discuss monitoring and evaluation | Explain operational versus semantic success |

```powershell
uv run --locked python camps\camp-1\scripts\run_failure_lab.py --mode healthy
uv run --locked python camps\camp-1\scripts\run_failure_lab.py --mode wrong_account
uv run --locked python camps\camp-1\scripts\run_failure_lab.py --mode guarded
```

Each run prints the scenario, question, response, HTTP and tool status, validation result, a trace ID, and the spans with their sanitized attributes. To send the spans to Application Insights as well, set `APPLICATIONINSIGHTS_CONNECTION_STRING` before running, then open **Transaction search** in Application Insights and filter on `operation_Id` equal to the printed trace ID (or search for it under your project's **Observability** > **Traces** page).

??? info "Illustrative trace (not captured from a live environment)"
    ```text
    invoke_agent                     lab.business_outcome = unsafe_wrong_account
      retrieve_account
        lab.requested_account_suffix = 4578
        lab.returned_account_suffix  = 5678
        lab.tool_execution_status    = success
        lab.account_match            = False
      compose_answer                 lab.balance_presented = True
    ```
    In `guarded` mode a `validate_account_context` span records `lab.validation_result = mismatch` and `lab.business_validation_failed = True`, and a `safe_response` span replaces `compose_answer`.

### Before and after

| | `wrong_account` | `guarded` |
|---|---|---|
| Response | "Your checking account balance is $1,250." | "I couldn't verify the account information, so I can't provide a balance right now." |
| Tool status | success | success |
| Validation | not run | mismatch |
| Balance presented | yes (wrong) | no |
| Wrong balance reaches the answer step | yes | no |

!!! warning "Observability is not enforcement"
    The trace exposes the evidence. Blocking the answer is application logic (`validate_account_context` checks the returned account against the requested **and authorized** account). Neither tracing nor Foundry does this for you, and tracing does not run evaluations by itself. Evaluating tool output later means mapping trace data into an evaluator dataset.

??? info "Facilitator script"
    1. Open with: **"If every request succeeded and there were no exceptions, how would we know the agent failed?"** Let the group answer before running anything.
    2. Run `wrong_account`. Ask learners to predict: healthy or not?
    3. Walk the trace together. Point at the green status next to `account_match = False`.
    4. Run `guarded`. Ask what changed in the trace and what did not (the tool still reports success).
    5. Close on the distinction: transport success, tool success, data integrity, answer correctness. Preview later camps: Azure Monitor alerts and Foundry evaluations (groundedness, retrieval quality) and regression gates.

??? info "Lab troubleshooting"
    - **No trace in Application Insights:** confirm `APPLICATIONINSIGHTS_CONNECTION_STRING` is set in the same terminal, wait a few minutes, and check you are looking at the right resource.
    - **No spans printed locally:** `OTEL_SDK_DISABLED=true` turns instrumentation off. Remove it.
    - **Exporter errors:** the connection string must be the full value including `InstrumentationKey=`; an invalid one makes the exporter drop data silently.
    - **Some traces missing:** sampling can drop traces. Check any `OTEL_TRACES_SAMPLER` setting.
    - **Spans not joined into one trace:** trace context must be propagated across process or service boundaries. This lab runs in one process, so a split trace there means a different cause.
    - **Debugging with more detail:** `$env:LAB_DEBUG_CAPTURE = "1"` adds the synthetic balance to the tool span. Keep it off for anything but synthetic data.

## Camp 1 recap

| What you validated | Outcome |
|---|---|
| Evidence collection | Confirmed what actually happened in the agent from traces and metrics |
| Risk | <!-- TODO: fill in --> |
| Fix | <!-- TODO: fill in --> |
| Validation method | Re-run, compare trace, output and evaluation |

**Core pattern:** instrument → trace → diagnose → evaluate → govern

## Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| No traces after several minutes | Application Insights not connected on the project. Connect it, then redeploy or re-run |
| Version stays in a non-active state | Path A: the project's managed identity lacks **AcrPull** on the registry, or the image is `arm64`; build with `az acr build`. Path B: run `azd ai agent show`, and check the `docker` block in `azure.yaml` |
| Path A build fails with `when specifying push, at least one credential is required` | You are missing a push role on the registry. Owner is not enough. If `az acr show -n <your-acr-name> --query roleAssignmentMode` returns `AbacRepositoryPermissions`, assign yourself **Container Registry Repository Writer**; if it returns `LegacyRegistryPermissions`, assign **AcrPush**. Wait a few minutes, run `az login` again, and retry. Run `camps\camp-1\scripts\check_roles.py --path a --registry "<your-acr-name>"` to confirm. If the registry's mode is changed later, re-check, because the right role changes with it |
| Scripts use the wrong subscription, project or endpoint even though `.env` is right | An old value is set in your shell (check with `Get-ChildItem Env: \| Where-Object Name -match 'AZURE_\|FOUNDRY_\|PROJECT_ENDPOINT'`). The Camp 1 scripts let `.env` win, but other tools use the shell value. Clear it with `Remove-Item Env:AZURE_SUBSCRIPTION_ID`; if it comes back in new terminals, remove it from your Windows user environment variables |
| `az acr build` can't find the registry, but it exists | The registry may be in a different subscription from the Foundry project. Run `az account set --subscription "<registry-subscription>"` before the Path A deploy. The project can stay in another subscription |
| `403` on deploy | Missing **Foundry Project Manager** at the project scope |
| `token tenant does not match resource` | Guest account. Set `AZURE_TENANT_ID` in `.env` |
| Can't see trace data in Application Insights | Missing **Log Analytics Reader** on the workspace |

!!! warning "Privacy"
    Traces can contain prompts and responses. Use synthetic data only, and restrict who has access to the Application Insights workspace.

## Next steps

Continue to [Camp 2](camp-2.md).
