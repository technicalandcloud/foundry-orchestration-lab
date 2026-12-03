"""'Demo' chat client: runs the 5 orchestrations with no model, no key, no cost.

Each agent gets its own instance, tied to a role. The client follows a
predictable script: it calls REAL tools (the framework runs the Python functions
in ``tools.py``), then writes an answer built from their results. The
orchestration itself is exactly the same as with a real model.

Use it to discover the lab, rehearse a video, or run CI.
It is not an LLM: the texts are written in advance, in French and in English.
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

from .i18n import t, tr
from .scenario_dates import ARRIVAL_TEXT, LEAVE_START

# Tool calls each role makes before answering: (tool, arguments).
TOOL_PLANS: dict[str, list[tuple[str, dict[str, Any]]]] = {
    "hr_analyst": [
        ("get_employee_record", {"employee": "Sarah Lefèvre"}),
        ("get_policy", {"topic": "onboarding"}),
    ],
    "legal_advisor": [("get_policy", {"topic": "remote_work"})],
    "team_manager": [("get_employee_record", {"employee": "Camille Martin"})],
    "leave": [
        ("get_leave_balance", {"employee": "Julien Bernard"}),
        ("submit_leave_request", {"employee": "Julien Bernard", "start_date": LEAVE_START.isoformat(), "days": 3}),
    ],
    "it_manager": [("get_policy", {"topic": "equipment"})],
}

# Fixed answers, for roles that do not build their answer from tool results.
TEXTS: dict[str, dict[str, str]] = {
    "writer": {
        "fr": "Objet : Bienvenue chez Néolia, Sarah !\n\n"
        f"Bonjour Sarah,\n\nToute l'équipe Data est ravie de t'accueillir le {ARRIVAL_TEXT['fr']}. "
        "Ton poste de travail et ton compte seront prêts à ton arrivée. Thomas Moreau, "
        "ton manager, t'accueillera à 9 h et te présentera l'équipe. Un parrain t'accompagnera "
        "pendant tes premières semaines.\n\nÀ très vite,\nL'équipe RH",
        "en": "Subject: Welcome to Néolia, Sarah!\n\n"
        f"Hi Sarah,\n\nThe whole Data team is delighted to welcome you on {ARRIVAL_TEXT['en']}. "
        "Your workstation and account will be ready when you arrive. Thomas Moreau, "
        "your manager, will greet you at 9 am and introduce you to the team. A buddy will "
        "support you during your first weeks.\n\nSee you soon,\nThe HR team",
    },
    "compliance_reviewer": {
        "fr": "Version validée.\n\nJ'ai vérifié l'e-mail contre la politique d'onboarding : "
        "commande du poste (J-10), livret et parrain (J-5), accueil manager (J0). "
        "J'ajoute le point d'étonnement RH à J+7, qui manquait.\n\n"
        "Ajout : « Nous ferons un point ensemble à J+7 pour recueillir tes premières impressions. »",
        "en": "Approved version.\n\nI checked the email against the onboarding policy: "
        "workstation order (D-10), booklet and buddy (D-5), manager welcome (D0). "
        "I am adding the HR check-in at D+7, which was missing.\n\n"
        'Added: "We will meet at D+7 to hear your first impressions."',
    },
    "wellbeing_advisor": {
        "fr": "Angle qualité de vie : 3 jours de télétravail réduiraient les trajets de Camille. "
        "Risque : isolement, à compenser par un rituel d'équipe hebdomadaire.",
        "en": "Wellbeing angle: 3 remote days would cut Camille's commute. "
        "Risk: isolation, to offset with a weekly team ritual.",
    },
    "synthesizer": {
        "fr": "Synthèse : la demande de 3 jours dépasse la politique (2 jours maximum). "
        "Recommandation : accepter 2 jours maintenant et réévaluer dans 3 mois.",
        "en": "Synthesis: the 3-day request exceeds the policy (2 days maximum). "
        "Recommendation: accept 2 days now and review in 3 months.",
    },
    "payroll": {
        "fr": "Pour la paie : versement le dernier jour ouvré, bulletin sous 48 h.",
        "en": "Payroll: paid on the last working day, payslip within 48 hours.",
    },
    "it_support": {
        "fr": "Pour le matériel : passez par le portail interne, réponse sous 4 h ouvrées.",
        "en": "For equipment: use the internal portal, answer within 4 working hours.",
    },
}

# First line of the answers built from tool results.
HEADERS: dict[str, dict[str, str]] = {
    "hr_analyst": {"fr": "Analyse du dossier :", "en": "Case analysis:"},
    "legal_advisor": {
        "fr": "Angle politique interne : la demande porte sur 3 jours, la règle en autorise 2.",
        "en": "Internal-policy angle: the request is for 3 days, the rule allows 2.",
    },
    "team_manager": {
        "fr": "Angle équipe : impact sur les rituels à vérifier.",
        "en": "Team angle: impact on team rituals to be checked.",
    },
    "it_manager": {"fr": "Côté IT, voici ce qui est prévu :", "en": "On the IT side, here is the plan:"},
}

ONBOARDING_PLAN = {
    "fr": f"Plan d'intégration — Sarah Lefèvre, data analyst (arrivée le {ARRIVAL_TEXT['fr']})\n"
    "- J-10 : commander l'ordinateur, l'écran et le casque ; créer le compte Entra ID.\n"
    "- J-5 : envoyer le livret d'accueil ; désigner une marraine dans l'équipe Data.\n"
    "- J0 : accueil par Thomas Moreau à 9 h, remise du matériel, présentation à l'équipe.\n"
    "- J+7 : point d'étonnement avec les RH.\n"
    "- J+30 : entretien de fin de premier mois avec le manager.",
    "en": f"Onboarding plan — Sarah Lefèvre, data analyst (joining {ARRIVAL_TEXT['en']})\n"
    "- D-10: order the laptop, monitor and headset; create the Entra ID account.\n"
    "- D-5: send the welcome booklet; assign a buddy in the Data team.\n"
    "- D0: welcome by Thomas Moreau at 9 am, equipment handover, team introduction.\n"
    "- D+7: first-impressions check-in with HR.\n"
    "- D+30: end-of-first-month review with the manager.",
}

MAGENTIC_FINAL = {
    "fr": f"Plan d'intégration de Sarah Lefèvre (arrivée le {ARRIVAL_TEXT['fr']}) :\n"
    "- J-10 : poste commandé, compte Entra ID créé (IT).\n"
    "- J-5 : livret d'accueil envoyé, marraine désignée (RH).\n"
    "- J0 : accueil par Thomas Moreau, remise de l'ordinateur, de l'écran et du casque.\n"
    "- J+7 : point d'étonnement avec les RH.\n"
    "- J+30 : entretien de fin de premier mois.",
    "en": f"Onboarding plan for Sarah Lefèvre (joining {ARRIVAL_TEXT['en']}):\n"
    "- D-10: workstation ordered, Entra ID account created (IT).\n"
    "- D-5: welcome booklet sent, buddy assigned (HR).\n"
    "- D0: welcome by Thomas Moreau, laptop, monitor and headset handed over.\n"
    "- D+7: first-impressions check-in with HR.\n"
    "- D+30: end-of-first-month review.",
}


def _text(message: Message) -> str:
    return message.text or ""


def _tool_results(messages: Sequence[Message]) -> list[str]:
    results: list[str] = []
    for m in messages:
        for c in m.contents or []:
            if c.type == "function_result":
                results.append(str(c.result))
    return results


def _call(name: str, args: dict[str, Any]) -> Content:
    return Content.from_function_call(call_id=f"call_{uuid.uuid4().hex[:8]}", name=name, arguments=args)


class _DemoChatClientRaw(BaseChatClient):
    OTEL_PROVIDER_NAME = "demo"

    def __init__(self, role: str, delay: float | None = None, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.role = role
        self.delay = float(os.getenv("DEMO_DELAY", "0.4")) if delay is None else delay
        self._turns = 0  # per-role counter (group chat, Magentic, handoff follow-ups)
        self._calls_this_turn = 0  # tools already called during the current turn

    # ------------------------------------------------------------------ API
    def _inner_get_response(
        self,
        *,
        messages: Sequence[Message],
        stream: bool,
        options: Mapping[str, Any],
        **kwargs: Any,
    ) -> Any:
        async def _response() -> ChatResponse:
            await self._validate_options(options)
            if self.delay:
                await asyncio.sleep(self.delay)
            contents = self._answer(list(messages), options)
            return ChatResponse(
                messages=[Message(role="assistant", contents=contents)],
                response_id=f"demo-{uuid.uuid4().hex[:8]}",
                model="demo",
            )

        if not stream:
            return _response()

        async def _stream() -> AsyncIterable[ChatResponseUpdate]:
            response = await _response()
            yield ChatResponseUpdate(role="assistant", contents=list(response.messages[0].contents))

        return self._build_response_stream(_stream(), response_format=options.get("response_format"))

    # -------------------------------------------------------------- script
    def _answer(self, messages: list[Message], options: Mapping[str, Any]) -> list[Content]:
        last = _text(messages[-1]) if messages else ""
        tool_names = {getattr(x, "name", "") for x in options.get("tools") or []}

        if self.role == "magentic_manager":
            return [Content.from_text(self._magentic(last))]
        if self.role == "reception":
            return [self._reception(messages, tool_names)]
        if self.role == "job_ad_writer":
            return [Content.from_text(self._job_ad_writer())]
        if self.role == "inclusion_reviewer":
            return [Content.from_text(self._inclusion_reviewer())]

        # Roles with tools: call the next planned tool, then answer.
        # The framework's tool loop calls the client again after each result:
        # we play the planned tools one by one, then answer with text.
        plan = TOOL_PLANS.get(self.role, [])
        if self.role == "leave" and self._turns:
            plan = plan[:1]  # follow-up question: check the balance, no new request
        if self._calls_this_turn < len(plan):
            name, args = plan[self._calls_this_turn]
            self._calls_this_turn += 1
            return [_call(name, args)]

        self._turns += 1
        self._calls_this_turn = 0
        return [Content.from_text(self._final_text(messages))]

    def _final_text(self, messages: list[Message]) -> str:
        last = _text(messages[-1]).lower()
        if self.role == "writer" and ("onboarding plan" in last or "plan d'intégration" in last):
            return t(ONBOARDING_PLAN)
        if self.role in TEXTS:
            return t(TEXTS[self.role])
        tool_count = 1 if (self.role == "leave" and self._turns > 1) else len(TOOL_PLANS.get(self.role, []))
        results = _tool_results(messages)[-tool_count or None :]
        if self.role == "leave":
            header = (
                tr("C'est fait.", "Done.")
                if self._turns <= 1
                else tr("Voici votre solde à jour :", "Here is your current balance:")
            )
        else:
            header = t(HEADERS.get(self.role, {"fr": "Réponse :", "en": "Answer:"}))
        lines = [header]
        for r in results:
            lines += [x if x.startswith("- ") else f"- {x}" for x in r.splitlines() if x.strip()]
        return "\n".join(lines)

    # Group chat: the writer improves the ad on every round.
    def _job_ad_writer(self) -> str:
        self._turns += 1
        if self._turns == 1:
            return tr(
                "Offre v1 — Data analyst H/F\nRejoins une équipe jeune et dynamique ! "
                "Tu es un ninja de la data, disponible 24/7, avec 10 ans d'expérience.",
                "Ad v1 — Data analyst\nJoin a young and dynamic team! "
                "You're a data ninja, available 24/7, with 10 years of experience.",
            )
        return tr(
            f"Offre v{self._turns} — Data analyst (F/H)\nRejoignez l'équipe Data de Néolia. "
            "Vous transformez les données en décisions, avec 3 ans d'expérience ou un parcours équivalent. "
            "Télétravail jusqu'à 2 jours par semaine, horaires respectueux de l'équilibre de vie.",
            f"Ad v{self._turns} — Data analyst\nJoin Néolia's Data team. "
            "You turn data into decisions, with 3 years of experience or an equivalent background. "
            "Up to 2 remote days per week, working hours that respect work-life balance.",
        )

    def _inclusion_reviewer(self) -> str:
        self._turns += 1
        if self._turns == 1:
            return tr(
                "À REVOIR : « jeune et dynamique » et « ninja » excluent des candidats, "
                "« 24/7 » contredit nos engagements, et 10 ans d'expérience est disproportionné.",
                "NEEDS WORK: 'young and dynamic' and 'ninja' exclude candidates, "
                "'24/7' contradicts our commitments, and 10 years of experience is excessive.",
            )
        return tr(
            "APPROUVÉ : le texte est inclusif, précis et conforme à la politique de télétravail.",
            "APPROVED: the text is inclusive, precise and consistent with the remote-work policy.",
        )

    # Handoff: the front desk routes to the right specialist.
    def _reception(self, messages: list[Message], tool_names: set[str]) -> Content:
        request = " ".join(_text(m) for m in messages if m.role == "user").lower()
        if any(
            w in request for w in ("congé", "conge", "vacances", "poser", "leave", "holiday", "day off", "days off")
        ):
            target = "leave"
        elif any(w in request for w in ("paie", "salaire", "bulletin", "payroll", "salary", "payslip")):
            target = "payroll"
        else:
            target = "it_support"
        tool_name = f"handoff_to_{target}"
        if tool_name in tool_names:
            return _call(tool_name, {})
        return Content.from_text(
            tr(
                "Je n'ai pas trouvé le bon interlocuteur, je transmets à un humain.",
                "I couldn't find the right desk, I'm passing this to a human.",
            )
        )

    # Magentic: the manager plans, then keeps its progress ledger (JSON).
    # The framework's manager prompts are in English: we recognise them by their wording.
    def _magentic(self, prompt: str) -> str:
        if "Below I will present you a request" in prompt or "pre-survey" in prompt:
            return tr(
                f"1. FAITS DONNÉS : Sarah Lefèvre arrive le {ARRIVAL_TEXT['fr']} comme data analyst.\n"
                "2. FAITS À VÉRIFIER : sa fiche, la politique d'onboarding, le matériel prévu.\n"
                "3. FAITS À DÉDUIRE : le planning J-10 à J+30.\n"
                "4. SUPPOSITIONS : aucune.",
                f"1. GIVEN FACTS: Sarah Lefèvre joins on {ARRIVAL_TEXT['en']} as a data analyst.\n"
                "2. FACTS TO LOOK UP: her record, the onboarding policy, the planned equipment.\n"
                "3. FACTS TO DERIVE: the D-10 to D+30 schedule.\n"
                "4. EDUCATED GUESSES: none.",
            )
        if "DO NOT OUTPUT ANYTHING OTHER THAN JSON" in prompt:
            self._turns += 1
            steps = [
                (
                    "hr_analyst",
                    tr(
                        "Récupère la fiche de Sarah Lefèvre et la politique d'onboarding.",
                        "Get Sarah Lefèvre's record and the onboarding policy.",
                    ),
                ),
                (
                    "it_manager",
                    tr(
                        "Liste le matériel et les accès à préparer pour Sarah.",
                        "List the equipment and access to prepare for Sarah.",
                    ),
                ),
                (
                    "writer",
                    tr(
                        "Rédige le plan d'intégration final à partir des éléments réunis.",
                        "Write the final onboarding plan from the facts gathered.",
                    ),
                ),
            ]
            done = self._turns > len(steps)
            next_speaker, instruction = steps[min(self._turns, len(steps)) - 1]
            return json.dumps(
                {
                    "is_request_satisfied": {
                        "reason": tr("Tous les éléments sont réunis.", "Everything is gathered.")
                        if done
                        else tr("Il manque des éléments.", "Some facts are still missing."),
                        "answer": done,
                    },
                    "is_in_loop": {
                        "reason": tr("Chaque étape apporte du nouveau.", "Each step adds something new."),
                        "answer": False,
                    },
                    "is_progress_being_made": {
                        "reason": tr("Le plan avance.", "The plan is moving forward."),
                        "answer": True,
                    },
                    "next_speaker": {
                        "reason": tr("Étape suivante du plan.", "Next step of the plan."),
                        "answer": next_speaker,
                    },
                    "instruction_or_question": {
                        "reason": tr("Consigne précise.", "Precise instruction."),
                        "answer": instruction,
                    },
                },
                ensure_ascii=False,
            )
        if "We have completed the task" in prompt or "Nous avons terminé la tâche" in prompt:
            return t(MAGENTIC_FINAL)
        # Initial plan (or plan update)
        return tr(
            "- hr_analyst : vérifier la fiche et la politique d'onboarding\n"
            "- it_manager : préparer le matériel et les accès\n"
            "- writer : rédiger le plan d'intégration final",
            "- hr_analyst: check the record and the onboarding policy\n"
            "- it_manager: prepare equipment and access\n"
            "- writer: write the final onboarding plan",
        )


class DemoChatClient(
    FunctionInvocationLayer,
    ChatMiddlewareLayer,
    ChatTelemetryLayer,
    _DemoChatClientRaw,
):
    """Complete demo client: tool execution, middleware and telemetry included."""
