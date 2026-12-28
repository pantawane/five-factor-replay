"""R1 and R2: deterministic position sizing, stops, costs and drawdown halting.

Every expectation is hand-computed from the synthetic worksheet in
docs/VERIFICATION.md (decision close $100, score +2, 10 bps per side) and
checked with exact Decimal arithmetic before any display rounding. Fixtures
are invented prices; no market data is opened.
"""

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from replay.config import Rules, load_rules, validate_rules
from replay.risk import (
    check_drawdown,
    exit_plan,
    size_position,
    trade_result,
)

TODAY = date(2006, 1, 3)
CLOSE = Decimal(100)
EQUITY = Decimal(100000)
CASH = Decimal(100000)


def current_rules() -> Rules:
    return load_rules()


# ---- R1: position sizing and the approved worksheet ----


def test_hand_worksheet_matches_spec() -> None:
    result = size_position(TODAY, CLOSE, EQUITY, CASH, current_rules())

    assert result.cap_price == Decimal(102)
    assert result.risk_budget == Decimal(500)
    assert result.loss_per_share_at_cap == Decimal("4.27992")
    assert result.risk_quantity == 116
    assert result.exposure_quantity == 196
    assert result.cash_quantity == 979
    assert result.quantity == 116
    assert result.affordable
    assert result.planned_loss_at_cap == Decimal("496.47072")


def test_entry_at_100_stop_96_normal_stop_loss() -> None:
    plan = exit_plan(Decimal(100), 116, current_rules())
    assert plan.stop_price == Decimal(96)
    assert plan.entry_cost == Decimal("11.60")
    assert plan.exit_cost == Decimal("11.136")
    assert plan.planned_loss == Decimal("486.736")


def test_fill_at_cap_planned_loss() -> None:
    plan = exit_plan(Decimal(102), 116, current_rules())
    assert plan.stop_price == Decimal("97.92")
    assert plan.entry_cost == Decimal("11.832")
    assert plan.exit_cost == Decimal("11.35872")
    assert plan.planned_loss == Decimal("496.47072")


def test_gap_exit_at_90_loss_and_overshoot() -> None:
    outcome = trade_result(Decimal(100), 116, Decimal(90), EQUITY, current_rules())
    assert outcome.entry_cost == Decimal("11.60")
    assert outcome.exit_cost == Decimal("10.44")
    assert outcome.price_pnl == Decimal(-1160)
    assert outcome.net_pnl == Decimal("-1182.04")
    assert outcome.risk_budget == Decimal(500)
    assert outcome.overshoot == Decimal("682.04")
    assert outcome.breached is True


def test_ordinary_exit_at_110_is_a_win_without_breach() -> None:
    outcome = trade_result(Decimal(100), 116, Decimal(110), EQUITY, current_rules())
    assert outcome.entry_cost == Decimal("11.60")
    assert outcome.exit_cost == Decimal("12.76")
    assert outcome.price_pnl == Decimal(1160)
    assert outcome.net_pnl == Decimal("1135.64")
    assert outcome.overshoot == Decimal(0)
    assert outcome.breached is False


def test_normal_stop_within_budget_is_not_a_breach() -> None:
    outcome = trade_result(Decimal(100), 116, Decimal(96), EQUITY, current_rules())
    assert outcome.net_pnl == Decimal("-486.736")
    assert outcome.overshoot == Decimal(0)
    assert outcome.breached is False


def test_loss_exactly_equal_to_budget_is_not_a_breach() -> None:
    # A breach requires the loss to strictly exceed the budget.
    outcome = trade_result(
        Decimal(200), 10, Decimal(100), Decimal(200600), current_rules()
    )
    assert outcome.risk_budget == Decimal(1003)
    assert outcome.net_pnl == Decimal(-1003)
    assert outcome.overshoot == Decimal(0)
    assert outcome.breached is False


