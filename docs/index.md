---
title: Cotopaxi
---

<div class="expedition expedition-home" markdown>
<p class="eyebrow">An evidence-first expedition</p>

## Better agent decisions start with better evidence.

Instrument an agent. Trace a request. Diagnose a failure. Evaluate quality. Govern what ships.

[Begin the journey](camps/base-camp.md){ .home-cta }
</div>

!!! note "Recommended background"
    This workshop is beginner-friendly overall, but assumes some familiarity with Azure AI services. It focuses on agent observability and best practices in Microsoft Foundry, rather than teaching Foundry from scratch.

    New to Foundry? Start with the [Microsoft Foundry Agent Service workshop](https://microsoft-foundry.github.io/foundry-agent-service-workshop/) or the [Microsoft Foundry documentation](https://learn.microsoft.com/azure/foundry/).

<div class="home-story" markdown>
<div class="home-story__text" markdown>

## The route ahead

Start with [Base Camp](camps/base-camp.md), then continue to the hosted-agent exercise in [Camp 1](camps/camp-1.md).

This independent community workshop is not an official Microsoft offering.

[Prerequisites](prerequisites.md) · [Official references](resources/references.md) · [Attribution](resources/attribution.md)

</div>

![Illustration: hikers resting at camp below a snow-capped volcano, with a tent, a stove and a llama.](assets/home-camp.png)
</div>

## Quick Start

From clone to a configured workshop in a few minutes.

### 1. Clone the repository

```
git clone https://github.com/gcb-mc/Cotopaxi.git
cd Cotopaxi
```

### 2. Check your tools and sign in

```
uv --version   # 0.11.19
az login
```

### 3. Run setup, then start at Base Camp

```
uv run --locked python camps/base-camp/setup/setup_foundry.py
```

Setup installs the locked Python environment, configures Azure, and writes `.env`. Then open the [Base Camp guide](camps/base-camp.md) and follow along. Setup may create resources, grant roles, and incur Azure charges.

!!! note "First time?"
    Check the [Prerequisites](prerequisites.md) for installing Git, uv and Azure CLI, full setup options, and Azure permissions.
