"""Scenario dates, computed from today so the lab never goes stale.

Fixed dates age badly: an arrival "on 7 December" is in the past a week later,
and its D-10 step even sooner. Every date of the scenario is therefore relative
to the day the lab runs:

- Sarah Lefèvre joins on a Monday about 3 weeks ahead (so D-10 is still to come);
- Julien Bernard's leave starts on a Monday about 2 months ahead.
"""

from __future__ import annotations

from datetime import date, timedelta

from .i18n import Localized


def _next_monday(d: date) -> date:
    return d + timedelta(days=(7 - d.weekday()) % 7)


ARRIVAL = _next_monday(date.today() + timedelta(days=21))
LEAVE_START = _next_monday(date.today() + timedelta(days=60))

_MONTHS = {
    "fr": [
        "janvier",
        "février",
        "mars",
        "avril",
        "mai",
        "juin",
        "juillet",
        "août",
        "septembre",
        "octobre",
        "novembre",
        "décembre",
    ],
    "en": [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    ],
}


def long_date(d: date) -> Localized[str]:
    """``{"fr": "1er mars 2027", "en": "1 March 2027"}``."""
    day_fr = "1er" if d.day == 1 else str(d.day)
    return {
        "fr": f"{day_fr} {_MONTHS['fr'][d.month - 1]} {d.year}",
        "en": f"{d.day} {_MONTHS['en'][d.month - 1]} {d.year}",
    }


ARRIVAL_TEXT = long_date(ARRIVAL)
LEAVE_START_TEXT = long_date(LEAVE_START)
