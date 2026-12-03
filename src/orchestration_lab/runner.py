"""Running a pattern: event stream, dialogue (handoff) and tracing."""

from __future__ import annotations

import os
from collections.abc import Awaitable, Callable, Sequence
from typing import Any

from agent_framework.orchestrations import HandoffAgentUserRequest
from rich.prompt import Prompt

from .config import Provider
from .display import Display, console, title
from .i18n import t, tr
from .tools import reset_requests


async def enable_tracing(p: Provider) -> None:
    """Sends OpenTelemetry traces to Foundry (Application Insights) or to an OTLP collector."""
    # enable_sensitive_data=True records the full text of prompts and answers: fine with the
    # lab's fictional data, NOT a default to copy into a real application (see the README).
    if p.name == "foundry":
        client = p.client("tracing")
        await client.configure_azure_monitor(enable_sensitive_data=True)
        console.print(
            tr(
                "[dim]Traces envoyées vers l'Application Insights du projet Foundry (onglet Traçage).[/dim]",
                "[dim]Traces sent to the Foundry project's Application Insights (Tracing tab).[/dim]",
            )
        )
    elif os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from agent_framework.observability import configure_otel_providers

        configure_otel_providers(enable_sensitive_data=True)
        console.print(
            f"[dim]{tr('Traces envoyées vers', 'Traces sent to')} {os.environ['OTEL_EXPORTER_OTLP_ENDPOINT']}.[/dim]"
        )
    else:
        console.print(
            tr(
                "[yellow]--trace : rien à configurer. Utilisez --provider foundry, ou définissez "
                "OTEL_EXPORTER_OTLP_ENDPOINT (ex. AI Toolkit de VS Code : http://localhost:4317).[/yellow]",
                "[yellow]--trace: nothing to configure. Use --provider foundry, or set "
                "OTEL_EXPORTER_OTLP_ENDPOINT (e.g. VS Code AI Toolkit: http://localhost:4317).[/yellow]",
            )
        )


async def run_pattern(
    module,
    p: Provider,
    task: str | None = None,
    *,
    interactive: bool = False,
    user_replies: Sequence[str] = (),
    verbose: bool = True,
    listener: Callable[[dict[str, Any]], None] | None = None,
    ask_user: Callable[[], Awaitable[str]] | None = None,
) -> Display:
    """Runs a pattern and returns the display (which keeps a record of the run).

    ``listener`` receives every event as a dict, and ``ask_user`` provides the
    user's replies in handoff: that is what the web page uses.
    """
    task = task or t(module.TASK)
    if verbose:
        title(f"{t(module.NAME)}  ·  {tr('fournisseur :', 'provider:')} {p.name}", t(module.DESCRIPTION), task)

    reset_requests()
    workflow = module.build(p)
    display = Display(verbose=verbose, listener=listener)
    replies = list(user_replies)

    stream = workflow.run(task, stream=True)
    while True:
        requests: dict[str, HandoffAgentUserRequest] = {}
        async for ev in stream:
            if ev.type == "request_info" and isinstance(ev.data, HandoffAgentUserRequest):
                requests[ev.request_id] = ev.data
            else:
                display.handle(ev)

        if not requests:
            break

        # Handoff: the specialist has answered and is waiting for the user.
        if replies:
            text = replies.pop(0)
            if verbose:
                console.print(f"\n\n[bold]{tr('Vous :', 'You:')}[/bold] {text}")
        elif ask_user:
            text = await ask_user()
        elif interactive:
            console.print()
            text = Prompt.ask(
                f"\n[bold]{tr('Vous', 'You')}[/bold] [dim]({tr('Entrée vide pour terminer', 'empty line to finish')})[/dim]",
                default="",
                show_default=False,
            )
        else:
            text = ""

        reply = HandoffAgentUserRequest.create_response(text) if text.strip() else HandoffAgentUserRequest.terminate()
        display.current_agent = None
        stream = workflow.run(responses={rid: reply for rid in requests}, stream=True)

    result_agent = getattr(module, "RESULT_AGENT", None)
    if result_agent and result_agent in display.texts:
        # This agent's last text is the deliverable (e.g. the approved ad).
        display.final_result = display.last_turn(result_agent)
    if display.final_result is None and display.turns:
        # No explicit final output: the last agent who spoke has the final word.
        display.final_result = "".join(display.turns[-1][1]).strip()
    display.summary()
    return display
