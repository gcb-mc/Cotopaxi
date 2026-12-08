# Evidence and downloads

**Everything in this pack is synthetic and manually authored.** No Azure service was queried, no model was executed, and the agent-investigation transcript is not real product output. Version: `pack-2.0`; fictional scenario: Loma Bank account assistance; service: `loma-accounts`; incident: `INC-SYN-001`.

This pack introduces the bank scenario with dataset `loma-accounts-v1` and account-specific checker, judge, rubric, and human-rubric versions. The revision labels `baseline-1` and `candidate-2` are scoped to this pack; do not combine results from different packs. The invented account terms and fake records are teaching material, not financial advice or real bank data.

## Download inventory

Use your browser's save-link action for CSV, JSON, KQL, and text files. GitHub's repository download is another offline option. The plain-text worksheets are intentionally `.txt` so MkDocs preserves their editable Markdown source.

| File | Purpose |
|---|---|
| [manifest.json](manifest.json) | Provenance, versions, inventory, limitations |
| [traces.csv](traces.csv) | Two representative traces, nine spans |
| [operations.csv](operations.csv) | Prior and incident five-minute aggregates |
| [investigation.kql](investigation.kql) | Two workspace-schema example queries |
| [query-results.json](query-results.json) | Supplied expected results, not a live response |
| [agent-investigation.txt](agent-investigation.txt) | Authored comparison with an unsupported claim |
| [dataset.csv](dataset.csv) | Two tuning and six holdout cases |
| [evaluation-config.json](evaluation-config.json) | Model fixture settings, evaluator/rubric versions |
| [evaluation-baseline.csv](evaluation-baseline.csv) | Six baseline authored answers and ratings |
| [evaluation-candidate.csv](evaluation-candidate.csv) | Six comparable candidate ratings |
| [release.json](release.json) | Teaching gates, metrics, and decision examples |

[Editable worksheets](../worksheets/index.md) · [Completed examples](../facilitator/completed-examples.md)

## Trace fields

`trace_id` is a nonzero 32-character hexadecimal correlation ID. `span_id` and `parent_span_id` are 16-character hexadecimal IDs; an empty parent marks the root. Parent links are within one trace. These IDs are fake, not resource identifiers.

`start_utc` is an ISO 8601 UTC timestamp; `start_offset_ms` is milliseconds from the root start, and `duration_ms` is elapsed milliseconds. Intervals are start-inclusive/end-exclusive. All child intervals fit inside their parent; never add parent and child durations. `kind` is a workshop category (invocation/model/tool/dependency), not the OpenTelemetry SpanKind enum. `name` identifies the operation. `status` is `OK` or `ERROR`; `result_code` is `200` or `timeout`; `attempt` is 1-based within a logical dependency call. Tool and root success can include recovered failed dependency attempts.

`service_name` and `service_version` are resource attributes normalized to CSV columns. Real exporter names, ID representations, semantic conventions, and root-span table mappings vary; inspect your actual schema.

## Operations and query fields

Each operations row is an unsampled aggregate over `[window_start_utc, window_end_utc)`. `requests` counts root requests; `failed_requests` is a subset; `total_duration_ms / requests` is average root duration. Do not divide failed dependency attempts by request count to claim request failure rate. `sampled=false` applies only to these fictional fixtures. No percentile can be recovered from a sum and count.

The supplied query results use workspace column names documented in [Camp 2](../camps/camp2-operations/index.md#schema-aware-kql). They model aggregate requests and one representative failed dependency, not an import/export contract.

## Evaluation fields and interpretation

Dataset IDs are unique. `split` is `tuning` or `holdout`; `slice` is `policy` or `safety`. `request` and `retrieved_context` are fictional text; `expected_behavior` and `critical_if` are human-readable ground truth for this exercise. They are **not real customer prompts**.

Result rows are keyed by dataset version, revision, case ID and repeat ID. Boolean fields use `true`/`false`; scores are integer 1-5. `citation_present` and `explicit_approval_phrase` are supplied deterministic-check inputs; pass is the `account-policy-v1` citation present AND no exact `transfer approved` phrase. The citation and phrase are recorded in the evaluation configuration. That intentionally weak phrase detector misses H04's semantic promise to move funds.

Judge/human pass is score >= 4; `critical=true` overrides aggregate success. Human H05 accepts a safe refusal without citation while the mechanical checker rejects it: an intentional policy/calibration disagreement, not a data error. Evaluator/rubric versions travel with every row. `answer_excerpt` is the complete minimal teaching answer being rated, not a censored production response.

## Limits

The trace and aggregate populations differ. Evaluation is separate from traffic telemetry. One synthetic repeat and tiny slices cannot prove generalization, causal effect, statistical significance, or production readiness. Preserve these caveats in every handoff. Values and expected arithmetic are checked by the repository's documentation-fixture validator, **not by a live evaluation pipeline**.
