"""1. Séquentiel : une chaîne de montage.

analyste_rh → redacteur → relecteur_conformite

L'ordre est fixé par le développeur. Chaque agent reçoit toute la conversation
précédente et y ajoute sa contribution.
"""

from agent_framework.orchestrations import SequentialBuilder

from .. import agents as A

NOM = "Séquentiel"
DESCRIPTION = "Ordre fixe : analyste RH → rédacteur → relecteur conformité."
TACHE = (
    "Sarah Lefèvre arrive le 7 décembre comme data analyst. Prépare son e-mail de bienvenue, "
    "conforme à notre politique d'onboarding."
)


def construire(f):
    return SequentialBuilder(
        participants=[A.analyste_rh(f), A.redacteur(f), A.relecteur_conformite(f)],
        intermediate_output_from="all_other",
    ).build()
