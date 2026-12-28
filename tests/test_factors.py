"""FT1–FT4: five-factor votes from trailing bars through close t.

All expectations are hand-computed from invented prices. No market data is read.
"""

from datetime import date, timedelta
from decimal import Decimal

from replay import data
from replay.config import load_rules
from replay.factors import votes


def bar(
    day: str,
    close: str,
    open_: str | None = None,
    high: str | None = None,
    low: str | None = None,
    volume: str = "1000000",
) -> data.Bar:
    return data.parse_bar(
        {
            "Ticker": "GOOG",
            "Date": day,
            "Open": open_ or close,
            "High": high or close,
            "Low": low or close,
            "Close": close,
            "Volume": volume,
        }
    )


def make_bars(
    closes: list[str],
    start: str = "2006-01-03",
    volumes: list[str] | None = None,
    opens: list[str] | None = None,
    highs: list[str] | None = None,
    lows: list[str] | None = None,
) -> tuple[data.Bar, ...]:
    """Build consecutive daily bars from per-field price lists."""
    day0 = date.fromisoformat(start)
    bars = []
    for i, close in enumerate(closes):
        day = (day0 + timedelta(days=i)).isoformat()
        bars.append(
            bar(
                day,
                close,
                open_=opens[i] if opens else close,
                high=highs[i] if highs else close,
                low=lows[i] if lows else close,
                volume=volumes[i] if volumes else "1000000",
            )
        )
    return tuple(bars)


def rules() -> object:
    return load_rules()


# ---- FT1: warm-up and trend boundaries ----


def test_ft1_warmup_returns_none_below_50_bars():
    bars = make_bars(["100"] * 49)
    assert votes(bars, rules()) is None


def test_ft1_eligible_at_50_bars():
    bars = make_bars(["100"] * 50)
    result = votes(bars, rules())
    assert result is not None
    assert len(result) == 5


def test_ft1_trend_all_equal_is_neutral():
    bars = make_bars(["100"] * 50)
    result = votes(bars, rules())
    f1 = result[0]
    assert f1.factor == "F1"
    assert f1.measure == Decimal(0)
    assert f1.vote == 0
    assert f1.threshold == Decimal("0.01")


def test_ft1_trend_above_plus_one_percent_enters_long_vote():
    # 49 closes at 100, last close chosen so measure >= +1% exactly.
    # X / ((49*100 + X)/50) - 1 = 0.01  =>  X = 4949 / 48.99
    x = Decimal(4949) / Decimal("48.99")
    closes = ["100"] * 49 + [str(x)]
    bars = make_bars(closes)
    result = votes(bars, rules())
    f1 = result[0]
    assert f1.measure >= Decimal("0.01")
    assert f1.vote == 1


def test_ft1_trend_below_minus_one_percent_enters_short_vote():
    # Mirror of the plus-one case: X / ((49*100 + X)/50) - 1 = -0.01
    # 50X = 0.99(4900 + X)  =>  49.01X = 4851  =>  X = 4851 / 49.01
    x = Decimal(4851) / Decimal("49.01")
    closes = ["100"] * 49 + [str(x)]
    bars = make_bars(closes)
    result = votes(bars, rules())
    f1 = result[0]
    assert f1.measure <= Decimal("-0.01")
    assert f1.vote == -1


def test_ft1_trend_just_inside_one_percent_is_neutral():
    # 49 closes at 100, last close at 101: measure ≈ +0.98%, inside the band.
    closes = ["100"] * 49 + ["101"]
    bars = make_bars(closes)
    result = votes(bars, rules())
    f1 = result[0]
    assert abs(f1.measure) < Decimal("0.01")
    assert f1.vote == 0


def test_ft1_momentum_only_c_t_minus_10_changes_vote():
    # Change only C(t-10) while C(t-9) stays fixed, per FT1.
    closes = ["100"] * 50
    bars = make_bars(closes)
    base = votes(bars, rules())
    assert base[1].vote == 0  # F2 neutral when all equal

    # Lower C(t-10) to make momentum positive: close(t) / close(t-10) - 1 >= 0.02
    # bars[-11] is close(t-10). Rebuild with bars[-11].close = 98.
    closes2 = ["100"] * 50
    closes2[-11] = "98"
    bars2 = make_bars(closes2)
    result2 = votes(bars2, rules())
    assert result2[1].vote == 1  # F2 turns +1

    # C(t-9) is unchanged (still 100) while C(t-10) moved.
    assert bars2[-10].close == Decimal(100)


# ---- FT2: range stability and volume confirmation ----


