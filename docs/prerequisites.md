# Prerequisites

## This workshop

Bring a browser, a text editor, and basic familiarity with HTTP, Python concepts, and tabular data. A spreadsheet is optional. Download the [evidence pack](evidence/index.md) and [editable worksheets](worksheets/index.md) if working offline. Every required result is supplied: no Azure sign-in, paid subscription, model access, portal access, SDK, or executable evaluation is required.

Read CSV as UTF-8 with a header. Read JSON as structured evidence, not service output. Download `.txt` worksheets and edit them as Markdown; these copies remain plain text instead of being transformed into web pages.

## Optional website authoring

The repository README documents an isolated Python environment and strict MkDocs build. This builds documentation only; it does not provision infrastructure or contact an AI service.

## Future live labs only

Do **not** create these resources for this edition. Future labs would need an Azure subscription and budget, a supported Foundry project/hosted-agent environment, available model deployment and quota, Python tooling, and Application Insights with a Log Analytics workspace. Resource creation and agent/model use require separately scoped permissions; a reader role is not deployment authorization.

For querying traces, current [Foundry guidance](https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup) specifies Log Analytics Reader on the connected Application Insights resource and Privileged Monitoring Data Reader for protected underlying tables. Administrators must verify effective resource/table access and organization policy. Use managed identity or approved Entra authentication for future ingestion and tools; never put tokens in worksheets.

Observability Agent requires Azure Copilot access, supported regions and telemetry read access. [Camp 2](camps/camp2-operations/index.md#availability-and-access) separates on-demand use from autonomous operations. Hosting, model inference, telemetry ingestion/retention, queries, and evaluations can incur charges. Agree on budgets, data residency, retention, and deletion before any live implementation.
