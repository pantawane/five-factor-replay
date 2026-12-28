"""E1-E4: ordered event engine from the spec.

All expectations are hand-computed from invented prices; no market data is
read. Decisions are injected so each test controls the actions while the
engine owns cash, shares, fills, stops and event ordering.
"""

from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal

from replay import data, risk
from replay.config import Rules, load_rules
from replay.engine import (
    run_block,
)
from replay.model import Decision

START_CASH = Decimal(100000)


def parse(day, open_, high, low, close, volume=1_000_000):
    return data.parse_bar(
        {
            "Ticker": "GOOG",
            "Date": day.isoformat(),
            "Open": str(open_),
            "High": str(high),
            "Low": str(low),
            "Close": str(close),
            "Volume": str(volume),
        }
    )


def history(count, end_day, close="100"):
    """`count` consecutive daily bars ending on `end_day` (calendar days)."""
    return tuple(
        parse(end_day - timedelta(days=count - 1 - i), close, close, close, close)
        for i in range(count)
    )


class Scripted:
    """Return scripted decisions and record every call."""

    def __init__(self, actions):
        self.actions = list(actions)
        self.calls = []

    def __call__(self, votes, state_before, halted, just_exited, rules):
        self.calls.append((state_before, halted, just_exited))
        action, reason = self.actions.pop(0)
        score = sum(v.vote for v in votes) if votes is not None else 0
        return Decision(votes[-1].session, state_before, score, action, reason)


def simulate(scored, actions, rules: Rules | None = None):
    """Run the default 50-bar history plus scored bars with a scripted decider."""
    if rules is None:
        rules = load_rules()
    return run_block(
        history(50, date(2006, 1, 12)), tuple(scored), rules, Scripted(actions)
    )


# ---- E1: opening priority, fills, stops, both costs, no late entry ----


def test_e1_gap_above_cap_expires_order_no_fill():
    """Friday close 2006-01-13, next valid session Tuesday 2006-01-17 (MLK holiday).

    Cap is $102; an opening gap to $102.01 expires the order: zero shares,
    zero fees, no trade.
    """
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 102.01, 102.01, 102.01, 102.01),
        parse(date(2006, 1, 18), 102.01, 102.01, 102.01, 102.01),
    ]
    result = simulate(
        scored, [("BUY", "score +2 enters"), ("HOLD", "flat after expiry")]
    )

    assert [d.action for d in result.decisions] == ["BUY", "HOLD", "STAY OUT"]
    assert "END_OF_BLOCK" in result.decisions[2].reason
    assert result.decisions[0].order_id is not None
    assert len(result.orders) == 1
    order = result.orders[0]
    assert order.status == "EXPIRED"
    assert order.trigger == "EXPIRED: open above cap"
    assert order.decision_session == date(2006, 1, 13)
    assert order.order_id == result.decisions[0].order_id
    assert order.quantity == 116
    assert order.cap_price == Decimal("102.00")
    assert order.budget == Decimal(500)
    assert order.resolved_session == date(2006, 1, 17)
    assert order.fill_price is None
    assert order.cost is None
    assert order.cash_after_fill is None
    assert result.trades == []
    assert result.final_cash == START_CASH
    assert result.marks[1].session == date(2006, 1, 17)


