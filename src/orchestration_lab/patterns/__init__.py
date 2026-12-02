"""The 5 orchestration patterns, from the most predictable to the most autonomous."""

from . import p1_sequential, p2_concurrent, p3_group_chat, p4_handoff, p5_magentic

PATTERNS = {
    "sequential": p1_sequential,
    "concurrent": p2_concurrent,
    "group-chat": p3_group_chat,
    "handoff": p4_handoff,
    "magentic": p5_magentic,
}

# French spellings accepted on the command line.
ALIASES = {"sequentiel": "sequential", "séquentiel": "sequential", "group_chat": "group-chat", "tous": "all"}
