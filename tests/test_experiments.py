"""X1: ten-scenario sensitivity matrix per block.

Base run, five leave-one-out vote neutralizations, two cost variants, and the
buy-and-hold plus fixed-allocation benchmarks: ten labeled scenarios per
block. All expectations are hand-computed from the spec's arithmetic on
synthetic fixtures; the dev smoke test reuses the released development block.

X1 checks: neutralize each vote separately on the same histories; an inactive
vote leaves the variant identical; a pivotal +2 -> +1 changes one action when
flat and none when long; two benchmark costs; ten labeled scenarios per block.
"""

import gzip
import json
import shutil
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import pytest

from replay import data, factors, protocol
from replay.config import load_rules
from replay.experiments import (
    FACTORS,
    cash_benchmark,
    fixed_allocation_illustration,
    full_minus_omitted,
    neutralize_vote,
    run_matrix,
    run_scenario,
)
from replay.metrics import fixed_allocation_fraction, fixed_allocation_return
from replay.model import Vote
from tools import prepare

START_CASH = Decimal(100000)
COST = Decimal("0.001")  # 10 bps per side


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


def session_votes(history, scored, rules):
    """Base per-session vote tallies, recomputed independently of the runner."""
    window = tuple(history) + tuple(scored)
    history_len = len(history)
    tallies = []
    for i in range(len(scored)):
        votes = factors.votes(window[: history_len + i + 1], rules)
        tallies.append({v.factor: v.vote for v in votes} if votes is not None else None)
    return tallies


LABELS = [
    "base",
    "no F1",
    "no F2",
    "no F3",
    "no F4",
    "no F5",
    "cost 0 bps",
    "cost 20 bps",
    "cash",
    "buy and hold",
]


def scored_bars(closes, opens=None, start=date(2006, 1, 13)):
    """Scored bars at consecutive dates; open defaults to close."""
    bars = []
    for i, close in enumerate(closes):
        day = start + timedelta(days=i)
        open_ = close if opens is None else opens[i]
        high = max(open_, close)
        low = min(open_, close)
        bars.append(parse(day, open_, high, low, close))
    return tuple(bars)


# ---- X1 core: ten labeled scenarios ----


def test_x1_ten_labeled_scenarios_per_block():
    rules = load_rules()
    hist = history(50, date(2006, 1, 12))
    scored = scored_bars([Decimal(100)] * 5)
    experiment = run_matrix(hist, scored, rules)

    assert experiment.block == "dev"
    assert [scenario.label for scenario in experiment.scenarios] == LABELS
    assert len(experiment.scenarios) == 10
    assert len({scenario.label for scenario in experiment.scenarios}) == 10
    assert "fixed allocation" not in [
        scenario.label for scenario in experiment.scenarios
    ]
    kinds = [scenario.kind for scenario in experiment.scenarios]
    assert kinds.count("base") == 1
    assert kinds.count("leave_one_out") == 5
    assert kinds.count("cost_variant") == 2
    assert kinds.count("benchmark") == 2
    assert all(
        scenario.starting_cash == START_CASH for scenario in experiment.scenarios
    )
    assert all(scenario.run is not None for scenario in experiment.scenarios[:8])
    assert experiment.scenarios[8].label == "cash"
    assert experiment.scenarios[8].run is None
    assert experiment.scenarios[9].label == "buy and hold"
    assert experiment.scenarios[9].run is None
    assert len(experiment.attribution) == 15
    assert {row.factor for row in experiment.attribution} == {
        "F1",
        "F2",
        "F3",
        "F4",
        "F5",
    }

    base, zero_bps, twenty_bps = (
        experiment.scenarios[0],
        experiment.scenarios[6],
        experiment.scenarios[7],
    )
    assert base.cost_bps_per_side == 10
    assert zero_bps.cost_bps_per_side == 0
    assert twenty_bps.cost_bps_per_side == 20
    for scenario, factor in zip(experiment.scenarios[1:6], FACTORS):
        assert scenario.kind == "leave_one_out"
        assert scenario.vote_neutralized == factor


