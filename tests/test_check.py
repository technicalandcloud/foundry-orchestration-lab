"""Tests for the end-to-end check command (python -m orchestration_lab --check)."""

import os

import pytest

os.environ["DEMO_DELAY"] = "0"

from orchestration_lab import check
from orchestration_lab.display import Display
from orchestration_lab.i18n import set_language


async def test_demo_passes_every_check_in_both_languages():
    assert await check.run_checks("demo", list(check.PATTERNS), ["fr", "en"]) == 0


def test_unconfigured_providers_are_skipped(monkeypatch):
    set_language("en")
    monkeypatch.setattr(check, "load_env", lambda: None)
    monkeypatch.delenv("FOUNDRY_PROJECT_ENDPOINT", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    assert "azd up" in check.provider_ready("foundry")
    assert "GOOGLE_API_KEY" in check.provider_ready("gemini")
    assert check.provider_ready("demo") is None


@pytest.mark.parametrize(
    ("message", "expected"),
    [
        ("ChatClientException: Error code: 401 - Unauthorized", "401"),
        ("Error code: 429 - Too many requests", "429"),
        ("Error code: 404 - unknown_model", "404"),
        ("APIConnectionError: Connection error.", "connect"),
        ("ClientError: 429 RESOURCE_EXHAUSTED", "429"),
    ],
)
def test_errors_are_explained(message, expected):
    set_language("en")
    assert expected in check.explain_error("foundry", message)


def _display(speakers, turns=(), handoffs=(), tools=(), result="The answer is ready for you."):
    d = Display(verbose=False)
    d.speakers, d.turns, d.handoffs, d.tools_called, d.final_result = (
        list(speakers),
        list(turns),
        list(handoffs),
        list(tools),
        result,
    )
    return d


def test_group_chat_without_approval_fails():
    set_language("en")
    r = check.Result("x", "en", "group-chat")
    turns = [("job_ad_writer", ["Ad"]), ("inclusion_reviewer", ["NEEDS WORK: fix it"])] * 3
    check.check_run("group-chat", _display([a for a, _ in turns], turns), [], r)
    assert r.status == check.FAIL


def test_wrong_handoff_fails_and_missing_request_warns():
    set_language("en")
    wrong = check.Result("x", "en", "handoff")
    check.check_run("handoff", _display(["payroll"], handoffs=[("reception", "payroll")]), [], wrong)
    assert wrong.status == check.FAIL
    lazy = check.Result("x", "en", "handoff")
    check.check_run("handoff", _display(["leave"], handoffs=[("reception", "leave")]), [], lazy)
    assert lazy.status == check.WARN


def test_answer_in_the_wrong_language_warns():
    set_language("fr")
    r = check.Result("x", "fr", "concurrent")
    d = _display(
        ["legal_advisor", "team_manager", "wellbeing_advisor"], result="The request is fine and you can accept it."
    )
    check.check_run("concurrent", d, [], r)
    assert r.status == check.WARN


def test_magentic_hitting_the_round_limit_fails():
    set_language("fr")
    r = check.Result("x", "fr", "magentic")
    d = _display(
        ["hr_analyst", "it_manager", "writer", "magentic_manager"],
        result="Workflow terminated due to reaching maximum round count.",
    )
    check.check_run("magentic", d, [], r)
    assert r.status == check.FAIL and "limite" in r.notes[0]


def test_gemini_overload_is_explained():
    set_language("fr")
    message = "ChatClientException: 503 Service Unavailable. This model is currently experiencing high demand."
    assert "saturé" in check.explain_error("gemini", message)