def test_loss_one_cent_above_budget_is_a_breach() -> None:
    outcome = trade_result(
        Decimal(200), 10, Decimal(100), Decimal(200599), current_rules()
    )
    assert outcome.risk_budget == Decimal("1002.995")
    assert outcome.net_pnl == Decimal(-1003)
    assert outcome.overshoot == Decimal("0.005")
    assert outcome.breached is True


def test_zero_affordable_shares_skips_order() -> None:
    result = size_position(TODAY, Decimal(100000), EQUITY, CASH, current_rules())
    assert result.cap_price == Decimal(102000)
    assert result.cash_quantity == 0
    assert result.quantity == 0
    assert not result.affordable


def test_zero_costs() -> None:
    result = size_position(
        TODAY, CLOSE, EQUITY, CASH, replace(current_rules(), cost_bps_per_side=0)
    )
    assert result.loss_per_share_at_cap == Decimal("4.08")
    assert result.risk_quantity == 122
    assert result.exposure_quantity == 196
    assert result.cash_quantity == 980
    assert result.quantity == 122


def test_doubled_costs() -> None:
    result = size_position(
        TODAY, CLOSE, EQUITY, CASH, replace(current_rules(), cost_bps_per_side=20)
    )
    assert result.loss_per_share_at_cap == Decimal("4.47984")
    assert result.risk_quantity == 111
    assert result.quantity == 111


def test_each_position_cap_binds_independently() -> None:
    base = size_position(TODAY, CLOSE, EQUITY, CASH, current_rules())
    assert base.quantity == base.risk_quantity == 116
    assert base.risk_quantity < base.exposure_quantity < base.cash_quantity

    # A generous risk budget lets the exposure cap bind.
    loose_risk = replace(current_rules(), risk_fraction=Decimal("0.10"))
    result = size_position(TODAY, CLOSE, EQUITY, CASH, loose_risk)
    assert result.risk_quantity > result.exposure_quantity
    assert result.quantity == result.exposure_quantity == 196

    # Scarce cash lets the cash cap bind.
    result = size_position(TODAY, CLOSE, EQUITY, Decimal("5105.10"), current_rules())
    assert result.cash_quantity < result.risk_quantity
    assert result.quantity == result.cash_quantity == 50


def test_exact_cap_divisions_floor_to_the_exact_share() -> None:
    result = size_position(
        TODAY,
        CLOSE,
        Decimal(10200),
        Decimal(10200),
        replace(current_rules(), cost_bps_per_side=0, stop_fraction=Decimal("0.10")),
    )
    assert result.cap_price == Decimal(102)
    assert result.loss_per_share_at_cap == Decimal("10.20")
    assert result.risk_quantity == 5  # 51 / 10.20 exactly
    assert result.exposure_quantity == 20  # 2040 / 102 exactly
    assert result.cash_quantity == 100  # 10200 / 102 exactly
    assert result.quantity == 5


def test_quantity_is_fixed_before_the_next_open_is_known() -> None:
    at_the_close = size_position(TODAY, CLOSE, EQUITY, CASH, current_rules())
    # The size decided at this close cannot change with the next opening:
    # the cap derives only from the decision close.
    assert at_the_close.quantity == 116
    assert at_the_close.cap_price == Decimal(102)
    assert Decimal(102) <= at_the_close.cap_price  # exact cap fills
    assert Decimal("102.01") > at_the_close.cap_price  # above cap expires


# ---- R2: drawdown halt ----


def test_drawdown_below_threshold_stays_active() -> None:
    state = check_drawdown(Decimal(100000), Decimal(90001), current_rules())
    assert state.peak == Decimal(100000)
    assert state.equity == Decimal(90001)
    assert state.drawdown == Decimal("0.09999")
    assert state.halted is False
    assert state.triggered is False


def test_drawdown_at_exact_threshold_halts() -> None:
    state = check_drawdown(Decimal(100000), Decimal(90000), current_rules())
    assert state.drawdown == Decimal("0.10")
    assert state.halted is True
    assert state.triggered is True


def test_drawdown_beyond_threshold_halts() -> None:
    state = check_drawdown(Decimal(100000), Decimal(89999), current_rules())
    assert state.drawdown == Decimal("0.10001")
    assert state.halted is True
    assert state.triggered is True