def test_x1_all_scenarios_share_histories_and_dates():
    rules = load_rules()
    hist = history(50, date(2006, 1, 12))
    scored = scored_bars([Decimal(100)] * 5)
    experiment = run_matrix(hist, scored, rules)

    sessions = [bar.session for bar in scored]
    assert experiment.history is hist
    assert experiment.scored is scored
    for scenario in experiment.scenarios:
        if scenario.run is not None:
            assert scenario.run.block == "dev"
            assert [mark.session for mark in scenario.run.marks] == sessions


# ---- Neutralize each vote separately ----


def test_x1_neutralize_each_vote_separately_on_same_histories():
    rules = load_rules()
    end = date(2006, 1, 12)
    hist = history(50, end)
    scored = scored_bars([Decimal(102), Decimal(99), Decimal(101), Decimal(100)])
    tallies = session_votes(hist, scored, rules)
    base_scores = [sum(tally.values()) for tally in tallies]
    assert base_scores == [2, -1, 0, 0]

    base = run_scenario(hist, scored, rules, "dev", label="base", kind="base")
    assert [decision.score for decision in base.run.decisions] == base_scores

    for factor in FACTORS:
        variant = run_scenario(
            hist,
            scored,
            rules,
            "dev",
            label=f"no {factor}",
            kind="leave_one_out",
            vote_neutralized=factor,
        )
        expected = [
            total - tally.get(factor, 0) for total, tally in zip(base_scores, tallies)
        ]
        assert [decision.score for decision in variant.run.decisions] == expected
        assert [decision.session for decision in variant.run.decisions] == [
            decision.session for decision in base.run.decisions
        ]
        # Same histories, same block; only the named vote's contribution differs.
        assert variant.run.block == base.run.block


# ---- Inactive vote ----


def test_x1_inactive_vote_variant_is_identical():
    rules = load_rules()
    hist = history(50, date(2006, 1, 12), "100")
    scored = scored_bars([Decimal(100)] * 5)
    base = run_scenario(hist, scored, rules, "dev", label="base", kind="base")

    assert base.final_equity == START_CASH
    assert base.trades == 0
    assert base.run.orders == []
    assert base.run.decisions[0].score == 0
    assert all(decision.action == "STAY OUT" for decision in base.run.decisions)

    for factor in FACTORS:
        variant = run_scenario(
            hist,
            scored,
            rules,
            "dev",
            label=f"no {factor}",
            kind="leave_one_out",
            vote_neutralized=factor,
        )
        assert variant.final_equity == base.final_equity
        assert variant.trades == base.trades
        assert variant.run.orders == base.run.orders
        assert variant.run.decisions == base.run.decisions
        assert variant.final_cash == START_CASH


# ---- Pivotal +2 -> +1 ----


def test_x1_pivotal_flat_action_changes():
    """Flat: score +2 (F1 + F2) enters; neutralizing F1 leaves +1, so no entry."""
    rules = load_rules()
    end = date(2006, 1, 12)
    hist = history(50, end)
    scored = scored_bars(
        [Decimal(102), Decimal(103), Decimal(103), Decimal(103)],
        opens=[Decimal(102), Decimal(102), Decimal(103), Decimal(103)],
    )

    base = run_scenario(hist, scored, rules, "dev", label="base", kind="base")
    assert [decision.action for decision in base.run.decisions] == [
        "BUY",
        "HOLD",
        "HOLD",
        "STAY OUT",
    ]
    assert base.run.decisions[0].score == 2
    buy = base.run.orders[0]
    assert buy.status == "FILLED"
    assert buy.quantity == 114
    assert buy.fill_price == Decimal(102)
    assert buy.cost == Decimal("11.628")
    assert base.run.trades[0].net_pnl == Decimal("90.63")
    assert base.final_cash == START_CASH + Decimal("90.63")

    neutralized = run_scenario(
        hist,
        scored,
        rules,
        "dev",
        label="no F1",
        kind="leave_one_out",
        vote_neutralized="F1",
    )
    assert [decision.action for decision in neutralized.run.decisions] == [
        "STAY OUT",
        "STAY OUT",
        "STAY OUT",
        "STAY OUT",
    ]
    assert neutralized.run.decisions[0].score == 1  # +2 -> +1
    assert neutralized.run.orders == []
    assert neutralized.run.trades == []
    assert neutralized.final_cash == START_CASH