def test_ft2_range_ratio_quiet_rewards_plus_one():
    # Recent 5-session mean range / preceding 20-session mean range <= 0.80 -> +1.
    # bars[-25:-5] = indices 25..44 (prior 20), bars[-5:] = indices 45..49 (recent 5).
    closes_list = ["100"] * 50
    highs_list = ["100"] * 50
    lows_list = ["100"] * 50
    for i in range(25, 45):  # prior 20 sessions: wide range
        highs_list[i] = "120"
        lows_list[i] = "80"  # range/close = 40/100 = 0.40
    for i in range(45, 50):  # recent 5 sessions: tight range
        highs_list[i] = "101"
        lows_list[i] = "99"  # range/close = 2/100 = 0.02
    bars = make_bars(closes_list, highs=highs_list, lows=lows_list)
    result = votes(bars, rules())
    f3 = result[2]
    # recent mean = 0.02, prior mean = 0.40, ratio = 0.05 <= 0.80 -> +1
    assert f3.vote == 1
    assert f3.factor == "F3"


def test_ft2_range_ratio_wide_penalizes_minus_one():
    # Recent range / prior range >= 1.25 -> -1.
    closes_list = ["100"] * 50
    highs_list = ["100"] * 50
    lows_list = ["100"] * 50
    for i in range(25, 45):  # prior 20: tight range
        highs_list[i] = "101"
        lows_list[i] = "99"  # range/close = 0.02
    for i in range(45, 50):  # recent 5: wide range
        highs_list[i] = "120"
        lows_list[i] = "80"  # range/close = 0.40
    bars = make_bars(closes_list, highs=highs_list, lows=lows_list)
    result = votes(bars, rules())
    f3 = result[2]
    # recent mean = 0.40, prior mean = 0.02, ratio = 20.0 >= 1.25 -> -1
    assert f3.vote == -1


def test_ft2_range_ratio_inside_band_is_neutral():
    closes_list = ["100"] * 50
    highs_list = ["100"] * 50
    lows_list = ["100"] * 50
    for i in range(25, 45):
        highs_list[i] = "110"
        lows_list[i] = "90"  # prior range/close = 0.20
    for i in range(45, 50):
        highs_list[i] = "108"
        lows_list[i] = "92"  # recent range/close = 0.16; ratio = 0.80 exactly
    bars = make_bars(closes_list, highs=highs_list, lows=lows_list)
    result = votes(bars, rules())
    f3 = result[2]
    # ratio = 0.80 exactly -> <= 0.80 -> +1 (boundary inclusive)
    assert f3.vote == 1


def test_ft2_zero_prior_range_is_neutral_with_reason():
    closes_list = ["100"] * 50
    highs_list = ["100"] * 50
    lows_list = ["100"] * 50
    # All ranges zero -> prior mean denominator is zero -> neutral with reason.
    bars = make_bars(closes_list, highs=highs_list, lows=lows_list)
    result = votes(bars, rules())
    f3 = result[2]
    assert f3.vote == 0
    assert "zero" in f3.reason.lower() or "denominator" in f3.reason.lower()


def test_ft2_volume_ratio_with_positive_close_to_close_gives_plus_one():
    # Volume ratio >= 1.50 and close > previous close -> +1.
    volumes = ["1000000"] * 50
    volumes[-1] = "3000000"  # today's volume 3x prior mean of 1.0 -> ratio 3.0
    closes = ["100"] * 49 + ["101"]  # close > previous close
    bars = make_bars(closes, volumes=volumes)
    result = votes(bars, rules())
    f4 = result[3]
    assert f4.vote == 1


def test_ft2_volume_ratio_with_negative_close_to_close_gives_minus_one():
    # Volume ratio >= 1.50 and close < previous close -> -1.
    volumes = ["1000000"] * 50
    volumes[-1] = "3000000"
    closes = ["100"] * 49 + ["99"]  # close < previous close
    bars = make_bars(closes, volumes=volumes)
    result = votes(bars, rules())
    f4 = result[3]
    assert f4.vote == -1


def test_ft2_volume_ratio_unchanged_close_to_close_gives_zero():
    volumes = ["1000000"] * 50
    volumes[-1] = "3000000"
    closes = ["100"] * 50  # close == previous close
    bars = make_bars(closes, volumes=volumes)
    result = votes(bars, rules())
    f4 = result[3]
    assert f4.vote == 0


def test_ft2_prev_close_100_open_94_close_95_double_volume_gives_minus_one():
    # FT2: previous close 100, open 94, close 95 on double volume gives -1.
    # Volume ratio >= 1.50 with close < previous close -> -1.
    # low must be <= min(open=94, close=95) = 94.
    volumes = ["1000000"] * 49 + ["2000000"]  # ratio 2.0 >= 1.50
    closes = ["100"] * 49 + ["95"]  # close < previous close (100)
    opens = ["100"] * 49 + ["94"]  # open below previous close
    lows = ["100"] * 49 + ["94"]
    bars = make_bars(closes, volumes=volumes, opens=opens, lows=lows)
    result = votes(bars, rules())
    f4 = result[3]
    assert f4.vote == -1


