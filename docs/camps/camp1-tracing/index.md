# Camp 1: Instrument and Trace AI Agents

**50 minutes · Observe.** Produce a trace evidence worksheet and one operational finding.

## Learn: trace the work, not the secrets

Foundry's current guidance recommends **server-side tracing first**: connect Application Insights to a Foundry project, then inspect hosted-agent runs in the Traces view. Extra client/application instrumentation is for custom logic the service cannot see. This workshop performs none of those setup steps. For a future implementation, use [official tracing setup](../../resources/references.md#tracing-and-telemetry) and verify SDK, hosting support, effective RBAC, and ingestion before adding instrumentation.

An OpenTelemetry trace groups spans with a trace ID. Each span has its own ID, an optional parent, start time, duration, status, and resource attributes identifying the service/version. A root invocation surrounds model calls and tool calls; a tool can surround its own dependency attempts. `ERROR` on a dependency need not mean the whole request failed: a retry can recover while consuming latency.

The [normalized CSV](../../evidence/traces.csv) contains two representative baseline traces. Its `kind` distinguishes invocation, model, tool, and dependency work; it is **not** a verbatim SDK export. Resource attributes are explicit columns, including `service_name` and `service_version`.

## Inspect: successful and problematic runs

| Run | Trace ID | Root duration | Root status | Key evidence |
|---|---|---:|---|---|
| Successful | `11111111111111111111111111111111` | 1,000 ms | OK | 400 ms lookup plus 400 ms model call |
| Problematic | `22222222222222222222222222222222` | 5,000 ms | OK | 3,000 ms timed-out attempt, 100 ms backoff, 1,000 ms retry |

For the problematic trace, the tool spans 100-4,200 ms relative to root start; the model spans 4,300-4,800 ms. The tool duration is **4,100 ms**, not 8,100 ms: child attempt durations overlap their enclosing tool. Do not sum parent and child spans. The sequential critical path is tool + model + 400 ms of gaps/root overhead = 5,000 ms. Gaps are unexplained time, **not automatically CPU**.

The first dependency attempt returns `timeout`, has status `ERROR`, and the retry returns `200`. The root is OK because the request completes. We cannot conclude policy accuracy, user satisfaction, network root cause, or full production impact from these spans.

## Exercise

1. Read [field definitions](../../evidence/index.md#trace-fields) and sort rows by trace/start offset.
2. Draw the parent-child tree for each trace. Identify the failed attempt and subsequent retry by span ID.
3. Calculate root latency difference, tool share of problematic latency, and non-double-counted critical path.
4. Write an observation, likely explanation, counter-hypothesis, and next check in the [Camp 1 worksheet](../../worksheets/camp1.txt).
5. Peer review the finding: does each numeric claim cite a row? Does it confuse recovered failure with request failure?

**Acceptance:** correct tree; 4,000 ms root latency increase; 82% tool share; at least one uncertainty and concrete verification step. Compare with the [completed example](../../facilitator/completed-examples.md#camp-1-trace-finding) after attempting the work.

## Safe telemetry handling

Use synthetic requests here. In live systems, allowlist metadata, redact at source, and omit content capture by default. Never log access tokens, policy secrets, personal identifiers, raw prompts/responses, or tool payloads. Validate server-side **and** application telemetry settings rather than assuming instrumentation defaults are safe.

Grant least-privilege resource/table access, restrict exports, set documented retention/deletion rules, and monitor ingestion cost. Sampling can remove parent/child spans or bias rare-failure analysis; record sampling policy and item weights before calculating rates. This pack is unsampled. A missing span may indicate sampling, exporter loss, permissions, or delayed ingestion rather than no activity.

**Handoff:** take your finding to [Camp 2](../camp2-operations/index.md).