def test_x1_pivotal_long_action_unchanged():
    """Long: score +2 vs +1 both hold; zero action change once invested.

    History ends with 25 wide-range then 25 calm-range sessions, so F3 votes +1
    on every calm scored session. Closes of 102+ make F1 and F2 vote +1.
    """
    rules = load_rules()
    end = date(2006, 1, 12)
    history_bars = []
    for i in range(50):
        day = end - timedelta(days=49 - i)
        if i < 25:
            history_bars.append(
                parse(day, Decimal(100), Decimal(102), Decimal(98), Decimal(100))
            )
        else:
            history_bars.append(
                parse(
                    day, Decimal(100), Decimal("100.5"), Decimal("99.5"), Decimal(100)
                )
            )
    hist = tuple(history_bars)
    scored = scored_bars(
        [Decimal(102), Decimal("101.5"), Decimal(103), Decimal(103)],
        opens=[Decimal(102), Decimal(102), Decimal(103), Decimal(103)],
    )

    base = run_scenario(hist, scored, rules, "dev", label="base", kind="base")
    neutralized = run_scenario(
        hist,
        scored,
        rules,
        "dev",
        label="no F3",
        kind="leave_one_out",
        vote_neutralized="F3",
    )
    assert [decision.action for decision in base.run.decisions] == [
        "BUY",
        "HOLD",
        "HOLD",
        "STAY OUT",
    ]
    assert [decision.action for decision in neutralized.run.decisions] == [
        "BUY",
        "HOLD",
        "HOLD",
        "STAY OUT",
    ]
    assert base.run.decisions[0].score == 3
    assert neutralized.run.decisions[0].score == 2  # both enter
    assert base.run.decisions[1].score == 2
    assert neutralized.run.decisions[1].score == 1  # +2 -> +1 while long: no change
    assert base.run.trades == neutralized.run.trades
    assert base.run.trades[0].net_pnl == Decimal("90.63")


# ---- Two benchmark costs ----


def test_x1_two_benchmark_costs_change_sizing_and_costs():
    rules = load_rules()
    end = date(2006, 1, 12)
    hist = history(50, end)
    scored = scored_bars([Decimal(102), Decimal(102), Decimal(103)])

    base = run_scenario(hist, scored, rules, "dev", label="base", kind="base")
    zero = run_scenario(
        hist,
        scored,
        rules,
        "dev",
        label="cost 0 bps",
        kind="cost_variant",
        cost_bps_per_side=0,
    )
    twenty = run_scenario(
        hist,
        scored,
        rules,
        "dev",
        label="cost 20 bps",
        kind="cost_variant",
        cost_bps_per_side=20,
    )

    assert base.cost_bps_per_side == 10
    assert zero.cost_bps_per_side == 0
    assert twenty.cost_bps_per_side == 20
    assert [decision.action for decision in base.run.decisions] == [
        "BUY",
        "HOLD",
        "STAY OUT",
    ]
    assert base.run.orders[0].quantity == 114
    assert zero.run.orders[0].quantity == 120  # cheaper loss per share at zero cost
    assert twenty.run.orders[0].quantity == 109  # costlier loss per share at 20 bps
    for order in (base.run.orders[0], zero.run.orders[0], twenty.run.orders[0]):
        assert order.fill_price == Decimal(102)
    assert base.run.total_costs == Decimal("23.37")
    assert zero.run.total_costs == Decimal(0)
    assert twenty.run.total_costs == Decimal("44.69")
    assert base.run.trades[0].net_pnl == Decimal("90.63")
    assert zero.run.trades[0].net_pnl == Decimal(120)
    assert twenty.run.trades[0].net_pnl == Decimal("64.31")
    assert zero.net_return > base.net_return > twenty.net_return


# ---- Benchmarks ----


