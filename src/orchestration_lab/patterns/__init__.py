"""Les 5 patterns d'orchestration, du plus prévisible au plus autonome."""

from . import p1_sequentiel, p2_concurrent, p3_group_chat, p4_handoff, p5_magentic

PATTERNS = {
    "sequentiel": p1_sequentiel,
    "concurrent": p2_concurrent,
    "group-chat": p3_group_chat,
    "handoff": p4_handoff,
    "magentic": p5_magentic,
}
