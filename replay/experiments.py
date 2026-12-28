"""Ten-scenario sensitivity matrix for one scored block.

Scenarios
---------
base
    All five votes active at the rules' cost per side (10 bps).
no F1 .. no F5
    Leave-one-out: one vote forced to zero, everything else identical.
cost 0 bps / cost 20 bps
    All votes active; cost per side changed and sizing recomputed at each rate.
buy and hold
    Benchmark: whole shares bought at the open following the first scored close with affordable
    cash including cost, sold at the final close with cost; unspent cash earns
    no return and the benchmark is exempt from strategy stops.
fixed allocation
    Illustration: buy-and-hold net block return scaled by the fixed base
    allocation fraction (about 11.92% at base costs); the rest is cash.

Every scenario shares the block's dates, warm-up history, initial capital
and risk settings. Only the named intervention differs; strategy parameters
are never tuned here.

Vote neutralization
-------------------
run_block recomputes votes from trailing bars and exposes no vote-injection
parameter, so a leave-one-out run temporarily wraps replay.factors.votes to
force the named factor's vote to zero for the duration of the run. The
wrapper is restored unconditionally; the engine, the strategy and the rules
are never modified.
"""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal
from math import floor
from pathlib import Path

from replay import factors
from replay.config import Rules, load_rules
from replay.data import load_block
from replay.engine import RunResult, run_block
from replay.metrics import (
    AttributionRow,
    MarkSnapshot,
    cost_fraction,
    drawdown,
    exposure,
    fixed_allocation_return,
    vote_attribution,
    win_rate,
)
from replay.model import Bar, Vote

FACTORS = ("F1", "F2", "F3", "F4", "F5")


@dataclass(frozen=True, slots=True)
class ScenarioResult:
    """One completed scenario of the ten-scenario matrix.

    `run` is the full engine ledger for the eight strategy scenarios and None
    for the two benchmarks, which are computed analytically.
    """

    label: str
    kind: str
    vote_neutralized: str | None
    cost_bps_per_side: int
    starting_cash: Decimal
    final_cash: Decimal
    final_equity: Decimal
    net_return: Decimal
    net_dollars: Decimal
    total_costs: Decimal
    trades: int
    wins: int
    break_even: int
    win_rate: Decimal | None
    max_drawdown: Decimal
    peak_session: date | None
    trough_session: date | None
    time_exposed: Decimal
    mean_weight_exposed: Decimal | None
    mean_weight_all: Decimal
    mean_return_exposed: Decimal | None
    run: RunResult | None


@dataclass(frozen=True, slots=True)
class BlockExperiment:
    """One block's ten-scenario matrix plus its vote-attribution table."""

    block: str
    rules: Rules
    history: tuple[Bar, ...]
    scored: tuple[Bar, ...]
    scenarios: tuple[ScenarioResult, ...]
    attribution: tuple[AttributionRow, ...]

    @property
    def base(self) -> ScenarioResult:
        return self.scenarios[0]


def neutralize_vote(
    votes: tuple[Vote, ...] | None, factor: str
) -> tuple[Vote, ...] | None:
    """Return votes with exactly the named factor forced to zero.

    None stays None. Every other vote keeps its measure, threshold, vote and
    reason, so only the named factor's contribution to the score changes.
    """
    if votes is None:
        return None
    return tuple(
        replace(existing, vote=0) if existing.factor == factor else existing
        for existing in votes
    )


@contextmanager
def _neutralizing(factor: str | None):
    """Temporarily force one factor's vote to zero inside a run_block call.

    The engine looks up replay.factors.votes on every scored session, so
    replacing it for the duration of the run neutralizes that factor in
    every decision. The original function is restored unconditionally.
    """
    if factor is None:
        yield
        return
    original = factors.votes

    def neutralized(bars: tuple[Bar, ...], rules: Rules):
        return neutralize_vote(original(bars, rules), factor)

    factors.votes = neutralized
    try:
        yield
    finally:
        factors.votes = original


def run_scenario(
    history: tuple[Bar, ...],
    scored: tuple[Bar, ...],
    rules: Rules,
    block: str,
    *,
    label: str,
    kind: str,
    vote_neutralized: str | None = None,
    cost_bps_per_side: int | None = None,
) -> ScenarioResult:
    """Run one scenario: base, one leave-one-out vote, or one cost variant."""
    scenario_rules = (
        rules
        if cost_bps_per_side is None
        else replace(rules, cost_bps_per_side=cost_bps_per_side)
    )
    with _neutralizing(vote_neutralized):
        run = run_block(history, scored, scenario_rules, block=block)
    return _scenario_result(label, kind, vote_neutralized, scenario_rules, run)


