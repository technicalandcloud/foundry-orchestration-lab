"""Client de chat « démo » : déroule les 5 orchestrations sans modèle, sans clé, sans coût.

Chaque agent reçoit sa propre instance, associée à un rôle. Le client suit un
script prévisible : il appelle de VRAIS outils (le framework exécute les
fonctions Python de ``tools.py``), puis rédige une réponse qui reprend leurs
résultats. L'orchestration, elle, est exactement celle du mode réel.

À utiliser pour : découvrir le lab, répéter une vidéo, faire tourner la CI.
Ce n'est pas un LLM : les textes sont écrits d'avance.
"""

from __future__ import annotations

import asyncio
import json
import os
import uuid
from collections.abc import AsyncIterable, Mapping, Sequence
from typing import Any

from agent_framework import (
    BaseChatClient,
    ChatMiddlewareLayer,
    ChatResponse,
    ChatResponseUpdate,
    Content,
    FunctionInvocationLayer,
    Message,
)
from agent_framework.observability import ChatTelemetryLayer

# Appels d'outils joués par chaque rôle avant de répondre : (outil, arguments).
PLANS_OUTILS: dict[str, list[tuple[str, dict[str, Any]]]] = {
    "analyste_rh": [
        ("fiche_employe", {"employe": "Sarah Lefèvre"}),
        ("consulter_politique", {"theme": "onboarding"}),
    ],
    "juriste": [("consulter_politique", {"theme": "teletravail"})],
    "manager_equipe": [("fiche_employe", {"employe": "Camille Martin"})],
    "conges": [
        ("solde_conges", {"employe": "Julien Bernard"}),
        ("enregistrer_demande_conges", {"employe": "Julien Bernard", "date_debut": "2027-02-15", "nb_jours": 3}),
    ],
    "responsable_it": [("consulter_politique", {"theme": "materiel"})],
}

TEXTES: dict[str, str] = {
    "redacteur": (
        "Objet : Bienvenue chez Néolia, Sarah !\n\n"
        "Bonjour Sarah,\n\nToute l'équipe Data est ravie de t'accueillir le 7 décembre. "
        "Ton poste de travail et ton compte seront prêts à ton arrivée. Thomas Moreau, "
        "ton manager, t'accueillera à 9 h et te présentera l'équipe. Un parrain t'accompagnera "
        "pendant tes premières semaines.\n\nÀ très vite,\nL'équipe RH"
    ),
    "relecteur_conformite": (
        "Version validée.\n\nJ'ai vérifié l'e-mail contre la politique d'onboarding : "
        "commande du poste (J-10), livret et parrain (J-5), accueil manager (J0). "
        "J'ajoute le point d'étonnement RH à J+7, qui manquait.\n\n"
        "Ajout : « Nous ferons un point ensemble à J+7 pour recueillir tes premières impressions. »"
    ),
    "bien_etre": (
        "Angle qualité de vie : 3 jours de télétravail réduiraient les trajets de Camille. "
        "Risque : isolement, à compenser par un rituel d'équipe hebdomadaire."
    ),
    "synthese": (
        "Synthèse : la demande de 3 jours dépasse la politique (2 jours maximum). "
        "Recommandation : accepter 2 jours maintenant et réévaluer dans 3 mois."
    ),
    "redacteur_offre": "",  # géré par _redacteur_offre (itératif)
    "relecteur_inclusif": "",  # géré par _relecteur_inclusif (itératif)
    "accueil": "",  # géré par _accueil (handoff)
    "paie": "Pour la paie : versement le dernier jour ouvré, bulletin sous 48 h.",
    "support_it": "Pour le matériel : passez par le portail interne, réponse sous 4 h ouvrées.",
}


def _texte(message: Message) -> str:
    return message.text or ""


def _resultats_outils(messages: Sequence[Message]) -> list[str]:
    """Résultats d'outils présents depuis le dernier message utilisateur."""
    resultats: list[str] = []
    for m in messages:
        for c in m.contents or []:
            if c.type == "function_result":
                resultats.append(str(c.result))
    return resultats


