"""Chronological event engine for the five-factor simulation.

Each scored session runs the spec's fixed sequence:

1. At the open, execute at most one sale: a pending forced liquidation
   (HALT), then a scheduled signal exit (SIGNAL), otherwise an opening gap
   at or below the protective stop (STOP_GAP). Secondary triggers are
   recorded on the single sale.
2. Fill a pending buy at the open only within its pre-declared cap; an
   opening gap above the cap expires the order. Penultimate buys are suppressed
   at decision time with END_OF_BLOCK.
3. For any remaining long, a low at or below the stop sells at the stop
   price (STOP_INTRADAY).
4. On the last session, liquidate any remaining long at the close (FINAL).
5. Mark-to-market, update the peak and latch the drawdown halt, then
   evaluate the decision for the next session.

Order sizes are fixed at the decision close, before the next open is known,
so tomorrow's opening price can never enter today's quantity. The engine is
pure: it takes history and scored bars and returns an append-only ledger.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from replay import factors, policy, risk
from replay.config import Rules
from replay.model import Bar, Decision, Vote

FLAT = "FLAT"
LONG = "LONG"
BUY = "BUY"
SELL = "SELL"
STAY_OUT = "STAY OUT"

_EXIT_PRIORITY = ("HALT", "SIGNAL", "STOP_GAP", "STOP_INTRADAY", "FINAL")


@dataclass(frozen=True, slots=True)
class Order:
    """One terminal order intent: FILLED, EXPIRED or SKIPPED.

    Only FILLED rows carry an execution price, cost and cash after fill.
    """

    order_id: str
    decision_session: date | None
    side: str
    submitted_session: date
    resolved_session: date
    quantity: int
    cap_price: Decimal | None
    budget: Decimal | None
    status: str
    trigger: str | None
    secondary_reasons: tuple[str, ...]
    fill_price: Decimal | None
    cost: Decimal | None
    cash_after_fill: Decimal | None
    trade_id: str | None


@dataclass(frozen=True, slots=True)
class Trade:
    """One closed round trip: both fills, both costs, budget and breach."""

    trade_id: str
    entry_session: date
    entry_price: Decimal
    entry_cost: Decimal
    quantity: int
    budget: Decimal
    entry_equity: Decimal
    exit_session: date | None = None
    exit_price: Decimal | None = None
    exit_cost: Decimal | None = None
    net_pnl: Decimal | None = None
    breached: bool = False
    overshoot: Decimal = Decimal(0)
    exit_reason: str | None = None
    entry_order_id: str = ""
    exit_order_id: str | None = None


@dataclass(frozen=True, slots=True)
class Mark:
    """One daily close mark: position, equity, peak, drawdown, halt flag."""

    session: date
    shares_before_open: int
    shares_after_open: int
    previous_equity: Decimal
    capital_weight: Decimal
    exposed: bool
    cash: Decimal
    closing_shares: int
    close: Decimal
    equity: Decimal
    peak: Decimal
    drawdown: Decimal
    halted: bool


@dataclass(frozen=True, slots=True)
class HaltRecord:
    """Drawdown halt: when it tripped, equity then, and the liquidation."""

    triggered_session: date
    equity_then: Decimal
    liquidated_session: date | None
    worst_overshoot: Decimal


@dataclass(frozen=True, slots=True)
class RunResult:
    """Append-only ledger of one scored block: decisions, orders, trades, marks."""

    block: str
    decisions: list[Decision]
    orders: list[Order]
    trades: list[Trade]
    marks: list[Mark]
    final_cash: Decimal
    final_equity: Decimal
    total_costs: Decimal
    halt: HaltRecord | None


@dataclass(slots=True)
class _PendingBuy:
    """A buy order queued for the next session's open, fixed at the decision close."""

    order_id: str
    decision_session: date
    submitted_session: date
    quantity: int
    cap_price: Decimal
    budget: Decimal
    entry_equity: Decimal


def enforce_boundary(d: Decision, remaining: int) -> Decision:
    """A buy requires a session beyond the fill day. Sales remain eligible."""
    if remaining == 1 and d.action == BUY:
        return Decision(
            d.session,
            d.state_before,
            d.score,
            STAY_OUT,
            "END_OF_BLOCK: no new position on the last session",
        )
    return d


