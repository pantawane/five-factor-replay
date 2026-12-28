"""S1: every combination of five ternary votes across flat and long states.

243 vote vectors per position state. Threshold inclusivity, no short, no
duplicate buy, halted and just-sold overrides.
"""

from datetime import date
from decimal import Decimal
from itertools import product

import pytest

from replay.config import load_rules
from replay.factors import Vote
from replay.model import Decision
from replay.policy import decision


def rules() -> object:
    return load_rules()


def make_votes(vector: tuple[int, ...]) -> tuple[Vote, ...]:
    today = date(2006, 1, 3)
    return tuple(
        Vote(
            session=today,
            factor=f"F{i + 1}",
            measure=Decimal(0),
            threshold=Decimal(0),
            vote=v,
            reason="synthetic",
        )
        for i, v in enumerate(vector)
    )


# ---- S1: 243 vectors x flat/long ----


@pytest.mark.parametrize("vector", list(product((-1, 0, 1), repeat=5)))
def test_s1_flat_state_threshold_inclusivity(vector):
    votes_t = make_votes(vector)
    score = sum(v.vote for v in votes_t)
    d = decision(votes_t, "FLAT", halted=False, just_exited=False, rules=rules())

    if score >= 2:
        assert d.action == "BUY", f"flat score={score} should BUY"
        assert d.score == score
    else:
        assert d.action == "STAY OUT", f"flat score={score} should STAY OUT"
        assert d.score == score


@pytest.mark.parametrize("vector", list(product((-1, 0, 1), repeat=5)))
def test_s1_long_state_threshold_inclusivity(vector):
    votes_t = make_votes(vector)
    score = sum(v.vote for v in votes_t)
    d = decision(votes_t, "LONG", halted=False, just_exited=False, rules=rules())

    if score <= 0:
        assert d.action == "SELL", f"long score={score} should SELL"
        assert d.score == score
    else:
        assert d.action == "HOLD", f"long score={score} should HOLD"
        assert d.score == score


def test_s1_no_short_sales_while_flat():
    # Even a score of -5 flat never produces a SELL.
    votes_t = make_votes((-1, -1, -1, -1, -1))
    d = decision(votes_t, "FLAT", halted=False, just_exited=False, rules=rules())
    assert d.action == "STAY OUT"
    assert d.score == -5


def test_s1_no_duplicate_buy_while_long():
    # While long, even score = +5 never produces a second BUY.
    votes_t = make_votes((1, 1, 1, 1, 1))
    d = decision(votes_t, "LONG", halted=False, just_exited=False, rules=rules())
    assert d.action == "HOLD"
    assert d.score == 5


def test_s1_halted_overrides_all_votes():
    # HALTED overrides all votes: no BUY even at score = +5.
    votes_t = make_votes((1, 1, 1, 1, 1))
    d = decision(votes_t, "FLAT", halted=True, just_exited=False, rules=rules())
    assert d.action == "STAY OUT"
    assert "halt" in d.reason.lower()

    # While long and halted, no HOLD either — but policy only decides new orders.
    d2 = decision(votes_t, "LONG", halted=True, just_exited=False, rules=rules())
    assert d2.action == "STAY OUT"


def test_s1_just_exited_blocks_reentry_today():
    # Flat with score >= +2 but already exited today -> STAY OUT, no re-entry.
    votes_t = make_votes((1, 1, 1, 1, 1))
    d = decision(votes_t, "FLAT", halted=False, just_exited=True, rules=rules())
    assert d.action == "STAY OUT"
    assert "exited" in d.reason.lower() or "re-entry" in d.reason.lower()

    # While long, just_exited should not force a sell (it's about re-entry).
    d2 = decision(votes_t, "LONG", halted=False, just_exited=True, rules=rules())
    assert d2.action == "HOLD"


def test_s1_boundary_exactly_plus_two_enters_buy():
    # score exactly +2 (entry_score) -> BUY when flat.
    votes_t = make_votes((1, 1, 0, 0, 0))
    d = decision(votes_t, "FLAT", halted=False, just_exited=False, rules=rules())
    assert d.action == "BUY"
    assert d.score == 2


def test_s1_boundary_exactly_zero_exits_long():
    # score exactly 0 (exit_score) -> SELL when long.
    votes_t = make_votes((0, 0, 0, 0, 0))
    d = decision(votes_t, "LONG", halted=False, just_exited=False, rules=rules())
    assert d.action == "SELL"
    assert d.score == 0


def test_s1_boundary_score_plus_one_long_holds():
    # score +1 > 0 -> HOLD when long.
    votes_t = make_votes((1, 0, 0, 0, 0))
    d = decision(votes_t, "LONG", halted=False, just_exited=False, rules=rules())
    assert d.action == "HOLD"
    assert d.score == 1


def test_s1_boundary_score_one_flat_stays_out():
    # score +1 < 2 -> STAY OUT when flat.
    votes_t = make_votes((1, 0, 0, 0, 0))
    d = decision(votes_t, "FLAT", halted=False, just_exited=False, rules=rules())
    assert d.action == "STAY OUT"
    assert d.score == 1


def test_s1_decision_is_immutable_record():
    votes_t = make_votes((1, 1, 0, 0, 0))
    d = decision(votes_t, "FLAT", halted=False, just_exited=False, rules=rules())
    assert isinstance(d, Decision)
    assert d.order_id is None
    assert d.session == date(2006, 1, 3)
    assert d.state_before == "FLAT"
