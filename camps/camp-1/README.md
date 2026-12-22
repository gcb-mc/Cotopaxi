# Camp 1: Trace and evaluate a hosted agent

Camp 1 is the runnable workshop for deploying and observing a synthetic banking
assistant. Its published, step-by-step lesson is in the
[Camp 1 walkthrough](../../docs/camps/camp-1.md).

## Camp contents

- `assets/`: images used by the published walkthrough.
- `agent-definition/`: the packaged hosted agent, synthetic account fixtures,
  prompt variants, and container definition.
- `scripts/`: deployment, invocation, tracing, dashboard, and regression
  utilities.

The shared [Base Camp setup](../base-camp/setup/setup_foundry.py) prepares the
Foundry project and local environment for this camp.

Run commands from the repository root so the shared `uv.lock` and `.env` are
used. Start with [Prerequisites](../../docs/prerequisites.md).
