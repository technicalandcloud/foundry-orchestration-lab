"""5. Magentic: a manager plans, delegates, checks and re-plans.

  magentic_manager
     │ task ledger: facts + plan
     │ progress ledger (every round): done? looping? who's next?
     ├→ hr_analyst
     ├→ it_manager
     └→ writer

Inspired by Magentic-One (Microsoft Research). The manager does not do the work
itself: it steers. If progress stalls, it re-plans. The most powerful pattern
for open-ended tasks, and the least predictable.
"""

from agent_framework.orchestrations import MagenticBuilder

from .. import agents as A

NAME = {"fr": "Magentic", "en": "Magentic"}
DESCRIPTION = {
    "fr": "Un manager planifie et délègue à l'analyste RH, au responsable IT et au rédacteur.",
    "en": "A manager plans and delegates to the HR analyst, the IT manager and the writer.",
}
TASK = {
    "fr": "Prépare l'arrivée de Sarah Lefèvre (E1003) : je veux un plan d'intégration complet, "
    "de J-10 à J+30, avec le matériel et les accès.",
    "en": "Prepare Sarah Lefèvre's arrival (E1003): I want a full onboarding plan, "
    "from D-10 to D+30, including equipment and access.",
}


def build(p):
    return MagenticBuilder(
        participants=[A.hr_analyst(p), A.it_manager(p), A.writer(p)],
        manager_agent=A.magentic_manager(p),
        max_round_count=10,  # cost guardrail: 10 rounds maximum
        max_stall_count=2,  # re-plan after 2 rounds without progress
        intermediate_output_from="all",
    ).build()