def test_x1_cash_benchmark():
    rules = load_rules()
    hist = history(50, date(2006, 1, 12))
    scored = scored_bars([Decimal(102), Decimal(102), Decimal(103)])
    experiment = run_matrix(hist, scored, rules)

    cash = experiment.scenarios[8]
    assert cash.label == "cash"
    assert cash.kind == "benchmark"
    assert cash.run is None
    assert cash.cost_bps_per_side == 10
    assert cash.starting_cash == START_CASH
    assert cash.final_cash == START_CASH
    assert cash.final_equity == START_CASH
    assert cash.net_return == Decimal(0)
    assert cash.net_dollars == Decimal(0)
    assert cash.total_costs == Decimal(0)
    assert cash.trades == 0
    assert cash.wins == 0
    assert cash.break_even == 0
    assert cash.win_rate is None
    assert cash.max_drawdown == Decimal(0)
    assert cash.peak_session is None
    assert cash.trough_session is None
    assert cash.time_exposed == Decimal(0)
    assert cash.mean_weight_exposed is None
    assert cash.mean_weight_all == Decimal(0)
    assert cash.mean_return_exposed is None


def test_x1_cash_benchmark_matches_direct_construction():
    rules = load_rules()
    scored = scored_bars([Decimal(102), Decimal(102), Decimal(103)])
    direct = cash_benchmark(scored, rules)
    from_matrix = run_matrix(history(50, date(2006, 1, 12)), scored, rules).scenarios[8]
    assert direct == from_matrix


def test_x1_buy_and_hold_benchmark():
    rules = load_rules()
    hist = history(50, date(2006, 1, 12))
    scored = scored_bars([Decimal(102), Decimal(102), Decimal(103)])
    experiment = run_matrix(hist, scored, rules)

    benchmark = experiment.scenarios[9]
    assert benchmark.label == "buy and hold"
    assert benchmark.kind == "benchmark"
    assert benchmark.run is None

    quantity = Decimal(979)  # floor(100000 / (102 * 1.001))
    entry_cost = Decimal(102) * quantity * COST
    exit_cost = Decimal(103) * quantity * COST
    net = quantity * (Decimal(103) - Decimal(102)) - entry_cost - exit_cost
    assert benchmark.net_dollars == net
    assert benchmark.net_return == net / START_CASH
    assert benchmark.total_costs == entry_cost + exit_cost
    assert benchmark.trades == 0
    assert benchmark.win_rate is None


def test_x1_fixed_allocation_stays_illustrative_outside_the_ten():
    """Fixed allocation is a separate illustrative comparison, not scenario 10."""
    rules = load_rules()
    hist = history(50, date(2006, 1, 12))
    scored = scored_bars([Decimal(102), Decimal(102), Decimal(103)])
    experiment = run_matrix(hist, scored, rules)

    assert len(experiment.scenarios) == 10
    assert "fixed allocation" not in [
        scenario.label for scenario in experiment.scenarios
    ]

    buy_and_hold = experiment.scenarios[9]
    assert buy_and_hold.label == "buy and hold"
    assert buy_and_hold.kind == "benchmark"

    fixed = fixed_allocation_illustration(buy_and_hold, rules)
    assert fixed.label == "fixed allocation"
    assert fixed.kind == "illustrative"
    assert fixed.run is None
    assert fixed.trades == 0
    assert fixed.total_costs == Decimal(0)
    assert fixed_allocation_fraction(rules) == Decimal("0.005") / Decimal("0.04196")
    assert fixed.net_return == fixed_allocation_return(buy_and_hold.net_return, rules)
    assert fixed.net_dollars == fixed.net_return * START_CASH
    assert fixed.final_equity == START_CASH * (Decimal(1) + fixed.net_return)


# ---- Comparisons ----


def test_x1_full_minus_omitted_comparison():
    rules = load_rules()
    end = date(2006, 1, 12)
    hist = history(50, end)
    scored = scored_bars([Decimal(102), Decimal(102), Decimal(103)])

    base = run_scenario(hist, scored, rules, "dev", label="base", kind="base")
    omitted = run_scenario(
        hist,
        scored,
        rules,
        "dev",
        label="no F1",
        kind="leave_one_out",
        vote_neutralized="F1",
    )
    comparison = full_minus_omitted(base, omitted)
    assert comparison["trade_count_delta"] == base.trades - omitted.trades == 1
    assert comparison["net_return_pp"] == (
        base.net_return - omitted.net_return
    ) * Decimal(100)
    assert comparison["net_return_pp"] == Decimal("0.09063")  # 90.63 / 100000 * 100


