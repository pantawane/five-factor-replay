"""M1-M5: hand-computed performance metrics on synthetic fixtures.

All expectations are computed separately from the implementation with exact
Decimal arithmetic. No market data is read; mark and trade snapshots are
built directly so each metric is tested independently of the engine.
"""

from datetime import date, timedelta
from decimal import Decimal

from replay import metrics
from replay.config import load_rules
from replay.metrics import MarkSnapshot, TradeSnapshot


def mks(
    session: date,
    equity: Decimal,
    previous_equity: Decimal | None = None,
    weight: Decimal = Decimal(0),
    exposed: bool = False,
) -> MarkSnapshot:
    if previous_equity is None:
        previous_equity = equity
    return MarkSnapshot(session, previous_equity, weight, exposed, equity)


# ---- M1: drawdown, win rate, monthly target hits, period telescoping ----


def test_m1_drawdown_peak_and_trough():
    sessions = [date(2006, 1, 4) + timedelta(days=i) for i in range(4)]
    equities = [Decimal(100), Decimal(120), Decimal(90), Decimal(108)]
    marks = tuple(mks(s, e) for s, e in zip(sessions, equities))
    result = metrics.drawdown(Decimal(100), marks)

    assert result.drawdown == Decimal("0.25")
    assert result.peak_session == sessions[1]
    assert result.trough_session == sessions[2]


def test_m1_drawdown_zero_has_no_dates():
    sessions = [date(2006, 1, 4), date(2006, 1, 5), date(2006, 1, 6)]
    marks = tuple(mks(s, Decimal(e)) for s, e in zip(sessions, [100, 105, 110]))
    result = metrics.drawdown(Decimal(100), marks)

    assert result.drawdown == Decimal(0)
    assert result.peak_session is None
    assert result.trough_session is None


def test_m1_initial_loss_uses_initial_peak():
    sessions = [date(2006, 1, 4)]
    marks = tuple(mks(s, Decimal(95)) for s in sessions)
    result = metrics.drawdown(Decimal(100), marks)

    assert result.drawdown == Decimal("0.05")
    assert result.peak_session is None  # INITIAL: starting capital is the peak
    assert result.trough_session == sessions[0]


def test_m1_win_rate():
    result = metrics.win_rate((Decimal(5), Decimal(0), Decimal(-1)))

    assert result.trades == 3
    assert result.wins == 1
    assert result.losses == 1
    assert result.break_even == 1
    assert result.rate == Decimal(1) / Decimal(3)


def test_m1_win_rate_no_trades_is_na():
    result = metrics.win_rate(())

    assert result.trades == 0
    assert result.rate is None


def test_m1_monthly_target_hit_exactly():
    marks = (
        mks(date(2006, 1, 31), Decimal("100.50")),
        mks(date(2006, 2, 28), Decimal("100.50"), previous_equity=Decimal("100.50")),
    )
    periods = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:7]
    )

    assert [p.label for p in periods] == ["2006-01", "2006-02"]
    assert periods[0].start_equity == Decimal(100)
    assert periods[0].end_equity == Decimal("100.50")
    assert periods[0].dollars == Decimal("0.50")
    assert periods[0].percent == Decimal("0.005")
    assert periods[0].target_dollars == Decimal("0.50")
    assert periods[0].hit is True
    assert periods[1].start_equity == Decimal("100.50")
    assert periods[1].end_equity == Decimal("100.50")
    assert periods[1].percent == Decimal(0)
    assert periods[1].hit is False
    assert sum(1 for p in periods if p.hit) == 1


def test_m1_miss_below_target_even_when_it_rounds_up():
    marks = (mks(date(2006, 1, 31), Decimal("100.499996")),)
    periods = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:7]
    )

    assert periods[0].percent == Decimal("0.00499996")
    assert periods[0].hit is False  # the unrounded comparison decides


def test_m1_period_returns_telescope():
    sessions = [date(2006, 1, 31), date(2006, 2, 28)]
    marks = (
        mks(sessions[0], Decimal(110)),
        mks(sessions[1], Decimal(99), previous_equity=Decimal(110)),
    )
    periods = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:7]
    )

    assert periods[0].percent == Decimal("0.10")
    assert periods[1].percent == Decimal("-0.1")
    compounded = Decimal(1)
    for p in periods:
        compounded *= Decimal(1) + p.percent
    assert compounded - 1 == Decimal("-0.01")
    assert sum(p.dollars for p in periods) == Decimal(-1)


