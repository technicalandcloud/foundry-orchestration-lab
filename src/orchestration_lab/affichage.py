"""Affichage console des événements de workflow, pensé pour être lisible en vidéo.

Chaque agent a sa couleur. On affiche :
- le texte des agents au fil de l'eau ;
- les appels d'outils et leurs résultats ;
- les décisions d'orchestration (transferts, choix du prochain orateur, plan Magentic).
"""

from __future__ import annotations

import json
from typing import Any

from agent_framework import AgentResponse, AgentResponseUpdate, Message, WorkflowEvent
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.rule import Rule

console = Console()

COULEURS = ["cyan", "magenta", "green", "yellow", "blue", "bright_red", "bright_cyan", "bright_magenta"]
_couleur_par_agent: dict[str, str] = {}

# Exécuteurs internes qu'on n'affiche pas comme des agents.
INTERNES = {"input-conversation", "end", "aggregator", "dispatcher", "group_chat_orchestrator", "magentic_orchestrator"}


def couleur(agent: str) -> str:
    if agent not in _couleur_par_agent:
        _couleur_par_agent[agent] = COULEURS[len(_couleur_par_agent) % len(COULEURS)]
    return _couleur_par_agent[agent]


def titre(pattern: str, description: str, tache: str) -> None:
    console.print(
        Panel.fit(f"[bold]{pattern}[/bold]\n{description}\n\n[dim]Tâche :[/dim] {tache}", border_style="white")
    )


