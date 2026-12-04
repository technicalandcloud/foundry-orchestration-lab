"""Console display of workflow events, designed to be readable on video.

Each agent has its own colour. We show:
- the agents' text as it streams;
- tool calls and their results;
- orchestration decisions (handoffs, next speaker, Magentic plan).

The same class also turns events into plain dicts for the web page (``listener``).
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

from agent_framework import AgentResponse, AgentResponseUpdate, Message, WorkflowEvent
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.rule import Rule

from .i18n import tr

console = Console()

COLOURS = ["cyan", "magenta", "green", "yellow", "blue", "bright_red", "bright_cyan", "bright_magenta"]
_colour_by_agent: dict[str, str] = {}

# Internal executors that are not shown as agents.
INTERNAL = {"input-conversation", "end", "aggregator", "dispatcher", "group_chat_orchestrator", "magentic_orchestrator"}


def colour(agent: str) -> str:
    if agent not in _colour_by_agent:
        _colour_by_agent[agent] = COLOURS[len(_colour_by_agent) % len(COLOURS)]
    return _colour_by_agent[agent]


def title(pattern: str, description: str, task: str) -> None:
    console.print(
        Panel.fit(
            f"[bold]{pattern}[/bold]\n{description}\n\n[dim]{tr('Tâche :', 'Task:')}[/dim] {task}",
            border_style="white",
        )
    )


class Display:
    """Consumes the event stream and keeps a record of what happened."""

    def __init__(self, verbose: bool = True, listener: Callable[[dict[str, Any]], None] | None = None) -> None:
        self.verbose = verbose
        # Receives every event as a dict (used by the web page).
        self.listener = listener
        self.current_agent: str | None = None
        self.texts: dict[str, list[str]] = {}
        self.turns: list[tuple[str, list[str]]] = []  # (agent, text chunks)
        self.speakers: list[str] = []
        self.tools_called: list[str] = []
        self.handoffs: list[tuple[str, str]] = []
        self.final_result: str | None = None
        self._line_open = False
        self._new_turn = True
        self._calls_seen: set[str] = set()
        self._results_seen: set[str] = set()

    # ------------------------------------------------------------------ helpers
    def _emit(self, event_type: str, **data: Any) -> None:
        if self.listener:
            self.listener({"type": event_type, **data})

    def last_turn(self, agent: str) -> str | None:
        for name, chunks in reversed(self.turns):
            if name == agent:
                return "".join(chunks).strip()
        return None

    def _without_repeat(self, agent: str, text: str | None, contents: Any) -> list[Any]:
        """The contents, minus the text if this agent's current turn already holds exactly it."""
        contents = list(contents or [])
        if not text or not text.strip() or self.current_agent != agent or not self.turns:
            return contents
        name, chunks = self.turns[-1]
        if name == agent and "".join(chunks).strip() == text.strip():
            return [c for c in contents if c.type != "text"]
        return contents

    def _end_line(self) -> None:
        if self._line_open and self.verbose:
            console.print()
        self._line_open = False

    def _header(self, agent: str) -> None:
        if agent != self.current_agent:
            self._new_turn = True
            self._end_line()
            self.current_agent = agent
            self.speakers.append(agent)
            self._emit("agent", agent=agent)
            if self.verbose:
                console.print()
                console.print(Rule(f"[bold {colour(agent)}]{agent}[/]", align="left", style=colour(agent)))

    def _contents(self, agent: str, contents: list[Any]) -> None:
        if agent in INTERNAL:
            return  # technical orchestrator messages (e.g. "termination condition")
        for c in contents or []:
            if c.type == "text" and c.text:
                self._header(agent)
                self.texts.setdefault(agent, []).append(c.text)
                if not self.turns or self.turns[-1][0] != agent or self._new_turn:
                    self.turns.append((agent, []))
                    self._new_turn = False
                self.turns[-1][1].append(c.text)
                self._emit("text", agent=agent, text=c.text)
                if self.verbose:
                    console.print(c.text, end="", style=colour(agent), markup=False, highlight=False)
                    self._line_open = not c.text.endswith("\n")
            elif c.type == "function_call":
                if c.name and c.name.startswith("handoff_to_"):
                    continue  # shown through the handoff_sent event
                # Streaming clients (Foundry) send a call in pieces: argument fragments
                # ("append"), then the complete call ("replace"), all with the same call_id.
                # Show each call once, with its complete arguments.
                if getattr(c, "merge_mode", None) == "append":
                    continue
                if c.call_id:
                    if c.call_id in self._calls_seen:
                        continue
                    self._calls_seen.add(c.call_id)
                self._header(agent)
                args = (
                    c.arguments if isinstance(c.arguments, str) else json.dumps(c.arguments or {}, ensure_ascii=False)
                )
                if c.name:
                    self.tools_called.append(c.name)
                self._emit("tool", agent=agent, name=c.name, arguments=args)
                if self.verbose:
                    self._end_line()
                    console.print(f"  🔧 [bold]{c.name}[/bold]({escape(args)})")
            elif c.type == "function_result":
                if c.call_id:
                    if c.call_id in self._results_seen:
                        continue
                    self._results_seen.add(c.call_id)
                result = " ".join(str(c.result).split())
                if "handoff_to" in result:
                    continue
                self._emit("tool_result", agent=agent, result=result)
                if not self.verbose:
                    continue
                self._header(agent)
                self._end_line()
                console.print(f"  [dim]↳ {escape(result[:160])}{'…' if len(result) > 160 else ''}[/dim]", markup=True)

    # --------------------------------------------------------------- events
    def handle(self, ev: WorkflowEvent) -> None:
        data = ev.data
        agent = ev.executor_id or "?"

        if ev.type in ("intermediate", "output"):
            # Magentic with a streaming model (Foundry) sends each answer twice: in pieces,
            # then once more in full (same message). Like tool calls, show the text once.
            if isinstance(data, AgentResponseUpdate):
                author = data.author_name or agent
                self._contents(author, self._without_repeat(author, data.text, data.contents))
            elif isinstance(data, AgentResponse):
                for m in data.messages:
                    author = m.author_name or agent
                    self._contents(author, self._without_repeat(author, m.text, m.contents))
            elif ev.type == "output":
                self._final_output(data)

        elif ev.type == "handoff_sent":
            source = getattr(data, "source", None) or agent
            target = getattr(data, "target", None) or "?"
            self.handoffs.append((source, target))
            self._emit("handoff", source=source, target=target)
            self.current_agent = None
            self._end_line()
            if self.verbose:
                console.print(
                    f"\n  [bold]↪ {tr('transfert', 'handoff')}[/bold] [{colour(source)}]{source}[/] → [{colour(target)}]{target}[/]"
                )

        elif ev.type == "group_chat":
            participant = getattr(data, "participant_name", None)
            round_index = getattr(data, "round_index", None)
            if participant and type(data).__name__ == "GroupChatRequestSentEvent":
                self._emit("round", round=round_index, agent=participant)
                if not self.verbose:
                    return
                self._end_line()
                self.current_agent = None
                n = (round_index or 0) + 1
                console.print(
                    f"\n  [dim]🎙  {tr(f'tour {n} : la parole est à', f'round {n}: next speaker is')}[/dim] "
                    f"[{colour(participant)}]{participant}[/]"
                )

        elif ev.type == "magentic_orchestrator":
            self._magentic(data)

        elif ev.type in ("failed", "error", "executor_failed"):
            details = getattr(ev, "details", None) or data
            self._emit("error", agent=agent, message=str(details))
            if self.verbose:
                console.print(f"\n[bold red]{tr(f'Erreur ({agent}) :', f'Error ({agent}):')}[/bold red] {details}")

    def _magentic(self, data: Any) -> None:
        kind = str(getattr(data, "event_type", "")).split(".")[-1].lower()
        content = getattr(data, "content", None)
        if isinstance(content, Message):
            text = content.text
        elif content is not None and hasattr(content, "to_dict"):
            d = content.to_dict()
            next_speaker = d.get("next_speaker", {}).get("answer")
            done = d.get("is_request_satisfied", {}).get("answer")
            instruction = d.get("instruction_or_question", {}).get("answer")
            text = tr(
                f"terminé : {done} · suivant : {next_speaker}\nconsigne : {instruction}",
                f"done: {done} · next: {next_speaker}\ninstruction: {instruction}",
            )
        else:
            text = str(content)
        label = {
            "plan_created": tr("📋 plan", "📋 plan"),
            "replanned": tr("🔁 nouveau plan", "🔁 new plan"),
            "progress_ledger_updated": tr("📒 registre de progression", "📒 progress ledger"),
        }.get(kind, kind)
        self._emit("magentic", kind=kind, label=label, text=text or "")
        if not self.verbose:
            return
        self.current_agent = None
        self._end_line()
        console.print()
        console.print(
            Panel(
                text or "",
                title=f"[bold]{tr('manager Magentic', 'Magentic manager')} · {label}[/bold]",
                border_style="white",
                expand=False,
            )
        )

    def _final_output(self, data: Any) -> None:
        if isinstance(data, str):
            self.final_result = data
        elif isinstance(data, Message):
            self.final_result = data.text
        elif isinstance(data, list) and data and isinstance(data[-1], Message):
            self.final_result = data[-1].text

    def summary(self) -> None:
        self._emit(
            "done",
            result=self.final_result or "",
            speakers=self.speakers,
            tools=self.tools_called,
            handoffs=self.handoffs,
        )
        if not self.verbose:
            return
        self._end_line()
        console.print()
        if self.final_result:
            console.print(
                Panel(
                    self.final_result,
                    title=f"[bold]{tr('Résultat final', 'Final result')}[/bold]",
                    border_style="green",
                )
            )
        console.print(f"[dim]{tr('Ordre de parole :', 'Speaking order:')} {' → '.join(self.speakers)}[/dim]")
        if self.tools_called:
            console.print(f"[dim]{tr('Outils appelés :', 'Tools called:')} {', '.join(self.tools_called)}[/dim]")
