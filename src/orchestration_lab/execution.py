"""Lancement d'un pattern : flux d'événements, dialogue (handoff) et traces."""

from __future__ import annotations

import os
from collections.abc import Sequence

from agent_framework.orchestrations import HandoffAgentUserRequest
from rich.prompt import Prompt

from .affichage import Afficheur, console, titre
from .config import Fournisseur


async def activer_traces(f: Fournisseur) -> None:
    """Envoie les traces OpenTelemetry vers Foundry (Application Insights) ou un collecteur OTLP."""
    if f.nom == "foundry":
        client = f.client("tracing")
        await client.configure_azure_monitor(enable_sensitive_data=True)
        console.print("[dim]Traces envoyées vers l'Application Insights du projet Foundry (onglet Traçage).[/dim]")
    elif os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
        from agent_framework.observability import configure_otel_providers

        configure_otel_providers(enable_sensitive_data=True)
        console.print(f"[dim]Traces envoyées vers {os.environ['OTEL_EXPORTER_OTLP_ENDPOINT']}.[/dim]")
    else:
        console.print(
            "[yellow]--trace : rien à configurer. Utilisez --provider foundry, ou définissez "
            "OTEL_EXPORTER_OTLP_ENDPOINT (ex. AI Toolkit de VS Code : http://localhost:4317).[/yellow]"
        )


async def executer(
    module,
    f: Fournisseur,
    tache: str | None = None,
    *,
    interactif: bool = False,
    reponses_utilisateur: Sequence[str] = (),
    verbeux: bool = True,
) -> Afficheur:
    """Exécute un pattern et renvoie l'afficheur (qui garde la trace du déroulé)."""
    tache = tache or module.TACHE
    if verbeux:
        titre(f"{module.NOM}  ·  fournisseur : {f.nom}", module.DESCRIPTION, tache)

    workflow = module.construire(f)
    afficheur = Afficheur(verbeux=verbeux)
    reponses = list(reponses_utilisateur)

    flux = workflow.run(tache, stream=True)
    while True:
        demandes: dict[str, HandoffAgentUserRequest] = {}
        async for ev in flux:
            if ev.type == "request_info" and isinstance(ev.data, HandoffAgentUserRequest):
                demandes[ev.request_id] = ev.data
            else:
                afficheur.traiter(ev)

        if not demandes:
            break

        # Handoff : le spécialiste a répondu et attend l'utilisateur.
        if reponses:
            texte = reponses.pop(0)
            if verbeux:
                console.print(f"\n\n[bold]Vous :[/bold] {texte}")
        elif interactif:
            console.print()
            texte = Prompt.ask(
                "\n[bold]Vous[/bold] [dim](Entrée vide pour terminer)[/dim]", default="", show_default=False
            )
        else:
            texte = ""

        if texte.strip():
            reponse = HandoffAgentUserRequest.create_response(texte)
        else:
            reponse = HandoffAgentUserRequest.terminate()
        afficheur.agent_courant = None
        flux = workflow.run(responses={rid: reponse for rid in demandes}, stream=True)

    agent_resultat = getattr(module, "AGENT_RESULTAT", None)
    if agent_resultat and agent_resultat in afficheur.textes:
        # Le dernier texte de cet agent est le livrable (ex. l'offre approuvée).
        afficheur.resultat_final = afficheur.derniere_intervention(agent_resultat)
    if afficheur.resultat_final is None and afficheur.interventions:
        # Sans sortie finale explicite, le dernier agent qui a parlé fait foi.
        afficheur.resultat_final = "".join(afficheur.interventions[-1][1]).strip()
    afficheur.bilan()
    return afficheur