def test_e1_open_at_cap_fills_then_intraday_stop_at_stop_price():
    """Fill 116 at $100 (within the $102 cap); next session low touches $96.

    The intraday stop sells at the stop price, not the low. Loss $486.736,
    end cash $99,513.264, no breach.
    """
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 96.50, 97.00, 96.00, 96.50),
    ]
    result = simulate(scored, [("BUY", "score +2 enters"), ("HOLD", "kept")])

    buy, sell = result.orders
    assert buy.status == "FILLED"
    assert buy.trigger == "FILLED"
    assert buy.fill_price == Decimal(100)
    assert buy.cost == Decimal("11.60")
    assert buy.cash_after_fill == Decimal("88388.40")
    assert buy.resolved_session == date(2006, 1, 17)
    assert buy.trade_id == result.trades[0].trade_id
    assert result.trades[0].entry_order_id == buy.order_id

    assert sell.status == "FILLED"
    assert sell.trigger == "STOP_INTRADAY"
    assert sell.secondary_reasons == ()
    assert sell.decision_session is None  # protective exit, no signal decision
    assert sell.fill_price == Decimal(96)
    assert sell.cost == Decimal("11.136")
    assert sell.cash_after_fill == Decimal("99513.264")
    assert sell.resolved_session == date(2006, 1, 18)

    trade = result.trades[0]
    assert trade.entry_price == Decimal(100)
    assert trade.exit_price == Decimal(96)
    assert trade.net_pnl == Decimal("-486.736")
    assert trade.breached is False
    assert trade.exit_reason == "STOP_INTRADAY"
    assert trade.exit_order_id == sell.order_id
    assert result.final_cash == Decimal("99513.264")
    assert result.total_costs == Decimal("22.736")


def test_e1_gap_below_stop_sells_at_open_once():
    """Overnight gap from $100 to $90 sells once at the open ($90).

    Loss $1,182.04; $682.04 above the $500 budget; breach; no second sale.
    """
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 90.00, 90.00, 90.00, 90.00),
        parse(date(2006, 1, 19), 100, 100, 100, 100),
    ]
    result = simulate(
        scored,
        [
            ("BUY", "score +2 enters"),
            ("HOLD", "kept overnight"),
            ("HOLD", "flat after gap exit"),
        ],
    )

    assert len(result.orders) == 2
    buy, sell = result.orders
    assert buy.status == "FILLED" and buy.fill_price == Decimal(100)
    assert buy.resolved_session == date(2006, 1, 17)
    assert sell.status == "FILLED"
    assert sell.trigger == "STOP_GAP"
    assert sell.secondary_reasons == ()
    assert sell.decision_session is None
    assert sell.fill_price == Decimal(90)
    assert sell.cost == Decimal("10.44")
    assert sell.cash_after_fill == Decimal("98817.96")
    assert sell.resolved_session == date(2006, 1, 18)

    trade = result.trades[0]
    assert trade.net_pnl == Decimal("-1182.04")
    assert trade.breached is True
    assert trade.overshoot == Decimal("682.04")
    assert result.final_cash == Decimal("98817.96")
    assert result.halt is None  # one gap loss does not reach the 10% halt
    assert result.marks[3].session == date(2006, 1, 19)


def test_e1_signal_exit_at_open_both_costs():
    """Scheduled signal exit sells at the open; both cost sides apply.

    Gain $1,135.64, total costs $24.36, end cash $101,135.64.
    """
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 110.00, 110.00, 110.00, 110.00),
    ]
    result = simulate(scored, [("BUY", "score +2 enters"), ("SELL", "signal exit")])

    buy, sell = result.orders
    assert buy.fill_price == Decimal(100)
    assert sell.trigger == "SIGNAL"
    assert sell.decision_session == date(2006, 1, 17)
    assert sell.fill_price == Decimal(110)
    assert sell.cost == Decimal("12.76")
    assert sell.cash_after_fill == Decimal("101135.64")

    trade = result.trades[0]
    assert trade.net_pnl == Decimal("1135.64")
    assert trade.breached is False
    assert result.final_cash == Decimal("101135.64")
    assert result.total_costs == Decimal("24.36")


def test_e1_no_entry_on_final_session():
    """A BUY signal on the last scored session is suppressed: no order, no fill."""
    scored = [parse(date(2006, 1, 13), 100, 100, 100, 100)]
    result = simulate(scored, [("BUY", "score +2 enters")])

    assert len(result.decisions) == 1
    assert result.decisions[0].action == "STAY OUT"
    assert "END_OF_BLOCK" in result.decisions[0].reason
    assert result.decisions[0].order_id is None
    assert result.orders == []
    assert result.trades == []
    assert result.final_cash == START_CASH


