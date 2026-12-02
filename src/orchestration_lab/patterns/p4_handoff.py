"""4. Handoff : l'agent actif décide lui-même de passer la main.

           ┌→ conges
  accueil ─┼→ paie
           └→ support_it

Pas de chef d'orchestre : chaque agent reçoit des outils ``handoff_to_<agent>``
générés par le framework, et c'est le modèle qui choisit de les appeler. Le
spécialiste prend alors la conversation en main.

Le workflow rend la main à l'utilisateur après chaque réponse : c'est un
dialogue. En mode non interactif, on termine après la première réponse.
"""

from agent_framework.orchestrations import HandoffBuilder

from .. import agents as A

NOM = "Handoff"
DESCRIPTION = "L'accueil RH transfère vers le bon spécialiste (congés, paie, IT), qui prend la main."
TACHE = "Bonjour, je suis Julien Bernard. Je voudrais poser 3 jours de congés à partir du 15 février 2027."


def construire(f):
    accueil = A.accueil(f)
    conges, paie, support_it = A.conges(f), A.paie(f), A.support_it(f)
    specialistes = [conges, paie, support_it]
    return (
        HandoffBuilder(participants=[accueil, *specialistes])
        .with_start_agent(accueil)
        # L'accueil peut transférer vers chaque spécialiste…
        .add_handoff(accueil, specialistes)
        # … et chaque spécialiste peut renvoyer à l'accueil si la demande n'est pas pour lui.
        .add_handoff(conges, [accueil])
        .add_handoff(paie, [accueil])
        .add_handoff(support_it, [accueil])
        .build()
    )