def _scenario_result(
    label: str,
    kind: str,
    vote_neutralized: str | None,
    rules: Rules,
    run: RunResult,
) -> ScenarioResult:
    marks = tuple(
        MarkSnapshot(
            mark.session,
            mark.previous_equity,
            mark.capital_weight,
            mark.exposed,
            mark.equity,
        )
        for mark in run.marks
    )
    closed_pnls = tuple(
        trade.net_pnl for trade in run.trades if trade.net_pnl is not None
    )
    drawdown_result = drawdown(rules.initial_cash_usd, marks)
    rate_result = win_rate(closed_pnls)
    exposure_result = exposure(marks)
    net_return = (run.final_equity - rules.initial_cash_usd) / rules.initial_cash_usd
    return ScenarioResult(
        label=label,
        kind=kind,
        vote_neutralized=vote_neutralized,
        cost_bps_per_side=rules.cost_bps_per_side,
        starting_cash=rules.initial_cash_usd,
        final_cash=run.final_cash,
        final_equity=run.final_equity,
        net_return=net_return,
        net_dollars=run.final_equity - rules.initial_cash_usd,
        total_costs=run.total_costs,
        trades=len(run.trades),
        wins=rate_result.wins,
        break_even=rate_result.break_even,
        win_rate=rate_result.rate,
        max_drawdown=drawdown_result.drawdown,
        peak_session=drawdown_result.peak_session,
        trough_session=drawdown_result.trough_session,
        time_exposed=exposure_result.time_exposed,
        mean_weight_exposed=exposure_result.mean_weight_exposed,
        mean_weight_all=exposure_result.mean_weight_all,
        mean_return_exposed=exposure_result.mean_return_exposed,
        run=run,
    )


def _buy_and_hold(scored: tuple[Bar, ...], rules: Rules) -> ScenarioResult:
    """Whole shares at the open after the first scored close, sold at the final close, both
    cost sides charged; the strategy's stops never apply to the benchmark."""
    cost = cost_fraction(rules)
    if len(scored) < 2:
        return replace(
            cash_benchmark(scored, rules),
            label="buy and hold",
            cost_bps_per_side=rules.cost_bps_per_side,
        )
    opening = scored[1].open
    closing = scored[-1].close
    quantity = floor(rules.initial_cash_usd / (opening * (Decimal(1) + cost)))
    entry_cost = opening * quantity * cost
    exit_cost = closing * quantity * cost
    net_dollars = quantity * (closing - opening) - entry_cost - exit_cost
    net_return = net_dollars / rules.initial_cash_usd
    ending_equity = rules.initial_cash_usd + net_dollars
    # Use the same fills and net result. Keep intermediate closes for the
    # shared drawdown and exposure functions, including the final exit fee.
    idle_cash = rules.initial_cash_usd - opening * quantity - entry_cost
    previous_equity = rules.initial_cash_usd
    prior_price = opening
    daily = [
        MarkSnapshot(
            scored[0].session, previous_equity, Decimal(0), False, previous_equity
        )
    ]
    for i, bar in enumerate(scored[1:], 1):
        equity = (
            ending_equity if i == len(scored) - 1 else idle_cash + quantity * bar.close
        )
        daily.append(
            MarkSnapshot(
                bar.session,
                previous_equity,
                quantity * prior_price / previous_equity,
                quantity > 0,
                equity,
            )
        )
        previous_equity, prior_price = equity, bar.close
    marks = tuple(daily)
    drawdown_result = drawdown(rules.initial_cash_usd, marks)
    utilization = exposure(marks)
    return ScenarioResult(
        label="buy and hold",
        kind="benchmark",
        vote_neutralized=None,
        cost_bps_per_side=rules.cost_bps_per_side,
        starting_cash=rules.initial_cash_usd,
        final_cash=ending_equity,
        final_equity=ending_equity,
        net_return=net_return,
        net_dollars=net_dollars,
        total_costs=entry_cost + exit_cost,
        trades=0,
        wins=0,
        break_even=0,
        win_rate=None,
        max_drawdown=drawdown_result.drawdown,
        peak_session=drawdown_result.peak_session,
        trough_session=drawdown_result.trough_session,
        time_exposed=utilization.time_exposed,
        mean_weight_exposed=utilization.mean_weight_exposed,
        mean_weight_all=utilization.mean_weight_all,
        mean_return_exposed=utilization.mean_return_exposed,
        run=None,
    )


