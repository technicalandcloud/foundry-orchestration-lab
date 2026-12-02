"""Outils métier du scénario RH.

Ce sont de vraies fonctions Python qui lisent les données locales du dossier
``scenario/``. Pas de faux appels web : ce que l'agent répond est vérifiable.
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from agent_framework import tool
from pydantic import Field

SCENARIO_DIR = Path(__file__).parent / "scenario"

# Demandes de congés enregistrées pendant l'exécution (mémoire du processus).
DEMANDES_ENREGISTREES: list[dict] = []


@lru_cache
def _employes() -> dict[str, dict]:
    data = json.loads((SCENARIO_DIR / "employes.json").read_text(encoding="utf-8"))
    return {e["matricule"]: e for e in data["employes"]}


@lru_cache
def _politiques() -> dict[str, str]:
    texte = (SCENARIO_DIR / "politiques.md").read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    for bloc in re.split(r"^## ", texte, flags=re.MULTILINE)[1:]:
        titre, _, corps = bloc.partition("\n")
        sections[titre.strip()] = corps.strip()
    return sections


def _jours(n: int) -> str:
    return f"{n} jour" if n <= 1 else f"{n} jours"


def _trouver_employe(identifiant: str) -> dict | None:
    identifiant = identifiant.strip()
    if identifiant.upper() in _employes():
        return _employes()[identifiant.upper()]
    for e in _employes().values():
        if identifiant.lower() in e["nom"].lower():
            return e
    return None


@tool
def consulter_politique(
    theme: Annotated[
        str,
        Field(description="Thème : conges, rtt, teletravail, paie, onboarding ou materiel"),
    ],
) -> str:
    """Renvoie la politique RH officielle de Néolia sur un thème."""
    sections = _politiques()
    cle = theme.strip().lower().replace("é", "e").replace("è", "e").replace("ê", "e")
    if cle in sections:
        return sections[cle]
    return f"Thème inconnu « {theme} ». Thèmes disponibles : {', '.join(sections)}."


@tool
def fiche_employe(
    employe: Annotated[str, Field(description="Matricule (ex. E1001) ou nom de l'employé")],
) -> str:
    """Renvoie la fiche RH d'un employé : poste, service, manager, date d'entrée."""
    e = _trouver_employe(employe)
    if e is None:
        return f"Aucun employé trouvé pour « {employe} »."
    manager = _employes().get(e["manager"] or "", {}).get("nom", "aucun")
    return (
        f"{e['nom']} ({e['matricule']}), {e['poste']}, service {e['service']}. "
        f"Manager : {manager}. Entrée : {e['date_entree']}." + (f" Statut : {e['statut']}." if e.get("statut") else "")
    )


@tool
def solde_conges(
    employe: Annotated[str, Field(description="Matricule (ex. E1001) ou nom de l'employé")],
) -> str:
    """Renvoie le solde de congés payés et de RTT d'un employé."""
    e = _trouver_employe(employe)
    if e is None:
        return f"Aucun employé trouvé pour « {employe} »."
    return (
        f"{e['nom']} : {_jours(e['conges_payes_restants'])} de congés payés "
        f"et {_jours(e['rtt_restants'])} de RTT restants."
    )


@tool
def enregistrer_demande_conges(
    employe: Annotated[str, Field(description="Matricule ou nom de l'employé")],
    date_debut: Annotated[str, Field(description="Date de début au format AAAA-MM-JJ")],
    nb_jours: Annotated[int, Field(description="Nombre de jours ouvrés demandés")],
) -> str:
    """Enregistre une demande de congés et la transmet au manager pour validation."""
    e = _trouver_employe(employe)
    if e is None:
        return f"Aucun employé trouvé pour « {employe} »."
    try:
        debut = datetime.strptime(date_debut, "%Y-%m-%d").date()
    except ValueError:
        return "Date invalide : utilisez le format AAAA-MM-JJ."
    if nb_jours > e["conges_payes_restants"]:
        return f"Refusé : {nb_jours} jours demandés, mais seulement {e['conges_payes_restants']} jours de solde."
    alerte = ""
    if nb_jours > 5 and (debut - date.today()).days < 28:
        alerte = " Attention : plus de 5 jours posés moins de 4 semaines avant, hors politique."
    numero = f"DC-{len(DEMANDES_ENREGISTREES) + 1:04d}"
    DEMANDES_ENREGISTREES.append(
        {"numero": numero, "matricule": e["matricule"], "debut": date_debut, "jours": nb_jours}
    )
    return (
        f"Demande {numero} enregistrée : {nb_jours} jours à partir du {date_debut} "
        f"pour {e['nom']}, transmise au manager.{alerte}"
    )


OUTILS_RH = [consulter_politique, fiche_employe, solde_conges, enregistrer_demande_conges]
