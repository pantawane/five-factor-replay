"""Deterministic position sizing, protective stops and drawdown halting.

All money is USD and all share counts are whole. Every calculation uses
Decimal arithmetic without intermediate rounding. A buy size is fixed at the
decision close, before the next opening price is known: the limit cap and the
planned loss both derive from that close only.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from replay.config import Rules


@dataclass(frozen=True, slots=True)
class SizeResult:
    """Whole-share buy size for a BUY decision, fixed before the next open.

    quantity is the order quantity; zero means the order is skipped. The
    risk, entry-exposure and cash caps are applied independently and the
    smallest wins.
    """

    session: date
    close: Decimal
    cap_price: Decimal
    risk_budget: Decimal
    loss_per_share_at_cap: Decimal
    risk_quantity: int
    exposure_quantity: int
    cash_quantity: int
    quantity: int

    @property
    def affordable(self) -> bool:
        """True when at least one whole share passes every cap."""
        return self.quantity >= 1

    @property
    def planned_loss_at_cap(self) -> Decimal:
        """Planned loss if the order fills at the cap price."""
        return self.quantity * self.loss_per_share_at_cap


@dataclass(frozen=True, slots=True)
class ExitPlan:
    """Protective stop for an open long, set at entry and unchanged until exit.

    stop_price = entry_price * (1 - stop_fraction). Both entry and exit
    transaction costs are included in planned_loss.
    """

    entry_price: Decimal
    quantity: int
    stop_price: Decimal
    entry_cost: Decimal
    exit_cost: Decimal
    planned_loss: Decimal


@dataclass(frozen=True, slots=True)
class TradeResult:
    """Settled trade accounting: price move plus both cost sides."""

    entry_price: Decimal
    exit_price: Decimal
    quantity: int
    entry_cost: Decimal
    exit_cost: Decimal
    price_pnl: Decimal
    net_pnl: Decimal
    risk_budget: Decimal
    overshoot: Decimal
    breached: bool


@dataclass(frozen=True, slots=True)
class DrawdownState:
    """Running peak equity and latched drawdown halt for one block.

    halted stays true for the rest of the block once tripped and resets only
    for a new independent evaluation block.
    """

    peak: Decimal
    equity: Decimal
    drawdown: Decimal
    halted: bool
    triggered: bool


def cost_fraction(rules: Rules) -> Decimal:
    """Transaction cost as a Decimal fraction, per side."""
    return Decimal(rules.cost_bps_per_side) / Decimal(10000)


def opening_cap(close: Decimal, rules: Rules) -> Decimal:
    """Maximum accepted opening price: close * (1 + opening_premium_cap)."""
    return close * (Decimal(1) + rules.opening_premium_cap)


def loss_per_share_at_cap(cap: Decimal, rules: Rules) -> Decimal:
    """Worst-case loss per share if the order fills at the cap.

    cap * [stop_fraction + cost * (2 - stop_fraction)] covers the stop
    distance plus both entry and exit costs at the stop price.
    """
    cost = cost_fraction(rules)
    return cap * (rules.stop_fraction + cost * (Decimal(2) - rules.stop_fraction))


def size_position(
    session: date,
    close: Decimal,
    equity: Decimal,
    cash: Decimal,
    rules: Rules,
) -> SizeResult:
    """Size a prospective buy at the decision close, before the next open.

    The quantity is floored to whole shares and is the minimum of the risk
    budget cap, the entry exposure cap and the cash cap. Zero means skip.
    """
    if close <= 0:
        raise ValueError(f"close must be positive, got {close}")
    if equity < 0:
        raise ValueError(f"equity must not be negative, got {equity}")
    if cash < 0:
        raise ValueError(f"cash must not be negative, got {cash}")

    cap = opening_cap(close, rules)
    risk_budget = rules.risk_fraction * equity
    loss_per_share = loss_per_share_at_cap(cap, rules)

    risk_quantity = math.floor(risk_budget / loss_per_share)
    exposure_quantity = math.floor(rules.entry_weight_cap * equity / cap)
    cash_quantity = math.floor(cash / (cap * (Decimal(1) + cost_fraction(rules))))

    quantity = min(risk_quantity, exposure_quantity, cash_quantity)
    return SizeResult(
        session=session,
        close=close,
        cap_price=cap,
        risk_budget=risk_budget,
        loss_per_share_at_cap=loss_per_share,
        risk_quantity=risk_quantity,
        exposure_quantity=exposure_quantity,
        cash_quantity=cash_quantity,
        quantity=quantity,
    )


def exit_plan(entry_price: Decimal, quantity: int, rules: Rules) -> ExitPlan:
    """Protective stop for an entry, unchanged until exit; both cost sides included."""
    if entry_price <= 0:
        raise ValueError(f"entry_price must be positive, got {entry_price}")
    if quantity < 1:
        raise ValueError(f"quantity must be at least 1, got {quantity}")

    stop_price = entry_price * (Decimal(1) - rules.stop_fraction)
    cost = cost_fraction(rules)
    entry_cost = entry_price * quantity * cost
    exit_cost = stop_price * quantity * cost
    planned_loss = quantity * (entry_price - stop_price) + entry_cost + exit_cost
    return ExitPlan(
        entry_price=entry_price,
        quantity=quantity,
        stop_price=stop_price,
        entry_cost=entry_cost,
        exit_cost=exit_cost,
        planned_loss=planned_loss,
    )


def trade_result(
    entry_price: Decimal,
    quantity: int,
    exit_price: Decimal,
    equity: Decimal,
    rules: Rules,
) -> TradeResult:
    """Account for a closed trade: price move plus entry and exit costs.

    breached is true only when the loss strictly exceeds the risk budget.
    """
    if entry_price <= 0 or exit_price <= 0:
        raise ValueError("entry_price and exit_price must be positive")
    if quantity < 1:
        raise ValueError(f"quantity must be at least 1, got {quantity}")
    if equity < 0:
        raise ValueError(f"equity must not be negative, got {equity}")

    cost = cost_fraction(rules)
    entry_cost = entry_price * quantity * cost
    exit_cost = exit_price * quantity * cost
    price_pnl = quantity * (exit_price - entry_price)
    net_pnl = price_pnl - entry_cost - exit_cost
    risk_budget = rules.risk_fraction * equity
    loss = -net_pnl
    overshoot = max(Decimal(0), loss - risk_budget)
    return TradeResult(
        entry_price=entry_price,
        exit_price=exit_price,
        quantity=quantity,
        entry_cost=entry_cost,
        exit_cost=exit_cost,
        price_pnl=price_pnl,
        net_pnl=net_pnl,
        risk_budget=risk_budget,
        overshoot=overshoot,
        breached=overshoot > 0,
    )


def check_drawdown(
    peak: Decimal,
    equity: Decimal,
    rules: Rules,
    halted: bool = False,
) -> DrawdownState:
    """Update the running peak and latch the drawdown halt.

    A close at or below peak * (1 - halt_drawdown) trips the halt. Once
    latched, halted stays true until a new independent evaluation block
    starts; the caller resets halted and re-seeds peak with starting cash.
    """
    if peak <= 0:
        raise ValueError(f"peak must be positive, got {peak}")

    new_peak = max(peak, equity)
    drawdown = (new_peak - equity) / new_peak

    if halted:
        return DrawdownState(new_peak, equity, drawdown, True, False)
    if drawdown >= rules.halt_drawdown:
        return DrawdownState(new_peak, equity, drawdown, True, True)
    return DrawdownState(new_peak, equity, drawdown, False, False)
