"""Language selection (French / English).

Everything the lab *shows* exists in both languages: agent instructions, scenario
data, demo answers, console output, web page. The code itself is in English.

The language is chosen, in this order, by:
1. ``--lang`` on the command line, or the FR/EN switch in the web page;
2. the ``LAB_LANG`` environment variable (``fr`` or ``en``, also read from ``.env``);
3. the system locale (``fr_FR`` → French), otherwise English.

The current language is a context variable, so two web runs in different languages
can never mix.
"""

from __future__ import annotations

import locale
import os
from contextvars import ContextVar
from typing import TypeVar

LANGUAGES = ("fr", "en")

T = TypeVar("T")
Localized = dict[str, T]  # {"fr": ..., "en": ...}

_current: ContextVar[str | None] = ContextVar("lab_language", default=None)


def default_language() -> str:
    """LAB_LANG, then the system locale, then English."""
    wanted = (os.getenv("LAB_LANG") or "").strip().lower()[:2]
    if wanted in LANGUAGES:
        return wanted
    candidates = [os.getenv(v, "") for v in ("LC_ALL", "LC_MESSAGES", "LANG")]
    try:
        candidates.append(locale.getlocale()[0] or "")
    except ValueError:  # unusual locale names on some systems
        pass
    return "fr" if any(c.lower().startswith("fr") for c in candidates) else "en"


def get_language() -> str:
    return _current.get() or default_language()


def set_language(lang: str | None) -> str:
    """Sets the language for the current context (and the tasks it starts)."""
    lang = (lang or default_language()).strip().lower()[:2]
    if lang not in LANGUAGES:
        raise SystemExit(f"Unknown language '{lang}'. Choose one of: {', '.join(LANGUAGES)}.")
    _current.set(lang)
    return lang


def t(value: Localized[T] | T) -> T:
    """Returns the current-language version of a ``{"fr": ..., "en": ...}`` dict.

    Anything else is returned unchanged, so ``t()`` is safe on plain values.
    """
    if isinstance(value, dict) and set(value) == set(LANGUAGES):
        return value[get_language()]
    return value  # type: ignore[return-value]


def tr(fr: str, en: str) -> str:
    """Inline shortcut: ``tr("Bonjour", "Hello")``."""
    return fr if get_language() == "fr" else en
