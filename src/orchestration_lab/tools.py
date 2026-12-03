"""HR business tools for the scenario.

These are real Python functions reading the local data in ``scenario/``. No fake
web calls: whatever the agent answers can be checked.

Tool names and descriptions are in English (the model reads them in either
language); the results they return follow the current language.
"""

from __future__ import annotations

import json
import re
import unicodedata
from contextvars import ContextVar
from datetime import date, datetime
from functools import cache
from pathlib import Path
from typing import Annotated

from agent_framework import tool
from pydantic import Field

from .i18n import get_language, t, tr
from .scenario_dates import ARRIVAL

SCENARIO_DIR = Path(__file__).parent / "scenario"

# Policy topics. French aliases are accepted, since a French-speaking model may use them.
TOPICS = ("leave", "rtt", "remote_work", "payroll", "onboarding", "equipment")
TOPIC_ALIASES = {
    "conges": "leave",
    "conge": "leave",
    "vacation": "leave",
    "holiday": "leave",
    "teletravail": "remote_work",
    "remote": "remote_work",
    "paie": "payroll",
    "salaire": "payroll",
    "salary": "payroll",
    "materiel": "equipment",
    "hardware": "equipment",
    "integration": "onboarding",
}

# Leave requests submitted during the run (kept in memory). A context variable, like the
# language: two runs at the same time (two tabs of the web page) each have their own list.
_submitted: ContextVar[list[dict] | None] = ContextVar("submitted_requests", default=None)


def submitted_requests() -> list[dict]:
    """This run's requests (created on first use)."""
    requests = _submitted.get()
    if requests is None:
        requests = []
        _submitted.set(requests)
    return requests


@cache
def _employees() -> dict[str, dict]:
    data = json.loads((SCENARIO_DIR / "employees.json").read_text(encoding="utf-8"))
    for e in data["employees"]:
        # The new joiner's start date is relative to today (see scenario_dates.py).
        if e["start_date"] == "scenario:arrival":
            e["start_date"] = ARRIVAL.isoformat()
    return {e["id"]: e for e in data["employees"]}


@cache
def _policies(lang: str) -> dict[str, str]:
    text = (SCENARIO_DIR / f"policies.{lang}.md").read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    for block in re.split(r"^## ", text, flags=re.MULTILINE)[1:]:
        title, _, body = block.partition("\n")
        sections[title.strip()] = body.strip()
    return sections


def _normalize(text: str) -> str:
    """Lower case, no accents, spaces and dashes as underscores."""
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[\s\-]+", "_", text.strip().lower())


def _days(n: int) -> str:
    return tr(f"{n} jour" if n <= 1 else f"{n} jours", f"{n} day" if n == 1 else f"{n} days")


def _find_employee(identifier: str) -> dict | str:
    """The employee, or a message explaining why there is none (shown to the model).

    By ID, or by name: every word given must be a whole word of the name ("Julien",
    "lefevre", "Sarah Lefèvre"). Never the first approximate match: a model that
    passes "a" or an empty string must not silently get somebody else's record.
    """
    identifier = identifier.strip()
    if identifier.upper() in _employees():
        return _employees()[identifier.upper()]
    wanted = _normalize(identifier).split("_")
    matches = [e for e in _employees().values() if identifier and set(wanted) <= set(_normalize(e["name"]).split("_"))]
    if len(matches) == 1:
        return matches[0]
    if matches:
        names = ", ".join(f"{e['name']} ({e['id']})" for e in matches)
        return tr(
            f"Plusieurs employés correspondent à « {identifier} » : {names}. Précisez l'identifiant.",
            f"Several employees match '{identifier}': {names}. Give the ID.",
        )
    return tr(f"Aucun employé trouvé pour « {identifier} ».", f"No employee found for '{identifier}'.")


@tool
def get_policy(
    topic: Annotated[
        str,
        Field(description="Topic: leave, rtt, remote_work, payroll, onboarding or equipment"),
    ],
) -> str:
    """Returns Néolia's official HR policy on a topic."""
    sections = _policies(get_language())
    key = _normalize(topic)
    key = TOPIC_ALIASES.get(key, key)
    if key in sections:
        return sections[key]
    return tr(
        f"Thème inconnu « {topic} ». Thèmes disponibles : {', '.join(sections)}.",
        f"Unknown topic '{topic}'. Available topics: {', '.join(sections)}.",
    )


