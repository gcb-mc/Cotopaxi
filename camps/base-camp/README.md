# Base Camp: a local agent and its traces

Start with the [Base Camp walkthrough](../../docs/camps/base-camp.md). Run its
commands from the repository root. The local agent uses the Foundry project
and model selected by the shared Base Camp setup script; it is not deployed
as a hosted agent.

- `scripts/agent.py`: local model and tool loop, with local trace capture.
- `scripts/tools.py`: synthetic tool and its separately instrumented version.
- `scripts/view_local_trace.py`: inspect a saved trace without another model call.
- `scripts/evaluate_run.py`: evaluate a saved response.
- `setup/`: shared Foundry project and local environment setup for both camps.

Use synthetic data only. Local runs call a Foundry model and can incur charges.
