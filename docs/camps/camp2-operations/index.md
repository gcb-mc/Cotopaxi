# Camp 2: Dashboards, Alerts, and Runbooks

**50 minutes · Investigate.** Produce a manual-versus-agent comparison, alert specification, and owned runbook.

## Design a dashboard that leads to action

Start with questions: how many requests, which revision, how slow, how many failures, and which dependency? Show request volume, p50/p95 latency (with counts), failed request count/rate, dependency timeouts/retries, and model/tool breakdown. Filter by time, service, version, environment, and dependency. Do not put user prompts or high-cardinality personal IDs on shared tiles.

Use [operations.csv](../../evidence/operations.csv) as the offline dashboard: two adjacent five-minute windows, 20 unsampled requests each. The incident window has 4 failed requests (20%) versus 0 in the prior window. The average latency increases from 1,000 to 3,000 ms. **These aggregate rows do not contain a latency distribution, so p95 cannot be reconstructed.** The dashboard should mark p95 unavailable instead of inventing it.

## Schema-aware KQL

The [query file](../../evidence/investigation.kql) is for **workspace-scoped Log Analytics**, using `AppRequests` and `AppDependencies`. It scopes by explicit UTC time and `AppRoleName`; a future user must additionally select the correct workspace/resource and inspect its actual schema. No live query is executed here.

| Workspace schema | Application Insights resource-query schema | Meaning |
|---|---|---|
| `AppRequests` / `AppDependencies` | `requests` / `dependencies` | Invocation / downstream calls |
| `TimeGenerated`, `DurationMs` | `timestamp`, `duration` | UTC timestamp / ms numeric versus duration |
| `OperationId`, `Id`, `ParentId` | `operation_Id`, `id`, `operation_ParentId` | Trace / span / parent |
| `AppRoleName`, `AppVersion` | `cloud_RoleName`, `application_Version` | Service / revision |
| `Properties`, `Success` | `customDimensions`, `success` | Custom fields / outcome |

Do not paste workspace queries into a different query scope unchanged. Actual agent invocations may be dependencies instead of requests depending on exporter/service conventions; map your root spans first. The pack assumes one `AppRequests` row per invocation and custom properties mapping `service_version` to the revision. The trace CSV is normalized and is not import-ready Azure telemetry.

The query file contains two independently runnable queries: request-window summary and failed dependency evidence. [Supplied results](../../evidence/query-results.json) match the aggregate CSV and problematic dependency span. The dependency query is illustrative of the representative trace, not all failures in the 20-request incident.

## Manual versus authored agent investigation

First investigate manually. Then read [agent-investigation.txt](../../evidence/agent-investigation.txt), an **authored fictional transcript, not Azure Copilot output**. It deliberately contains one unsupported claim.

Ask an on-demand investigator: "For loma-accounts, compare the two supplied UTC windows. Cite query scope, counts and failed dependency spans. Separate observations from hypotheses and do not recommend unapproved changes." Verify every claim against the underlying rows. An AI summary is not a new independent source.

### Availability and access

Official documentation checked **2026-12-08** describes on-demand chat and deep investigation without provisioning an Observability Agent resource. Start from supported Azure Monitor/Application Insights experiences with Azure Copilot access and appropriate telemetry permissions. Administrator access controls and regional availability still apply; no live access is required here.

The overview lists Australia East, Canada Central, Central US, East Asia, East US, South Central US, UK South, West Central US, and West Europe; some processing is geographically based. Recheck the [current overview](https://learn.microsoft.com/azure/azure-monitor/aiops/observability-agent-overview) before live use. Conversations cannot continue beyond 24 hours; English is supported, other languages have limited support; conversation CMK is not supported.

**Autonomous operations are a separate preview**, using a provisioned Observability Agent resource for durable identity/configuration and background alert correlation. They do not restart resources or change configuration on their own. This course neither provisions nor requires that resource. Do not turn optional preview setup into a prerequisite for on-demand chat.

## Exercise and response design

1. Calculate request failure rate and average latency for each window using the CSV.
2. Reproduce the supplied query-result numbers offline; identify the transcript's supported findings and its unsupported "model saturation" conclusion.
3. Complete the [Camp 2 worksheet](../../worksheets/camp2.txt), including dashboard tiles and the comparison.
4. Specify an **example teaching alert**: failed requests >= 10% over five minutes, at least 20 requests, evaluate every five minutes, severity 2. State query/resource scope, null/sampling behavior, owner, escalation, deduplication, and recovery.
5. Write a runbook with evidence preservation, safe read-only checks, human-authorized mitigation, recovery verification, and handoff.

For this example: 4/20 triggers; 0/20 does not. Below 20 requests is **insufficient volume**, not healthy. Deduplicate by service/environment/condition for 15 minutes; do not suppress a new affected service or higher severity. Missing telemetry gets a separate pipeline-health investigation. Recovery requires two complete healthy windows and restored telemetry. These are teaching choices, not Azure or production defaults.

**Acceptance:** numbers match; unsupported causation rejected; alert has an actionable owner and minimum volume; runbook includes escalation and authorized recovery. See the [worked example](../../facilitator/completed-examples.md#camp-2-investigation-and-response).

Continue to [Camp 3](../camp3-evaluation/index.md).