class Afficheur:
    """Consomme le flux d'événements et garde la trace de ce qui s'est passé."""

    def __init__(self, verbeux: bool = True) -> None:
        self.verbeux = verbeux
        self.agent_courant: str | None = None
        self.textes: dict[str, list[str]] = {}
        self.interventions: list[tuple[str, list[str]]] = []  # (agent, morceaux de texte)
        self.ordre_parole: list[str] = []
        self.outils_appeles: list[str] = []
        self.transferts: list[tuple[str, str]] = []
        self.resultat_final: str | None = None
        self._ligne_ouverte = False
        self._nouvelle_intervention = True

    # ------------------------------------------------------------------ outils
    def derniere_intervention(self, agent: str) -> str | None:
        for nom, morceaux in reversed(self.interventions):
            if nom == agent:
                return "".join(morceaux).strip()
        return None

    def _fin_de_ligne(self) -> None:
        if self._ligne_ouverte and self.verbeux:
            console.print()
        self._ligne_ouverte = False

    def _entete(self, agent: str) -> None:
        if agent != self.agent_courant:
            self._nouvelle_intervention = True
            self._fin_de_ligne()
            self.agent_courant = agent
            self.ordre_parole.append(agent)
            if self.verbeux:
                console.print()
                console.print(Rule(f"[bold {couleur(agent)}]{agent}[/]", align="left", style=couleur(agent)))

    def _contenus(self, agent: str, contenus: list[Any]) -> None:
        if agent in INTERNES:
            return  # messages techniques de l'orchestrateur (ex. « termination condition »)
        for c in contenus or []:
            if c.type == "text" and c.text:
                self._entete(agent)
                self.textes.setdefault(agent, []).append(c.text)
                if not self.interventions or self.interventions[-1][0] != agent or self._nouvelle_intervention:
                    self.interventions.append((agent, []))
                    self._nouvelle_intervention = False
                self.interventions[-1][1].append(c.text)
                if self.verbeux:
                    console.print(c.text, end="", style=couleur(agent), markup=False, highlight=False)
                    self._ligne_ouverte = not c.text.endswith("\n")
            elif c.type == "function_call":
                if c.name and c.name.startswith("handoff_to_"):
                    continue  # affiché via l'événement handoff_sent
                self._entete(agent)
                args = (
                    c.arguments if isinstance(c.arguments, str) else json.dumps(c.arguments or {}, ensure_ascii=False)
                )
                if c.name:
                    self.outils_appeles.append(c.name)
                if self.verbeux:
                    self._fin_de_ligne()
                    console.print(f"  🔧 [bold]{c.name}[/bold]({escape(args)})")
            elif c.type == "function_result" and self.verbeux:
                resultat = " ".join(str(c.result).split())
                if "handoff_to" in resultat:
                    continue
                self._entete(agent)
                self._fin_de_ligne()
                console.print(
                    f"  [dim]↳ {escape(resultat[:160])}{'…' if len(resultat) > 160 else ''}[/dim]", markup=True
                )

    # --------------------------------------------------------------- événements
    def traiter(self, ev: WorkflowEvent) -> None:
        data = ev.data
        agent = ev.executor_id or "?"

        if ev.type in ("intermediate", "output"):
            if isinstance(data, AgentResponseUpdate):
                self._contenus(data.author_name or agent, list(data.contents or []))
            elif isinstance(data, AgentResponse):
                for m in data.messages:
                    self._contenus(m.author_name or agent, list(m.contents or []))
            elif ev.type == "output":
                self._sortie_finale(data)

        elif ev.type == "handoff_sent":
            source = getattr(data, "source", None) or agent
            cible = getattr(data, "target", None) or "?"
            self.transferts.append((source, cible))
            self.agent_courant = None
            self._fin_de_ligne()
            if self.verbeux:
                console.print(
                    f"\n  [bold]↪ transfert[/bold] [{couleur(source)}]{source}[/] → [{couleur(cible)}]{cible}[/]"
                )

        elif ev.type == "group_chat" and self.verbeux:
            participant = getattr(data, "participant_name", None)
            tour = getattr(data, "round_index", None)
            if participant and type(data).__name__ == "GroupChatRequestSentEvent":
                self._fin_de_ligne()
                self.agent_courant = None
                console.print(
                    f"\n  [dim]🎙  tour {tour} : la parole est à[/dim] [{couleur(participant)}]{participant}[/]"
                )

        elif ev.type == "magentic_orchestrator" and self.verbeux:
            self._magentic(data)

        elif ev.type in ("failed", "error", "executor_failed"):
            details = getattr(ev, "details", None) or data
            console.print(f"\n[bold red]Erreur ({agent}) :[/bold red] {details}")

    def _magentic(self, data: Any) -> None:
        genre = str(getattr(data, "event_type", "")).split(".")[-1].lower()
        contenu = getattr(data, "content", None)
        if isinstance(contenu, Message):
            texte = contenu.text
        elif contenu is not None and hasattr(contenu, "to_dict"):
            d = contenu.to_dict()
            suivant = d.get("next_speaker", {}).get("answer")
            fini = d.get("is_request_satisfied", {}).get("answer")
            consigne = d.get("instruction_or_question", {}).get("answer")
            texte = f"terminé : {fini} · suivant : {suivant}\nconsigne : {consigne}"
        else:
            texte = str(contenu)
        libelle = {
            "plan_created": "📋 plan",
            "replanned": "🔁 nouveau plan",
            "progress_ledger_updated": "📒 registre de progression",
        }.get(genre, genre)
        self.agent_courant = None
        self._fin_de_ligne()
        console.print()
        console.print(
            Panel(texte or "", title=f"[bold]manager Magentic · {libelle}[/bold]", border_style="white", expand=False)
        )

    def _sortie_finale(self, data: Any) -> None:
        if isinstance(data, str):
            self.resultat_final = data
        elif isinstance(data, Message):
            self.resultat_final = data.text
        elif isinstance(data, list) and data and isinstance(data[-1], Message):
            self.resultat_final = data[-1].text

    def bilan(self) -> None:
        if not self.verbeux:
            return
        self._fin_de_ligne()
        console.print()
        if self.resultat_final:
            console.print(Panel(self.resultat_final, title="[bold]Résultat final[/bold]", border_style="green"))
        parole = (
            " → ".join(dict.fromkeys(self.ordre_parole))
            if len(set(self.ordre_parole)) == len(self.ordre_parole)
            else " → ".join(self.ordre_parole)
        )
        console.print(f"[dim]Ordre de parole : {parole}[/dim]")
        if self.outils_appeles:
            console.print(f"[dim]Outils appelés : {', '.join(self.outils_appeles)}[/dim]")