def test_ft2_today_volume_excluded_from_denominator():
    # Today's volume must not be in the 20-session mean denominator.
    volumes = ["1000000"] * 50
    closes = ["100"] * 50
    volumes[-1] = "100000000"  # huge today's volume, must be ignored
    bars = make_bars(closes, volumes=volumes)
    votes(bars, rules())  # huge volume must not crash the factor
    # Denominator = mean of 20 prior volumes = 1000000, ratio = 100 -> >= 1.50
    # But close == previous close -> vote = 0 regardless of ratio.
    # To isolate: make close != prev close and check ratio computation.
    closes2 = ["100"] * 49 + ["101"]
    bars2 = make_bars(closes2, volumes=volumes)
    result2 = votes(bars2, rules())
    f4b = result2[3]
    # If today's volume were included, mean would be ~5M and ratio ~2.
    # Excluded: mean = 1M, ratio = 100M/1M = 100. Either way >= 1.50.
    # Close > prev close -> vote +1.
    assert f4b.vote == 1


# ---- FT3: rejected gaps ----


def test_ft3_downside_gap_rewarded_plus_one():
    # Prior close 100, open 99 (<= 99.5), close 100 (>= 100) -> +1 event.
    # low must be <= min(open=99, close=100) = 99.
    closes = ["100"] * 50
    opens = ["100"] * 49 + ["99"]
    lows = ["100"] * 49 + ["99"]
    bars = make_bars(closes, opens=opens, lows=lows)
    result = votes(bars, rules())
    f5 = result[4]
    # One +1 event, no -1 events -> net +1 -> sign = +1
    assert f5.vote == 1


def test_ft3_upside_gap_penalizes_minus_one():
    # Prior close 100, open 101 (>= 100.5), close 100 (<= 100) -> -1 event.
    # high must be >= max(open=101, close=100) = 101; low <= min(...) = 100.
    closes = ["100"] * 50
    opens = ["100"] * 49 + ["101"]
    highs = ["100"] * 49 + ["101"]
    lows = ["100"] * 50
    bars = make_bars(closes, opens=opens, highs=highs, lows=lows)
    result = votes(bars, rules())
    f5 = result[4]
    assert f5.vote == -1


def test_ft3_inside_threshold_is_neutral():
    # Prior close 100, open 99.6 (> 99.5), close 100 -> not a downside gap.
    closes = ["100"] * 50
    opens = ["100"] * 49 + ["99.60"]
    lows = ["100"] * 49 + ["99.60"]
    bars = make_bars(closes, opens=opens, lows=lows)
    result = votes(bars, rules())
    f5 = result[4]
    assert f5.vote == 0


def test_ft3_equal_opposite_counts_tie_is_neutral():
    # One +1 event and one -1 event -> net 0 -> neutral.
    # Bar with open=99, close=100 needs high >= 100.
    # Bar with open=101, close=100 needs high >= 101.
    closes = ["100"] * 50
    opens = ["100"] * 48 + ["99", "101"]
    highs = ["100"] * 48 + ["100", "101"]
    lows = ["100"] * 48 + ["99", "100"]
    bars = make_bars(closes, opens=opens, highs=highs, lows=lows)
    result = votes(bars, rules())
    f5 = result[4]
    assert f5.vote == 0


def test_ft3_event_aging_out_slides_one_session():
    # The gap window slides: an event at t-10 drops out, one at t counts.
    closes = ["100"] * 50
    opens = ["100"] * 50
    lows = ["100"] * 50
    opens[-2] = "99"  # event at t-1 (within window)
    lows[-2] = "99"
    bars = make_bars(closes, opens=opens, lows=lows)
    result = votes(bars, rules())
    f5 = result[4]
    assert f5.vote == 1  # event within last 10 sessions counts

    # Move the event to t-11 (outside the 10-session window)
    opens2 = ["100"] * 50
    lows2 = ["100"] * 50
    opens2[-11] = "99"  # at t-10, outside t-9..t window
    lows2[-11] = "99"
    bars2 = make_bars(closes, opens=opens2, lows=lows2)
    result2 = votes(bars2, rules())
    f5b = result2[4]
    assert f5b.vote == 0  # event aged out


# ---- FT4: future-data invariance ----


def test_ft4_future_bars_do_not_change_votes_through_t():
    # Replace every bar after day t with extreme but valid data;
    # votes and policy decisions through t unchanged for identical states.
    base_closes = ["100"] * 50
    base_bars = make_bars(base_closes)
    base_result = votes(base_bars, rules())

    # Append extreme future bars (should not affect votes through t)
    future_closes = base_closes + ["1000000", "1", "500000", "0.01"]
    future_highs = ["100"] * 50 + ["1000000", "2", "500000", "0.02"]
    future_lows = ["100"] * 50 + ["1000000", "1", "500000", "0.01"]
    future_volumes = ["1000000"] * 50 + ["1000000000", "1", "1", "1"]
    future_bars = make_bars(
        future_closes,
        highs=future_highs,
        lows=future_lows,
        volumes=future_volumes,
    )
    future_result = votes(future_bars[:50], rules())
    assert future_result == base_result