# ---- Neutralization helper ----


def test_neutralize_vote_zeroes_only_the_named_factor():
    session = date(2006, 1, 13)
    votes = (
        Vote(session, "F1", Decimal("0.02"), Decimal("0.01"), 1, "trend up"),
        Vote(session, "F2", Decimal("-0.03"), Decimal("0.02"), -1, "momentum down"),
        Vote(session, "F3", Decimal("0.5"), Decimal("0.80"), 0, "neutral"),
        Vote(session, "F4", Decimal("2.0"), Decimal("1.50"), 1, "volume up"),
        Vote(session, "F5", Decimal(1), Decimal("0.005"), 0, "tie"),
    )
    neutralized = neutralize_vote(votes, "F2")
    assert neutralized is not votes
    assert [vote.vote for vote in neutralized] == [1, 0, 0, 1, 0]
    assert [vote.factor for vote in neutralized] == ["F1", "F2", "F3", "F4", "F5"]
    assert neutralized[1].measure == votes[1].measure
    assert neutralized[1].reason == votes[1].reason
    assert neutralize_vote(None, "F1") is None
    assert neutralize_vote(votes, "F9") == votes


# ---- Dev smoke test on released data ----


def test_x1_dev_block_runs_ten_scenarios_on_released_data():
    from pathlib import Path

    from replay.data import load_block

    history, scored = load_block(Path.cwd(), "dev")
    experiment = run_matrix(history, scored, block="dev")

    assert len(experiment.scenarios) == 10
    assert [scenario.label for scenario in experiment.scenarios] == LABELS
    assert "fixed allocation" not in LABELS
    sessions = [bar.session for bar in scored]
    for scenario in experiment.scenarios[:8]:
        assert [mark.session for mark in scenario.run.marks] == sessions
    assert experiment.scenarios[8].run is None  # cash benchmark
    assert experiment.scenarios[9].run is None  # buy-and-hold benchmark
    assert len(experiment.attribution) == 15


# Release tests build every bar in memory. Never copy market inputs or receipts.
@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    root = tmp_path / "synthetic project"
    source = Path(__file__).resolve().parents[1]
    for name in ("replay", "tools"):
        shutil.copytree(
            source / name, root / name, ignore=shutil.ignore_patterns("__pycache__")
        )
    for name in ("pyproject.toml", "uv.lock", "rules.toml", "docs/SPEC.md"):
        (root / name).parent.mkdir(exist_ok=True)
        shutil.copyfile(source / name, root / name)
    days = {}
    lines = [",".join(data.FIELDS)]
    for year, name in enumerate(("history", "dev", "validation", "final"), 2005):
        dates = tuple(
            (date(year, 1, 3) + timedelta(days=i)).isoformat() for i in range(53)
        )
        days[name] = dates
        monkeypatch.setitem(data.PERIODS, name, (dates[0], dates[-1], len(dates)))
        for i, day in enumerate(dates):
            price = 100 + i % 6
            lines.append(f"GOOG,{day},{price},{price},{price},{price},1000000")
    payload = gzip.compress(("\n".join(lines) + "\n").encode(), mtime=0)
    monkeypatch.setattr(data, "SOURCE_HASH", sha256(payload).hexdigest())
    monkeypatch.setattr(prepare, "fetch", lambda: payload)
    monkeypatch.setattr(
        prepare, "calendar", lambda: {k: days[k] for k in ("history", "dev")}
    )
    monkeypatch.setattr(prepare, "stage_calendar", lambda name: {name: days[name]})
    prepare.release(root, "dev")
    protocol.evaluate(root, "dev")
    return root


def approved_validation(root):
    protocol.approve(root, "dev")
    prepare.release(root, "validation")
    protocol.evaluate(root, "validation")
    protocol.approve(root, "validation")


def frozen(root):
    approved_validation(root)
    protocol.freeze(root)
    prepare.release(root, "final")


