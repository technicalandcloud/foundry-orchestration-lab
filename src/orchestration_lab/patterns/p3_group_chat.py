"""3. Group chat: a writer and a reviewer iterate until approval.

job_ad_writer ⇄ inclusion_reviewer   (until "APPROVED" / « APPROUVÉ », or 8 rounds)

Every participant sees the whole conversation. An orchestrator picks who speaks
(here, a simple alternation) and when to stop.

The stop criterion is explicit: the reviewer's answer *starts with* the approval
word. This avoids the classic trap of a keyword buried in a refusal
("not ready" contains "ready").
"""

from agent_framework.orchestrations import GroupChatBuilder, GroupChatState

from .. import agents as A

NAME = {"fr": "Group chat", "en": "Group chat"}
DESCRIPTION = {
    "fr": "Maker-checker : rédacteur ⇄ relecteur, jusqu'à « APPROUVÉ » (8 tours maximum).",
    "en": "Maker-checker: writer ⇄ reviewer, until 'APPROVED' (8 rounds maximum).",
}
TASK = {
    "fr": "Rédige l'offre d'emploi du poste de data analyst de l'équipe Data. "
    "Elle doit être inclusive et cohérente avec notre politique de télétravail.",
    "en": "Write the job ad for the data analyst role in the Data team. "
    "It must be inclusive and consistent with our remote-work policy.",
}
MAX_ROUNDS = 8  # 4 writer/reviewer exchanges
RESULT_AGENT = "job_ad_writer"  # the deliverable is the latest version of the ad
APPROVAL_WORDS = ("APPROVED", "APPROUV")  # « APPROUVÉ » in French


def pick_next_speaker(state: GroupChatState) -> str:
    """Alternation: the writer opens, then reviewer, writer, reviewer…"""
    names = list(state.participants)
    return names[state.current_round % len(names)]


def is_approved(conversation) -> bool:
    """Stops as soon as the reviewer explicitly approves."""
    for m in reversed(conversation):
        if m.author_name == "inclusion_reviewer":
            return (m.text or "").strip().upper().startswith(APPROVAL_WORDS)
    return False


def build(p):
    return GroupChatBuilder(
        participants=[A.job_ad_writer(p), A.inclusion_reviewer(p)],
        selection_func=pick_next_speaker,
        termination_condition=is_approved,
        max_rounds=MAX_ROUNDS,
        intermediate_output_from="all",
    ).build()
