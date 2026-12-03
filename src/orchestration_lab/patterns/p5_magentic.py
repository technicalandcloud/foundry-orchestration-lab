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
from ..i18n import t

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


MAX_ROUNDS = 10  # cost guardrail
# The framework's prompts are in English. The final answer is the one the user reads,
# so we ask for it in the lab's language. (The demo client recognises both versions.)
FINAL_ANSWER_PROMPT = {
    "fr": "Nous travaillons sur la demande suivante :\n{task}\n\n"
    "Nous avons terminé la tâche. Les messages ci-dessus contiennent le travail de l'équipe.\n\n"
    "À partir de ces informations, rédige la réponse finale à la demande d'origine, "
    "en t'adressant directement à l'utilisateur. Réponds en français.",
    "en": "We are working on the following request:\n{task}\n\n"
    "We have completed the task. The messages above contain the team's work.\n\n"
    "Based on this information, write the final answer to the original request, "
    "speaking directly to the user. Answer in English.",
}

# The plan shown to the user (task ledger) is a template filled by the framework.
# Same placeholders as the framework's own version, in the lab's language.
TASK_LEDGER_PROMPT = {
    "fr": "Demande à traiter :\n\n{task}\n\n\nÉquipe réunie pour y répondre :\n\n{team}\n\n\n"
    "Faits de départ :\n\n{facts}\n\n\nPlan à suivre :\n\n{plan}\n",
    "en": "Request to address:\n\n{task}\n\n\nTeam assembled to answer it:\n\n{team}\n\n\n"
    "Initial facts:\n\n{facts}\n\n\nPlan to follow:\n\n{plan}\n",
}


def build(p):
    return MagenticBuilder(
        participants=[A.hr_analyst(p), A.it_manager(p), A.writer(p)],
        manager_agent=A.magentic_manager(p),
        task_ledger_full_prompt=t(TASK_LEDGER_PROMPT),
        final_answer_prompt=t(FINAL_ANSWER_PROMPT),
        max_round_count=MAX_ROUNDS,  # cost guardrail: 10 rounds maximum
        max_stall_count=2,  # re-plan after 2 rounds without progress
        intermediate_output_from="all",
    ).build()