def test_x2_reproduce_and_duplicate(sandbox):
    root = sandbox
    frozen(root)
    protocol.evaluate(root, "final")
    original = root / "results/final"
    original_log = (root / "protocol/access.jsonl").read_bytes()
    clone = protocol.reproduce(root)
    assert (root / "protocol/access.jsonl").read_bytes() == original_log
    assert clone.parent == root / "reproductions"
    assert (clone / "index.html").read_bytes() == (original / "index.html").read_bytes()
    assert protocol.reproduce(root) != clone
    with pytest.raises(ValueError, match="attempt"):
        protocol.evaluate(root, "final")
    for name in (
        "rules.toml",
        "data/dev.csv",
        "data/validation/validation.manifest.json",
        "data/final/final.csv",
        "protocol/freeze.json",
    ):
        path = root / name
        old = path.read_bytes()
        path.write_bytes(old + b" ")
        with pytest.raises(ValueError, match=path.name):
            protocol.reproduce(root)
        path.write_bytes(old)
    for name in ("orders.csv", "index.html", "metrics.json"):
        (original / name).write_bytes(b"tampered")
    with pytest.raises(ValueError) as exc:
        protocol.reproduce(root)
    assert all(
        n in str(exc.value) for n in ("orders.csv", "index.html", "metrics.json")
    )
    original.rename(root / "archived")
    with pytest.raises(ValueError, match="attempt"):
        protocol.evaluate(root, "final")


def test_x3_gates_and_crash(sandbox, monkeypatch):
    root = sandbox
    for stage in ("validation", "final"):
        with pytest.raises(ValueError, match="sealed"):
            prepare.release(root, stage)
        with pytest.raises(ValueError, match="sealed"):
            protocol.evaluate(root, stage)
    with pytest.raises(ValueError):
        protocol.freeze(root)
    approved_validation(root)
    (root / "README.md").write_text("presentation edits")
    with pytest.raises(ValueError, match="sealed"):
        prepare.release(root, "final")
    protocol.freeze(root)
    prepare.release(root, "final")
    log = root / "protocol/access.jsonl"

    def crash(*args, **kwargs):
        event = json.loads(log.read_bytes().splitlines()[-1])
        assert (event["stage"], event["operation"], event["status"]) == (
            "final",
            "evaluate",
            "attempt",
        )
        raise OSError("simulated interruption")

    with monkeypatch.context() as patch:
        patch.setattr(data, "load_block", crash)
        with pytest.raises(OSError, match="interruption"):
            protocol.evaluate(root, "final")
    assert not (root / "results/final").exists()
    with pytest.raises(ValueError, match="attempt"):
        protocol.evaluate(root, "final")
    protocol.evaluate(root, "final", recovery="Disk interruption after logging")
    assert "RECOVERY" in (root / "results/final-recovery/index.html").read_text()
    protocol.reproduce(root, label="final-recovery")
    assert [
        json.loads(line)["status"]
        for line in log.read_bytes().splitlines()
        if json.loads(line)["stage"] == "final"
        and json.loads(line)["operation"] == "evaluate"
    ] == ["attempt", "failure", "attempt", "success"]


