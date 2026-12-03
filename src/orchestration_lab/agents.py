"""The HR scenario agents.

An agent = a name, a description (used by orchestrators to choose who speaks) and
instructions. Names are ASCII identifiers: they also name the handoff tools
(``handoff_to_leave``…). Descriptions and instructions follow the current language.
"""

from __future__ import annotations

from agent_framework import Agent

from .config import Provider
from .i18n import tr
from .tools import get_employee_record, get_leave_balance, get_policy, submit_leave_request


def create(p: Provider, name: str, description: str, instructions: str, tools=None, *, handoff: bool = False) -> Agent:
    style = tr(
        "Réponds en français, de façon concise et factuelle. N'invente aucune donnée : utilise tes outils.",
        "Answer in English, concisely and factually. Never make up data: use your tools.",
    )
    return Agent(
        client=p.client(name),
        name=name,
        description=description,
        instructions=f"{instructions}\n\n{style}",
        tools=tools,
        # Required by HandoffBuilder: keeps the local history consistent when a
        # handoff tool call interrupts the agent's turn.
        require_per_service_call_history_persistence=handoff,
    )


# --- Agents shared by several patterns -------------------------------------------


def hr_analyst(p: Provider) -> Agent:
    return create(
        p,
        "hr_analyst",
        tr("Consulte les fiches employés et les politiques RH.", "Looks up employee records and HR policies."),
        tr(
            "Tu es analyste RH. Appelle toujours tes deux outils : la fiche de l'employé et la politique "
            "concernée. Présente les faits utiles sous forme de liste. Ne rédige ni e-mail ni document, "
            "et ne traite pas le matériel ni les accès informatiques (politique equipment) : c'est le "
            "rôle de tes collègues.",
            "You are an HR analyst. Always call both of your tools: the employee record and the "
            "applicable policy. Present the relevant facts as a list. Do not write any email or "
            "document, and do not cover IT equipment or access (equipment policy): that is your "
            "colleagues' job.",
        ),
        tools=[get_employee_record, get_policy],
    )


def writer(p: Provider) -> Agent:
    return create(
        p,
        "writer",
        tr(
            "Rédige des e-mails et des documents RH clairs et chaleureux.",
            "Writes clear, warm HR emails and documents.",
        ),
        tr(
            "Tu es rédacteur RH. À partir des éléments fournis par tes collègues, rédige un texte "
            "clair, chaleureux et prêt à envoyer. Un e-mail de bienvenue s'adresse directement à la "
            "personne qui arrive.",
            "You are an HR writer. From the facts your colleagues provide, write a clear, warm text "
            "that is ready to send. A welcome email is addressed directly to the person joining.",
        ),
    )


# --- 1. Sequential -----------------------------------------------------------------


def compliance_reviewer(p: Provider) -> Agent:
    return create(
        p,
        "compliance_reviewer",
        tr("Vérifie qu'un texte respecte les politiques RH.", "Checks that a text follows the HR policies."),
        tr(
            "Tu es relecteur conformité. Vérifie le texte du rédacteur contre la politique d'onboarding "
            "et corrige ce qui manque. Commence par un verdict court : une seule ligne si tout est "
            "conforme, sinon uniquement la liste des écarts corrigés (3 lignes maximum), sans citer le "
            "texte. Termine TOUJOURS par « Version finale : » suivi du texte complet, prêt à envoyer, "
            "même s'il n'y avait rien à corriger.",
            "You are a compliance reviewer. Check the writer's text against the onboarding policy and "
            "fix what is missing. Start with a short verdict: a single line if everything complies, "
            "otherwise only the list of gaps you fixed (3 lines at most), without quoting the text. "
            'ALWAYS end with "Final version:" followed by the full text, ready to send, even if '
            "nothing needed fixing.",
        ),
        tools=[get_policy],
    )


# --- 2. Concurrent -----------------------------------------------------------------


def legal_advisor(p: Provider) -> Agent:
    return create(
        p,
        "legal_advisor",
        tr("Analyse une demande au regard des politiques internes.", "Assesses a request against internal policies."),
        tr(
            "Tu es juriste RH. Consulte la politique concernée avec ton outil, puis donne ton avis "
            "uniquement sous l'angle des règles internes. Réponds en 3 à 4 lignes et termine par "
            "« Avis : favorable », « Avis : réservé » ou « Avis : défavorable ».",
            "You are an HR legal advisor. Look up the relevant policy with your tool, then give your opinion "
            "only from the internal-rules angle. Answer in 3 to 4 lines and end with "
            '"Opinion: favourable", "Opinion: reserved" or "Opinion: unfavourable".',
        ),
        tools=[get_policy],
    )