# ---- E2: month boundaries, halt, reconciliation, determinism ----


def test_e2_cash_reconciles_with_closed_pnl():
    """Final cash equals starting cash plus net closed P&L across a month end."""
    scored = [
        parse(date(2006, 1, 31), 100, 100, 100, 100),
        parse(date(2006, 2, 1), 100, 100, 100, 100),
        parse(date(2006, 2, 2), 110, 110, 110, 110),
    ]
    result = simulate(scored, [("BUY", "enters"), ("SELL", "exits"), ("HOLD", "flat")])

    assert [m.session for m in result.marks] == [
        date(2006, 1, 31),
        date(2006, 2, 1),
        date(2006, 2, 2),
    ]
    assert result.marks[1].previous_equity == result.marks[0].equity
    assert result.marks[2].previous_equity == result.marks[1].equity
    assert result.trades[0].net_pnl == Decimal("1135.64")
    assert result.final_cash == START_CASH + Decimal("1135.64")
    assert result.final_cash == START_CASH + sum(t.net_pnl for t in result.trades)
    assert result.total_costs == Decimal("24.36")


def test_e2_halt_blocks_re_entry_even_on_rebound():
    """A gap to $1 realises an 11.5% drawdown and latches the halt.

    Later BUY scripts are blocked: no further orders, no state leak between
    sessions. The block never un-halts.
    """
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 1, 1, 1, 1),
        parse(date(2006, 1, 19), 100, 100, 100, 100),
        parse(date(2006, 1, 20), 100, 100, 100, 100),
    ]
    result = simulate(
        scored,
        [("BUY", "enters"), ("HOLD", "kept"), ("BUY", "blocked"), ("BUY", "blocked")],
    )

    buy, sell = result.orders
    assert buy.status == "FILLED" and buy.fill_price == Decimal(100)
    assert (
        sell.status == "FILLED"
        and sell.trigger == "STOP_GAP"
        and sell.fill_price == Decimal(1)
    )
    assert len(result.orders) == 2  # no re-entry order after the halt

    assert result.marks[2].halted is True
    assert result.marks[3].halted is True
    assert result.marks[4].halted is True
    assert result.halt is not None
    assert result.halt.triggered_session == date(2006, 1, 18)
    assert result.halt.equity_then == Decimal("88504.284")
    assert result.halt.liquidated_session is None  # already flat at the halt close
    assert result.final_cash == Decimal("88504.284")
    assert result.final_cash == START_CASH + sum(t.net_pnl for t in result.trades)
    assert result.trades[0].breached is True


def test_e2_independent_restart_is_deterministic():
    """Two runs of the same inputs produce byte-identical ledgers."""
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 110, 110, 110, 110),
    ]
    actions = [("BUY", "enters"), ("SELL", "exits")]
    first = simulate(scored, actions)
    second = simulate(scored, actions)
    assert first.decisions == second.decisions
    assert first.orders == second.orders
    assert first.trades == second.trades
    assert first.marks == second.marks
    assert first.final_cash == second.final_cash


# ---- E3: no look-ahead into tomorrow's open ----


