"""2. Concurrent: several opinions in parallel, then a synthesis.

            ┌→ legal_advisor ─────┐
  request ──┼→ team_manager ──────┼→ synthesizer
            └→ wellbeing_advisor ─┘

The three experts never see each other's work. The aggregator (here a
synthesis agent) merges their opinions.
"""

from agent_framework.orchestrations import ConcurrentBuilder

from .. import agents as A

NAME = {"fr": "Concurrent", "en": "Concurrent"}
DESCRIPTION = {
    "fr": "Trois experts en parallèle (juriste, manager, qualité de vie), puis une synthèse.",
    "en": "Three experts in parallel (legal, manager, wellbeing), then a synthesis.",
}
TASK = {
    "fr": "Camille Martin (E1001) demande à passer à 3 jours de télétravail par semaine. Faut-il accepter ?",
    "en": "Camille Martin (E1001) asks to move to 3 remote days per week. Should we accept?",
}


def build(p):
    synthesizer = A.synthesizer(p)

    async def synthesize(results):
        """Aggregator: hands the three opinions to the synthesis agent."""
        request = results[0].full_conversation[0].text
        opinions = "\n\n".join(f"## {r.executor_id}\n{r.agent_response.messages[-1].text}" for r in results)
        answer = await synthesizer.run(f"{request}\n\n{opinions}")
        return answer.text

    return (
        ConcurrentBuilder(
            participants=[A.legal_advisor(p), A.team_manager(p), A.wellbeing_advisor(p)],
            intermediate_output_from="all",
        )
        .with_aggregator(synthesize)
        .build()
    )