def test_halt_latches_until_the_next_independent_block() -> None:
    state = check_drawdown(Decimal(100000), Decimal(90000), current_rules())
    assert state.halted is True
    rebounded = check_drawdown(state.peak, Decimal(95000), current_rules(), halted=True)
    assert rebounded.halted is True
    assert rebounded.triggered is False
    assert rebounded.drawdown == Decimal("0.05")
    assert rebounded.peak == Decimal(100000)


def test_new_high_clears_drawdown_without_a_halt() -> None:
    state = check_drawdown(Decimal(100000), Decimal(110000), current_rules())
    assert state.peak == Decimal(110000)
    assert state.drawdown == Decimal(0)
    assert state.halted is False


def test_fresh_block_begins_unhalted() -> None:
    state = check_drawdown(EQUITY, EQUITY, current_rules())
    assert state.drawdown == Decimal(0)
    assert state.halted is False
    assert state.triggered is False


# ---- settings validation ----


def test_default_rules_pass_validation() -> None:
    validate_rules(current_rules())


@pytest.mark.parametrize(
    "changes",
    [
        {"initial_cash_usd": Decimal(0)},
        {"initial_cash_usd": Decimal(-100)},
        {"monthly_target": Decimal("-0.005")},
        {"cost_bps_per_side": -5},
        {"risk_fraction": Decimal(0)},
        {"risk_fraction": Decimal("1.5")},
        {"stop_fraction": Decimal(0)},
        {"stop_fraction": Decimal(1)},
        {"entry_weight_cap": Decimal(0)},
        {"entry_weight_cap": Decimal("1.5")},
        {"opening_premium_cap": Decimal("-0.01")},
        {"halt_drawdown": Decimal(0)},
        {"halt_drawdown": Decimal(1)},
        {"entry_score": 0, "exit_score": 0},
        {"entry_score": 0, "exit_score": 2},
        {"entry_score": 6},
        {"exit_score": -6},
        {"trend_sessions": 0},
        {"momentum_sessions": 0},
        {"recent_range_sessions": 0},
        {"prior_range_sessions": 0},
        {"volume_sessions": 0},
        {"gap_sessions": 0},
        {"trend_threshold": Decimal(0)},
        {"momentum_threshold": Decimal("-0.01")},
        {"quiet_ratio": Decimal(0)},
        {"quiet_ratio": Decimal("1.25"), "wide_ratio": Decimal("0.80")},
        {"volume_ratio": Decimal(0)},
        {"gap_threshold": Decimal("-0.005")},
    ],
)
def test_invalid_settings_are_rejected(changes: dict) -> None:
    with pytest.raises(ValueError, match="invalid rules"):
        validate_rules(replace(current_rules(), **changes))


def test_load_rules_rejects_invalid_settings(tmp_path) -> None:
    bad = tmp_path / "bad.toml"
    bad.write_text(
        'symbol = "GOOG"\n'
        "initial_cash_usd = -100000\n"
        "monthly_target = 0.005\n"
        "cost_bps_per_side = 10\n"
        "risk_fraction = 0.005\n"
        "stop_fraction = 0.04\n"
        "entry_weight_cap = 0.20\n"
        "opening_premium_cap = 0.02\n"
        "halt_drawdown = 0.10\n"
        "entry_score = 2\n"
        "exit_score = 0\n"
        "trend_sessions = 50\n"
        "trend_threshold = 0.01\n"
        "momentum_sessions = 10\n"
        "momentum_threshold = 0.02\n"
        "recent_range_sessions = 5\n"
        "prior_range_sessions = 20\n"
        "quiet_ratio = 0.80\n"
        "wide_ratio = 1.25\n"
        "volume_sessions = 20\n"
        "volume_ratio = 1.50\n"
        "gap_sessions = 10\n"
        "gap_threshold = 0.005\n"
    )
    with pytest.raises(ValueError, match="initial_cash_usd"):
        load_rules(bad)
