"""Performance metrics for the five-factor replay.

Pure functions over close marks, closed trades and votes: drawdown, win rate,
period returns, target hits, exposure, capital weight and the fixed-allocation
illustration, plus the vote-attribution table joined to in-block opens.

Metrics never change trades: they only read a completed ledger. The vote
attribution is a separate reporting calculation that recomputes votes from
trailing bars alone and joins them to in-block opens at horizons of one and
five sessions. Nothing here reads market data, and nothing is rounded for
computation; display rounding belongs to the report layer.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

from replay import factors
from replay.config import Rules
from replay.model import Bar


@dataclass(frozen=True, slots=True)
class MarkSnapshot:
    """One close mark reduced to what metrics need."""

    session: date
    previous_equity: Decimal
    capital_weight: Decimal
    exposed: bool
    equity: Decimal


@dataclass(frozen=True, slots=True)
class TradeSnapshot:
    """One closed trade reduced to what metrics need."""

    entry_notional: Decimal
    exit_session: date | None
    net_pnl: Decimal


@dataclass(frozen=True, slots=True)
class DrawdownResult:
    drawdown: Decimal
    peak_session: date | None
    trough_session: date | None


def drawdown(starting_cash: Decimal, marks: tuple[MarkSnapshot, ...]) -> DrawdownResult:
    """Maximum drawdown over close marks including starting cash.

    Starting cash is the initial peak; its session is reported as None
    (INITIAL). The earliest peak before the earliest tied trough is kept.
    Exact-zero drawdown carries no dates. A positive drawdown keeps its dates
    even when it rounds to zero for display.
    """
    peak_value = starting_cash
    running_peak_session = None
    peak_session: date | None = None
    max_drawdown = Decimal(0)
    trough_session: date | None = None

    for mark in marks:
        if mark.equity > peak_value:
            peak_value = mark.equity
            running_peak_session = mark.session
        current = (peak_value - mark.equity) / peak_value
        if current > max_drawdown:
            peak_session = running_peak_session
            max_drawdown = current
            trough_session = mark.session

    if max_drawdown == 0:
        return DrawdownResult(Decimal(0), None, None)
    return DrawdownResult(max_drawdown, peak_session, trough_session)


@dataclass(frozen=True, slots=True)
class WinRateResult:
    trades: int
    wins: int
    losses: int
    break_even: int
    rate: Decimal | None


def win_rate(net_pnls: tuple[Decimal, ...]) -> WinRateResult:
    """Win rate: strictly profitable trades over all closed trades.

    Break-even trades stay in the denominator. No trades means N/A.
    """
    trades = len(net_pnls)
    wins = sum(1 for pnl in net_pnls if pnl > 0)
    losses = sum(1 for pnl in net_pnls if pnl < 0)
    rate = Decimal(wins) / Decimal(trades) if trades else None
    return WinRateResult(trades, wins, losses, trades - wins - losses, rate)


@dataclass(frozen=True, slots=True)
class PeriodResult:
    label: str
    start_equity: Decimal
    end_equity: Decimal
    dollars: Decimal
    percent: Decimal
    target_dollars: Decimal
    hit: bool


def period_returns(
    starting_cash: Decimal,
    marks: tuple[MarkSnapshot, ...],
    target: Decimal,
    period_of: Callable[[date], str],
) -> tuple[PeriodResult, ...]:
    """Marked-to-market period returns in chronological first-appearance order.

    A period starts at the previous period's end equity (starting cash for the
    first) and ends at its last close. Zero-activity months are retained. The
    hit flag is computed from the unrounded percent: exactly the target is a
    hit, anything below is a miss even if it rounds to the target.
    """
    groups: dict[str, list[MarkSnapshot]] = {}
    order: list[str] = []
    for mark in marks:
        key = period_of(mark.session)
        if key not in groups:
            groups[key] = []
            order.append(key)
        groups[key].append(mark)

    results: list[PeriodResult] = []
    start_equity = starting_cash
    for key in order:
        period_marks = groups[key]
        end_equity = period_marks[-1].equity
        dollars = end_equity - start_equity
        percent = end_equity / start_equity - Decimal(1)
        results.append(
            PeriodResult(
                label=key,
                start_equity=start_equity,
                end_equity=end_equity,
                dollars=dollars,
                percent=percent,
                target_dollars=start_equity * target,
                hit=percent >= target,
            )
        )
        start_equity = end_equity
    return tuple(results)


def realized_period_returns(
    trades: tuple[TradeSnapshot, ...],
    labels: tuple[str, ...],
    period_of: Callable[[date | None], str],
) -> tuple[Decimal, ...]:
    """Realized net PnL per period as a percent of the trades' entry notionals.

    Periods without an exit contribute zero. Trades still open are excluded;
    only exits dated inside the block count. Realized and marked views can
    differ by month while agreeing over the whole flat-to-flat block.
    """
    sums: dict[str, Decimal] = {}
    notionals: dict[str, Decimal] = {}
    for trade in trades:
        if trade.exit_session is None:
            continue
        key = period_of(trade.exit_session)
        sums[key] = sums.get(key, Decimal(0)) + trade.net_pnl
        notionals[key] = notionals.get(key, Decimal(0)) + trade.entry_notional

    results: list[Decimal] = []
    for label in labels:
        notional = notionals.get(label, Decimal(0))
        if notional > 0:
            results.append(sums.get(label, Decimal(0)) / notional)
        else:
            results.append(Decimal(0))
    return tuple(results)


@dataclass(frozen=True, slots=True)
class ExposureResult:
    sessions: int
    exposed: int
    time_exposed: Decimal
    mean_weight_exposed: Decimal | None
    mean_weight_all: Decimal
    mean_return_exposed: Decimal | None


def exposure(marks: tuple[MarkSnapshot, ...]) -> ExposureResult:
    """Session exposure and capital weight from the daily marks.

    A session counts once if shares were held immediately before or after
    opening execution. Overnight weight uses prior-close position value over
    prior equity; a new entry uses actual entry notional over prior equity.
    Mean exposed-session return is over net daily portfolio returns.
    """
    sessions = len(marks)
    exposed_marks = [mark for mark in marks if mark.exposed]
    exposed = len(exposed_marks)
    time_exposed = Decimal(exposed) / Decimal(sessions) if sessions else Decimal(0)

    mean_weight_all = (
        sum((mark.capital_weight for mark in marks), Decimal(0)) / Decimal(sessions)
        if sessions
        else Decimal(0)
    )

    if exposed:
        mean_weight_exposed = sum(
            (mark.capital_weight for mark in exposed_marks), Decimal(0)
        ) / Decimal(exposed)
        mean_return_exposed = sum(
            (mark.equity / mark.previous_equity - Decimal(1) for mark in exposed_marks),
            Decimal(0),
        ) / Decimal(exposed)
    else:
        mean_weight_exposed = None
        mean_return_exposed = None

    return ExposureResult(
        sessions,
        exposed,
        time_exposed,
        mean_weight_exposed,
        mean_weight_all,
        mean_return_exposed,
    )


def cost_fraction(rules: Rules) -> Decimal:
    """Transaction cost as a Decimal fraction, per side."""
    return Decimal(rules.cost_bps_per_side) / Decimal(10000)


def fixed_allocation_fraction(rules: Rules) -> Decimal:
    """Base risk fraction over the base stop-loss fraction including costs.

    risk_fraction / (stop_fraction + cost * (2 - stop_fraction)); about 11.92%
    at base costs. This proportionally scales an already costed benchmark with
    no second fee or rebalancing.
    """
    cost = cost_fraction(rules)
    return rules.risk_fraction / (
        rules.stop_fraction + cost * (Decimal(2) - rules.stop_fraction)
    )


def fixed_allocation_return(benchmark_net_return: Decimal, rules: Rules) -> Decimal:
    """Illustrative scaled benchmark return from a fixed starting allocation.

    Multiply the benchmark's net block return by the base risk fraction
    divided by the base stop-loss fraction including costs; the rest is
    zero-interest cash.
    """
    return benchmark_net_return * fixed_allocation_fraction(rules)


@dataclass(frozen=True, slots=True)
class AttributionRow:
    factor: str
    vote: int
    count_h1: int
    mean_h1: Decimal | None
    count_h5: int
    mean_h5: Decimal | None


def vote_attribution(
    history: tuple[Bar, ...], scored: tuple[Bar, ...], rules: Rules
) -> tuple[AttributionRow, ...]:
    """Gross stock returns grouped by each factor vote at horizons one and five.

    The return for session t runs from open(t+1) to open(t+1+h); only pairs
    wholly inside the scored block are used, so no cross-boundary price ever
    enters a diagnostic. Votes are recomputed from trailing bars alone, after
    all decisions are complete. Buckets without observations keep count zero
    and a None mean.
    """
    n = len(scored)
    window = tuple(history) + tuple(scored)
    history_len = len(history)

    session_votes: list[dict[str, int] | None] = []
    for i in range(n):
        session_bars = window[: history_len + i + 1]
        votes = factors.votes(session_bars, rules)
        session_votes.append(
            {vote.factor: vote.vote for vote in votes} if votes is not None else None
        )

    rows: list[AttributionRow] = []
    for factor in ("F1", "F2", "F3", "F4", "F5"):
        for vote in (-1, 0, 1):
            h1_returns: list[Decimal] = []
            h5_returns: list[Decimal] = []
            for i, votes_at in enumerate(session_votes):
                if votes_at is None or votes_at.get(factor) != vote:
                    continue
                if i + 2 <= n - 1:
                    h1_returns.append(
                        scored[i + 2].open / scored[i + 1].open - Decimal(1)
                    )
                if i + 6 <= n - 1:
                    h5_returns.append(
                        scored[i + 6].open / scored[i + 1].open - Decimal(1)
                    )
            rows.append(
                AttributionRow(
                    factor=factor,
                    vote=vote,
                    count_h1=len(h1_returns),
                    mean_h1=(
                        sum(h1_returns, Decimal(0)) / Decimal(len(h1_returns))
                        if h1_returns
                        else None
                    ),
                    count_h5=len(h5_returns),
                    mean_h5=(
                        sum(h5_returns, Decimal(0)) / Decimal(len(h5_returns))
                        if h5_returns
                        else None
                    ),
                )
            )
    return tuple(rows)
