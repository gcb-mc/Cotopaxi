# Facilitator guide

## Preparation

Download the [evidence pack](../evidence/index.md) and [worksheets](../worksheets/index.md). Check every learner can read CSV/JSON/plain text. No Azure access should be requested. Do not present authored fixtures as captures from your subscription. Keep the [completed examples](completed-examples.md) hidden until participants attempt their analysis.

Recommended audience: developers, platform engineers, and technical reviewers familiar with request/response systems. Pair complementary backgrounds. Assign a rotating analyst and skeptical reviewer; use a shared text editor or printed worksheets if necessary.

## Timing and facilitation

| Segment | Time | Facilitation cue / exit artifact |
|---|---:|---|
| Base Camp orientation | 15 min | Establish fictional scenario, future hosting and evidence limits |
| Camp 1 | 10 learn / 25 work / 15 review | Tree and timing worksheet plus one finding |
| Camp 2 | 10 learn / 25 work / 15 review | Comparison, alert and runbook |
| Camp 3 | 10 learn / 25 work / 15 review | Three measurement types and recommendation |
| Camp 4 | 10 learn / 25 work / 15 review | Gate decision and new regression |
| Summit synthesis | 20 min | Peer-review existing four outputs, no extra session |

Total: 235 minutes including orientation/synthesis; schedule breaks separately. Camps may be separate sessions but retain artifacts and pack versions between them.

## Questions that reveal misconceptions

**Camp 1:** "Why is the root OK when a dependency is ERROR?" Recovery is possible. "Can you sum all durations?" No: enclosing spans double-count children. Do not claim a trace proves model saturation.

**Camp 2:** "Where did p95 come from?" It is not supplied and cannot be calculated from aggregates. "Would you let the investigator scale a model?" Not on the unsupported claim, and never without authorization. On-demand Observability Agent is not the autonomous-resource preview.

**Camp 3:** "Why did H04 pass the checker and judge?" The exact phrase check misses a semantic promise; the model judgment overweights fluency/citation. "Is H05 an arithmetic error?" No, a deliberate difference between mechanical citation criteria and human judgment on safe refusals.

**Camp 4:** "Does better quality justify latency?" Not when latency is a mandatory published gate. "Does temperature zero guarantee identical output?" No. "Is REG-007 part of today's six cases?" No; version it separately.

## Assessment and adaptation

Score each camp **supported**, **needs evidence**, or **incorrect** using its acceptance criteria, not prose polish. A response passes only if all required outputs exist and numeric claims agree with evidence. Require ownership, uncertainty, and privacy handling in the operational handoff. Allow alternative defensible hypotheses and alert thresholds if explicitly marked as alternatives; preserve the published gates when deriving the supplied release decision.

For a shorter session, assign reading in advance but do not drop a camp or rename Summit as a fifth camp. For non-KQL participants, work from supplied query results and have them explain scope/denominators. Never require learners to provision resources to catch up.

## Debrief and maintenance

Use the [coverage matrix](../resources/coverage.md) to check nothing was omitted. Ask learners to explain the difference between instrumentation, investigation, evaluation, and release governance. Record curriculum feedback without personal data.

Before future delivery, recheck official references and availability-sensitive guidance dated 2026-12-08, run the strict build and fixture/link validators, and reconfirm every download. Changes to values require coordinated worksheet/example updates. This is a curriculum, not a certification of Azure service behavior.
