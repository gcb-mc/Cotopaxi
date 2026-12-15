# Server-side vs client-side tracing

## Explain it like I'm five

Imagine a **toy factory** that makes answers.

- You (the **app**) drop a question in a box and the **factory** (Foundry) makes the answer.
- A **security camera inside the factory** records what happens in there: "question arrived, robot thought for 2 seconds, robot used a calculator, answer sent." You didn't install it; the factory did. That is **server-side tracing**.
- Sometimes *you* also do work at home: you check a rulebook and add numbers yourself before handing the answer back. The factory camera can't see inside your house. If you want that recorded, you put up **your own camera** at home. That is **client-side tracing**.
- Both cameras send their videos to the **same video library** (Application Insights). Because every clip has the same **ticket number** (the trace ID), the library can stitch them into one story.

| | Server-side | Client-side |
|---|---|---|
| Whose camera? | The service's (Foundry) | Yours (code you write) |
| Where does it film? | Inside Foundry: agent run, model calls, tool calls | Inside your app or function |
| Do you write code? | No. Connect Application Insights once | Yes. Add OpenTelemetry to your code |
| What does it miss? | Anything that happens outside Foundry | Anything that happens inside Foundry |

## The pieces

```text
 YOU                         FOUNDRY (Microsoft-run)                  AZURE MONITOR
+------------------+        +-----------------------------------+    +----------------------+
| Your app         |        | Project                           |    | Application Insights |
| (Python, web,    |        |  +-----------------------------+  |    |  (stores the traces) |
|  VS Code script) |        |  | Agent Service               |  |    |          |           |
|                  |        |  |  - runs the agent           |  |    |          v           |
| Your function    |        |  |  - calls the model          |  |    |  Log Analytics       |
| code (optional)  |        |  |  - runs built-in tools      |  |    |  workspace (KQL)     |
+------------------+        |  +-----------------------------+  |    +----------------------+
                            |  Model deployment                 |
                            |  Project connection --------------+---> (to Application Insights)
                            +-----------------------------------+
```

## Server-side tracing, step by step

**Setup (once):** in the project, connect an Application Insights resource (portal **Tracing** page, or the setup script). No agent code changes.

```text
1. Your app           --- "Michelle C. What is my balance?" --->  Foundry Agent Service
2. Agent Service      starts a trace (new TRACE ID) and a root "agent run" span
3. Agent Service      --- prompt --->  Model deployment            [model call span]
4. Model              --- "use the file search tool" --->  Agent Service
5. Agent Service      runs the built-in tool itself (file search /     [tool span]
                      code interpreter)
6. Agent Service      --- tool result + prompt --->  Model         [model call span]
7. Agent Service      --- answer --->  Your app
8. Agent Service      sends all spans to Application Insights
                      through the project connection
9. You                open Foundry Tracing or Application Insights and see the whole run
```

Everything in steps 2-8 happens inside Foundry, so Foundry can record it with no help from you.

## Client-side tracing, step by step

**Setup (once):** add OpenTelemetry to *your* code and point it at the same Application Insights resource (for Python, the `azure-monitor-opentelemetry` package, already included by `uv sync --locked`). Do not add a second exporter to the hosted agent: its protocol library owns the telemetry pipeline.

```text
1. Your app           starts a span (trace ID created) for "handle customer request"
2. Your app           --- request, with the trace ID passed along (traceparent header) --->  Foundry
3. Foundry            joins your trace (if it reads the header) and records its server-side spans
4. Foundry            --- "call your function: interest(balance, rate)" --->  Your app
5. Your function      runs on YOUR machine or service, in its own span:
                      attributes like inputs and result            [only you can record this]
6. Your app           --- function result --->  Foundry
7. Foundry            --- answer --->  Your app
8. Your app           ends its span; the OpenTelemetry SDK exports spans
                      directly to Application Insights
```

Step 5 is the key difference: Foundry paused and waited. That time shows up as a **gap** in the server-side trace unless your own span explains it.

## What about a Foundry-hosted agent?

A **hosted agent** is *your* agent code (for example a Python app in a container) that Foundry runs for you on its infrastructure. That puts it in between:

```text
You  -->  Foundry hosting  -->  [ Your agent code (container) ]  -->  Model, tools
                                      |  (your code, running in Foundry)
                                      v
                          OpenTelemetry in your code  --->  Application Insights
          Foundry platform spans (request in, run) ------->  Application Insights
```

- **Foundry's part (server-side):** the platform can record the request coming in, the run, and platform-side calls, once Application Insights is connected.
- **Your part (client-side style):** because your agent code runs inside the container, anything *inside* your code (custom logic, your own tool functions, retries) is only recorded if you add OpenTelemetry there. Foundry can't see inside your code.
- **Where it runs doesn't matter, who wrote it does.** Code you wrote is yours to instrument, even when Foundry hosts it.

Exact span names and which platform spans appear depend on the SDK and service version, so compare with your own traces and the [official tracing setup](../resources/references.md#tracing-and-telemetry).

## Which do I need?

| Situation | Use |
|---|---|
| Portal-built (prompt) agent with built-in tools such as file search or code interpreter | **Server-side only** |
| Your app calls the agent and you want the app's side of the request, timings and errors | Add **client-side** in the app |
| You add custom function tools | Add **client-side** in the function |
| Hosted agent with your own logic | **Server-side** for the platform, **client-side** inside your code |

## Don't double up

If both sides record the same work you may see duplicate spans. Instrument only what the other side can't see, and keep the trace ID passed between them so everything lands in one story.

!!! warning "Privacy"
    Either camera can record prompts, tool arguments and results. Keep content recording off by default and use synthetic data only.