def test_x4_drift_and_reviewed_correction(sandbox):
    root = sandbox
    engine = root / "replay/engine.py"
    correct = engine.read_bytes()
    # Model a reviewed historical revision with the actual penultimate-day defect.
    engine.write_bytes(correct.replace(b"remaining == 1 and", b"remaining == 0 and"))
    protocol.evaluate(root, "dev")
    protocol.approve(root, "dev")
    approval = (root / "protocol/dev/receipt.json").read_bytes()
    for name in (
        "rules.toml",
        "docs/SPEC.md",
        "replay/engine.py",
        "data/history.csv",
        "results/dev/orders.csv",
    ):
        p = root / name
        saved = p.read_bytes()
        changed = (
            saved.replace(b"entry_score = 2", b"entry_score = 3")
            if name == "rules.toml"
            else saved + b" "
        )
        assert changed != saved
        p.write_bytes(changed)
        with pytest.raises(ValueError, match=p.name):
            prepare.release(root, "validation")
        p.write_bytes(saved)
    prepare.release(root, "validation")
    protocol.evaluate(root, "validation")
    protocol.approve(root, "validation")
    original = (root / "results/validation/index.html").read_bytes()
    rule = root / "rules.toml"
    before = rule.read_bytes()
    rule.write_bytes(before.replace(b"entry_score = 2", b"entry_score = 3"))
    with pytest.raises(ValueError, match="rules.toml"):
        protocol.freeze(root)
    rule.write_bytes(before)
    test = root / "synthetic.py"
    test.write_text(
        "from datetime import date\nfrom replay.engine import Decision,enforce_boundary\n"
        "signal=Decision(date(2006,1,3),'FLAT',2,'BUY','entry')\n"
        "assert enforce_boundary(signal,1).action=='STAY OUT'\n"
    )
    with pytest.raises(ValueError):
        protocol.record_defect(root, "not a valid clause", "bad timing", test)
    protocol.record_defect(root, "Never queue a buy", "synthetic timing defect", test)
    engine.write_bytes(correct)
    with pytest.raises(ValueError, match="engine.py"):
        protocol.freeze(root)
    protocol.review_correction(root)
    with pytest.raises(ValueError):
        protocol.freeze(root)
    protocol.evaluate(root, "validation", corrected=True)
    protocol.approve(root, "validation-corrected")
    protocol.freeze(root)
    assert (root / "protocol/dev/receipt.json").read_bytes() == approval
    assert (root / "results/validation/index.html").read_bytes() == original
    assert "CORRECTED" in (root / "results/validation-corrected/index.html").read_text()


def test_x3_practice_isolation(sandbox):
    root = sandbox
    before = (root / "results/dev/metrics.json").read_bytes()
    shutil.copyfile(root / "rules.toml", root / "practice.toml")
    audit = (root / "protocol/access.jsonl").read_bytes()
    practice = root / "practice.toml"
    practice.write_bytes(
        practice.read_bytes().replace(b"entry_score = 2", b"entry_score = 3")
    )
    run = protocol.evaluate(root, "dev", rules_path="practice.toml")
    assert run.rules.entry_score == 3
    assert load_rules(root / "rules.toml").entry_score == 2
    assert (root / "protocol/access.jsonl").read_bytes() == audit
    assert "PRACTICE" in (root / "practice/dev/index.html").read_text()
    assert (root / "results/dev/metrics.json").read_bytes() == before
    for stage, path in (
        ("dev", "rules.toml"),
        ("validation", "practice.toml"),
        ("final", "practice.toml"),
    ):
        with pytest.raises(ValueError):
            protocol.evaluate(root, stage, rules_path=path)


def test_x3_cli_and_offline_copy_without_private_log(sandbox, monkeypatch):
    from replay.__main__ import main

    root = sandbox
    monkeypatch.chdir(root)
    assert main(["run", "--block", "final"]) == 1
    assert main(["approve", "--block", "dev"]) == 0
    prepare.release(root, "validation")
    assert main(["run", "--block", "validation"]) == 0
    assert main(["approve", "--block", "validation"]) == 0
    assert main(["freeze"]) == 0
    assert main(["freeze"]) == 1
    prepare.release(root, "final")
    assert main(["run", "--block", "final"]) == 0
    assert main(["run", "--block", "final"]) == 1
    audit = (root / "protocol/final.audit.json").read_bytes()
    assert b"reason" not in audit and b"evaluate" in audit
    frozen = protocol.verify_freeze(root)
    assert "replay/report.py" not in frozen["sources"]
    assert not any("final" in k for k in frozen["inputs"])
    assert frozen["sources"]["rules.toml"] == protocol.digest(root / "rules.toml")
    manifest = json.loads((root / "results/final/manifest.json").read_bytes())
    assert manifest["renderer_sha256"] == protocol.digest(root / "replay/report.py")
    assert len(manifest["css_sha256"]) == 64
    copy = root.parent / "offline copy"
    shutil.copytree(
        root, copy, ignore=shutil.ignore_patterns("access.jsonl", ".git", "__pycache__")
    )
    monkeypatch.chdir(copy)
    assert main(["reproduce", "--block", "final"]) == 0
    assert (copy / "results/final/index.html").read_bytes() == (
        root / "results/final/index.html"
    ).read_bytes()


