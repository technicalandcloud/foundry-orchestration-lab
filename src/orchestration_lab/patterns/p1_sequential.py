"""1. Sequential: an assembly line.

hr_analyst → writer → compliance_reviewer

The developer fixes the order. Each agent receives the whole conversation so far
and adds its own contribution.
"""

from agent_framework.orchestrations import SequentialBuilder

from .. import agents as A

NAME = {"fr": "Séquentiel", "en": "Sequential"}
DESCRIPTION = {
    "fr": "Ordre fixe : analyste RH → rédacteur → relecteur conformité.",
    "en": "Fixed order: HR analyst → writer → compliance reviewer.",
}
TASK = {
    "fr": "Sarah Lefèvre arrive le 7 décembre comme data analyst. "
    "Prépare son e-mail de bienvenue, conforme à notre politique d'onboarding.",
    "en": "Sarah Lefèvre joins on 7 December as a data analyst. "
    "Prepare her welcome email, in line with our onboarding policy.",
}


def build(p):
    return SequentialBuilder(
        participants=[A.hr_analyst(p), A.writer(p), A.compliance_reviewer(p)],
        intermediate_output_from="all_other",
    ).build()