# ---- M2: compounding, zero-activity months, month and year sums ----


def test_m2_compounding_plus_ten_minus_ten():
    sessions = [date(2006, 1, 31), date(2006, 2, 28)]
    marks = (
        mks(sessions[0], Decimal(110)),
        mks(sessions[1], Decimal(99), previous_equity=Decimal(110)),
    )
    periods = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:7]
    )

    assert periods[0].percent == Decimal("0.10")
    assert periods[1].percent == Decimal("-0.1")
    assert (Decimal(1) + periods[0].percent) * (
        Decimal(1) + periods[1].percent
    ) - 1 == Decimal("-0.01")


def test_m2_zero_activity_month_is_retained():
    sessions = [date(2006, 1, 31), date(2006, 2, 28)]
    marks = (
        mks(sessions[0], Decimal(100)),
        mks(sessions[1], Decimal(110), previous_equity=Decimal(100)),
    )
    periods = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:7]
    )

    assert [p.percent for p in periods] == [Decimal(0), Decimal("0.10")]
    assert len(periods) == 2


def test_m2_month_and_year_dollars_sum_to_block_profit():
    sessions = [date(2006, 1, 31), date(2006, 6, 30), date(2006, 12, 31)]
    marks = (
        mks(sessions[0], Decimal(110)),
        mks(sessions[1], Decimal(115), previous_equity=Decimal(110)),
        mks(sessions[2], Decimal(120), previous_equity=Decimal(115)),
    )
    months = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:7]
    )
    years = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:4]
    )

    assert sum(p.dollars for p in months) == Decimal(20)
    assert sum(p.dollars for p in years) == Decimal(20)
    assert len(months) == 3 and len(years) == 1


def test_m2_cross_year_trade_marked_and_realized_differ_by_month():
    sessions = [date(2009, 12, 31), date(2010, 1, 31)]
    marks = (
        mks(sessions[0], Decimal(110)),
        mks(sessions[1], Decimal("104.50"), previous_equity=Decimal(110)),
    )
    months = metrics.period_returns(
        Decimal(100), marks, Decimal("0.005"), lambda d: d.isoformat()[:7]
    )

    assert [p.percent for p in months] == [Decimal("0.10"), Decimal("-0.05")]

    trades = (TradeSnapshot(Decimal(100), date(2010, 1, 31), Decimal("4.50")),)
    realized = metrics.realized_period_returns(
        trades,
        ("2009-12", "2010-01"),
        lambda s: s.isoformat()[:7] if s is not None else "",
    )
    assert realized == (Decimal(0), Decimal("0.045"))
    # They agree over the whole flat-to-flat block but differ by month.
    assert months[-1].end_equity / Decimal(100) - Decimal(1) == Decimal("0.045")
    assert sum(realized) == Decimal("0.045")


# ---- M3: time and capital exposure, fixed-allocation illustration ----


def test_m3_time_and_capital_exposure():
    sessions = [date(2006, 1, 3), date(2006, 1, 4), date(2006, 1, 5), date(2006, 1, 6)]
    marks = (
        mks(sessions[0], Decimal(1000), Decimal(1000), Decimal(0), False),
        mks(sessions[1], Decimal(1000), Decimal(1000), Decimal("0.10"), True),
        mks(sessions[2], Decimal(1010), Decimal(1000), Decimal("0.10"), True),
        mks(sessions[3], Decimal(1010), Decimal(1010), Decimal(0), False),
    )
    result = metrics.exposure(marks)

    assert result.sessions == 4
    assert result.exposed == 2
    assert result.time_exposed == Decimal(2) / Decimal(4)
    assert result.mean_weight_exposed == Decimal("0.10")
    assert result.mean_weight_all == Decimal("0.05")
    assert result.mean_return_exposed == Decimal("0.005")


