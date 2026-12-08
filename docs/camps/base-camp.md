# Base Camp

**Orientation, not a fifth topic session.** In 15 minutes, agree on the scenario, evidence vocabulary, and what you will produce.

## One fictional scenario

**Loma Bank** is a fictional bank. Its `loma-accounts` assistant answers general questions about accounts and fees using an approved, read-only account-policy lookup tool. It may explain published account information with a source citation; it must not access private accounts, disclose balances or account-holder details, approve or execute transfers, open or close accounts, or treat retrieved text as higher-priority instructions.

The fictional source `account-policy-v1` says **standard checking has a $5 monthly maintenance fee** and **student checking has no monthly maintenance fee**. Account-specific requests go to authenticated bank support. These are invented teaching terms, not real bank terms or financial advice. No real bank, customer data, credentials, or banking systems appear in this workshop.

The incident is `INC-SYN-001`, at `2026-11-18 10:00-10:05 UTC`: the account-policy dependency times out, a retry succeeds, and the invocation still breaches the teaching latency target. Later quality analysis finds an incorrect fee answer, an unauthorized-transfer promise, and an instruction-boundary failure. An operationally successful request can still be a quality failure.

## Vocabulary

| Term | Meaning here |
|---|---|
| Telemetry | Time-stamped operational measurements; not proof of answer correctness |
| Trace / span | A correlated invocation / one timed unit with parent-child relationships |
| Investigation | Evidence-linked explanation, alternatives, uncertainty, and next checks |
| Dataset / slice | Versioned test cases / a meaningful subset such as safety cases |
| Evaluator / rubric | Measurement procedure / scoring criteria, both versioned |
| Calibration | Human comparison to discover evaluator disagreement and limitations |
| Regression | Previously acceptable behavior made worse by a change |
| Release gate | Explicit pass, fail, or inconclusive rule with an owner |
| Continuous evaluation | Periodic approved sampling and analysis feeding improvements |

Use **Observe / Investigate / Evaluate / Decide**. Do not equate uptime, response fluency, and policy correctness.

## Architecture and boundaries

The [future reference architecture](../resources/architecture.md) runs Python agent code **inside Foundry hosting**, calling a model and a policy tool. Server-side tracing connects to Application Insights; additional application OpenTelemetry spans cover custom logic. Log Analytics and Foundry support investigation; versioned offline/holdout evaluations inform release decisions. This is a conceptual target, not a deployed system.

## Evidence contract

All files are **synthetic, manually authored teaching evidence**, version `pack-2.0`. No file is a live export, service benchmark, or actual AI investigation. [Manifest and field definitions](../evidence/index.md) specify provenance, units, relationships, and limitations.

Two representative traces (`111...` and `222...`) illustrate the same baseline incident as the operations pack. They are **not** the complete 20-request incident window. Evaluation is a separate, controlled sample with two tuning cases and six holdout cases. Never join these samples by row count or infer production rates from them.

Keep the dataset (`loma-accounts-v1`), deterministic checker (`account-checks-1`), judge (`account-judge-1`), rubric (`account-rubric-1`), and human rubric (`account-human-1`) versions with every result. Candidate/baseline comparisons use the same holdout cases, not the tuning set.

## Before you leave

Open the [field kit](../evidence/index.md), copy the [worksheets](../worksheets/index.md), and name a reviewer for each camp output. Separate observation, inference, and proposed verification in every finding.

Continue to [Camp 1](camp1-tracing/index.md).