def test_x3_interrupted_extraction_and_input_drift(sandbox, monkeypatch):
    root = sandbox
    protocol.approve(root, "dev")

    def fail_fetch():
        last = json.loads(
            (root / "protocol/access.jsonl").read_bytes().splitlines()[-1]
        )
        assert last["operation"] == "extract" and last["status"] == "attempt"
        raise OSError("interrupted")

    with monkeypatch.context() as patch:
        patch.setattr(prepare, "fetch", fail_fetch)
        with pytest.raises(OSError, match="interrupted"):
            prepare.release(root, "validation")
    assert not (root / "data/validation").exists()
    with pytest.raises(ValueError, match="attempt"):
        prepare.release(root, "validation")
    prepare.release(root, "validation", recovery="interrupted transfer")
    p = root / "rules.toml"
    original = p.read_bytes()
    p.write_bytes(original + b" ")
    with pytest.raises(ValueError, match="rules.toml"):
        protocol.evaluate(root, "validation")
    p.write_bytes(original)
    protocol.evaluate(root, "validation")
    protocol.approve(root, "validation")
    protocol.freeze(root)
    p.write_bytes(original + b" ")
    with monkeypatch.context() as patch:
        patch.setattr(
            prepare, "fetch", lambda: pytest.fail("download before verification")
        )
        with pytest.raises(ValueError, match="rules.toml"):
            prepare.release(root, "final")


def test_x2_prevent_stale_or_unreviewed_approval(sandbox):
    root = sandbox
    code = root / "replay/policy.py"
    saved = code.read_bytes()
    code.write_bytes(saved + b" ")
    with pytest.raises(ValueError, match="policy.py"):
        protocol.approve(root, "dev")
    code.write_bytes(saved)
    protocol.approve(root, "dev")
    with pytest.raises(FileExistsError):
        protocol.approve(root, "dev")
    with pytest.raises(ValueError, match="sealed"):
        protocol.evaluate(root, "dev")
    with pytest.raises(ValueError):
        protocol.freeze(root)
    with pytest.raises(ValueError):
        protocol.evaluate(root, "validation")
    assert not (root / "protocol/validation.evaluate.attempt").exists()


def test_x3_abrupt_exit_keeps_one_shot_guard(sandbox):
    import subprocess
    import sys

    root = sandbox
    frozen(root)
    # A separate interpreter dies before reading its first synthetic final bar.
    script = f"""
import os
from pathlib import Path
from replay import data,protocol
data.SOURCE_HASH={data.SOURCE_HASH!r}
data.PERIODS={data.PERIODS!r}
data.load_block=lambda *args:os._exit(17)
protocol.evaluate(Path.cwd(),"final")
"""
    child = subprocess.run(
        [sys.executable, "-E", "-S", "-c", script], cwd=root, timeout=30, check=False
    )
    assert child.returncode == 17
    assert not (root / "results/final").exists()
    log = root / "protocol/access.jsonl"
    assert json.loads(log.read_bytes().splitlines()[-1])["status"] == "attempt"
    with pytest.raises(ValueError, match="attempt"):
        protocol.evaluate(root, "final")
    protocol.evaluate(root, "final", recovery="Power interruption during evaluation")
    assert (root / "results/final-recovery/metrics.json").is_file()


def test_x3_crash_after_input_rename(sandbox, monkeypatch):
    root = sandbox
    protocol.approve(root, "dev")
    with monkeypatch.context() as patch:
        save = protocol._save

        def crash(path, record):
            if path.name == "validation.extract.json":
                raise OSError("receipt interrupted")
            save(path, record)

        patch.setattr(protocol, "_save", crash)
        with pytest.raises(OSError, match="interrupted"):
            prepare.release(root, "validation")
    prior = (root / "data/validation/validation.csv").read_bytes()
    with pytest.raises(ValueError):
        protocol.evaluate(root, "validation")
    with monkeypatch.context() as patch:
        patch.setattr(
            prepare, "fetch", lambda: pytest.fail("must preserve extracted data")
        )
        prepare.release(
            root, "validation", recovery="Interrupted after completed directory rename"
        )
    assert (root / "data/validation/validation.csv").read_bytes() == prior
    protocol.evaluate(root, "validation")
