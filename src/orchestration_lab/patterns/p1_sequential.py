"""1. Sequential: an assembly line.

hr_analyst → writer → compliance_reviewer

The developer fixes the order. Each agent receives the whole conversation so far
and adds its own contribution.
"""

from agent_framework.orchestrations import SequentialBuilder

from .. import agents as A
from ..scenario_dates import ARRIVAL_TEXT

NAME = {"fr": "Séquentiel", "en": "Sequential"}
DESCRIPTION = {
    "fr": "Ordre fixe : analyste RH → rédacteur → relecteur conformité.",
    "en": "Fixed order: HR analyst → writer → compliance reviewer.",
}
TASK = {
    "fr": f"Sarah Lefèvre arrive le {ARRIVAL_TEXT['fr']} comme data analyst. "
    "Prépare son e-mail de bienvenue, conforme à notre politique d'onboarding.",
    "en": f"Sarah Lefèvre joins on {ARRIVAL_TEXT['en']} as a data analyst. "
    "Prepare her welcome email, in line with our onboarding policy.",
}


def build(p):
    return SequentialBuilder(
        participants=[A.hr_analyst(p), A.writer(p), A.compliance_reviewer(p)],
        intermediate_output_from="all_other",
    ).build()
