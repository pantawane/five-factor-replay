"""Pure five-factor votes from trailing bars through close t.

All measures use Decimal arithmetic with unrounded comparisons. Every window
counts observed sessions through close t only — no future data ever enters a
vote. Returns None when fewer than trend_sessions bars exist (warm-up).
"""

from __future__ import annotations

from decimal import Decimal

from replay.config import Rules
from replay.model import Bar, Vote


def _mean(values: list[Decimal]) -> Decimal:
    """Arithmetic mean of Decimal values, unrounded."""
    return sum(values, Decimal(0)) / len(values)


def _sign(value: Decimal) -> int:
    """Sign of a Decimal: +1, -1, or 0."""
    if value > 0:
        return 1
    if value < 0:
        return -1
    return 0


def votes(bars: tuple[Bar, ...], rules: Rules) -> tuple[Vote, ...] | None:
    """Return the five ordered factor votes for close t, or None when warming up.

    Fewer than rules.trend_sessions bars (including t) means WARMUP: no vote,
    no order. All windows use sessions through close t only.
    """
    if len(bars) < rules.trend_sessions:
        return None

    today = bars[-1]
    closes = [b.close for b in bars]
    volumes = [b.volume for b in bars]

    # ---- F1 Trend: close / mean(last 50 closes incl. t) - 1 ----
    mean_close = _mean(closes[-rules.trend_sessions :])
    measure_f1 = today.close / mean_close - Decimal(1)
    threshold_f1 = rules.trend_threshold
    if measure_f1 >= threshold_f1:
        vote_f1 = 1
        reason_f1 = (
            f"close {today.close} is {measure_f1:.6%} above "
            f"{rules.trend_sessions}-session mean"
        )
    elif measure_f1 <= -threshold_f1:
        vote_f1 = -1
        reason_f1 = (
            f"close {today.close} is {measure_f1:.6%} below "
            f"{rules.trend_sessions}-session mean"
        )
    else:
        vote_f1 = 0
        reason_f1 = (
            f"close {today.close} is within {threshold_f1:.6%} of "
            f"{rules.trend_sessions}-session mean"
        )

    # ---- F2 Momentum: C(t) / C(t-10) - 1 (11 closes incl. today) ----
    close_t = closes[-1]
    close_t_minus_10 = closes[-(rules.momentum_sessions + 1)]
    measure_f2 = close_t / close_t_minus_10 - Decimal(1)
    threshold_f2 = rules.momentum_threshold
    if measure_f2 >= threshold_f2:
        vote_f2 = 1
        reason_f2 = f"momentum {measure_f2:.6%} >= {threshold_f2:.6%} threshold"
    elif measure_f2 <= -threshold_f2:
        vote_f2 = -1
        reason_f2 = f"momentum {measure_f2:.6%} <= -{threshold_f2:.6%} threshold"
    else:
        vote_f2 = 0
        reason_f2 = f"momentum {measure_f2:.6%} within neutral band"

    # ---- F3 Range stability: recent 5-session mean range / prior 20 (no overlap) ----
    recent_ranges = [(b.high - b.low) / b.close for b in bars[-5:]]
    prior_ranges = [(b.high - b.low) / b.close for b in bars[-25:-5]]
    recent_mean = _mean(recent_ranges)
    prior_mean = _mean(prior_ranges)
    threshold_f3 = rules.quiet_ratio
    if prior_mean == 0:
        measure_f3 = Decimal(0)
        vote_f3 = 0
        reason_f3 = "prior range mean is zero; neutral with reason"
    else:
        measure_f3 = recent_mean / prior_mean
        if measure_f3 <= rules.quiet_ratio:
            vote_f3 = 1
            reason_f3 = f"range ratio {measure_f3:.6f} <= quiet {rules.quiet_ratio}"
        elif measure_f3 >= rules.wide_ratio:
            vote_f3 = -1
            reason_f3 = f"range ratio {measure_f3:.6f} >= wide {rules.wide_ratio}"
        else:
            vote_f3 = 0
            reason_f3 = f"range ratio {measure_f3:.6f} within neutral band"

    # ---- F4 Volume confirmation: today's volume / mean of 20 prior volumes ----
    prior_volumes = [Decimal(v) for v in volumes[-21:-1]]
    mean_prior_volume = _mean(prior_volumes)
    measure_f4 = Decimal(today.volume) / mean_prior_volume
    threshold_f4 = rules.volume_ratio
    if measure_f4 >= threshold_f4:
        close_to_close = today.close / closes[-2] - Decimal(1)
        vote_f4 = _sign(close_to_close)
        if vote_f4 == 1:
            reason_f4 = (
                f"volume ratio {measure_f4:.6f} >= {threshold_f4}, "
                f"close up vs previous close"
            )
        elif vote_f4 == -1:
            reason_f4 = (
                f"volume ratio {measure_f4:.6f} >= {threshold_f4}, "
                f"close down vs previous close"
            )
        else:
            reason_f4 = (
                f"volume ratio {measure_f4:.6f} >= {threshold_f4}, "
                f"close unchanged vs previous close"
            )
    else:
        vote_f4 = 0
        reason_f4 = f"volume ratio {measure_f4:.6f} below {threshold_f4}"

    # ---- F5 Rejected gaps: downside reclaimed minus upside surrendered, last 10 ----
    gap_threshold = rules.gap_threshold
    net = 0
    for i in range(-10, 0):  # bars[-10]..bars[-1] = sessions t-9..t
        bar_i = bars[i]
        prev_close = bars[i - 1].close
        downside_limit = prev_close * (Decimal(1) - gap_threshold)
        upside_limit = prev_close * (Decimal(1) + gap_threshold)
        if bar_i.open <= downside_limit and bar_i.close >= prev_close:
            net += 1
        elif bar_i.open >= upside_limit and bar_i.close <= prev_close:
            net -= 1
    vote_f5 = _sign(Decimal(net))
    measure_f5 = Decimal(net)
    if vote_f5 == 1:
        reason_f5 = f"rejected gaps: net {net} downside reclaimed over last 10 sessions"
    elif vote_f5 == -1:
        reason_f5 = f"rejected gaps: net {net} upside surrendered over last 10 sessions"
    else:
        reason_f5 = f"rejected gaps: net {net} over last 10 sessions; tie or no events"

    return (
        Vote(today.session, "F1", measure_f1, threshold_f1, vote_f1, reason_f1),
        Vote(today.session, "F2", measure_f2, threshold_f2, vote_f2, reason_f2),
        Vote(today.session, "F3", measure_f3, threshold_f3, vote_f3, reason_f3),
        Vote(today.session, "F4", measure_f4, threshold_f4, vote_f4, reason_f4),
        Vote(today.session, "F5", measure_f5, gap_threshold, vote_f5, reason_f5),
    )
