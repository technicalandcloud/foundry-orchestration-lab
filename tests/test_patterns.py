"""End-to-end tests in demo mode: no key, no network, no cost.

They check the orchestration (who speaks, in which order, which tools are
called), not the quality of the texts. Every test runs in French and in English.
"""

import os

import pytest
from agent_framework import Message

os.environ["DEMO_DELAY"] = "0"

from orchestration_lab import tools
from orchestration_lab.config import get_provider
from orchestration_lab.i18n import set_language
from orchestration_lab.patterns import PATTERNS, p3_group_chat
from orchestration_lab.runner import run_pattern


@pytest.fixture(params=["fr", "en"])
def lang(request):
    set_language(request.param)
    return request.param


async def run(key, **kwargs):
    return await run_pattern(PATTERNS[key], get_provider("demo"), verbose=False, **kwargs)


@pytest.mark.parametrize("key", list(PATTERNS))
async def test_every_pattern_produces_a_result(key, lang):
    d = await run(key)
    assert d.final_result, f"{key}: no final result"


async def test_sequential_keeps_the_order(lang):
    d = await run("sequential")
    assert d.speakers == ["hr_analyst", "writer", "compliance_reviewer"]
    assert d.tools_called == ["get_employee_record", "get_policy"]


async def test_concurrent_asks_the_three_experts(lang):
    d = await run("concurrent")
    assert {"legal_advisor", "team_manager", "wellbeing_advisor"} <= set(d.speakers)
    assert d.final_result.startswith({"fr": "Synthèse", "en": "Synthesis"}[lang])


async def test_group_chat_stops_on_approval(lang):
    d = await run("group-chat")
    assert d.speakers == ["job_ad_writer", "inclusion_reviewer"] * 2
    assert d.final_result.startswith({"fr": "Offre v2", "en": "Ad v2"}[lang])


@pytest.mark.parametrize(
    ("text", "approved"),
    [
        ("APPROUVÉ : parfait.", True),
        ("APPROVED: great.", True),
        # The classic trap: a positive keyword in the middle of a refusal.
        ("À REVOIR : ce n'est pas encore ready, pas approuvé.", False),
        ("NEEDS WORK: not approved yet.", False),
    ],
)
def test_group_chat_stop_criterion_is_strict(text, approved):
    msg = Message(role="assistant", contents=[text], author_name="inclusion_reviewer")
    assert p3_group_chat.is_approved([msg]) is approved


async def test_handoff_routes_to_the_right_specialist(lang):
    d = await run("handoff")
    assert d.handoffs == [("reception", "leave")]
    assert d.tools_called == ["get_leave_balance", "submit_leave_request"]


async def test_handoff_dialogue_then_ends(lang):
    follow_up = {
        "fr": "Merci, et combien de RTT me reste-t-il ?",
        "en": "Thanks, and how many RTT days do I have left?",
    }
    d = await run("handoff", user_replies=[follow_up[lang]])
    assert d.speakers.count("leave") == 2


async def test_magentic_delegates_to_the_three_agents(lang):
    d = await run("magentic")
    assert [x for x in d.speakers if x != "magentic_manager"] == ["hr_analyst", "it_manager", "writer"]
    assert {"fr": "J+30", "en": "D+30"}[lang] in d.final_result


def test_tool_rejects_insufficient_balance(lang):
    result = tools.submit_leave_request.func("E1002", "2027-03-01", 10)
    assert result.startswith({"fr": "Refusé", "en": "Rejected"}[lang])


def test_tool_unknown_topic(lang):
    assert {"fr": "Thèmes disponibles", "en": "Available topics"}[lang] in tools.get_policy.func("canteen")


def test_tool_accepts_french_topic_names():
    set_language("en")
    assert "remote" in tools.get_policy.func("télétravail")


def test_streamed_tool_calls_are_shown_once():
    """Foundry streams a call as fragments ("append") then the full call ("replace")."""
    from agent_framework import AgentResponseUpdate, Content, WorkflowEvent

    from orchestration_lab.display import Display

    pieces = [
        Content.from_function_call(call_id="c1", name="get_policy", arguments='{"to', merge_mode="append"),
        Content.from_function_call(call_id="c1", name="get_policy", arguments='pic":"x"}', merge_mode="append"),
        Content.from_function_call(call_id="c1", name="get_policy", arguments='{"topic":"x"}', merge_mode="replace"),
        Content.from_function_call(call_id="c1", name="get_policy", arguments='{"topic":"x"}'),
    ]
    events = []
    d = Display(verbose=False, listener=events.append)
    for piece in pieces:
        update = AgentResponseUpdate(contents=[piece], author_name="hr_analyst")
        d.handle(WorkflowEvent("output", data=update, executor_id="hr_analyst"))
    tools = [e for e in events if e["type"] == "tool"]
    assert len(tools) == 1 and tools[0]["arguments"] == '{"topic":"x"}'
    assert d.tools_called == ["get_policy"]
