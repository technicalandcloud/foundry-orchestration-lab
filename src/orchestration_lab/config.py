"""Model provider selection.

One setting, ``MODEL_PROVIDER`` (or the ``--provider`` CLI option):

==========  ============================  ======================================
Value       Cost                          What you need
==========  ============================  ======================================
demo        free, offline                 nothing (scripted answers, real orchestration)
gemini      free (limited quota)          a Gemini API key from Google AI Studio
foundry     a few cents per run           a Microsoft Foundry project + ``az login``
==========  ============================  ======================================
"""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from .i18n import tr

PROVIDERS = ("demo", "gemini", "foundry")

# Gemini model used by default. Model names change often: override it with GOOGLE_MODEL.
DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite"  # light and less in demand on the free tier


def load_env() -> None:
    """Loads the .env file at the repository root, if there is one."""
    root = Path(__file__).resolve().parents[2]
    load_dotenv(root / ".env", override=False)


@dataclass
class Provider:
    name: str
    # Demo mode only: pause between two scripted answers (None: DEMO_DELAY or 0.4 s).
    # Set per run by the web page, without touching the process environment.
    demo_delay: float | None = None
    _shared_client: Any = None

    def client(self, role: str) -> Any:
        """Returns the chat client for one agent.

        In demo mode each role gets its own scripted client. Otherwise all agents
        share the same client (same model, same connection).
        """
        if self.name == "demo":
            from .demo_client import DemoChatClient

            return DemoChatClient(role=role, delay=self.demo_delay)
        if self._shared_client is None:
            self._shared_client = _create_client(self.name)
        return self._shared_client


def get_provider(name: str | None = None) -> Provider:
    load_env()
    name = (name or os.getenv("MODEL_PROVIDER") or "demo").lower()
    if name not in PROVIDERS:
        raise SystemExit(
            tr(
                f"Fournisseur inconnu « {name} ». Choix possibles : {', '.join(PROVIDERS)}.",
                f"Unknown provider '{name}'. Choose one of: {', '.join(PROVIDERS)}.",
            )
        )
    return Provider(name)


def _require(variable: str, help_fr: str, help_en: str) -> str:
    value = os.getenv(variable)
    if not value:
        raise SystemExit(tr(f"Variable {variable} manquante. {help_fr}", f"Missing variable {variable}. {help_en}"))
    return value


def _create_client(name: str) -> Any:
    if name == "gemini":
        return _gemini_client()

    if name == "foundry":
        from agent_framework.foundry import FoundryChatClient
        from azure.identity import AzureCliCredential

        return FoundryChatClient(
            project_endpoint=_require(
                "FOUNDRY_PROJECT_ENDPOINT",
                "Lancez « azd up » (dossier infra/) ou copiez l'endpoint du projet depuis le portail Foundry.",
                "Run 'azd up' (infra/ folder) or copy the project endpoint from the Foundry portal.",
            ),
            model=os.getenv("FOUNDRY_MODEL", "gpt-5.4-mini"),
            credential=AzureCliCredential(),
        )

    raise AssertionError(name)


# HandoffBuilder sets ``allow_multiple_tool_calls=False`` on every agent. The Gemini
# connector forwards unknown options to Google's ``GenerateContentConfig``, which rejects
# them ("Extra inputs are not permitted"), so the handoff pattern would fail.
GEMINI_UNSUPPORTED_OPTIONS = frozenset({"allow_multiple_tool_calls"})


# The free Gemini quota is counted per minute: Magentic sends a dozen requests in a few
# seconds and can hit it ("429 RESOURCE_EXHAUSTED"). Google's SDK can retry these, but
# retries are off by default: we turn them on, waiting 10 s, 20 s, 40 s, then 60 s.
GEMINI_RETRY = {
    "attempts": 6,
    "initial_delay": 10.0,
    "max_delay": 60.0,
    "exp_base": 2,
    "http_status_codes": [429, 500, 503],
}


def _gemini_client() -> Any:
    from agent_framework.gemini import GeminiChatClient
    from google import genai
    from google.genai import types

    class LabGeminiChatClient(GeminiChatClient):
        """Gemini client adapted to multi-agent conversations.

        - It drops the options Google's API rejects (see GEMINI_UNSUPPORTED_OPTIONS).
        - Gemini sees every agent's answer as a "model" turn, and refuses two of its rules
          that multi-agent conversations break all the time:
          "requests ending with a model turn are not supported" (the next agent receives the
          previous agent's answer last), and "a function call turn must come right after a
          user turn or a function response" (an agent calls a tool right after another
          agent's message, e.g. a Magentic instruction). Wherever two model turns follow
          each other, and at the end, we insert a short user turn handing over; when the
          conversation starts with a model turn, we open it with a short user turn.
        """

        def _prepare_config(self, options, system_instruction):  # type: ignore[override]
            kept = {k: v for k, v in options.items() if k not in GEMINI_UNSUPPORTED_OPTIONS}
            return super()._prepare_config(kept, system_instruction)

        def _prepare_request(self, messages, options):  # type: ignore[override]
            model, contents, config = super()._prepare_request(messages, options)
            handover = types.Content(
                role="user",
                parts=[
                    types.Part(
                        text=tr(
                            "À toi : poursuis le travail à partir des messages ci-dessus, selon ton rôle.",
                            "Your turn: continue the work from the messages above, according to your role.",
                        )
                    )
                ],
            )
            fixed: list[Any] = []
            if contents and contents[0].role == "model":
                # The conversation may start with this agent's own tool call (Magentic):
                # Gemini wants a user turn first.
                opening = tr("Voici la conversation jusqu'ici.", "Here is the conversation so far.")
                fixed.append(types.Content(role="user", parts=[types.Part(text=opening)]))
            for content in contents:
                if content.role == "model" and fixed and fixed[-1].role == "model":
                    fixed.append(handover)
                fixed.append(content)
            if fixed and fixed[-1].role == "model":
                fixed.append(handover)
            if os.getenv("LAB_DEBUG"):
                print(f"[gemini] {describe_turns(fixed)}", file=sys.stderr)
            return model, fixed, config

    api_key = _require(
        "GOOGLE_API_KEY",
        "Créez une clé gratuite sur https://aistudio.google.com/apikey et ajoutez-la au .env.",
        "Create a free key at https://aistudio.google.com/apikey and add it to .env.",
    )
    google_client = genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(retry_options=types.HttpRetryOptions(**GEMINI_RETRY)),
    )
    return LabGeminiChatClient(client=google_client, model=os.getenv("GOOGLE_MODEL") or DEFAULT_GEMINI_MODEL)


def describe_turns(contents: Any) -> str:
    """Shape of a Gemini request, without its text: U(text) M(call:get_policy) U(result:get_policy)…"""
    turns = []
    for c in contents:
        kinds = []
        for p in c.parts or []:
            if p.function_call:
                kinds.append(f"call:{p.function_call.name}")
            elif p.function_response:
                kinds.append(f"result:{p.function_response.name}")
            elif p.thought:
                kinds.append("thought")
            elif p.text is not None:
                kinds.append("text")
            else:
                kinds.append("other")
        turns.append(f"{'U' if c.role == 'user' else 'M'}({','.join(kinds)})")
    return " ".join(turns)
