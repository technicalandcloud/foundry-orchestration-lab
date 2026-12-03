"""Entry point: ``python -m orchestration_lab <pattern> [options]``.

Examples:
    python -m orchestration_lab --list
    python -m orchestration_lab sequential                       # demo mode, offline
    python -m orchestration_lab handoff --provider foundry --interactive
    python -m orchestration_lab magentic --provider gemini
    python -m orchestration_lab magentic --provider foundry --trace
    python -m orchestration_lab all --lang fr                    # everything, in French
    python -m orchestration_lab --web                            # local web page
    python -m orchestration_lab --check --provider all           # end-to-end check of every provider
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys

from .config import PROVIDERS, get_provider, load_env
from .display import console
from .i18n import LANGUAGES, get_language, set_language, t, tr
from .patterns import ALIASES, PATTERNS
from .runner import enable_tracing, run_pattern


def _pattern(value: str) -> str:
    key = ALIASES.get(value.lower(), value.lower())
    if key not in (*PATTERNS, "all"):
        raise argparse.ArgumentTypeError(
            tr("pattern inconnu « {} ». Choix : {}", "unknown pattern '{}'. Choose from: {}").format(
                value, ", ".join([*PATTERNS, "all"])
            )
        )
    return key


def _language_from_argv(argv: list[str]) -> str | None:
    """Reads --lang before argparse, so that the help itself is in the right language."""
    for i, arg in enumerate(argv):
        if arg == "--lang" and i + 1 < len(argv):
            return argv[i + 1]
        if arg.startswith("--lang="):
            return arg.split("=", 1)[1]
    return None


def main(argv: list[str] | None = None) -> None:
    argv = sys.argv[1:] if argv is None else argv
    load_env()
    set_language(_language_from_argv(argv))

    parser = argparse.ArgumentParser(
        prog="python -m orchestration_lab",
        description=tr(
            "Lab des 5 patterns d'orchestration multi-agents.", "Lab of the 5 multi-agent orchestration patterns."
        ),
    )
    parser.add_argument(
        "pattern", nargs="?", type=_pattern, help=tr("pattern à exécuter, ou « all »", "pattern to run, or 'all'")
    )
    parser.add_argument(
        "--lang",
        choices=LANGUAGES,
        help=tr(
            "langue : fr ou en (défaut : LAB_LANG ou la langue du système)",
            "language: fr or en (default: LAB_LANG or the system language)",
        ),
    )
    parser.add_argument(
        "--provider",
        choices=[*PROVIDERS, "all"],
        help=tr(
            "fournisseur de modèle (défaut : MODEL_PROVIDER ou demo)",
            "model provider (default: MODEL_PROVIDER or demo)",
        ),
    )
    parser.add_argument(
        "--task",
        "--tache",
        dest="task",
        help=tr("remplace la tâche par défaut du pattern", "replaces the pattern's default task"),
    )
    parser.add_argument(
        "--interactive",
        "--interactif",
        dest="interactive",
        action="store_true",
        help=tr(
            "handoff : dialoguer avec l'agent après sa réponse",
            "handoff: keep chatting with the agent after its answer",
        ),
    )
    parser.add_argument(
        "--trace",
        action="store_true",
        help=tr("envoie les traces OpenTelemetry (Foundry ou OTLP)", "send OpenTelemetry traces (Foundry or OTLP)"),
    )
    parser.add_argument(
        "--list", "--liste", dest="list", action="store_true", help=tr("liste les patterns", "list the patterns")
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help=tr(
            "ouvre l'interface web locale (http://127.0.0.1:8000)", "open the local web page (http://127.0.0.1:8000)"
        ),
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help=tr("port de l'interface web (défaut : 8000)", "web page port (default: 8000)"),
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help=tr(
            "vérifie de bout en bout les patterns (un fournisseur, ou --provider all)",
            "end-to-end check of the patterns (one provider, or --provider all)",
        ),
    )
    args = parser.parse_args(argv)

    if args.check:
        from .check import run_checks

        keys = list(PATTERNS) if args.pattern in (None, "all") else [args.pattern]
        # Without --lang, the check covers both languages, except on Gemini's free quota:
        # there, one language (the current one) keeps the number of requests down.
        if args.lang:
            languages = [args.lang]
        elif args.provider == "gemini":
            languages = [get_language()]
            console.print(
                tr(
                    f"[dim]Gemini : vérification en {get_language()} seulement, pour ménager le quota "
                    "gratuit (--lang en pour l'autre langue).[/dim]",
                    f"[dim]Gemini: checking in {get_language()} only, to spare the free quota "
                    "(--lang fr for the other language).[/dim]",
                )
            )
        else:
            languages = list(LANGUAGES)
        sys.exit(asyncio.run(run_checks(args.provider, keys, languages)))

    if args.provider == "all":
        parser.error(tr("--provider all ne s'utilise qu'avec --check", "--provider all only works with --check"))

    if args.web:
        from .web import start_server

        tracing = get_provider(args.provider).name if args.trace else None
        start_server(port=args.port, tracing=tracing)
        return

    if args.list or not args.pattern:
        for i, (key, module) in enumerate(PATTERNS.items(), 1):
            console.print(f"  {i}. [bold]{key:<11}[/bold] {t(module.DESCRIPTION)}")
        return

    p = get_provider(args.provider)
    keys = list(PATTERNS) if args.pattern == "all" else [args.pattern]

    async def run() -> None:
        if args.trace:
            await enable_tracing(p)
        for key in keys:
            await run_pattern(PATTERNS[key], p, args.task, interactive=args.interactive)
            console.print()

    try:
        asyncio.run(run())
    except KeyboardInterrupt:
        sys.exit(130)
    except Exception as e:  # a clear message instead of a long traceback
        from .check import explain_error

        console.print(
            f"\n[bold red]{tr('Échec :', 'Failed:')}[/bold red] {explain_error(p.name, f'{type(e).__name__}: {e}')}"
        )
        console.print(
            tr("[dim]Détails : relancez avec LAB_DEBUG=1.[/dim]", "[dim]Details: run again with LAB_DEBUG=1.[/dim]")
        )
        if os.getenv("LAB_DEBUG"):
            raise
        sys.exit(1)


if __name__ == "__main__":
    main()
