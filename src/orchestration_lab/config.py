"""Choix du fournisseur de modèle.

Un seul paramètre, ``MODEL_PROVIDER`` (ou l'option ``--provider`` de la CLI) :

==========  ============================  ======================================
Valeur      Coût                          Ce qu'il faut
==========  ============================  ======================================
demo        0 €, hors ligne               rien (réponses scriptées, vraie orchestration)
github      0 € (quota gratuit)           un token GitHub (GITHUB_TOKEN)
ollama      0 €, local                    Ollama installé + un modèle qui gère les outils
foundry     quelques centimes par run     un projet Microsoft Foundry + ``az login``
==========  ============================  ======================================
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

FOURNISSEURS = ("demo", "github", "ollama", "foundry")

GITHUB_MODELS_ENDPOINT = "https://models.github.ai/inference"


def charger_env() -> None:
    """Charge le fichier .env à la racine du dépôt, s'il existe."""
    racine = Path(__file__).resolve().parents[2]
    load_dotenv(racine / ".env", override=False)


@dataclass
class Fournisseur:
    nom: str
    _client_partage: Any = None

    def client(self, role: str) -> Any:
        """Renvoie le client de chat pour un agent.

        En mode démo, chaque rôle a son propre client scripté. Sinon, tous les
        agents partagent le même client (même modèle, même connexion).
        """
        if self.nom == "demo":
            from .demo_client import DemoChatClient

            return DemoChatClient(role=role)
        if self._client_partage is None:
            self._client_partage = _creer_client(self.nom)
        return self._client_partage


def fournisseur(nom: str | None = None) -> Fournisseur:
    charger_env()
    nom = (nom or os.getenv("MODEL_PROVIDER") or "demo").lower()
    if nom not in FOURNISSEURS:
        raise SystemExit(f"Fournisseur inconnu « {nom} ». Choix possibles : {', '.join(FOURNISSEURS)}.")
    return Fournisseur(nom)


def _exiger(variable: str, aide: str) -> str:
    valeur = os.getenv(variable)
    if not valeur:
        raise SystemExit(f"Variable {variable} manquante. {aide}")
    return valeur


def _creer_client(nom: str) -> Any:
    if nom == "github":
        from agent_framework.openai import OpenAIChatCompletionClient

        return OpenAIChatCompletionClient(
            model=os.getenv("GITHUB_MODEL", "openai/gpt-4.1-mini"),
            api_key=_exiger(
                "GITHUB_TOKEN",
                "Créez un token GitHub (fine-grained, permission « Models: read ») et ajoutez-le au .env.",
            ),
            base_url=GITHUB_MODELS_ENDPOINT,
        )

    if nom == "ollama":
        from agent_framework.ollama import OllamaChatClient

        return OllamaChatClient(
            host=os.getenv("OLLAMA_HOST", "http://localhost:11434"),
            model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
        )

    if nom == "foundry":
        from agent_framework.foundry import FoundryChatClient
        from azure.identity import AzureCliCredential

        return FoundryChatClient(
            project_endpoint=_exiger(
                "FOUNDRY_PROJECT_ENDPOINT",
                "Lancez « azd up » (dossier infra/) ou copiez l'endpoint du projet depuis le portail Foundry.",
            ),
            model=os.getenv("FOUNDRY_MODEL", "gpt-5.4-mini"),
            credential=AzureCliCredential(),
        )

    raise AssertionError(nom)
