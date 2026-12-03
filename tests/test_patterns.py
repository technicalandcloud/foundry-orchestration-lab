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


def test_balance_follows_submitted_requests(lang):
    tools.reset_requests()
    tools.submit_leave_request.func("E1002", "2027-02-15", 3)
    result = tools.submit_leave_request.func("E1002", "2027-02-18", 1, "rtt")
    balance = tools.get_leave_balance.func("E1002")
    expected = {"fr": "1 jour de congés payés et 0 jour de RTT", "en": "1 day of paid leave and 0 days of RTT"}[lang]
    assert expected in result
    assert expected in balance
    assert tools.submit_leave_request.func("E1002", "2027-03-01", 1, "rtt").startswith(
        {"fr": "Refusé", "en": "Rejected"}[lang]
    )
    tools.reset_requests()
    assert "4" in tools.get_leave_balance.func("E1002")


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


def test_gemini_client_ignores_the_handoff_only_option(monkeypatch):
    """HandoffBuilder sets allow_multiple_tool_calls: the Gemini request must still build."""
    from agent_framework import Message

    from orchestration_lab.config import DEFAULT_GEMINI_MODEL, get_provider

    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    monkeypatch.delenv("GOOGLE_MODEL", raising=False)
    client = get_provider("gemini").client("reception")
    model, _contents, config = client._prepare_request(
        [Message(role="user", contents=["hi"])],
        {"allow_multiple_tool_calls": False, "instructions": "Be brief."},
    )
    assert model == DEFAULT_GEMINI_MODEL
    assert "allow_multiple_tool_calls" not in str(config)


def test_gemini_without_key_explains_what_to_do(monkeypatch):
    from orchestration_lab.config import get_provider

    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setattr("orchestration_lab.config.load_env", lambda: None)
    set_language("en")
    with pytest.raises(SystemExit, match="aistudio.google.com/apikey"):
        get_provider("gemini").client("writer")


def test_gemini_client_retries_quota_errors(monkeypatch):
    """The free quota is per minute: 429 errors are retried instead of failing the run."""
    from orchestration_lab.config import get_provider

    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    client = get_provider("gemini").client("writer")
    retry = client._genai_client._api_client._http_options.retry_options
    assert retry.attempts > 1 and 429 in retry.http_status_codes


def test_gemini_request_never_ends_with_a_model_turn(monkeypatch):
    """Gemini rejects "requests ending with a model turn": the next agent must get a user turn."""
    from agent_framework import Message

    from orchestration_lab.config import get_provider

    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    set_language("fr")
    client = get_provider("gemini").client("writer")
    _model, contents, _config = client._prepare_request(
        [
            Message(role="user", contents=["Prépare l'e-mail de bienvenue."]),
            Message(role="assistant", contents=["Faits : Sarah arrive le 7 décembre."], author_name="hr_analyst"),
        ],
        {},
    )
    assert contents[-1].role == "user"
    assert "À toi" in contents[-1].parts[0].text


def test_gemini_tool_call_never_follows_another_model_turn(monkeypatch):
    """Gemini: "function call turn comes immediately after a user turn or a function response"."""
    from agent_framework import Content, Message

    from orchestration_lab.config import get_provider

    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    client = get_provider("gemini").client("hr_analyst")
    _model, contents, _config = client._prepare_request(
        [
            Message(role="user", contents=["Plan d'intégration de Sarah."]),
            Message(role="assistant", contents=["Récupère sa fiche."], author_name="magentic_manager"),
            Message(
                role="assistant",
                contents=[Content.from_function_call(call_id="c1", name="get_employee_record", arguments={})],
                author_name="hr_analyst",
            ),
            Message(role="tool", contents=[Content.from_function_result(call_id="c1", result="Sarah Lefèvre (E1003)")]),
        ],
        {},
    )
    import itertools

    for previous, current in itertools.pairwise(contents):
        if current.role == "model" and any(p.function_call for p in current.parts):
            assert previous.role == "user", "a tool call must follow a user or function response turn"
    assert contents[-1].role == "user"


def test_gemini_request_never_starts_with_a_model_turn(monkeypatch):
    """In Magentic an agent can receive a history that starts with its own tool call."""
    from agent_framework import Content, Message

    from orchestration_lab.config import get_provider

    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")
    client = get_provider("gemini").client("hr_analyst")
    _model, contents, _config = client._prepare_request(
        [
            Message(
                role="assistant",
                contents=[Content.from_function_call(call_id="c1", name="get_employee_record", arguments={})],
                author_name="hr_analyst",
            ),
            Message(role="tool", contents=[Content.from_function_result(call_id="c1", result="Sarah Lefèvre (E1003)")]),
        ],
        {},
    )
    assert contents[0].role == "user"
    assert contents[1].parts[0].function_call is not None
