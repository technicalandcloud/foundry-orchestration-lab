"""3. Group chat : un rédacteur et un relecteur itèrent jusqu'à validation.

redacteur_offre ⇄ relecteur_inclusif   (jusqu'à « APPROUVÉ » ou 6 tours)

Tous les participants voient toute la conversation. Un orchestrateur choisit
qui parle (ici, une alternance simple) et quand s'arrêter.

Le critère d'arrêt est explicite : le relecteur commence sa réponse par
« APPROUVÉ ». On évite le piège classique du mot-clé noyé dans le texte
(« not ready » contient « ready »).
"""

from agent_framework.orchestrations import GroupChatBuilder, GroupChatState

from .. import agents as A

NOM = "Group chat"
DESCRIPTION = "Maker-checker : rédacteur ⇄ relecteur, jusqu'à « APPROUVÉ » (6 tours maximum)."
TACHE = (
    "Rédige l'offre d'emploi du poste de data analyst de l'équipe Data. "
    "Elle doit être inclusive et cohérente avec notre politique de télétravail."
)
TOURS_MAX = 6
AGENT_RESULTAT = "redacteur_offre"  # le livrable est la dernière version de l'offre


def choisir_orateur(etat: GroupChatState) -> str:
    """Alternance : le rédacteur ouvre, puis relecteur, rédacteur, relecteur…"""
    noms = list(etat.participants)
    return noms[etat.current_round % len(noms)]


def approuve(conversation) -> bool:
    """Arrêt dès que le relecteur valide explicitement."""
    for m in reversed(conversation):
        if m.author_name == "relecteur_inclusif":
            return (m.text or "").strip().upper().startswith("APPROUV")
    return False


def construire(f):
    return GroupChatBuilder(
        participants=[A.redacteur_offre(f), A.relecteur_inclusif(f)],
        selection_func=choisir_orateur,
        termination_condition=approuve,
        max_rounds=TOURS_MAX,
        intermediate_output_from="all",
    ).build()
