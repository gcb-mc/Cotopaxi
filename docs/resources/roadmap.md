# Status and roadmap

## Available now

The curriculum site, exactly four topic camps, Base Camp orientation, Summit synthesis, complete synthetic evidence, editable worksheets, completed examples, facilitator guidance, official references, coverage matrix, contribution guidance, and MIT notices are implemented.

The repository includes strict documentation CI, offline fixture-arithmetic checks and generated-site link/anchor/download checks. These are **documentation checks**, not executable agent evaluations. GitHub Pages publishes the static website; pull requests do not deploy.

## Explicitly deferred: future runnable labs

1. Approve an implementation design, budgets, data governance, roles and supported hosting/model regions.
2. Implement the fictional agent in **Python hosted in Foundry**, with approved tool authorization and no real customer data.
3. Configure Application Insights and server-side tracing; add necessary custom OpenTelemetry instrumentation with content capture disabled/minimized and verified.
4. Build real dashboards, reviewed schema-aware KQL, alerts, and owned runbooks. Optionally demonstrate on-demand Observability Agent if access allows.
5. Implement executable versioned evaluations, repeated baseline/candidate comparisons and human calibration.
6. Add approved release automation and continuous-evaluation feedback with cost, privacy and rollback controls.

No Azure resources, agent source, application IaC, live evaluation automation, or autonomous Observability Agent resource are delivered in this edition. The future roadmap is not authorization to provision any of them. A separate persistent Cotopaxi Project is managed outside this repository by the owning Project coordinator.
