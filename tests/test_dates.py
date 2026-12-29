from datetime import date, datetime

import pytest

from app.dates import canary_date


@pytest.mark.parametrize("instant, expected", [
    ("2026-12-30T00:30:00+01:00", date(2026, 12, 29)),
    ("2026-07-01T00:30:00+02:00", date(2026, 6, 30)),
    ("2026-07-01T00:30:00+01:00", date(2026, 7, 1)),
])
def test_canary_date(instant, expected):
    assert canary_date(datetime.fromisoformat(instant)) == expected


def test_reject_unknown_timezone():
    with pytest.raises(ValueError):
        canary_date(datetime(2026, 12, 30))
