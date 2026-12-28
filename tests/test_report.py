"""H1: report generation produces deterministic, accurate, safe artifacts.

All expectations are hand-computed from the spec's arithmetic on synthetic
fixtures; the dev smoke test reuses the released development block.
"""

from __future__ import annotations

import csv
import json
from datetime import date, timedelta
from decimal import Decimal

import pytest

from replay import data
from replay.config import load_rules
from replay.experiments import run_matrix
from replay.report import generate_report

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


def experiment(closes, opens=None):
    rules = load_rules()
    hist = history(50, date(2006, 1, 12))
    scored = scored_bars(closes, opens)
    return run_matrix(hist, scored, rules, block="dev")


ARTIFACTS = [
    "decisions.csv",
    "orders.csv",
    "trades.csv",
    "equity.csv",
    "periods.csv",
    "scenarios.csv",
    "metrics.json",
    "manifest.json",
    "index.html",
]


# ---- H1: artifacts exist ----


def test_report_writes_all_nine_artifacts(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    for name in ARTIFACTS:
        path = out / name
        assert path.exists(), f"missing artifact: {name}"
        assert path.stat().st_size > 0, f"empty artifact: {name}"


def test_report_manifest_lists_all_artifacts(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    manifest = json.loads((out / "manifest.json").read_text())
    assert set(manifest["artifacts"]) == set(ARTIFACTS)
    assert manifest["block"] == "dev"
    for name in ARTIFACTS:
        assert manifest["hashes"][name]
        assert (out / name).read_bytes().hex()  # readable


# ---- H1: decisions.csv ----


def test_report_decisions_csv(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    rows = list(csv.DictReader((out / "decisions.csv").open()))
    assert len(rows) == 3
    assert rows[0]["session"] == "2006-01-13"
    assert rows[0]["action"] == "BUY"
    assert rows[0]["score"] == "2"
    assert rows[0]["order_id"] is not None and rows[0]["order_id"] != ""
    assert rows[2]["action"] == "STAY OUT"
    assert rows[2]["reason"] == "END_OF_BLOCK: no new orders on the last session"


# ---- H1: orders.csv ----


def test_report_orders_csv_links_to_trades(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    rows = list(csv.DictReader((out / "orders.csv").open()))
    buy = next(r for r in rows if r["side"] == "BUY")
    assert buy["status"] == "FILLED"
    assert buy["quantity"] == "114"
    assert buy["fill_price"] == "102"
    assert buy["trade_id"] is not None and buy["trade_id"] != ""
    assert buy["decision_session"] == "2006-01-13"
    assert buy["submitted_session"] == "2006-01-13"
    assert buy["resolved_session"] == "2006-01-14"


# ---- H1: trades.csv ----


def test_report_trades_csv_hand_computed(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    rows = list(csv.DictReader((out / "trades.csv").open()))
    assert len(rows) == 1
    trade = rows[0]
    assert trade["trade_id"] == "T-0001"
    assert trade["entry_session"] == "2006-01-14"
    assert trade["entry_price"] == "102"
    assert trade["quantity"] == "114"
    assert trade["exit_session"] == "2006-01-15"
    assert trade["exit_price"] == "103"
    assert trade["net_pnl"] == "90.63"
    assert trade["breached"] == "False"
    assert trade["exit_reason"] == "FINAL"


# ---- H1: equity.csv ----


def test_report_equity_csv_daily_marks(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    rows = list(csv.DictReader((out / "equity.csv").open()))
    assert len(rows) == 3
    assert rows[0]["session"] == "2006-01-13"
    assert rows[0]["exposed"] in ("True", "False")
    assert rows[0]["capital_weight"] != ""
    assert rows[-1]["session"] == "2006-01-15"
    assert rows[-1]["equity"] != ""


# ---- H1: periods.csv ----


def test_report_periods_csv(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    rows = list(csv.DictReader((out / "periods.csv").open()))
    assert len(rows) >= 1
    for row in rows:
        assert row["label"] != ""
        assert row["start_equity"] != ""
        assert row["end_equity"] != ""
        assert row["dollars"] != ""
        assert row["percent"] != ""
        assert row["target_dollars"] != ""
        assert row["hit"] in ("True", "False")


# ---- H1: scenarios.csv ----


def test_report_scenarios_csv(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    rows = list(csv.DictReader((out / "scenarios.csv").open()))
    assert len(rows) == 10
    labels = [row["label"] for row in rows]
    assert labels == [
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
    base = rows[0]
    assert base["kind"] == "base"
    assert base["net_dollars"] == "90.63"
    assert base["trades"] == "1"
    cash = rows[8]
    assert cash["kind"] == "benchmark"
    assert cash["net_dollars"] == "0"
    assert cash["trades"] == "0"


# ---- H1: metrics.json - 15 vote rows ----


def test_report_metrics_json_attribution_rows(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    metrics = json.loads((out / "metrics.json").read_text())
    rows = metrics["attribution"]
    assert len(rows) == 15
    factors = {row["factor"] for row in rows}
    assert factors == {"F1", "F2", "F3", "F4", "F5"}
    for row in rows:
        assert row["vote"] in (-1, 0, 1)
        assert "count_h1" in row and "count_h5" in row
        assert row["mean_h1"] is None or isinstance(row["mean_h1"], (int, float, str))
        assert row["mean_h5"] is None or isinstance(row["mean_h5"], (int, float, str))


def test_report_metrics_json_scenarios_match_scenarios_csv(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    metrics = json.loads((out / "metrics.json").read_text())
    csv_rows = list(csv.DictReader((out / "scenarios.csv").open()))
    json_scenarios = metrics["scenarios"]
    assert len(json_scenarios) == len(csv_rows) == 10
    for json_row, csv_row in zip(json_scenarios, csv_rows):
        assert json_row["label"] == csv_row["label"]
        assert json_row["net_dollars"] == csv_row["net_dollars"]
        assert json_row["trades"] == csv_row["trades"]
        assert json_row["max_drawdown"] == csv_row["max_drawdown"]


# ---- H1: no trades / N/A handling ----


def test_report_no_trades_uses_na(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(100), Decimal(100), Decimal(100)])
    generate_report(exp, out)
    rows = list(csv.DictReader((out / "trades.csv").open()))
    assert rows == []
    metrics = json.loads((out / "metrics.json").read_text())
    base = metrics["scenarios"][0]
    assert base["win_rate"] is None or base["win_rate"] == "N/A"
    assert base["trades"] == "0"


def test_report_zero_drawdown_no_dates(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(100), Decimal(100), Decimal(100)])
    generate_report(exp, out)
    metrics = json.loads((out / "metrics.json").read_text())
    base = metrics["scenarios"][0]
    assert base["max_drawdown"] == "0"
    assert base["peak_session"] in (None, "N/A", "")
    assert base["trough_session"] in (None, "N/A", "")


# ---- H1: negative returns ----


def test_report_negative_return_displayed(tmp_path):
    out = tmp_path / "results" / "dev"
    # Rise through entry, fill at 102, then close below entry.
    exp = experiment([Decimal(102), Decimal(102), Decimal(99)])
    generate_report(exp, out)
    metrics = json.loads((out / "metrics.json").read_text())
    base = metrics["scenarios"][0]
    assert Decimal(base["net_return"]) < 0
    assert Decimal(base["net_dollars"]) < 0


# ---- H1: HTML escaping / no script injection ----


def test_report_html_escapes_reasons_and_has_no_network(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    html_text = (out / "index.html").read_text()
    assert "<script" not in html_text.lower()
    assert "http://" not in html_text and "https://" not in html_text
    assert "src=" not in html_text.lower() or "svg" in html_text.lower()
    # Reasons containing HTML-ish text must be escaped.
    assert "&lt;" in html_text or "<script" not in html_text


# ---- H1: DEVELOPMENT DATA label ----


def test_report_html_labels_development_data(tmp_path):
    out = tmp_path / "results" / "dev"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out)
    html_text = (out / "index.html").read_text()
    assert "DEVELOPMENT DATA" in html_text


# ---- H1: determinism ----


def test_report_deterministic_bytes(tmp_path):
    out_a = tmp_path / "a"
    out_b = tmp_path / "b"
    exp = experiment([Decimal(102), Decimal(102), Decimal(103)])
    generate_report(exp, out_a)
    generate_report(exp, out_b)
    for name in ARTIFACTS:
        assert (out_a / name).read_bytes() == (out_b / name).read_bytes()


# ---- H1: dev block smoke test on released data ----


def test_report_dev_block_runs_on_released_data(tmp_path):
    from pathlib import Path as _P

    from replay.data import load_block

    history_bars, scored = load_block(_P.cwd(), "dev")
    exp = run_matrix(history_bars, scored, block="dev")
    out = tmp_path / "results" / "dev"
    generate_report(exp, out)
    for name in ARTIFACTS:
        assert (out / name).exists()
    metrics = json.loads((out / "metrics.json").read_text())
    assert len(metrics["attribution"]) == 15
    assert len(metrics["scenarios"]) == 10
    check_ledgers(out)


def test_drawdown_keeps_peak_before_trough_after_recovery():
    from replay.metrics import MarkSnapshot, drawdown

    marks = tuple(
        MarkSnapshot(
            date(2006, 1, day), Decimal(100), Decimal(0), False, Decimal(value)
        )
        for day, value in enumerate([110, 88, 120], 1)
    )
    result = drawdown(Decimal(100), marks)
    assert result.peak_session == date(2006, 1, 1)
    assert result.trough_session == date(2006, 1, 2)
    assert result.drawdown == Decimal("0.2")


def test_nested_decimals_and_manifest_integrity(tmp_path):
    import hashlib

    from replay.report import _json

    value = Decimal("123456789123456789123456789.12345678901234567890")
    assert json.loads(_json([{"v": [value, Decimal("1E-12"), Decimal("-0.00")]}]))[0][
        "v"
    ] == ["123456789123456789123456789.1234567890123456789", "0.000000000001", "0"]
    exp = experiment([102, 102, 103])
    generate_report(exp, tmp_path)
    manifest = json.loads((tmp_path / "manifest.json").read_bytes())
    digest = manifest["hashes"].pop("manifest.json")
    payload = (json.dumps(manifest, sort_keys=True, indent=2) + "\n").encode()
    assert digest == hashlib.sha256(payload).hexdigest()
    for name, expected in manifest["hashes"].items():
        content = (tmp_path / name).read_bytes()
        assert "\r" not in content.decode("utf8")
        assert hashlib.sha256(content).hexdigest() == expected
    m = json.loads((tmp_path / "metrics.json").read_bytes())
    assert m["hits"] == 0
    assert m["months"][0]["realized"] == m["months"][0]["dollars"] == "90.63"


def test_missing_artifact_prevents_publication(tmp_path, monkeypatch):
    from replay import report

    out = tmp_path / "dev"
    exp = experiment([102, 102, 103])
    original = report._write_staged

    def omit(path, content):
        if path.name != "orders.csv":
            original(path, content)

    monkeypatch.setattr(report, "_write_staged", omit)
    with pytest.raises(FileNotFoundError, match="orders.csv"):
        generate_report(exp, out)
    assert not out.exists()
    out.mkdir()
    (out / "index.html").write_bytes(b"old")
    with pytest.raises(FileNotFoundError):
        generate_report(exp, out)
    assert list(out.iterdir()) == [out / "index.html"]
    assert (out / "index.html").read_bytes() == b"old"


def test_hostile_reason_is_text_and_csv_roundtrips(tmp_path):
    from dataclasses import replace

    exp = experiment([102, 102, 99])
    decisions = exp.base.run.decisions
    reason = '<script>alert("x")</script>&' + "x" * 2048
    decisions[0] = replace(decisions[0], reason=reason)
    generate_report(exp, tmp_path)
    page = (tmp_path / "index.html").read_text(encoding="utf8")
    assert "&lt;script&gt;" in page and "<script" not in page
    assert "-$" in page and "0 / 1" in page
    assert (
        next(csv.DictReader((tmp_path / "decisions.csv").read_text().splitlines()))[
            "reason"
        ]
        == reason
    )


def test_benchmark_displays_daily_exposure_and_intermediate_loss(tmp_path):
    exp = experiment([200, 80, 110], [200, 100, 110])
    generate_report(exp, tmp_path)
    benchmark = json.loads((tmp_path / "metrics.json").read_bytes())["scenarios"][-1]
    # 999 shares, 99.90 entry cost, 0.10 idle cash.
    assert Decimal(benchmark["time_exposed"]) == Decimal(2) / 3
    assert benchmark["max_drawdown"] == "0.200799"
    assert Decimal(benchmark["mean_weight_exposed"]) > Decimal("0.99")
    assert Decimal("0.66") < Decimal(benchmark["mean_weight_all"]) < Decimal("0.67")
    assert benchmark["mean_return_exposed"] is not None


def test_swap_failure_restores_last_complete_report(tmp_path, monkeypatch):
    from pathlib import Path

    dest = tmp_path / "dev"
    generate_report(experiment([102, 102, 103]), dest)
    before = {name: (dest / name).read_bytes() for name in ARTIFACTS}
    original = Path.rename

    def fail_new(path, target):
        if path.name == "new" and target == dest:
            raise PermissionError("simulated publication failure")
        return original(path, target)

    monkeypatch.setattr(Path, "rename", fail_new)
    with pytest.raises(PermissionError, match="publication failure"):
        generate_report(experiment([100, 100, 100]), dest)
    assert before == {name: (dest / name).read_bytes() for name in ARTIFACTS}


def check_ledgers(folder):
    def load(name):
        return list(
            csv.DictReader((folder / name).read_text(encoding="utf8").splitlines())
        )

    metrics = json.loads((folder / "metrics.json").read_bytes())
    base = metrics["scenarios"][0]
    trades = load("trades.csv")
    orders = {row["order_id"]: row for row in load("orders.csv")}
    decisions = {row["session"]: row for row in load("decisions.csv")}
    for order in orders.values():
        if order["side"] == "BUY":
            d = decisions[order["decision_session"]]
            assert d["action"] == "BUY" and d["order_id"] == order["order_id"]
            if order["status"] != "SKIPPED":
                assert d["session"] < order["resolved_session"]
    net = Decimal(0)
    for trade in trades:
        entry = orders[trade["entry_order_id"]]
        exit_order = orders[trade["exit_order_id"]]
        assert entry["trade_id"] == exit_order["trade_id"] == trade["trade_id"]
        profit = (
            (Decimal(exit_order["fill_price"]) - Decimal(entry["fill_price"]))
            * int(trade["quantity"])
            - Decimal(entry["cost"])
            - Decimal(exit_order["cost"])
        )
        assert profit == Decimal(trade["net_pnl"])
        net += profit
    assert (
        net
        == Decimal(base["net_dollars"])
        == sum(Decimal(p["dollars"]) for p in load("periods.csv"))
    )
    assert net == sum(Decimal(p["realized"]) for p in metrics["years"])
    assert sum(
        Decimal(o["cost"]) for o in orders.values() if o["status"] == "FILLED"
    ) == Decimal(base["total_costs"])
    peak = Decimal(base["starting_cash"])
    worst = Decimal(0)
    marks = load("equity.csv")
    for mark in marks:
        equity = Decimal(mark["equity"])
        peak = max(peak, equity)
        worst = max(worst, (peak - equity) / peak)
    assert worst == Decimal(base["max_drawdown"])
    assert marks[-1]["equity"] == marks[-1]["cash"] == base["final_cash"]
    assert Decimal(base["starting_cash"]) + net == Decimal(base["final_cash"])


def test_first_day_cash_and_two_day_boundary(tmp_path):
    from replay.metrics import fixed_allocation_return

    exp = experiment([200, 110], [200, 100])
    b = exp.scenarios[-1]
    assert b.total_costs == Decimal("209.79")
    assert b.net_dollars == Decimal("9780.21")
    assert b.time_exposed == Decimal("0.5")
    assert b.mean_weight_all == Decimal("0.4995")
    assert not exp.base.run.orders
    generate_report(exp, tmp_path)
    m = json.loads((tmp_path / "metrics.json").read_bytes())
    assert Decimal(m["fixed_allocation"]["net_return"]) == fixed_allocation_return(
        b.net_return, exp.rules
    )
    assert all(s["pivotal"] == 0 for s in m["sensitivity"])
    single = experiment([200], [100]).scenarios[-1]
    assert single.total_costs == single.net_return == single.time_exposed == 0


def test_entry_factor_records(tmp_path):
    import html

    from replay import factors

    exp = experiment([102, 102, 103])
    generate_report(exp, tmp_path)
    trade = (
        (tmp_path / "index.html")
        .read_text(encoding="utf8")
        .split('<details class="trade">')[1]
        .split("</details>")[0]
    )
    for v in factors.votes(exp.history + exp.scored[:1], exp.rules):
        assert html.escape(v.reason) in trade
        assert format(v.measure, "f") in trade
        assert format(v.threshold, "f") in trade
    for name in (
        "Trend",
        "Momentum",
        "Range stability",
        "Volume confirmation",
        "Rejected gaps",
    ):
        assert name in trade