@tool
def get_employee_record(
    employee: Annotated[str, Field(description="Employee ID (e.g. E1001) or name")],
) -> str:
    """Returns an employee's HR record: job, department, manager, start date, current remote days per week."""
    e = _find_employee(employee)
    if isinstance(e, str):
        return e
    manager = _employees().get(e["manager"] or "", {}).get("name", tr("aucun", "none"))
    status = t(e["status"]) if e.get("status") else None
    remote = e.get("remote_days_per_week", 0)
    return tr(
        f"{e['name']} ({e['id']}), {t(e['job'])}, service {t(e['department'])}. "
        f"Manager : {manager}. Entrée : {e['start_date']}. "
        f"Télétravail actuel : {_days(remote)} par semaine." + (f" Statut : {status}." if status else ""),
        f"{e['name']} ({e['id']}), {t(e['job'])}, {t(e['department'])} department. "
        f"Manager: {manager}. Start date: {e['start_date']}. "
        f"Current remote work: {_days(remote)} per week." + (f" Status: {status}." if status else ""),
    )


LEAVE_TYPES = ("paid_leave", "rtt")


def reset_requests() -> None:
    """Starts a new list of requests, so each run starts from the scenario balances.

    A new list, not ``clear()``: clearing would also empty the list of a run in progress.
    """
    _submitted.set([])


def _remaining(e: dict) -> dict[str, int]:
    """Scenario balance minus the requests already submitted during this run."""
    left = {"paid_leave": e["paid_leave_days"], "rtt": e["rtt_days"]}
    for r in submitted_requests():
        if r["employee"] == e["id"]:
            left[r["type"]] -= r["days"]
    return left


def _balance_text(e: dict) -> str:
    left = _remaining(e)
    return tr(
        f"{_days(left['paid_leave'])} de congés payés et {_days(left['rtt'])} de RTT",
        f"{_days(left['paid_leave'])} of paid leave and {_days(left['rtt'])} of RTT",
    )


@tool
def get_leave_balance(
    employee: Annotated[str, Field(description="Employee ID (e.g. E1001) or name")],
) -> str:
    """Returns an employee's remaining paid leave and RTT days, after the requests already submitted."""
    e = _find_employee(employee)
    if isinstance(e, str):
        return e
    return tr(f"{e['name']} : {_balance_text(e)} restants.", f"{e['name']}: {_balance_text(e)} left.")


@tool
def submit_leave_request(
    employee: Annotated[str, Field(description="Employee ID or name")],
    start_date: Annotated[str, Field(description="Start date, format YYYY-MM-DD")],
    days: Annotated[int, Field(description="Number of working days requested")],
    leave_type: Annotated[str, Field(description="paid_leave or rtt")] = "paid_leave",
) -> str:
    """Submits a paid leave or RTT request, sends it to the manager and returns the new balance."""
    e = _find_employee(employee)
    if isinstance(e, str):
        return e
    kind = "rtt" if "rtt" in _normalize(leave_type) else "paid_leave"
    label = tr("RTT" if kind == "rtt" else "congés payés", "RTT" if kind == "rtt" else "paid leave")
    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
    except ValueError:
        return tr("Date invalide : utilisez le format AAAA-MM-JJ.", "Invalid date: use the YYYY-MM-DD format.")
    # The tool is the guardrail, not the prompt: a model (or a user in the dialogue) can
    # ask for anything. Negative days would *add* to the balance.
    if days < 1:
        return tr(
            f"Refusé : le nombre de jours doit être au moins 1 (reçu : {days}).",
            f"Rejected: the number of days must be at least 1 (got {days}).",
        )
    if start < date.today():
        return tr(
            f"Refusé : la date de début {start_date} est déjà passée.",
            f"Rejected: the start date {start_date} is in the past.",
        )
    balance = _remaining(e)[kind]
    if days > balance:
        return tr(
            f"Refusé : {days} jours de {label} demandés, mais seulement {balance} jours de solde.",
            f"Rejected: {days} days of {label} requested, but only {balance} days left.",
        )
    warning = ""
    if days > 5 and (start - date.today()).days < 28:
        warning = tr(
            " Attention : plus de 5 jours posés moins de 4 semaines avant, hors politique.",
            " Warning: more than 5 days requested less than 4 weeks ahead, outside policy.",
        )
    requests = submitted_requests()
    number = f"{tr('DC', 'LR')}-{len(requests) + 1:04d}"
    requests.append({"number": number, "employee": e["id"], "type": kind, "start": start_date, "days": days})
    return tr(
        f"Demande {number} enregistrée : {_days(days)} de {label} à partir du {start_date} pour {e['name']}, "
        f"transmise au manager. Nouveau solde : {_balance_text(e)}.{warning}",
        f"Request {number} submitted: {_days(days)} of {label} from {start_date} for {e['name']}, "
        f"sent to the manager. New balance: {_balance_text(e)}.{warning}",
    )


HR_TOOLS = [get_policy, get_employee_record, get_leave_balance, submit_leave_request]
