"""Read the strategy settings once, without passing through binary floats."""

import tomllib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

SYMBOL = "GOOG"
DEFAULT_RULES = Path(__file__).resolve().parents[1] / "rules.toml"


@dataclass(frozen=True, slots=True)
class Rules:
    symbol: str
    initial_cash_usd: Decimal
    monthly_target: Decimal
    cost_bps_per_side: int
    risk_fraction: Decimal
    stop_fraction: Decimal
    entry_weight_cap: Decimal
    opening_premium_cap: Decimal
    halt_drawdown: Decimal
    entry_score: int
    exit_score: int
    trend_sessions: int
    trend_threshold: Decimal
    momentum_sessions: int
    momentum_threshold: Decimal
    recent_range_sessions: int
    prior_range_sessions: int
    quiet_ratio: Decimal
    wide_ratio: Decimal
    volume_sessions: int
    volume_ratio: Decimal
    gap_sessions: int
    gap_threshold: Decimal


def validate_rules(rules: Rules) -> None:
    """Reject incoherent settings before they reach sizing or policy.

    Checks cover nonpositive capital, negative rates, stop fractions and
    windows outside (0, 1), out-of-range scores, overlapping entry/exit
    thresholds and factor bands that cannot separate.
    """
    errors: list[str] = []

    if rules.initial_cash_usd <= 0:
        errors.append("initial_cash_usd must be positive")
    if rules.monthly_target < 0:
        errors.append("monthly_target must not be negative")
    if rules.cost_bps_per_side < 0:
        errors.append("cost_bps_per_side must not be negative")
    if not Decimal(0) < rules.risk_fraction <= 1:
        errors.append("risk_fraction must be greater than 0 and at most 1")
    if not Decimal(0) < rules.stop_fraction < 1:
        errors.append("stop_fraction must be between 0 and 1 exclusive")
    if not Decimal(0) < rules.entry_weight_cap <= 1:
        errors.append("entry_weight_cap must be greater than 0 and at most 1")
    if rules.opening_premium_cap < 0:
        errors.append("opening_premium_cap must not be negative")
    if not Decimal(0) < rules.halt_drawdown < 1:
        errors.append("halt_drawdown must be between 0 and 1 exclusive")
    for name in ("entry_score", "exit_score"):
        value = getattr(rules, name)
        if not -5 <= value <= 5:
            errors.append(f"{name} must be between -5 and 5")
    if rules.entry_score <= rules.exit_score:
        errors.append("entry_score must exceed exit_score")
    for name in (
        "trend_sessions",
        "momentum_sessions",
        "recent_range_sessions",
        "prior_range_sessions",
        "volume_sessions",
        "gap_sessions",
    ):
        if getattr(rules, name) < 1:
            errors.append(f"{name} must be at least 1")
    if rules.trend_threshold <= 0:
        errors.append("trend_threshold must be positive")
    if rules.momentum_threshold <= 0:
        errors.append("momentum_threshold must be positive")
    if rules.quiet_ratio <= 0:
        errors.append("quiet_ratio must be positive")
    if rules.wide_ratio <= rules.quiet_ratio:
        errors.append("wide_ratio must exceed quiet_ratio")
    if rules.volume_ratio <= 0:
        errors.append("volume_ratio must be positive")
    if rules.gap_threshold < 0:
        errors.append("gap_threshold must not be negative")

    if errors:
        raise ValueError("invalid rules: " + "; ".join(errors))


def load_rules(path: Path = DEFAULT_RULES) -> Rules:
    with path.open("rb") as source:
        values = tomllib.load(source, parse_float=Decimal)
    rules = Rules(**values)
    if rules.symbol != SYMBOL:
        raise ValueError(f"Expected symbol {SYMBOL}")
    validate_rules(rules)
    return rules