def test_e3_tomorrows_open_changes_execution_only():
    """Sizing at the close uses only the close; a changed opening changes
    execution (fill vs expiry) but never the queued order."""
    base = [parse(date(2006, 1, 13), 100, 100, 100, 100)]
    actions = [("BUY", "enters"), ("HOLD", "kept"), ("HOLD", "flat")]

    def run(open_price):
        scored = [
            *base,
            parse(date(2006, 1, 17), open_price, open_price, open_price, open_price),
            parse(date(2006, 1, 18), 100, 100, 100, 100),
        ]
        return run_block(
            history(50, date(2006, 1, 12)),
            tuple(scored),
            load_rules(),
            Scripted(actions),
        )

    filled = run(Decimal(102))
    expired = run(Decimal("102.01"))

    assert filled.decisions[0] == expired.decisions[0]
    a, b = filled.orders[0], expired.orders[0]
    assert (
        a.order_id,
        a.decision_session,
        a.side,
        a.quantity,
        a.cap_price,
        a.budget,
        a.submitted_session,
    ) == (
        b.order_id,
        b.decision_session,
        b.side,
        b.quantity,
        b.cap_price,
        b.budget,
        b.submitted_session,
    )
    assert a.status == "FILLED" and b.status == "EXPIRED"
    assert a.fill_price == Decimal(102) and a.cash_after_fill == Decimal("88156.168")
    assert b.fill_price is None and b.cost is None
    assert a.resolved_session == b.resolved_session == date(2006, 1, 17)
    # The filled run also liquidates at the final close (session 1/18); the
    # expired run holds no position, so it has only the expiry order.
    assert len(expired.orders) == 1
    assert len(filled.orders) == 2
    liq = filled.orders[1]
    assert liq.side == "SELL"
    assert liq.trigger == "FINAL"
    assert liq.fill_price == Decimal(100)
    assert liq.cost is not None
    assert liq.resolved_session == date(2006, 1, 18)


# ---- E4: final session, simultaneous triggers, sizing rejects, breach ----


def test_e4_penultimate_buy_is_suppressed_on_final_session():
    """A BUY on the penultimate close never reaches the final open."""
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
    ]
    result = simulate(scored, [("BUY", "penultimate signal")])

    assert result.decisions[0].action == "STAY OUT"
    assert result.decisions[0].order_id is None
    assert result.decisions[0].reason.startswith("END_OF_BLOCK")
    assert result.decisions[1].action == "STAY OUT"
    assert "END_OF_BLOCK" in result.decisions[1].reason
    assert not result.orders
    assert result.trades == []
    assert result.final_cash == START_CASH


def test_e4_signal_and_gap_capture_secondary_triggers():
    """One sale at the open: signal exit primary, gap stop secondary.

    Net loss $1,182.04; $682.04 above budget; breach.
    """
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 90.00, 90.00, 90.00, 90.00),
    ]
    result = simulate(scored, [("BUY", "enters"), ("SELL", "signal exit")])

    assert len(result.orders) == 2
    buy, sell = result.orders
    assert buy.status == "FILLED" and buy.fill_price == Decimal(100)
    assert sell.status == "FILLED"
    assert sell.trigger == "SIGNAL"
    assert sell.secondary_reasons == ("STOP_GAP",)
    assert sell.decision_session == date(2006, 1, 17)
    assert sell.fill_price == Decimal(90)
    assert sell.cash_after_fill == Decimal("98817.96")

    trade = result.trades[0]
    assert trade.net_pnl == Decimal("-1182.04")
    assert trade.breached is True
    assert trade.overshoot == Decimal("682.04")
    assert trade.exit_reason == "SIGNAL"


def test_e4_zero_quantity_is_skipped_and_links_decision():
    """With $50 cash no whole share is affordable: SKIPPED row links to the
    decision, no fill, no cost, cash untouched."""
    tiny = replace(load_rules(), initial_cash_usd=Decimal(50))
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 100, 100, 100, 100),
    ]
    result = simulate(scored, [("BUY", "enters"), ("STAY OUT", "flat")], rules=tiny)

    assert len(result.orders) == 1
    order = result.orders[0]
    assert order.status == "SKIPPED"
    assert order.trigger == "SKIPPED: zero affordable shares"
    assert order.quantity == 0
    assert order.decision_session == date(2006, 1, 13)
    assert order.order_id == result.decisions[0].order_id
    assert order.budget == Decimal("0.25")
    assert result.trades == []
    assert result.final_cash == Decimal(50)


