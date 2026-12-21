"""Business-date helpers. Calendar dates (deadlines) are interpreted in Europe/Riga."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

BUSINESS_TZ = ZoneInfo("Europe/Riga")


def today_riga() -> date:
    return datetime.now(BUSINESS_TZ).date()
