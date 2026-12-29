"""Referencia temporal para las consultas sobre Tenerife."""
from datetime import date, datetime
from zoneinfo import ZoneInfo

TIMEZONE = "Atlantic/Canary"


def canary_date(instant: datetime | None = None) -> date:
    zone = ZoneInfo(TIMEZONE)
    if instant is None:
        return datetime.now(zone).date()
    if instant.utcoffset() is None:
        raise ValueError("El instante debe incluir su zona horaria.")
    return instant.astimezone(zone).date()