def cash_benchmark(scored: tuple[Bar, ...], rules: Rules) -> ScenarioResult:
    """Cash benchmark: cash earns zero return, trades nothing and costs nothing.

    Kept as one of the ten actual scenarios; fixed allocation is a separate
    illustrative comparison and must never replace it.
    """
    return ScenarioResult(
        label="cash",
        kind="benchmark",
        vote_neutralized=None,
        cost_bps_per_side=rules.cost_bps_per_side,
        starting_cash=rules.initial_cash_usd,
        final_cash=rules.initial_cash_usd,
        final_equity=rules.initial_cash_usd,
        net_return=Decimal(0),
        net_dollars=Decimal(0),
        total_costs=Decimal(0),
        trades=0,
        wins=0,
        break_even=0,
        win_rate=None,
        max_drawdown=Decimal(0),
        peak_session=None,
        trough_session=None,
        time_exposed=Decimal(0),
        mean_weight_exposed=None,
        mean_weight_all=Decimal(0),
        mean_return_exposed=None,
        run=None,
    )


def fixed_allocation_illustration(
    buy_and_hold: ScenarioResult, rules: Rules
) -> ScenarioResult:
    """Illustrative scaled benchmark: net return times the fixed base
    allocation fraction (about 11.92% at base costs); the rest is cash.

    Deliberately outside the ten scenarios: it scales the already costed
    buy-and-hold benchmark with no second fee or rebalancing.
    """
    net_return = fixed_allocation_return(buy_and_hold.net_return, rules)
    return ScenarioResult(
        label="fixed allocation",
        kind="illustrative",
        vote_neutralized=None,
        cost_bps_per_side=rules.cost_bps_per_side,
        starting_cash=rules.initial_cash_usd,
        final_cash=rules.initial_cash_usd * (Decimal(1) + net_return),
        final_equity=rules.initial_cash_usd * (Decimal(1) + net_return),
        net_return=net_return,
        net_dollars=net_return * rules.initial_cash_usd,
        total_costs=Decimal(0),
        trades=0,
        wins=0,
        break_even=0,
        win_rate=None,
        max_drawdown=Decimal(0),
        peak_session=None,
        trough_session=None,
        time_exposed=Decimal(0),
        mean_weight_exposed=None,
        mean_weight_all=Decimal(0),
        mean_return_exposed=None,
        run=None,
    )


def run_matrix(
    history: tuple[Bar, ...],
    scored: tuple[Bar, ...],
    rules: Rules | None = None,
    block: str = "dev",
) -> BlockExperiment:
    """Run the ten-scenario matrix for one block.

    base, five leave-one-out votes, two cost variants, then the two
    benchmarks: ten labeled scenarios sharing the same block, dates, history,
    initial capital and risk settings.
    """
    if rules is None:
        rules = load_rules()

    scenarios: list[ScenarioResult] = [
        run_scenario(history, scored, rules, block, label="base", kind="base")
    ]
    scenarios.extend(
        run_scenario(
            history,
            scored,
            rules,
            block,
            label=f"no {factor}",
            kind="leave_one_out",
            vote_neutralized=factor,
        )
        for factor in FACTORS
    )
    scenarios.extend(
        (
            run_scenario(
                history,
                scored,
                rules,
                block,
                label="cost 0 bps",
                kind="cost_variant",
                cost_bps_per_side=0,
            ),
            run_scenario(
                history,
                scored,
                rules,
                block,
                label="cost 20 bps",
                kind="cost_variant",
                cost_bps_per_side=20,
            ),
        )
    )
    cash = cash_benchmark(scored, rules)
    buy_and_hold = _buy_and_hold(scored, rules)
    scenarios.extend((cash, buy_and_hold))
    attribution = vote_attribution(history, scored, rules)
    return BlockExperiment(
        block=block,
        rules=rules,
        history=history,
        scored=scored,
        scenarios=tuple(scenarios),
        attribution=attribution,
    )


def full_minus_omitted(
    base: ScenarioResult, scenario: ScenarioResult
) -> dict[str, Decimal | int]:
    """Full run minus the omitted-vote run: net return and maximum drawdown
    in percentage points, plus the closed trade count delta. Positive net
    return means the full strategy earned more in this block."""
    return {
        "net_return_pp": (base.net_return - scenario.net_return) * Decimal(100),
        "max_drawdown_pp": (base.max_drawdown - scenario.max_drawdown) * Decimal(100),
        "trade_count_delta": base.trades - scenario.trades,
    }


def vote_activity(
    history: tuple[Bar, ...], scored: tuple[Bar, ...], rules: Rules
) -> dict[str, int]:
    """Scored sessions where each factor's vote is nonzero in the base run."""
    counts = {factor: 0 for factor in FACTORS}
    window = tuple(history) + tuple(scored)
    history_len = len(history)
    for i in range(len(scored)):
        votes = factors.votes(window[: history_len + i + 1], rules)
        if votes is None:
            continue
        for vote in votes:
            if vote.vote != 0:
                counts[vote.factor] += 1
    return counts


def run_block_experiments(root: Path, block: str = "dev") -> BlockExperiment:
    """Load a released block and run its ten scenarios."""
    history, scored = load_block(root, block)
    return run_matrix(history, scored, block=block)