def test_m3_no_exposure_conditional_means_are_na():
    marks = (mks(date(2006, 1, 3), Decimal(1000), Decimal(1000), Decimal(0), False),)
    result = metrics.exposure(marks)

    assert result.time_exposed == Decimal(0)
    assert result.mean_weight_exposed is None
    assert result.mean_return_exposed is None
    assert result.mean_weight_all == Decimal(0)


def test_m3_entry_and_exit_on_same_session_counts_once():
    marks = (
        mks(date(2006, 1, 3), Decimal(1000), Decimal(1000), Decimal("0.10"), True),
    )
    result = metrics.exposure(marks)

    assert result.exposed == 1
    assert result.time_exposed == Decimal(1)


def test_m3_fixed_allocation_illustration():
    rules = load_rules()
    fraction = metrics.fixed_allocation_fraction(rules)
    assert fraction == Decimal("0.005") / Decimal("0.04196")
    assert (
        metrics.fixed_allocation_return(Decimal("0.10"), rules)
        == Decimal("0.10") * fraction
    )


# ---- M4: vote attribution buckets ----


def _session_bar(day: date, open_, high, low, close, volume=1_000_000):
    from replay import data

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


def test_m4_vote_attribution_counts_and_horizons():
    start = date(2006, 1, 2)
    history = tuple(
        _session_bar(start + timedelta(days=i), 100, 100, 100, 100) for i in range(50)
    )
    opens = [
        Decimal(90),
        Decimal(100),
        Decimal(102),
        Decimal(103),
        Decimal(104),
        Decimal(105),
        Decimal(110),
    ]
    closes = [Decimal(102)] + [Decimal(100)] * 6
    scored = tuple(
        _session_bar(
            start + timedelta(days=50 + i),
            opens[i],
            max(opens[i], closes[i]),
            min(opens[i], closes[i]),
            closes[i],
        )
        for i in range(7)
    )

    rows = metrics.vote_attribution(history, scored, load_rules())
    by = {(row.factor, row.vote): row for row in rows}

    f1_plus = by[("F1", 1)]
    assert f1_plus.count_h1 == 1
    assert f1_plus.mean_h1 == Decimal("0.02")  # open 102 / open 100 - 1
    assert f1_plus.mean_h5 == Decimal("0.10")  # open 110 / open 100 - 1

    for factor in ("F1", "F2", "F3", "F4", "F5"):
        factor_rows = [row for row in rows if row.factor == factor]
        assert sum(row.count_h1 for row in factor_rows) == 5
        assert sum(row.count_h5 for row in factor_rows) == 1

    empty = by[("F1", -1)]
    assert empty.count_h1 == 0
    assert empty.mean_h1 is None
    assert empty.count_h5 == 0
    assert empty.mean_h5 is None


# ---- M5: drawdown dates ----


def test_m5_tied_peak_and_trough_keep_the_first():
    sessions = [date(2006, 1, 4) + timedelta(days=i) for i in range(5)]
    marks = tuple(mks(s, Decimal(e)) for s, e in zip(sessions, [120, 120, 90, 90, 108]))
    result = metrics.drawdown(Decimal(100), marks)

    assert result.drawdown == Decimal("0.25")
    assert result.peak_session == sessions[0]  # first 120
    assert result.trough_session == sessions[2]  # first 90


def test_m5_positive_drawdown_rounded_to_zero_keeps_dates():
    sessions = [date(2006, 1, 4), date(2006, 1, 5)]
    marks = tuple(
        mks(s, Decimal(e))
        for s, e in zip(sessions, [Decimal(100), Decimal("99.999999")])
    )
    result = metrics.drawdown(Decimal(100), marks)

    assert result.drawdown > 0
    assert result.peak_session is None  # INITIAL: starting cash is the peak
    assert result.trough_session == sessions[1]


def test_m5_non_decreasing_equity_has_no_drawdown_dates():
    sessions = [date(2006, 1, 4), date(2006, 1, 5), date(2006, 1, 6)]
    marks = tuple(mks(s, Decimal(e)) for s, e in zip(sessions, [100, 105, 110]))
    result = metrics.drawdown(Decimal(100), marks)

    assert result.drawdown == Decimal(0)
    assert result.peak_session is None
    assert result.trough_session is None
