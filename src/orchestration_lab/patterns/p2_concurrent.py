"""2. Concurrent : plusieurs avis en parallèle, puis une synthèse.

            ┌→ juriste ───────┐
  demande ──┼→ manager_equipe ┼→ synthese
            └→ bien_etre ─────┘

Les trois experts ne se voient pas entre eux. L'agrégateur (ici un agent de
synthèse) fusionne leurs avis.
"""

from agent_framework.orchestrations import ConcurrentBuilder

from .. import agents as A

NOM = "Concurrent"
DESCRIPTION = "Trois experts en parallèle (juriste, manager, qualité de vie), puis une synthèse."
TACHE = "Camille Martin (E1001) demande à passer à 3 jours de télétravail par semaine. Faut-il accepter ?"


def construire(f):
    agent_synthese = A.synthese(f)

    async def synthetiser(resultats):
        """Agrégateur : on donne les trois avis à l'agent de synthèse."""
        demande = resultats[0].full_conversation[0].text
        avis = "\n\n".join(f"## Avis de {r.executor_id}\n{r.agent_response.messages[-1].text}" for r in resultats)
        reponse = await agent_synthese.run(f"Demande : {demande}\n\n{avis}")
        return reponse.text

    return (
        ConcurrentBuilder(
            participants=[A.juriste(f), A.manager_equipe(f), A.bien_etre(f)],
            intermediate_output_from="all",
        )
        .with_aggregator(synthetiser)
        .build()
    )