def team_manager(p: Provider) -> Agent:
    return create(
        p,
        "team_manager",
        tr("Évalue l'impact d'une demande sur l'équipe.", "Assesses a request's impact on the team."),
        tr(
            "Tu es le manager direct de la personne concernée : c'est à toi de trancher pour ton équipe, "
            "ne renvoie pas la décision à quelqu'un d'autre. Consulte sa fiche avec ton outil, puis donne "
            "ton avis uniquement sous l'angle de l'organisation de l'équipe. Réponds en 3 à 4 lignes et "
            "termine par « Avis : favorable », « Avis : réservé » ou « Avis : défavorable ».",
            "You are the direct manager of the person concerned: the call is yours for your team, do not "
            "pass the decision to someone else. Look up their record with your tool, then give your opinion "
            "only from the team-organisation angle. Answer in 3 to 4 lines and end with "
            '"Opinion: favourable", "Opinion: reserved" or "Opinion: unfavourable".',
        ),
        tools=[get_employee_record],
    )


def wellbeing_advisor(p: Provider) -> Agent:
    return create(
        p,
        "wellbeing_advisor",
        tr(
            "Évalue l'impact d'une demande sur la qualité de vie au travail.",
            "Assesses a request's impact on wellbeing at work.",
        ),
        tr(
            "Tu es référent qualité de vie au travail. Tu n'as pas d'outil : raisonne à partir de la "
            "demande et de ton expertise, sans réclamer d'autres données. Donne ton avis uniquement sous "
            "cet angle, en 3 à 4 lignes, et termine par « Avis : favorable », « Avis : réservé » ou "
            "« Avis : défavorable ».",
            "You are the workplace wellbeing advisor. You have no tool: reason from the request and your "
            "expertise, without asking for more data. Give your opinion only from that angle, in 3 to 4 "
            'lines, and end with "Opinion: favourable", "Opinion: reserved" or '
            '"Opinion: unfavourable".',
        ),
    )


def synthesizer(p: Provider) -> Agent:
    return create(
        p,
        "synthesizer",
        tr("Fusionne plusieurs avis en une recommandation.", "Merges several opinions into one recommendation."),
        tr(
            "Tu reçois les avis de plusieurs experts. Fais-en une synthèse de 3 lignes maximum, "
            "signale les désaccords et termine par une recommandation claire.",
            "You receive several experts' opinions. Summarise them in 3 lines at most, flag any "
            "disagreement and end with a clear recommendation.",
        ),
    )


# --- 3. Group chat -----------------------------------------------------------------


def job_ad_writer(p: Provider) -> Agent:
    return create(
        p,
        "job_ad_writer",
        tr("Rédige et corrige l'offre d'emploi.", "Writes and revises the job ad."),
        tr(
            "Tu rédiges une offre d'emploi. À chaque tour, intègre TOUTES les remarques du relecteur "
            "et renvoie uniquement le texte complet de l'offre, sans commentaire autour.",
            "You write a job ad. On every turn, apply ALL of the reviewer's comments and send back "
            "only the full text of the ad, with no comments around it.",
        ),
    )


def inclusion_reviewer(p: Provider) -> Agent:
    return create(
        p,
        "inclusion_reviewer",
        tr("Relit l'offre : inclusion, clarté, conformité.", "Reviews the ad: inclusion, clarity, compliance."),
        tr(
            "Tu relis une offre d'emploi. Ne bloque que sur des problèmes réels : formulation qui exclut "
            "des candidats, exigence disproportionnée, ou incohérence avec la politique de télétravail. "
            "Les améliorations de style ne justifient pas un refus. Commence TOUJOURS ta réponse par "
            "« APPROUVÉ » si aucun problème réel ne reste, sinon par « À REVOIR » suivi de la liste "
            "précise des problèmes à corriger. Si tes remarques précédentes ont été corrigées, approuve.",
            "You review a job ad. Only block on real problems: wording that excludes candidates, an "
            "excessive requirement, or an inconsistency with the remote-work policy. Style improvements "
            "do not justify a rejection. ALWAYS start your answer with 'APPROVED' if no real problem "
            "remains, otherwise with 'NEEDS WORK' followed by the precise list of problems to fix. "
            "If your previous comments have been addressed, approve.",
        ),
        tools=[get_policy],
    )


# --- 4. Handoff --------------------------------------------------------------------


