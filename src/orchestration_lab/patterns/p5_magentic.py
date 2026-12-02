"""5. Magentic : un manager planifie, délègue, vérifie et replanifie.

  manager_magentic
     │ registre de tâche : faits + plan
     │ registre de progression (à chaque tour) : fini ? on boucle ? qui ensuite ?
     ├→ analyste_rh
     ├→ responsable_it
     └→ redacteur

Inspiré de Magentic-One (Microsoft Research). Le manager ne travaille pas
lui-même : il pilote. S'il constate qu'on stagne, il refait son plan.
C'est le plus puissant pour les tâches ouvertes, et le moins prévisible.
"""

from agent_framework.orchestrations import MagenticBuilder

from .. import agents as A

NOM = "Magentic"
DESCRIPTION = "Un manager planifie et délègue à l'analyste RH, au responsable IT et au rédacteur."
TACHE = (
    "Prépare l'arrivée de Sarah Lefèvre (E1003) : je veux un plan d'intégration complet, "
    "de J-10 à J+30, avec le matériel et les accès."
)


def construire(f):
    return MagenticBuilder(
        participants=[A.analyste_rh(f), A.responsable_it(f), A.redacteur(f)],
        manager_agent=A.manager_magentic(f),
        max_round_count=10,  # garde-fou coût : 10 tours maximum
        max_stall_count=2,  # replanifie après 2 tours sans progrès
        intermediate_output_from="all",
    ).build()
