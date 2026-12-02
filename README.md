# Lab: the 5 multi-agent orchestration patterns with Microsoft Foundry

🇬🇧 English · [🇫🇷 Français](README.fr.md)

One scenario, **an HR assistant**, built five times with the five orchestration
patterns of [Microsoft Agent Framework](https://github.com/microsoft/agent-framework):
sequential, concurrent, group chat, handoff and Magentic.

- ✅ **Official builders** from Agent Framework 1.x (`SequentialBuilder`, `ConcurrentBuilder`, `GroupChatBuilder`, `HandoffBuilder`, `MagenticBuilder`), pinned versions.
- ✅ **Running in 30 seconds, no key, no cost**, thanks to the `demo` mode.
- ✅ **Bilingual**: everything the lab shows (agents, data, console, web page) exists in English and French.
- ✅ **A teaching web page** that shows, live, who decides which agent speaks.
- ✅ **4 providers**: offline demo, GitHub Models (free), Ollama (local), Microsoft Foundry.
- ✅ **Real tools**: agents read local HR data (records, balances, policies); nothing is made up.
- ✅ **Foundry deployed in one command** (`azd up`), Entra ID authentication, traces in the portal.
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

```bash
git clone https://github.com/technicalandcloud/foundry-orchestration-lab.git
cd foundry-orchestration-lab
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e .

python -m orchestration_lab --list
python -m orchestration_lab sequential
python -m orchestration_lab all
python -m orchestration_lab --web      # the same, in a teaching web page
```

![The group chat pattern in demo mode](docs/images/group-chat-en.svg)

In `demo` mode, the agents' answers are **written in advance**, but everything else is
real: the orchestration, the tool calls, the handoffs between agents, Magentic's progress
ledger. It's ideal to understand the mechanics, rehearse a demo or run CI. To watch real
models reason, switch to one of the providers below.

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

All the options work too: `--provider github`, `--trace`, `--port 8080`.

## Using a real model

Copy `.env.example` to `.env`, then pick a provider. You can also choose it on each run
with `--provider`.

| Provider | Cost | What you need |
|---|---|---|
| `demo` | Free, offline | Nothing |
| `github` | Free (limited quota) | A [GitHub token](https://github.com/settings/personal-access-tokens/new) with the **Models: read** permission, in `GITHUB_TOKEN` |
| `ollama` | Free, on your machine | [Ollama](https://ollama.com) and a model that supports tools: `ollama pull qwen2.5:7b` |
| `foundry` | A few cents per run | An Azure subscription, see below |

```bash
python -m orchestration_lab handoff --provider github --interactive
python -m orchestration_lab magentic --provider ollama
```

With `--interactive`, the handoff pattern becomes a real dialogue: after each answer,
you can keep talking to the agent ("and how many RTT days do I have left?").

### Microsoft Foundry in one command

You need the [Azure Developer CLI](https://learn.microsoft.com/azure/developer/azure-developer-cli/install-azd) and the Azure CLI.

```bash
az login
azd auth login
azd up          # ~5 min: Foundry + project + model + Application Insights + role
python -m orchestration_lab all --provider foundry --trace
```

`azd up` creates a resource group `rg-<environment>` containing:
- a **Foundry** resource and a **project**;
- a **gpt-5.4-mini** deployment in GlobalStandard (pay per token, no fixed cost);
- **Application Insights**, connected to the project;
- the **Azure AI User** role for you. Authentication goes through Entra ID: API keys are disabled.

The `postprovision` hook then writes the project endpoint to your `.env`.

With `--trace`, each run shows up in the Foundry portal (**Tracing** tab): the tree of
agent calls, the tools called, the tokens used. It's the best way to compare the cost of
the patterns.

To change region or model: `azd env set AZURE_LOCATION francecentral` before `azd up`,
or edit the parameters in `infra/main.bicep`. First check that the model is
[available in the region](https://learn.microsoft.com/azure/foundry/foundry-models/concepts/models-sold-directly-by-azure-region-availability).

To delete everything: `azd down --purge`.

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
├── config.py                ← provider selection (demo, github, ollama, foundry)
├── demo_client.py           ← the scripted client used in demo mode
├── display.py               ← console output (one colour per agent)
├── runner.py                ← running a pattern: event stream, dialogue, tracing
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
- **Unpinned dependencies.** Agent Framework moves fast: versions are pinned in `pyproject.toml`, and the weekly CI flags breaking changes.

## Resources

- [Microsoft Agent Framework](https://github.com/microsoft/agent-framework)
- [AI agent orchestration patterns (Azure Architecture Center)](https://learn.microsoft.com/azure/architecture/ai-ml/guide/ai-agent-design-patterns)
- [Magentic-One (Microsoft Research)](https://www.microsoft.com/research/articles/magentic-one-a-generalist-multi-agent-system-for-solving-complex-tasks/)
- [Microsoft Foundry RBAC roles](https://learn.microsoft.com/azure/foundry/concepts/rbac-foundry)

## License

MIT