def test_engine_warmup_records_decision_but_no_order():
    """Fewer than 50 sessions through close: WARMUP, no order, decider untouched."""
    scored = [
        parse(date(2006, 1, 13), 100, 100, 100, 100),
        parse(date(2006, 1, 17), 100, 100, 100, 100),
        parse(date(2006, 1, 18), 100, 100, 100, 100),
        parse(date(2006, 1, 19), 100, 100, 100, 100),
    ]
    result = run_block(
        history(48, date(2006, 1, 12)),
        tuple(scored),
        load_rules(),
        Scripted([("BUY", "eligible"), ("SELL", "exits")]),
    )

    assert result.decisions[0].action == "STAY OUT"
    assert "WARMUP" in result.decisions[0].reason
    assert result.decisions[0].score == 0
    assert [d.action for d in result.decisions] == [
        "STAY OUT",
        "BUY",
        "SELL",
        "STAY OUT",
    ]
    assert "END_OF_BLOCK" in result.decisions[3].reason

    buy, sell = result.orders
    assert buy.status == "FILLED" and buy.fill_price == Decimal(100)
    assert buy.resolved_session == date(2006, 1, 18)
    assert sell.status == "FILLED" and sell.trigger == "SIGNAL"
    assert sell.fill_price == Decimal(100)
    assert sell.resolved_session == date(2006, 1, 19)
    assert result.trades[0].net_pnl == Decimal("-23.20")
    assert result.final_cash == Decimal("99976.80")


def test_engine_plan_fixture_gap_exit_matches_worksheet():
    """The worked T4 fixture through the real factors and policy.

    49 closes at $100 then $103: F1 +1 and F2 +1, score +2 -> BUY.
    Size at the $103 close: cap $105.06, 113 shares, stop $98.88.
    Next bar repeats $103: fill 113 at $103. Final bar gaps to $90: one
    stop-gap sale at $90, net loss $1,490.809, final cash $98,509.191.
    """
    rules = load_rules()
    history_bars = history(50, date(2006, 3, 8), "100")
    scored = [
        parse(date(2006, 3, 9), 103, 104.03, 101.97, 103),
        parse(date(2006, 3, 10), 103, 104.03, 101.97, 103),
        parse(date(2006, 3, 13), 90, 90, 90, 90),
    ]
    result = run_block(history_bars, tuple(scored), rules)

    sizing = risk.size_position(
        date(2006, 3, 9), Decimal(103), START_CASH, START_CASH, rules
    )
    assert sizing.quantity == 113
    assert sizing.cap_price == Decimal("105.06")

    buy, sell = result.orders
    assert buy.quantity == 113
    assert buy.cap_price == Decimal("105.06")
    assert buy.status == "FILLED"
    assert buy.fill_price == Decimal(103)
    assert buy.cost == Decimal("11.639")
    assert buy.cash_after_fill == Decimal("88349.361")
    assert buy.resolved_session == date(2006, 3, 10)

    assert sell.status == "FILLED"
    assert sell.trigger == "STOP_GAP"
    assert sell.secondary_reasons == ()
    assert sell.fill_price == Decimal(90)
    assert sell.cost == Decimal("10.17")
    assert sell.cash_after_fill == Decimal("98509.191")
    assert sell.resolved_session == date(2006, 3, 13)

    trade = result.trades[0]
    assert trade.entry_price == Decimal(103)
    assert trade.exit_price == Decimal(90)
    assert trade.net_pnl == Decimal("-1490.809")
    assert trade.breached is True
    assert trade.overshoot == Decimal("990.809")

    assert [d.action for d in result.decisions] == ["BUY", "HOLD", "STAY OUT"]
    assert result.decisions[2].reason.startswith("END_OF_BLOCK")
    assert result.final_cash == Decimal("98509.191")
    assert result.total_costs == Decimal("21.809")