def run_block(
    history: tuple[Bar, ...],
    scored: tuple[Bar, ...],
    rules: Rules,
    decide: Callable[
        [tuple[Vote, ...], str, bool, bool, Rules], Decision
    ] = policy.decision,
    block: str = "dev",
) -> RunResult:
    """Simulate one scored block session by session and return its ledger.

    `decide` is the trading policy (production: `replay.policy.decision`);
    tests may supply a fixed action. History bars feed factor windows only -
    they produce no orders, decisions or marks.
    """
    cost = risk.cost_fraction(rules)

    cash = rules.initial_cash_usd
    equity = cash
    peak = cash
    shares = 0
    state = FLAT
    halted = False
    stop_price = Decimal(0)
    pending: _PendingBuy | None = None
    queued_signal: tuple[date, str] | None = None
    previous_equity = cash
    previous_close = history[-1].close if history else Decimal(0)

    decisions: list[Decision] = []
    orders: list[Order] = []
    trades: list[Trade] = []
    marks: list[Mark] = []

    halt_triggered: date | None = None
    halt_equity = Decimal(0)
    halt_liquidated: date | None = None
    halt_worst_overshoot = Decimal(0)

    order_seq = 0
    trade_seq = 0
    open_trade: dict | None = None

    window = tuple(history) + tuple(scored)
    history_len = len(history)

    def next_order_id() -> str:
        nonlocal order_seq
        order_seq += 1
        return f"O-{order_seq:04d}"

    def next_trade_id() -> str:
        nonlocal trade_seq
        trade_seq += 1
        return f"T-{trade_seq:04d}"

    def sell_at(
        session: date,
        price: Decimal,
        trigger: str,
        secondary: tuple[str, ...] = (),
        decision_session: date | None = None,
    ) -> None:
        """Execute the single permitted sale for the session."""
        nonlocal cash, shares, state, just_exited, open_trade
        nonlocal halt_liquidated, halt_worst_overshoot
        entry = open_trade
        if entry is None:
            raise AssertionError(f"{session}: sale with no open position")
        quantity = entry["quantity"]
        fill_cost = price * quantity * cost
        cash += price * quantity - fill_cost
        if cash < 0:
            raise AssertionError(f"{session}: negative cash after sale")
        shares = 0
        state = FLAT
        just_exited = True
        result = risk.trade_result(
            entry["entry_price"], quantity, price, entry["entry_equity"], rules
        )
        trade_id = entry["id"]
        trade = Trade(
            trade_id=trade_id,
            entry_session=entry["entry_session"],
            entry_price=entry["entry_price"],
            entry_cost=entry["entry_cost"],
            quantity=quantity,
            budget=entry["budget"],
            entry_equity=entry["entry_equity"],
            exit_session=session,
            exit_price=price,
            exit_cost=fill_cost,
            net_pnl=result.net_pnl,
            breached=result.breached,
            overshoot=result.overshoot,
            exit_reason=trigger,
            entry_order_id=entry["entry_order_id"],
        )
        trades.append(trade)
        order_id = next_order_id()
        orders.append(
            Order(
                order_id=order_id,
                decision_session=decision_session,
                side=SELL,
                submitted_session=session,
                resolved_session=session,
                quantity=quantity,
                cap_price=None,
                budget=entry["budget"],
                status="FILLED",
                trigger=trigger,
                secondary_reasons=secondary,
                fill_price=price,
                cost=fill_cost,
                cash_after_fill=cash,
                trade_id=trade_id,
            )
        )
        trades[-1] = dataclasses.replace(trade, exit_order_id=order_id)
        if halted:
            halt_liquidated = session
            halt_worst_overshoot = max(halt_worst_overshoot, result.overshoot)
        open_trade = None

    for i, bar in enumerate(scored):
        session = bar.session
        final = i == len(scored) - 1
        shares_before = shares
        just_exited = False
        open_sold = False
        open_fill_notional = Decimal(0)

        # ---- 1. At the open: at most one sale ----
        if shares > 0:
            active = []
            if halted:
                active.append("HALT")
            if queued_signal is not None:
                active.append("SIGNAL")
            if bar.open <= stop_price:
                active.append("STOP_GAP")
            if active:
                primary = next(t for t in _EXIT_PRIORITY if t in active)
                secondary = tuple(
                    t for t in _EXIT_PRIORITY if t in active and t is not primary
                )
                decision_session = queued_signal[0] if primary == "SIGNAL" else None
                sell_at(session, bar.open, primary, secondary, decision_session)
                open_sold = True
                queued_signal = None

        # ---- 2. Pending buy fills at the open within its cap ----
        shares_after_open = shares
        if shares == 0 and pending is not None:
            if final:
                raise AssertionError("Unexpected pending buy on final session")
            if bar.open <= pending.cap_price:
                price = bar.open
                quantity = pending.quantity
                spend = price * quantity
                fill_cost = spend * cost
                cash -= spend + fill_cost
                if cash < 0:
                    raise AssertionError(f"{session}: negative cash after fill")
                shares = quantity
                state = LONG
                stop_price = price * (Decimal(1) - rules.stop_fraction)
                open_fill_notional = price * quantity
                shares_after_open = shares
                trade_id = next_trade_id()
                open_trade = {
                    "id": trade_id,
                    "entry_session": session,
                    "entry_price": price,
                    "entry_cost": fill_cost,
                    "quantity": quantity,
                    "budget": pending.budget,
                    "entry_equity": pending.entry_equity,
                    "entry_order_id": pending.order_id,
                }
                orders.append(
                    Order(
                        pending.order_id,
                        pending.decision_session,
                        BUY,
                        pending.submitted_session,
                        session,
                        quantity,
                        pending.cap_price,
                        pending.budget,
                        "FILLED",
                        "FILLED",
                        (),
                        price,
                        fill_cost,
                        cash,
                        trade_id,
                    )
                )
                pending = None
            else:
                orders.append(
                    Order(
                        pending.order_id,
                        pending.decision_session,
                        BUY,
                        pending.submitted_session,
                        session,
                        pending.quantity,
                        pending.cap_price,
                        pending.budget,
                        "EXPIRED",
                        "EXPIRED: open above cap",
                        (),
                        None,
                        None,
                        None,
                        None,
                    )
                )
                pending = None

        # ---- 3. Intraday protective stop ----
        if shares > 0 and not open_sold and bar.low <= stop_price:
            sell_at(session, stop_price, "STOP_INTRADAY")
            open_sold = True

        # ---- 4. Final-session liquidation at the close ----
        if final and shares > 0 and not open_sold:
            sell_at(session, bar.close, "FINAL")

        # ---- 5. Mark-to-market, peak, drawdown halt ----
        equity = cash + shares * bar.close
        peak = max(peak, equity)
        drawdown = (peak - equity) / peak
        if not halted and drawdown >= rules.halt_drawdown:
            halted = True
            halt_triggered = session
            halt_equity = equity

        if shares_before > 0 and previous_equity > 0:
            weight = shares_before * previous_close / previous_equity
        elif open_fill_notional > 0 and previous_equity > 0:
            weight = open_fill_notional / previous_equity
        else:
            weight = Decimal(0)

        marks.append(
            Mark(
                session=session,
                shares_before_open=shares_before,
                shares_after_open=shares_after_open,
                previous_equity=previous_equity,
                capital_weight=weight,
                exposed=(shares_before > 0 or shares_after_open > 0),
                cash=cash,
                closing_shares=shares,
                close=bar.close,
                equity=equity,
                peak=peak,
                drawdown=drawdown,
                halted=halted,
            )
        )
        previous_equity = equity
        previous_close = bar.close

        # ---- Decision for the next session ----
        session_bars = window[: history_len + i + 1]
        votes = factors.votes(session_bars, rules)
        score = sum(v.vote for v in votes) if votes is not None else 0

        if final:
            decisions.append(
                Decision(
                    session,
                    state,
                    score,
                    STAY_OUT,
                    "END_OF_BLOCK: no new orders on the last session",
                    None,
                )
            )
        elif votes is None:
            decisions.append(
                Decision(
                    session,
                    state,
                    0,
                    STAY_OUT,
                    "WARMUP: fewer than 50 sessions through close",
                    None,
                )
            )
        else:
            d = decide(votes, state, halted, just_exited, rules)
            d = enforce_boundary(d, len(scored) - 1 - i)
            decisions.append(d)
            if d.action == BUY and state == FLAT and not halted:
                sizing = risk.size_position(session, bar.close, equity, cash, rules)
                order_id = next_order_id()
                if sizing.quantity >= 1:
                    pending = _PendingBuy(
                        order_id,
                        session,
                        session,
                        sizing.quantity,
                        sizing.cap_price,
                        sizing.risk_budget,
                        equity,
                    )
                    d = Decision(
                        d.session, d.state_before, d.score, d.action, d.reason, order_id
                    )
                    decisions[-1] = d
                else:
                    orders.append(
                        Order(
                            order_id,
                            session,
                            BUY,
                            session,
                            session,
                            0,
                            sizing.cap_price,
                            sizing.risk_budget,
                            "SKIPPED",
                            "SKIPPED: zero affordable shares",
                            (),
                            None,
                            None,
                            None,
                            None,
                        )
                    )
                    d = Decision(
                        d.session, d.state_before, d.score, d.action, d.reason, order_id
                    )
                    decisions[-1] = d
            elif d.action == SELL and state == LONG and open_trade is not None:
                queued_signal = (session, open_trade["id"])

    halt = None
    if halt_triggered is not None:
        halt = HaltRecord(
            halt_triggered, halt_equity, halt_liquidated, halt_worst_overshoot
        )
    total_costs = sum((o.cost for o in orders if o.cost is not None), Decimal(0))
    final_equity = marks[-1].equity if marks else cash

    return RunResult(
        block=block,
        decisions=decisions,
        orders=orders,
        trades=trades,
        marks=marks,
        final_cash=cash,
        final_equity=final_equity,
        total_costs=total_costs,
        halt=halt,
    )
