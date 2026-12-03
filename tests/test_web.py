"""Tests for the local web page, in demo mode (no key, no network)."""

import os

import pytest
from fastapi.testclient import TestClient

os.environ["DEMO_DELAY"] = "0"

from orchestration_lab.patterns import PATTERNS
from orchestration_lab.web import app

client = TestClient(app)
# The WebSocket only accepts the lab's own page (the test client says "testserver" otherwise).
LOCAL = {"host": "127.0.0.1:8000", "origin": "http://127.0.0.1:8000"}


def run_over_websocket(pattern, lang="en", replies=()):
    """Runs a pattern the way the page does, and returns every event received."""
    replies = list(replies)
    events = []
    with client.websocket_connect("/ws", headers=LOCAL) as ws:
        ws.send_json({"type": "run", "pattern": pattern, "provider": "demo", "lang": lang, "delay": 0})
        while True:
            ev = ws.receive_json()
            events.append(ev)
            if ev["type"] == "waiting":
                ws.send_json({"type": "reply", "text": replies.pop(0) if replies else ""})
            if ev["type"] == "done":
                return events


def test_the_page_loads():
    r = client.get("/")
    assert r.status_code == 200
    assert "orchestration" in r.text


def test_configuration_exposes_both_languages_and_the_code():
    config = client.get("/api/config").json()
    assert config["languages"] == ["fr", "en"]
    assert [p["key"] for p in config["patterns"]] == list(PATTERNS)
    group_chat = next(p for p in config["patterns"] if p["key"] == "group-chat")
    assert set(group_chat["task"]) == {"fr", "en"}
    assert "def is_approved" in group_chat["code"] and "GroupChatBuilder" in group_chat["code"]


@pytest.mark.parametrize("lang", ["fr", "en"])
@pytest.mark.parametrize("pattern", list(PATTERNS))
def test_every_pattern_runs_over_websocket(pattern, lang):
    events = run_over_websocket(pattern, lang)
    assert events[0]["type"] == "start"
    assert events[-1]["type"] == "done" and events[-1]["result"]
    assert not [e for e in events if e["type"] == "error"]


def test_the_run_language_is_respected():
    fr = run_over_websocket("group-chat", "fr")[-1]["result"]
    en = run_over_websocket("group-chat", "en")[-1]["result"]
    assert fr.startswith("Offre") and en.startswith("Ad")


def test_handoff_dialogue_in_the_page():
    events = run_over_websocket("handoff", "en", ["And how many RTT days do I have left?"])
    assert [e for e in events if e["type"] == "handoff"] == [
        {"type": "handoff", "source": "reception", "target": "leave"}
    ]
    assert sum(e["type"] == "waiting" for e in events) == 2  # after each specialist answer
    assert events[-1]["speakers"].count("leave") == 2


def test_a_configuration_error_is_shown_cleanly():
    with client.websocket_connect("/ws", headers=LOCAL) as ws:
        ws.send_json({"type": "run", "pattern": "unknown", "provider": "demo"})
        assert ws.receive_json()["type"] == "error"
        assert ws.receive_json()["type"] == "done"


@pytest.mark.parametrize(
    "headers",
    [
        {"host": "127.0.0.1:8000", "origin": "https://evil.example"},  # another website open in the same browser
        {"host": "127.0.0.1:8000", "origin": "http://127.0.0.1:9999"},  # another local server
        {"host": "evil.example:8000", "origin": "http://evil.example:8000"},  # DNS rebinding
    ],
)
def test_websocket_refuses_other_origins(headers):
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect), client.websocket_connect("/ws", headers=headers) as ws:
        ws.receive_json()


def test_websocket_accepts_the_page_itself():
    with client.websocket_connect("/ws", headers=LOCAL) as ws:
        ws.send_json({"type": "run", "pattern": "unknown", "provider": "demo"})
        assert ws.receive_json()["type"] == "error"
