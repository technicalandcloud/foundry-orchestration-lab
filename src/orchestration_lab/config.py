"""Model provider selection.

One setting, ``MODEL_PROVIDER`` (or the ``--provider`` CLI option):

==========  ============================  ======================================
Value       Cost                          What you need
==========  ============================  ======================================
demo        free, offline                 nothing (scripted answers, real orchestration)
ollama      free, on your machine         Ollama + a model that supports tool calling
foundry     a few cents per run           a Microsoft Foundry project + ``az login``
==========  ============================  ======================================
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

from .i18n import tr

PROVIDERS = ("demo", "ollama", "foundry")


def load_env() -> None:
    """Loads the .env file at the repository root, if there is one."""
    root = Path(__file__).resolve().parents[2]
    load_dotenv(root / ".env", override=False)


@dataclass
class Provider:
    name: str
    _shared_client: Any = None

    def client(self, role: str) -> Any:
        """Returns the chat client for one agent.

        In demo mode each role gets its own scripted client. Otherwise all agents
        share the same client (same model, same connection).
        """
        if self.name == "demo":
            from .demo_client import DemoChatClient

            return DemoChatClient(role=role)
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
    if name == "ollama":
        from agent_framework.ollama import OllamaChatClient

        return OllamaChatClient(
            host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
        )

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
