# Coverage matrix

Every required topic and hands-on outcome has a teaching location and reviewable artifact. Base Camp and Summit are orientation/synthesis, **not additional topic sessions**.

| Requirement | Learning location | Evidence / output |
|---|---|---|
| Terminology and telemetry versus quality | [Base Camp](../camps/base-camp.md#vocabulary) | [Evidence contract](../evidence/index.md) |
| Future Python hosted in Foundry, Application Insights and feedback loop | [Architecture](architecture.md) | [Deferred implementation boundary](roadmap.md) |
| Offline/live prerequisites, identity, permissions, model access, costs | [Prerequisites](../prerequisites.md) | [Current/future status](roadmap.md) |
| Evidence provenance, versions, correlation, units, limitations | [Field definitions](../evidence/index.md) | [Manifest](../evidence/manifest.json) |
| Foundry tracing, Application Insights, server/application distinction | [Camp 1](../camps/camp1-tracing/index.md#learn-trace-the-work-not-the-secrets) | [Trace pack](../evidence/traces.csv) |
| OpenTelemetry, parent-child/resource attributes, model/tool/dependency spans | [Camp 1](../camps/camp1-tracing/index.md) | [Trace fields](../evidence/index.md#trace-fields) |
| Latency, critical path, retries, successful/problematic traces, failure analysis | [Camp 1 inspection](../camps/camp1-tracing/index.md#inspect-successful-and-problematic-runs) | [Trace worksheet](../worksheets/camp1.txt) |
| Redaction, no content capture default, secrets, RBAC, retention, sampling | [Safe telemetry](../camps/camp1-tracing/index.md#safe-telemetry-handling) | [Architecture boundaries](architecture.md) |
| Trace worksheet plus operational finding with uncertainty | [Camp 1 exercise](../camps/camp1-tracing/index.md#exercise) | [Completed finding](../facilitator/completed-examples.md#camp-1-trace-finding) |
| Dashboards, latency/failure dimensions and missing p95 | [Camp 2 dashboard](../camps/camp2-operations/index.md#design-a-dashboard-that-leads-to-action) | [Operations pack](../evidence/operations.csv) |
| Schema-aware KQL, scope and field mappings, supplied offline results | [Camp 2 KQL](../camps/camp2-operations/index.md#schema-aware-kql) | [Queries](../evidence/investigation.kql), [results](../evidence/query-results.json) |
| Azure Copilot Observability Agent access, regions and limitations | [Availability](../camps/camp2-operations/index.md#availability-and-access) | [Official reference](references.md#investigation-and-response) |
| On-demand versus autonomous preview resource distinction | [Camp 2 availability](../camps/camp2-operations/index.md#availability-and-access) | [No-provisioning prerequisites](../prerequisites.md) |
| Manual versus authored agent investigation, evidence verification | [Camp 2 comparison](../camps/camp2-operations/index.md#manual-versus-authored-agent-investigation) | [Authored transcript](../evidence/agent-investigation.txt), [comparison worksheet](../worksheets/camp2.txt) |
| Alert window, threshold, minimum volume, severity, suppression/dedup, recovery | [Camp 2 exercise](../camps/camp2-operations/index.md#exercise-and-response-design) | [Completed alert](../facilitator/completed-examples.md#camp-2-investigation-and-response) |
| Ownership, escalation, runbook and handoff | [Camp 2](../camps/camp2-operations/index.md) | [Runbook worksheet](../worksheets/camp2.txt), [worked runbook](../facilitator/completed-examples.md#camp-2-investigation-and-response) |
| Versioned datasets, provenance, tuning/holdout separation and slices | [Camp 3](../camps/camp3-evaluation/index.md#freeze-what-you-measure) | [Dataset](../evidence/dataset.csv), [configuration](../evidence/evaluation-config.json) |
| Deterministic/model/human evaluations and versioned rubrics | [Camp 3 measurements](../camps/camp3-evaluation/index.md#three-complementary-measurements) | [Baseline ratings](../evidence/evaluation-baseline.csv) |
| Human calibration, judge disagreement, failure categorization | [Camp 3 exercise](../camps/camp3-evaluation/index.md#exercise) | [Evaluation worksheet](../worksheets/camp3.txt) |
| Critical failures not hidden by averages, improvement recommendation | [Camp 3 improvement](../camps/camp3-evaluation/index.md#decide-what-to-improve) | [Completed quality analysis](../facilitator/completed-examples.md#camp-3-quality-analysis) |
| Comparable baseline/candidate, per-case regression and example thresholds | [Camp 4](../camps/camp4-release/index.md#compare-like-with-like) | [Candidate](../evidence/evaluation-candidate.csv), [gates](../evidence/release.json) |
| Pass/fail/inconclusive, nondeterminism, uncertainty, release ownership | [Camp 4 gates](../camps/camp4-release/index.md#example-release-gates) | [Release worksheet](../worksheets/camp4.txt), [completed decision](../facilitator/completed-examples.md#camp-4-release-decision) |
| Controlled developer-focused safety / prompt-injection cases | [Camp 4 safety](../camps/camp4-release/index.md#controlled-safety-and-prompt-injection-testing) | Dataset H04/H05; [REG-007 example](../facilitator/completed-examples.md#completed-new-regression-case) |
| Continuous evaluation, monitoring feedback, privacy and new regression | [Camp 4 feedback loop](../camps/camp4-release/index.md#continuous-evaluation-feedback-loop) | [New case worksheet](../worksheets/camp4.txt) |
| Summit synthesizes existing outputs, not fifth session | [Summit](../camps/summit.md) | Four existing worksheets reviewed |
| Facilitation and answer keys separated from learners | [Facilitator guide](../facilitator/index.md) | [Completed examples](../facilitator/completed-examples.md) |
| Official references and availability review date | [References](references.md) | Checked 2026-12-08; no live-service claims |
| Contribution, attribution, MIT reuse and nonofficial status | [Contributing](contributing.md), [attribution](attribution.md) | Repository CONTRIBUTING.md and LICENSE |
| Lightweight responsive branding and keyboard access | Home and shared theme | CSS focus treatment; generated-site checks; publication validation |
| Strict CI and least-privilege Pages; PRs never deploy | Repository `.github/workflows/docs.yml` | Separate read-only build and guarded deployment job |
