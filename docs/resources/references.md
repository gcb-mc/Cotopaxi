# Official references

Product guidance checked **2026-12-08** against current Microsoft Learn documentation. These references ground concepts and future directions; **none is a required live setup task** for the offline workshop. Availability, role names, preview status, regions, and portal navigation can change: recheck before live delivery.

## Tracing and telemetry

- [Set up tracing in Microsoft Foundry](https://learn.microsoft.com/azure/foundry/observability/how-to/trace-agent-setup): server-side tracing first, Application Insights connection, querying permissions and content/privacy cautions. The current guide states tracing is GA for prompt, hosted, and external agents; workflow agents are preview.
- [Enable Azure Monitor OpenTelemetry](https://learn.microsoft.com/azure/azure-monitor/app/opentelemetry-enable): application instrumentation concepts; future implementation reference, not a requirement to run a local agent.
- [AppRequests table](https://learn.microsoft.com/azure/azure-monitor/reference/tables/apprequests) and [AppDependencies table](https://learn.microsoft.com/azure/azure-monitor/reference/tables/appdependencies): authoritative workspace fields, units and sampling `ItemCount`.
- [Application Insights data model](https://learn.microsoft.com/azure/azure-monitor/app/data-model-complete): telemetry correlation and resource-query naming context.

## Investigation and response

- [Azure Copilot Observability Agent overview](https://learn.microsoft.com/azure/azure-monitor/aiops/observability-agent-overview): on-demand chat/deep investigation versus autonomous operations preview, regional list, Copilot access, conversation lifetime and encryption limitations.
- [Chat with observability data](https://learn.microsoft.com/azure/azure-monitor/aiops/observability-agent-chat): resource-scoped conversational investigation.
- [Manage Azure Copilot access](https://learn.microsoft.com/azure/copilot/manage-access): organizational access controls.
- [Azure Monitor alert types](https://learn.microsoft.com/azure/azure-monitor/alerts/alerts-types): choose alert semantics for the monitored signal; workshop thresholds are authored teaching choices.
- [Log query scope](https://learn.microsoft.com/azure/azure-monitor/logs/scope): select workspace/resource scope before adapting KQL.

## Evaluation and release learning

- [Evaluate AI agents](https://learn.microsoft.com/azure/foundry/observability/how-to/evaluate-agent): agent evaluation, rubric-based and safety evaluators, dataset and role/region prerequisites.
- [Cloud evaluation with Foundry SDK](https://learn.microsoft.com/azure/foundry/observability/how-to/cloud-evaluation): predeployment and production evaluation workflows; not implemented here.
- [Continuous and scheduled evaluation](https://learn.microsoft.com/azure/foundry/observability/how-to/continuous-scheduled-evaluation): evaluation rules for completed responses or scheduled workloads; future live reference only.
- [Human evaluation (preview)](https://learn.microsoft.com/azure/foundry/observability/how-to/human-evaluation): structured human review and role requirements. The workshop's manual worksheet is independent of this preview feature.
- [AI red teaming agent](https://learn.microsoft.com/azure/foundry/concepts/ai-red-teaming-agent): future authorized safety assessment context. Current safety exercises are inert fictional cases, not a red-team service run.

## Source framework

[Sherpa source](https://github.com/Azure-Samples/sherpa) · [MkDocs](https://www.mkdocs.org/) · [mkdocs-shadcn](https://pypi.org/project/mkdocs-shadcn/)

The framework references are not Microsoft product instructions. See [attribution](attribution.md) for reuse boundaries.
