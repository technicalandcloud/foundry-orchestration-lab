# Lab: the 5 multi-agent orchestration patterns with Microsoft Foundry

🇬🇧 English · [🇫🇷 Français](README.fr.md)

One scenario, **an HR assistant**, built five times with the five orchestration
patterns of [Microsoft Agent Framework](https://github.com/microsoft/agent-framework):
sequential, concurrent, group chat, handoff and Magentic.

- ✅ **Official builders** from Agent Framework 1.x (`SequentialBuilder`, `ConcurrentBuilder`, `GroupChatBuilder`, `HandoffBuilder`, `MagenticBuilder`), pinned versions.
- ✅ **Running in 30 seconds, no key, no cost**, thanks to the `demo` mode.
- ✅ **Bilingual**: everything the lab shows (agents, data, console, web page) exists in English and French.
- ✅ **A teaching web page** that shows, live, who decides which agent speaks.
- ✅ **3 providers**: an offline demo (free), Google Gemini (a real model, free with an API key) and Microsoft Foundry (in Azure, pay per token).
- ✅ **Real tools**: agents read local HR data (records, balances, policies); nothing is made up.
- ✅ **Tested in CI** every week, to catch breaking changes in new framework versions early.

> The company "Néolia" and all its data are fictional.

## The 5 patterns at a glance

| # | Pattern | Who decides who speaks? | The HR scenario | Command |
|---|---|---|---|---|
| 1 | **Sequential** | The developer, in advance | Analyst → writer → reviewer: a new hire's welcome email | `sequential` |
| 2 | **Concurrent** | Nobody: all in parallel, then a synthesis | Legal, manager and wellbeing advisors assess a remote-work request | `concurrent` |
| 3 | **Group chat** | A central orchestrator | Writer ⇄ reviewer on a job ad, until "APPROVED" | `group-chat` |
| 4 | **Handoff** | The active agent itself | The HR front desk hands off to the leave desk, which files the request | `handoff` |
| 5 | **Magentic** | A manager who plans and re-plans | A full onboarding plan for a new hire, from D-10 to D+30 | `magentic` |

To pick the right pattern for your need: [docs/choosing-a-pattern.md](docs/choosing-a-pattern.md).

## Quick start (demo mode, free)

You need Python 3.11 or later.

**Windows** (Command Prompt or PowerShell):

```bat
git clone https://github.com/technicalandcloud/foundry-orchestration-lab.git
cd foundry-orchestration-lab
python -m venv .venv
.venv\Scripts\activate
python -m pip install -e .
```

**macOS / Linux**:

```bash
git clone https://github.com/technicalandcloud/foundry-orchestration-lab.git
cd foundry-orchestration-lab
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

> Use `python -m pip`, not plain `pip`: it guarantees the lab is installed in the
> environment you just activated. Otherwise you may get `No module named orchestration_lab`.

Then, on every system:

```bash
python -m orchestration_lab --list
python -m orchestration_lab sequential
python -m orchestration_lab all
python -m orchestration_lab --web
```

The last command opens the same thing in a teaching web page.

![The group chat pattern in demo mode](docs/images/group-chat-en.svg)

In `demo` mode, the agents' answers are **written in advance**, but everything else is
real: the orchestration, the tool calls, the handoffs between agents, Magentic's progress
ledger. It's ideal to understand the mechanics, rehearse a demo or run CI. To watch real
models reason, switch to Gemini or Microsoft Foundry (see below).

## Checking everything end to end

One command runs the 5 patterns on every provider you have configured, in both
languages, and checks the **orchestration** (not the wording):

```bash
python -m orchestration_lab --check --provider all
```

| Pattern | What is checked |
|---|---|
| Sequential | The three agents spoke in the planned order; the analyst used its tools |
| Concurrent | All three experts answered, and a synthesis came out |
| Group chat | The reviewer approved before the 8-round limit |
| Handoff | The front desk handed off to `leave`, which submitted the request |
| Magentic | The manager delegated to the three agents and finished |
| All | No error, a final result, an answer in the requested language |

✅ means the orchestration behaved as designed, ⚠️ that it worked but a real model took
another path (skipped a tool, for instance), ❌ that something is broken. Providers that
are not set up (no Gemini key, no `azd up` yet for Foundry) are skipped with the reason,
and a connection or authentication error comes with a hint on how to fix it.

Narrow it down when needed: `--provider gemini`, `--lang fr`, or a single pattern
(`python -m orchestration_lab handoff --check --provider foundry`).

## English or French

The lab picks the language from, in this order: the `--lang en|fr` option, the
`LAB_LANG` variable (in `.env` or your shell), then your system language. The web page
has an **FR / EN** switch and follows your browser's language by default.

```bash
python -m orchestration_lab handoff --lang fr
```

The code itself (function, agent and tool names) is in English. What changes with the
language is everything that's shown or sent to the model: agent instructions, HR data,
demo answers, console output and the web page.

## The teaching web page

To show the lab to an audience, or simply to really understand the difference between
the patterns, start the local web page:

```bash
python -m orchestration_lab --web
```

It opens at http://127.0.0.1:8000 (and can only be reached from your machine).

![The web page, group chat pattern](docs/images/web-en.png)

- **The pattern diagram lights up live**: you see which agent is working.
- **💡 notes explain each orchestration decision** as it happens: why the orchestrator
  starts another round, why the front desk hands off, what's in the Magentic manager's
  ledger. One click turns them off for a cleaner demo.
- **The "Understand this pattern" panel** sums up who decides, the analogy, when to use it,
  the trap, the lab's guardrail, and shows the pattern's **real code**.
- **The concurrent pattern is shown in columns**, one per expert: you can see the parallelism.
- **Handoff becomes a dialogue**: reply to the agent right in the page.
- **The "Compare the 5 patterns" tab** puts the patterns side by side and compares your runs:
  number of agent turns, tool calls and orchestration decisions.
- **The demo speed** can be set (fast, normal, slow) to match your pace when explaining out loud.

All the options work too: `--provider foundry`, `--trace`, `--port 8080`.

## Using a real model

The `demo` mode is free and offline, but its answers are written in advance. To watch
real models reason, pick one of two options:

| | Google Gemini | Microsoft Foundry |
|---|---|---|
| Where the model runs | Google's API | Your Azure subscription |
| Cost | Free, within a daily quota | Pay per token, a few cents for the 5 patterns |
| What you need | A Google account | An Azure subscription |
| Install | Nothing: an API key in `.env` | Azure CLI + azd, then `azd up` |
| Extras | | Tracing in the Foundry portal |

Both run the same code: only `--provider` changes.

### Option A: Google Gemini (free, an API key is enough)

#### Step 1: get a free API key

1. Open [Google AI Studio](https://aistudio.google.com/apikey) and sign in with a Google account.
2. Create an API key and copy it. No credit card is needed.

#### Step 2: put the key in `.env`

If you don't have a `.env` yet, create it from the example: `copy .env.example .env` on Windows,
`cp .env.example .env` on macOS / Linux. Then open `.env` in a text editor and fill in:

```
GOOGLE_API_KEY=your-key
```

Leave `GOOGLE_MODEL` empty to use the lab's default model. Never commit `.env`: it is already
in `.gitignore`.

#### Step 3: check that it works

```bash
python -m orchestration_lab --check --provider gemini --lang en
```

Check one language at a time: the free quota is limited, and Magentic alone makes a dozen
calls or more. ✅ means the orchestration worked; a ⚠️ means the model took another path (a
skipped tool, for instance) and the note says which.

#### Step 4: use it

```bash
python -m orchestration_lab sequential --provider gemini
python -m orchestration_lab handoff --provider gemini --interactive
python -m orchestration_lab --web
```

In the web page, click the "gemini" button. To make Gemini the default, set
`MODEL_PROVIDER=gemini` in your `.env`.

#### Good to know

- **Your requests may be used by Google.** On the free tier, Google uses the data sent to
  improve its products. The lab only sends fictional data, but don't put real personal data in
  your tasks.
- **The quota is per project and per day.** Daily limits reset at midnight Pacific time. If you
  hit it, wait, or switch to a lighter model.
- **Model names change often.** If the default model is refused, copy an exact model id from
  the [Gemini models page](https://ai.google.dev/gemini-api/docs/models) into `GOOGLE_MODEL`.

| Symptom | Fix |
|---|---|
| `Missing variable GOOGLE_API_KEY` | Step 2: the key is not in `.env`, or `.env` is not in the repository folder. |
| `Gemini key rejected` | The key was copied incompletely or deleted: create a new one in AI Studio. |
| `503` or `model overloaded` | Google's model is in high demand: try again later, or set `GOOGLE_MODEL=gemini-3.1-flash-lite`. |
| `429` or `quota reached` | Wait a minute (or until the next day), check one language at a time, or set `GOOGLE_MODEL=gemini-3.1-flash-lite`. |
| `404: model not found` | The default model was renamed: set `GOOGLE_MODEL` to an id from the models page. |
| `403` | The key is not valid for this project, or a company proxy blocks Google's API. |

### Option B: Microsoft Foundry (in Azure)

#### What you need

- **An Azure subscription** in which you can create resources **and assign roles**
  (Owner, or Contributor + Role Based Access Control Administrator). The template gives
  you the *Azure AI User* role on the Foundry resource.
- **Azure CLI** and **Azure Developer CLI (azd)**:

  | System | Command |
  |---|---|
  | Windows | `winget install Microsoft.AzureCLI` then `winget install Microsoft.Azd` |
  | macOS | `brew install azure-cli` then `brew tap azure/azd && brew install azd` |
  | Linux | [Azure CLI](https://learn.microsoft.com/cli/azure/install-azure-cli-linux) and [azd](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd) |

  Close and reopen your terminal afterwards, then check: `az version` and `azd version`.

#### Step 1: sign in

```bash
az login
azd auth login
```

`az login` opens the browser: pick the account and the subscription.

#### Step 2: deploy Foundry (~5 minutes)

From the repository folder:

```bash
azd up
```

`azd` asks a few questions:
1. **Environment name**: anything short, e.g. `orchestration-lab`. It names the resource group `rg-orchestration-lab`.
2. **Tenant** (if your account has several) and **subscription**: pick yours.
3. **Location**: pick **Sweden Central** (`swedencentral`), where the model is available.

It then creates:
- a **Foundry** resource and a **project**;
- a **gpt-5.4-mini** deployment in GlobalStandard (pay per token, no fixed cost);
- **Application Insights**, connected to the project for tracing;
- the **Azure AI User** role for you. Authentication goes through Entra ID: API keys are disabled.

At the end, the `postprovision` hook writes three lines to your `.env`:
`MODEL_PROVIDER=foundry`, `FOUNDRY_PROJECT_ENDPOINT=…` and `FOUNDRY_MODEL=…`.
From now on, **Foundry is the default provider**; add `--provider demo` to go back to demo mode.

#### Step 3: check that it works

```bash
python -m orchestration_lab --check --provider foundry
```

You should get a table of ✅, one per pattern and per language. A ⚠️ means the model
took another path (skipped a tool, for instance); the note says which.

#### Step 4: use it

```bash
python -m orchestration_lab all --trace
python -m orchestration_lab handoff --interactive
python -m orchestration_lab --web
```

In order: the 5 patterns with tracing, a real dialogue with the leave desk, and the web page (click the "foundry" button).

With `--interactive`, the handoff pattern becomes a real dialogue: after each answer,
you can keep talking to the agent ("and how many RTT days do I have left?").

With `--trace`, each run shows up in the [Foundry portal](https://ai.azure.com), in your
project's **Tracing** tab: the tree of agent calls, the tools called, the tokens used.
It's the best way to compare the cost of the patterns.

> [!WARNING]
> The lab records traces with `enable_sensitive_data=True`: the **full text** of prompts,
> answers and tool arguments is stored in Application Insights. That is fine here, the data
> is fictional. Do not copy this setting into a real application without checking what your
> users' data may contain (personal data, secrets) and who can read the traces.

#### Step 5: clean up

```bash
azd down --purge
```

This deletes everything `azd up` created. Run it when you're done, so nothing is left behind.

| Symptom | Fix |
|---|---|
| `The 'location' property must be specified` | No region was recorded: `azd env set AZURE_LOCATION swedencentral`, then `azd up` again. |
| `RequestConflict: Another operation is in progress` | Two operations hit the Foundry resource at once. Run `azd up` again: what already exists is kept. |
| `Missing variable FOUNDRY_PROJECT_ENDPOINT` | `azd up` did not finish, or `.env` was not written. `azd env get-values` shows the values; copy them into `.env`. |
| 401 or 403 right after `azd up` | The role takes a few minutes to propagate. Wait 5 minutes, check that `az login` uses the same account, then try again. |
| `azd up` fails on the role assignment | Your account cannot assign roles on the subscription: ask for *Role Based Access Control Administrator*, or ask an admin to run `azd up`. |
| Model or quota not available in the region | `azd env set AZURE_LOCATION francecentral` (or another region), then `azd up` again. Check the [model availability by region](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability). |
| `AzureCliCredential` error | Your Azure session expired: `az login`. |

## Repository layout

```
src/orchestration_lab/
├── patterns/
│   ├── p1_sequential.py     ← each file fits on one page: read these first
│   ├── p2_concurrent.py
│   ├── p3_group_chat.py
│   ├── p4_handoff.py
│   └── p5_magentic.py
├── agents.py                ← the HR agents (instructions, tools)
├── tools.py                 ← the business tools (records, balances, policies, requests)
├── scenario/                ← Néolia's fictional data (policies in fr and en)
├── i18n.py                  ← language selection (fr / en)
├── config.py                ← provider selection (demo, gemini, foundry)
├── demo_client.py           ← the scripted client used in demo mode
├── display.py               ← console output (one colour per agent)
├── runner.py                ← running a pattern: event stream, dialogue, tracing
├── check.py                 ← the end-to-end check (--check)
├── web.py                   ← the web page server (FastAPI + WebSocket)
└── web/index.html           ← the teaching web page
infra/                       ← Bicep for azd (Foundry, model, tracing, role)
tests/                       ← end-to-end tests in demo mode, in both languages
docs/choosing-a-pattern.md   ← which pattern for which need
```

## Going further

1. **Sequential**: add a translator agent at the end of the chain. One line to change.
2. **Concurrent**: replace the synthesis agent with a majority vote, without an LLM.
3. **Group chat**: replace `selection_func` with `orchestrator_agent=...`, so an LLM chooses who speaks. Compare the number of rounds and the tokens used.
4. **Handoff**: add a "health insurance" specialist with its own tool, and check that the front desk finds it on its own.
5. **Magentic**: turn on `enable_plan_review=True` to approve the manager's plan before it runs (human in the loop).

## Traps this lab avoids

- **A stop criterion based on a keyword buried in the text.** An answer saying "*not ready*" contains "ready". Here, the reviewer must **start** its answer with "APPROVED" (see `is_approved()` and its test).
- **A handoff faked with `if "status" in text`.** Here, the `handoff_to_<agent>` tools are generated by the framework, and the model decides to call them.
- **A Magentic demo that silently falls back to a simulation.** Here, if something fails, the error is shown.
- **Connectors that forward options the provider rejects.** The handoff pattern sets `allow_multiple_tool_calls`; the Gemini connector passes it on to Google, which refuses the request. The lab drops it (see `config.py` and its test).
- **Provider-specific conversation rules.** Gemini refuses a request that ends with a model turn, yet in sequential and group chat the next agent receives a conversation ending with the previous agent's answer. The lab adds a short hand-over turn (see `config.py`).
- **Unpinned dependencies.** Agent Framework moves fast: versions are pinned in `pyproject.toml`, and the weekly CI flags breaking changes.

## Resources

- [Microsoft Agent Framework](https://github.com/microsoft/agent-framework)
- [AI agent orchestration patterns (Azure Architecture Center)](https://learn.microsoft.com/azure/architecture/ai-ml/guide/ai-agent-design-patterns)
- [Magentic-One (Microsoft Research)](https://www.microsoft.com/research/articles/magentic-one-a-generalist-multi-agent-system-for-solving-complex-tasks/)
- [Microsoft Foundry RBAC roles](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry)

## License

MIT
