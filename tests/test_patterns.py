"""Tests de bout en bout en mode démo : aucune clé, aucun réseau, aucun coût.

Ils vérifient l'orchestration (qui parle, dans quel ordre, quels outils sont
appelés), pas la qualité des textes.
"""

import os

import pytest
from agent_framework import Message

os.environ["DEMO_DELAY"] = "0"

from orchestration_lab import tools
from orchestration_lab.config import fournisseur
from orchestration_lab.execution import executer
from orchestration_lab.patterns import PATTERNS, p3_group_chat


async def lancer(cle, **kwargs):
    return await executer(PATTERNS[cle], fournisseur("demo"), verbeux=False, **kwargs)


@pytest.mark.parametrize("cle", list(PATTERNS))
async def test_chaque_pattern_produit_un_resultat(cle):
    a = await lancer(cle)
    assert a.resultat_final, f"{cle} : aucun résultat final"


async def test_sequentiel_respecte_l_ordre():
    a = await lancer("sequentiel")
    assert a.ordre_parole == ["analyste_rh", "redacteur", "relecteur_conformite"]
    assert a.outils_appeles == ["fiche_employe", "consulter_politique"]


async def test_concurrent_interroge_les_trois_experts():
    a = await lancer("concurrent")
    assert {"juriste", "manager_equipe", "bien_etre"} <= set(a.ordre_parole)
    assert "Synthèse" in a.resultat_final


async def test_group_chat_s_arrete_a_l_approbation():
    a = await lancer("group-chat")
    assert a.ordre_parole == ["redacteur_offre", "relecteur_inclusif"] * 2
    assert a.resultat_final.startswith("Offre v2")


def test_critere_d_arret_group_chat_est_strict():
    def msg(texte):
        return Message(role="assistant", contents=[texte], author_name="relecteur_inclusif")

    assert p3_group_chat.approuve([msg("APPROUVÉ : parfait.")])
    # Le piège de l'ancien dépôt : un mot-clé positif au milieu d'un refus.
    assert not p3_group_chat.approuve([msg("À REVOIR : ce n'est pas encore ready, pas approuvé.")])


async def test_handoff_transfere_vers_le_bon_specialiste():
    a = await lancer("handoff")
    assert a.transferts == [("accueil", "conges")]
    assert a.outils_appeles == ["solde_conges", "enregistrer_demande_conges"]


async def test_handoff_dialogue_puis_termine():
    a = await lancer("handoff", reponses_utilisateur=["Merci, et combien de RTT me reste-t-il ?"])
    assert a.ordre_parole.count("conges") == 2


async def test_magentic_delegue_aux_trois_agents():
    a = await lancer("magentic")
    assert [x for x in a.ordre_parole if x != "manager_magentic"] == ["analyste_rh", "responsable_it", "redacteur"]
    assert "J+30" in a.resultat_final


def test_outil_refuse_un_solde_insuffisant():
    resultat = tools.enregistrer_demande_conges.func("E1002", "2027-03-01", 10)
    assert resultat.startswith("Refusé")


def test_outil_politique_inconnue():
    assert "Thèmes disponibles" in tools.consulter_politique.func("cantine")