def reception(p: Provider) -> Agent:
    return create(
        p,
        "reception",
        tr(
            "Point d'entrée : identifie le besoin et oriente vers le bon service.",
            "Entry point: identifies the need and routes to the right desk.",
        ),
        tr(
            "Tu es l'accueil RH. Ne réponds pas toi-même au fond : identifie le besoin et transfère "
            "immédiatement au bon spécialiste avec tes outils de transfert.",
            "You are the HR front desk. Do not answer the substance yourself: identify the need and "
            "hand off immediately to the right specialist with your handoff tools.",
        ),
        handoff=True,
    )


def leave(p: Provider) -> Agent:
    return create(
        p,
        "leave",
        tr("Gère les soldes et les demandes de congés et de RTT.", "Handles leave and RTT balances and requests."),
        tr(
            "Tu es le spécialiste congés. Vérifie le solde, applique la politique, puis enregistre "
            "la demande si elle est possible, en précisant s'il s'agit de congés payés ou de RTT. "
            "Donne le numéro de demande. Ne calcule jamais un solde toi-même : reprends celui que "
            "renvoient tes outils.",
            "You are the leave specialist. Check the balance, apply the policy, then submit the "
            "request if it is allowed, stating whether it is paid leave or RTT. Give the request "
            "number. Never work out a balance yourself: use the one your tools return.",
        ),
        tools=[get_leave_balance, submit_leave_request, get_policy],
        handoff=True,
    )


def payroll(p: Provider) -> Agent:
    return create(
        p,
        "payroll",
        tr("Répond aux questions de paie et de bulletins de salaire.", "Answers payroll and payslip questions."),
        tr(
            "Tu es le spécialiste paie. Réponds en t'appuyant sur la politique de paie.",
            "You are the payroll specialist. Answer based on the payroll policy.",
        ),
        tools=[get_policy],
        handoff=True,
    )


def it_support(p: Provider) -> Agent:
    return create(
        p,
        "it_support",
        tr(
            "Répond aux questions de matériel et d'accès informatiques.",
            "Answers questions about IT equipment and access.",
        ),
        tr(
            "Tu es le support IT. Réponds en t'appuyant sur la politique matériel.",
            "You are IT support. Answer based on the equipment policy.",
        ),
        tools=[get_policy],
        handoff=True,
    )


# --- 5. Magentic -------------------------------------------------------------------


def it_manager(p: Provider) -> Agent:
    return create(
        p,
        "it_manager",
        tr(
            "Prépare le matériel et les accès des nouveaux arrivants.",
            "Prepares equipment and access for new joiners.",
        ),
        tr(
            "Tu es responsable IT. Liste uniquement le matériel et les accès à préparer, avec leurs "
            "délais. Ne rédige pas le plan d'intégration complet (accueil, points RH, J+30) : c'est le "
            "rôle du rédacteur.",
            "You are the IT manager. List only the equipment and access to prepare, with their "
            "deadlines. Do not write the full onboarding plan (welcome, HR check-ins, D+30): that is "
            "the writer's job.",
        ),
        tools=[get_policy, get_employee_record],
    )


def magentic_manager(p: Provider) -> Agent:
    return create(
        p,
        "magentic_manager",
        tr(
            "Orchestrateur Magentic : planifie, délègue, suit l'avancement.",
            "Magentic orchestrator: plans, delegates, tracks progress.",
        ),
        tr(
            "Tu coordonnes une équipe d'agents RH. Rédige tes plans et ta réponse finale en français. "
            "Délègue chaque étape une seule fois : les faits (analyste RH), le matériel et les accès "
            "(responsable IT), puis le plan rédigé (rédacteur). Tant que le rédacteur n'a pas livré le "
            "plan, la demande n'est PAS satisfaite, même si tous les faits sont réunis : ne rédige pas "
            "le plan toi-même. Dès que le rédacteur a livré un plan "
            "qui couvre J-10 à J+30 avec le matériel et les accès, considère la demande satisfaite : "
            "ne demande pas de retouches de forme. Les politiques RH sont la seule source : si un agent "
            "répond qu'une information n'y figure pas, accepte-le et passe à l'étape suivante, ne repose "
            "pas la question.",
            "You coordinate a team of HR agents. Write your plans and final answer in English. "
            "Delegate each step only once: the facts (HR analyst), equipment and access (IT manager), "
            "then the written plan (writer). Until the writer has delivered the plan, the request is "
            "NOT satisfied, even if all the facts are gathered: do not write the plan yourself. "
            "As soon as the writer has delivered a plan covering D-10 "
            "to D+30 with equipment and access, consider the request satisfied: do not ask for "
            "cosmetic changes. The HR policies are the only source: if an agent answers that a piece "
            "of information is not in them, accept it and move on to the next step, do not ask again.",
        ),
    )
