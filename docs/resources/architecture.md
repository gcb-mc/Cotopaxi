# Future architecture

**Conceptual only. Nothing is deployed.** The agent runtime is Python **hosted in Foundry**, not a local agent. A developer workstation may author code in a future lab, but is not the agent's hosting tier.

```text
Approved user request
        |
        v
Foundry hosting: Python loma-accounts agent
        |                     |
        v                     v
Model deployment       Read-only account-policy tool -> account-policy dependency
        \_____________________/
                  |
       correlated OpenTelemetry spans
                  v
Application Insights -> Log Analytics workspace
       |                       |
Foundry trace view     Dashboards / KQL / alerts / runbooks
                               |
                 Azure Copilot Observability Agent
                  (on-demand, human-verified)

Privacy-reviewed incident patterns
        -> new versioned regression cases
        -> deterministic + model + calibrated human evaluation
        -> baseline/candidate gates -> human release decision
        -> approved hosted-agent revision (future)
```

Server-side Foundry tracing is the recommended starting point after linking Application Insights. Add application-level instrumentation for custom Python logic only where necessary; avoid duplicate instrumentation and preserve correlation. Exact span types and attributes depend on SDK/service versions: the workshop uses a normalized teaching schema, not a promise of an Azure export shape.

The fictional Loma Bank agent answers general account and fee questions only. Its account-policy tool reads published teaching terms, not customer accounts or transaction systems. It cannot retrieve balances, disclose account-holder details, move money, or open/close accounts; account-specific requests go to authenticated bank support. No real bank integrations or financial advice are included.

Trust boundaries separate user input, untrusted retrieved account-policy text, model output, and authorized tool actions. Tool authorization must be enforced outside model prose. Telemetry access is separately controlled; read access to a model response must not automatically grant production log access.

**Privacy by design:** do not enable prompt/response, tool arguments/results, or secret capture by default. Check actual service-side settings, client settings, and sample exports: server telemetry may capture content unless configured and governed. Record allowlisted operational fields, controlled retention, role-based access, redaction tests, and approved sampling. This design does not assert that a toggle removes every sensitive field automatically.

Future choices needing explicit approval include hosting support and quotas, deployment identity, network boundaries, retry budget, model/version selection, ingestion configuration, resource/table RBAC, data residency, cost limits, and executable evaluation tooling. [Roadmap](roadmap.md) keeps these out of the current edition.
