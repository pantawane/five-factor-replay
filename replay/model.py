"""Immutable market observations and data review findings."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True, slots=True)
class Bar:
    session: date
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int


@dataclass(frozen=True, slots=True)
class WarningFlag:
    session: date
    measure: str
    value: Decimal


@dataclass(frozen=True, slots=True)
class Vote:
    """One factor's vote at a single session: measure, threshold, vote, reason."""

    session: date
    factor: str
    measure: Decimal
    threshold: Decimal
    vote: int
    reason: str


@dataclass(frozen=True, slots=True)
class Decision:
    """Immutable trading decision at a session: state, score, action, reason."""

    session: date
    state_before: str
    score: int
    action: str
    reason: str
    order_id: str | None = None