class _DemoChatClientRaw(BaseChatClient):
    OTEL_PROVIDER_NAME = "demo"

    def __init__(self, role: str, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.role = role
        self.delai = float(os.getenv("DEMO_DELAY", "0.4"))
        self._tours = 0  # compteur propre à ce rôle (group chat, Magentic)
        self._appels_en_cours = 0  # outils déjà appelés pendant le tour en cours

    # ------------------------------------------------------------------ API
    def _inner_get_response(
        self,
        *,
        messages: Sequence[Message],
        stream: bool,
        options: Mapping[str, Any],
        **kwargs: Any,
    ) -> Any:
        async def _reponse() -> ChatResponse:
            await self._validate_options(options)
            if self.delai:
                await asyncio.sleep(self.delai)
            contenu = self._repondre(list(messages), options)
            return ChatResponse(
                messages=[Message(role="assistant", contents=contenu)],
                response_id=f"demo-{uuid.uuid4().hex[:8]}",
                model="demo",
            )

        if not stream:
            return _reponse()

        async def _flux() -> AsyncIterable[ChatResponseUpdate]:
            reponse = await _reponse()
            yield ChatResponseUpdate(role="assistant", contents=list(reponse.messages[0].contents))

        return self._build_response_stream(_flux(), response_format=options.get("response_format"))

    # -------------------------------------------------------------- script
    def _repondre(self, messages: list[Message], options: Mapping[str, Any]) -> list[Content]:
        dernier = _texte(messages[-1]) if messages else ""
        noms_outils = {getattr(t, "name", "") for t in options.get("tools") or []}

        if self.role == "manager_magentic":
            return [Content.from_text(self._magentic(dernier, messages))]
        if self.role == "accueil":
            return [self._accueil(messages, noms_outils)]
        if self.role == "redacteur_offre":
            return [Content.from_text(self._redacteur_offre())]
        if self.role == "relecteur_inclusif":
            return [Content.from_text(self._relecteur_inclusif())]

        # Rôles avec outils : appeler le prochain outil prévu, puis répondre.
        # La boucle d'appel d'outils du framework rappelle le client après chaque
        # résultat : on joue les outils prévus un par un, puis on répond en texte.
        plan = PLANS_OUTILS.get(self.role, [])
        if self.role == "conges" and self._tours:
            plan = plan[:1]  # question de suivi : on consulte le solde, sans nouvelle demande
        if self._appels_en_cours < len(plan):
            nom, args = plan[self._appels_en_cours]
            self._appels_en_cours += 1
            return [Content.from_function_call(call_id=f"call_{uuid.uuid4().hex[:8]}", name=nom, arguments=args)]

        self._tours += 1
        self._appels_en_cours = 0
        return [Content.from_text(self._texte_final(messages))]

    def _texte_final(self, messages: list[Message]) -> str:
        if self.role == "redacteur" and "plan d'intégration" in _texte(messages[-1]).lower():
            return (
                "Plan d'intégration — Sarah Lefèvre, data analyst (arrivée le 7 décembre)\n"
                "- J-10 : commander l'ordinateur, l'écran et le casque ; créer le compte Entra ID.\n"
                "- J-5 : envoyer le livret d'accueil ; désigner une marraine dans l'équipe Data.\n"
                "- J0 : accueil par Thomas Moreau à 9 h, remise du matériel, présentation à l'équipe.\n"
                "- J+7 : point d'étonnement avec les RH.\n"
                "- J+30 : entretien de fin de premier mois avec le manager."
            )
        if TEXTES.get(self.role):
            return TEXTES[self.role]
        nb_outils = 1 if (self.role == "conges" and self._tours > 1) else len(PLANS_OUTILS.get(self.role, []))
        resultats = _resultats_outils(messages)[-nb_outils or None :]
        entetes = {
            "analyste_rh": "Analyse du dossier :",
            "juriste": "Angle politique interne : la demande porte sur 3 jours, la règle en autorise 2.",
            "manager_equipe": "Angle équipe : impact sur les rituels à vérifier.",
            "conges": "C'est fait." if self._tours <= 1 else "Voici votre solde à jour :",
            "responsable_it": "Côté IT, voici ce qui est prévu :",
        }
        lignes = [entetes.get(self.role, "Réponse :")]
        for r in resultats:
            lignes += [l if l.startswith("- ") else f"- {l}" for l in r.splitlines() if l.strip()]
        return "\n".join(lignes)

    # Group chat : le rédacteur améliore son texte à chaque tour.
    def _redacteur_offre(self) -> str:
        self._tours += 1
        if self._tours == 1:
            return (
                "Offre v1 — Data analyst H/F\nRejoins une équipe jeune et dynamique ! "
                "Tu es un ninja de la data, disponible 24/7, avec 10 ans d'expérience."
            )
        return (
            f"Offre v{self._tours} — Data analyst (F/H)\nRejoignez l'équipe Data de Néolia. "
            "Vous transformez les données en décisions, avec 3 ans d'expérience ou un parcours équivalent. "
            "Télétravail jusqu'à 2 jours par semaine, horaires respectueux de l'équilibre de vie."
        )

    def _relecteur_inclusif(self) -> str:
        self._tours += 1
        if self._tours == 1:
            return (
                "À REVOIR : « jeune et dynamique » et « ninja » excluent des candidats, "
                "« 24/7 » contredit nos engagements, et 10 ans d'expérience est disproportionné."
            )
        return "APPROUVÉ : le texte est inclusif, précis et conforme à la politique de télétravail."

    # Handoff : l'accueil oriente vers le bon spécialiste.
    def _accueil(self, messages: list[Message], noms_outils: set[str]) -> Content:
        demande = " ".join(_texte(m) for m in messages if m.role == "user").lower()
        if any(mot in demande for mot in ("congé", "conge", "vacances", "poser")):
            cible = "conges"
        elif any(mot in demande for mot in ("paie", "salaire", "bulletin")):
            cible = "paie"
        else:
            cible = "support_it"
        outil = f"handoff_to_{cible}"
        if outil in noms_outils:
            return Content.from_function_call(call_id=f"call_{uuid.uuid4().hex[:8]}", name=outil, arguments={})
        return Content.from_text("Je n'ai pas trouvé le bon interlocuteur, je transmets à un humain.")

    # Magentic : le manager planifie puis tient son registre de progression (JSON).
    def _magentic(self, consigne: str, messages: list[Message]) -> str:
        if "Below I will present you a request" in consigne or "pre-survey" in consigne:
            return (
                "1. FAITS DONNÉS : Sarah Lefèvre arrive le 7 décembre comme data analyst.\n"
                "2. FAITS À VÉRIFIER : sa fiche, la politique d'onboarding, le matériel prévu.\n"
                "3. FAITS À DÉDUIRE : le planning J-10 à J+30.\n"
                "4. SUPPOSITIONS : aucune."
            )
        if "DO NOT OUTPUT ANYTHING OTHER THAN JSON" in consigne:
            self._tours += 1
            etapes = [
                ("analyste_rh", "Récupère la fiche de Sarah Lefèvre et la politique d'onboarding."),
                ("responsable_it", "Liste le matériel et les accès à préparer pour Sarah."),
                ("redacteur", "Rédige le plan d'intégration final à partir des éléments réunis."),
            ]
            fini = self._tours > len(etapes)
            suivant, consigne_agent = etapes[min(self._tours, len(etapes)) - 1]
            return json.dumps(
                {
                    "is_request_satisfied": {
                        "reason": "Tous les éléments sont réunis." if fini else "Il manque des éléments.",
                        "answer": fini,
                    },
                    "is_in_loop": {"reason": "Chaque étape apporte du nouveau.", "answer": False},
                    "is_progress_being_made": {"reason": "Le plan avance.", "answer": True},
                    "next_speaker": {"reason": "Étape suivante du plan.", "answer": suivant},
                    "instruction_or_question": {"reason": "Consigne précise.", "answer": consigne_agent},
                },
                ensure_ascii=False,
            )
        if "We have completed the task" in consigne:
            return (
                "Plan d'intégration de Sarah Lefèvre (arrivée le 7 décembre) :\n"
                "- J-10 : poste commandé, compte Entra ID créé (IT).\n"
                "- J-5 : livret d'accueil envoyé, marraine désignée (RH).\n"
                "- J0 : accueil par Thomas Moreau, remise de l'ordinateur, de l'écran et du casque.\n"
                "- J+7 : point d'étonnement avec les RH.\n"
                "- J+30 : entretien de fin de premier mois."
            )
        # Plan initial (ou mise à jour du plan)
        return (
            "- analyste_rh : vérifier la fiche et la politique d'onboarding\n"
            "- responsable_it : préparer le matériel et les accès\n"
            "- redacteur : rédiger le plan d'intégration final"
        )


class DemoChatClient(
    FunctionInvocationLayer,
    ChatMiddlewareLayer,
    ChatTelemetryLayer,
    _DemoChatClientRaw,
):
    """Client démo complet : exécution des outils, middleware et télémétrie inclus."""
