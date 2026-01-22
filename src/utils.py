from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from src.config import SECONDS_PER_DAY


def days_between(start: datetime, end: datetime) -> Decimal:
    """
    Calculates the elapsed time between two datetimes in days.

    The result may be fractional and is returned as a Decimal to avoid
    floating-point precision issues in financial calculations. This
    function makes no assumptions about billing boundaries and simply
    reflects the exact elapsed time.
    """
    diff_seconds = (end - start).total_seconds()
    return Decimal(diff_seconds) / Decimal(SECONDS_PER_DAY)


def round_currency(value: Decimal) -> Decimal:
    """
    Rounds a monetary value to two decimal places using standard
    financial rounding (ROUND_HALF_UP).

    This rounding policy ensures predictable and auditable behavior
    across invoice calculations and avoids banker's rounding, which
    is often undesirable in billing contexts.
    """
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
