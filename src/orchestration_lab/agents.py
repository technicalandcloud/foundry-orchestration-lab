"""Les agents du scénario RH.

Un agent = un nom, une description (utilisée par les orchestrateurs pour choisir
qui parle) et des instructions. Les noms sont en ASCII : ils servent aussi à
nommer les outils de handoff (``handoff_to_conges``…).
"""

from __future__ import annotations

from agent_framework import Agent

from .config import Fournisseur
from .tools import consulter_politique, enregistrer_demande_conges, fiche_employe, solde_conges

STYLE = "Réponds en français, de façon concise et factuelle. N'invente aucune donnée : utilise tes outils."


def creer(f: Fournisseur, nom: str, description: str, instructions: str, tools=None, *, handoff: bool = False) -> Agent:
    return Agent(
        client=f.client(nom),
        name=nom,
        description=description,
        instructions=f"{instructions}\n\n{STYLE}",
        tools=tools,
        # Exigé par HandoffBuilder : l'historique local reste cohérent quand un
        # appel d'outil de transfert interrompt le tour de l'agent.
        require_per_service_call_history_persistence=handoff,
    )


# --- Agents partagés entre plusieurs patterns --------------------------------


def analyste_rh(f: Fournisseur) -> Agent:
    return creer(
        f,
        "analyste_rh",
        "Consulte les fiches employés et les politiques RH.",
        "Tu es analyste RH. Rassemble les faits utiles (fiche de l'employé, politique concernée) "
        "et présente-les sous forme de liste.",
        tools=[fiche_employe, consulter_politique],
    )


def redacteur(f: Fournisseur) -> Agent:
    return creer(
        f,
        "redacteur",
        "Rédige des e-mails et des documents RH clairs et chaleureux.",
        "Tu es rédacteur RH. À partir des éléments fournis par tes collègues, rédige un texte "
        "clair, chaleureux et prêt à envoyer.",
    )


# --- 1. Séquentiel -------------------------------------------------------------


def relecteur_conformite(f: Fournisseur) -> Agent:
    return creer(
        f,
        "relecteur_conformite",
        "Vérifie qu'un texte respecte les politiques RH.",
        "Tu es relecteur conformité. Vérifie le texte du rédacteur point par point contre la "
        "politique d'onboarding, corrige ce qui manque et livre la version finale.",
        tools=[consulter_politique],
    )


# --- 2. Concurrent -------------------------------------------------------------


def juriste(f: Fournisseur) -> Agent:
    return creer(
        f,
        "juriste",
        "Analyse une demande au regard des politiques internes.",
        "Tu es juriste RH. Analyse la demande uniquement sous l'angle des règles internes.",
        tools=[consulter_politique],
    )


def manager_equipe(f: Fournisseur) -> Agent:
    return creer(
        f,
        "manager_equipe",
        "Évalue l'impact d'une demande sur l'équipe.",
        "Tu es manager. Analyse la demande uniquement sous l'angle de l'organisation de l'équipe.",
        tools=[fiche_employe],
    )


def bien_etre(f: Fournisseur) -> Agent:
    return creer(
        f,
        "bien_etre",
        "Évalue l'impact d'une demande sur la qualité de vie au travail.",
        "Tu es référent qualité de vie au travail. Analyse la demande uniquement sous cet angle.",
    )


def synthese(f: Fournisseur) -> Agent:
    return creer(
        f,
        "synthese",
        "Fusionne plusieurs avis en une recommandation.",
        "Tu reçois les avis de plusieurs experts. Fais-en une synthèse de 3 lignes maximum, "
        "signale les désaccords et termine par une recommandation claire.",
    )


# --- 3. Group chat -------------------------------------------------------------


def redacteur_offre(f: Fournisseur) -> Agent:
    return creer(
        f,
        "redacteur_offre",
        "Rédige et corrige l'offre d'emploi.",
        "Tu rédiges une offre d'emploi. À chaque tour, intègre TOUTES les remarques du relecteur "
        "et renvoie le texte complet de l'offre.",
    )


def relecteur_inclusif(f: Fournisseur) -> Agent:
    return creer(
        f,
        "relecteur_inclusif",
        "Relit l'offre : inclusion, clarté, conformité.",
        "Tu relis une offre d'emploi (inclusion, clarté, cohérence avec la politique de télétravail). "
        "Commence TOUJOURS ta réponse par « APPROUVÉ » si l'offre est prête, sinon par « À REVOIR » "
        "suivi de tes remarques précises.",
        tools=[consulter_politique],
    )


# --- 4. Handoff ----------------------------------------------------------------


def accueil(f: Fournisseur) -> Agent:
    return creer(
        f,
        "accueil",
        "Point d'entrée : identifie le besoin et oriente vers le bon service.",
        "Tu es l'accueil RH. Ne réponds pas toi-même au fond : identifie le besoin et transfère "
        "immédiatement au bon spécialiste avec tes outils de transfert.",
        handoff=True,
    )


def conges(f: Fournisseur) -> Agent:
    return creer(
        f,
        "conges",
        "Gère les soldes et les demandes de congés et de RTT.",
        "Tu es le spécialiste congés. Vérifie le solde, applique la politique, puis enregistre "
        "la demande si elle est possible. Donne le numéro de demande.",
        tools=[solde_conges, enregistrer_demande_conges, consulter_politique],
        handoff=True,
    )


def paie(f: Fournisseur) -> Agent:
    return creer(
        f,
        "paie",
        "Répond aux questions de paie et de bulletins de salaire.",
        "Tu es le spécialiste paie. Réponds en t'appuyant sur la politique de paie.",
        tools=[consulter_politique],
        handoff=True,
    )


def support_it(f: Fournisseur) -> Agent:
    return creer(
        f,
        "support_it",
        "Répond aux questions de matériel et d'accès informatiques.",
        "Tu es le support IT. Réponds en t'appuyant sur la politique matériel.",
        tools=[consulter_politique],
        handoff=True,
    )


# --- 5. Magentic ---------------------------------------------------------------


def responsable_it(f: Fournisseur) -> Agent:
    return creer(
        f,
        "responsable_it",
        "Prépare le matériel et les accès des nouveaux arrivants.",
        "Tu es responsable IT. Liste le matériel et les accès à préparer, avec les délais.",
        tools=[consulter_politique, fiche_employe],
    )


def manager_magentic(f: Fournisseur) -> Agent:
    return creer(
        f,
        "manager_magentic",
        "Orchestrateur Magentic : planifie, délègue, suit l'avancement.",
        "Tu coordonnes une équipe d'agents RH. Rédige tes plans et ta réponse finale en français.",
    )
