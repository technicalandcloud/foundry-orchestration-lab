"""Point d'entrée : ``python -m orchestration_lab <pattern> [options]``.

Exemples :
    python -m orchestration_lab --liste
    python -m orchestration_lab sequentiel                       # mode démo, hors ligne
    python -m orchestration_lab handoff --provider github --interactif
    python -m orchestration_lab magentic --provider foundry --trace
    python -m orchestration_lab tous --provider demo
"""

from __future__ import annotations

import argparse
import asyncio

from .affichage import console
from .config import FOURNISSEURS, fournisseur
from .execution import activer_traces, executer
from .patterns import PATTERNS


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m orchestration_lab", description="Lab des 5 patterns d'orchestration multi-agents."
    )
    parser.add_argument("pattern", nargs="?", choices=[*PATTERNS, "tous"], help="pattern à exécuter")
    parser.add_argument(
        "--provider", choices=FOURNISSEURS, help="fournisseur de modèle (défaut : MODEL_PROVIDER ou demo)"
    )
    parser.add_argument("--tache", help="remplace la tâche par défaut du pattern")
    parser.add_argument("--interactif", action="store_true", help="handoff : dialoguer avec l'agent après sa réponse")
    parser.add_argument("--trace", action="store_true", help="envoie les traces OpenTelemetry (Foundry ou OTLP)")
    parser.add_argument("--liste", action="store_true", help="liste les patterns")
    args = parser.parse_args()

    if args.liste or not args.pattern:
        for i, (cle, module) in enumerate(PATTERNS.items(), 1):
            console.print(f"  {i}. [bold]{cle:<11}[/bold] {module.DESCRIPTION}")
        return

    f = fournisseur(args.provider)
    cles = list(PATTERNS) if args.pattern == "tous" else [args.pattern]

    async def lancer() -> None:
        if args.trace:
            await activer_traces(f)
        for cle in cles:
            await executer(PATTERNS[cle], f, args.tache, interactif=args.interactif)
            console.print()

    asyncio.run(lancer())


if __name__ == "__main__":
    main()
