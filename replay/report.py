"""Report generation for the five-factor replay.

`generate_report(experiment, out_dir)` writes the nine release artifacts under
`results/<block>/` and returns nothing. Everything is deterministic: no
timestamps, Decimal values serialized as strings, HTML escaped everywhere,
charts drawn as inline SVG with no external dependencies and no network access.

Artifacts
---------
decisions.csv   one row per scored session: session, state, score, action, reason
orders.csv      one row per order: id, side, quantity, cap, status, trigger, fill
trades.csv      one row per closed trade: entry/exit, prices, P&L, costs, breach
equity.csv      one row per mark: cash, shares, equity, peak, drawdown, exposure
periods.csv     monthly marked-to-market periods: dollars, percent, target, hit
scenarios.csv   the ten scenario summary rows from metrics.json
metrics.json    scenario summaries plus the 15-row vote-attribution table
manifest.json   artifact list with SHA-256 hashes and block identity
index.html      self-contained dark financial dashboard (inline CSS + SVG)

The dashboard never fabricates results: every number is rendered from the
completed experiment ledger and the stored metrics only.
"""

from __future__ import annotations

import csv
import hashlib
import html
import io
import json
from dataclasses import asdict, fields
from datetime import date
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import factors, policy
from replay.engine import enforce_boundary
from replay.experiments import (
    FACTORS,
    BlockExperiment,
    ScenarioResult,
    fixed_allocation_illustration,
    full_minus_omitted,
    neutralize_vote,
)
from replay.metrics import fixed_allocation_fraction, period_returns

ARTIFACTS = (
    "decisions.csv",
    "orders.csv",
    "trades.csv",
    "equity.csv",
    "periods.csv",
    "scenarios.csv",
    "metrics.json",
    "manifest.json",
    "index.html",
)


def _money(value: Decimal) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def _pct(value: Decimal) -> str:
    return f"{value * Decimal(100):+.2f}%"


def _rate(value) -> str:
    if value is None:
        return "N/A"
    return f"{value * Decimal(100):.2f}%"


def _date(value) -> str:
    return "N/A" if value is None else value.isoformat()


def _bool(value: bool) -> str:
    return "True" if value else "False"


def _na(value) -> str:
    """Render a possibly-None Decimal as a string, N/A when absent."""
    if value is None:
        return "N/A"
    return _plain(value) if isinstance(value, Decimal) else str(value)


def _escape(text: str) -> str:
    return html.escape(str(text), quote=True)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_staged(path: Path, content: str) -> None:
    """Write text atomically via a sibling staging file then rename."""
    path.parent.mkdir(parents=True, exist_ok=True)
    staged = path.with_name(path.name + ".tmp")
    staged.write_text(content, encoding="utf-8", newline="")
    staged.replace(path)


def _plain(value: Decimal) -> str:
    if not value.is_finite():
        raise ValueError("Non-finite decimal")
    if not value:
        return "0"
    text = format(value, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def _encode(value):
    if isinstance(value, Decimal):
        return _plain(value)
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Unexpected type {type(value).__name__}")


def _json(value) -> str:
    return (
        json.dumps(value, default=_encode, indent=2, sort_keys=True, allow_nan=False)
        + "\n"
    )


# ---- CSV rendering -------------------------------------------------------


def _decisions_csv(experiment: BlockExperiment, votes: dict) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "session",
            "state_before",
            "score",
            "action",
            "reason",
            *FACTORS,
            "order_id",
        ]
    )
    for decision in experiment.base.run.decisions:
        writer.writerow(
            [
                decision.session.isoformat(),
                decision.state_before,
                decision.score,
                decision.action,
                decision.reason,
                *[votes[decision.session].get(f, "N/A") for f in FACTORS],
                decision.order_id or "",
            ]
        )
    return buffer.getvalue()


def _orders_csv(experiment: BlockExperiment) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "order_id",
            "side",
            "quantity",
            "cap_price",
            "budget",
            "status",
            "trigger",
            "secondary_reasons",
            "fill_price",
            "cost",
            "cash_after_fill",
            "trade_id",
            "decision_session",
            "submitted_session",
            "resolved_session",
        ]
    )
    for order in experiment.base.run.orders:
        writer.writerow(
            [
                order.order_id,
                order.side,
                order.quantity,
                _na(order.cap_price),
                _na(order.budget),
                order.status,
                order.trigger or "",
                ";".join(order.secondary_reasons),
                _na(order.fill_price),
                _na(order.cost),
                _na(order.cash_after_fill),
                order.trade_id or "",
                (
                    order.decision_session.isoformat()
                    if order.decision_session is not None
                    else ""
                ),
                order.submitted_session.isoformat(),
                order.resolved_session.isoformat(),
            ]
        )
    return buffer.getvalue()


def _trades_csv(experiment: BlockExperiment) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "trade_id",
            "entry_session",
            "entry_price",
            "quantity",
            "budget",
            "exit_session",
            "exit_price",
            "net_pnl",
            "breached",
            "overshoot",
            "exit_reason",
            "entry_order_id",
            "exit_order_id",
            "entry_cost",
            "exit_cost",
        ]
    )
    for trade in experiment.base.run.trades:
        writer.writerow(
            [
                trade.trade_id,
                trade.entry_session.isoformat(),
                _plain(trade.entry_price),
                trade.quantity,
                _plain(trade.budget),
                _date(trade.exit_session),
                _na(trade.exit_price),
                _plain(trade.net_pnl),
                _bool(trade.breached),
                _plain(trade.overshoot),
                trade.exit_reason or "",
                trade.entry_order_id,
                trade.exit_order_id or "",
                _na(trade.entry_cost),
                _na(trade.exit_cost),
            ]
        )
    return buffer.getvalue()


def _equity_csv(experiment: BlockExperiment) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(
        [
            "session",
            "shares_before_open",
            "shares_after_open",
            "previous_equity",
            "capital_weight",
            "exposed",
            "cash",
            "closing_shares",
            "close",
            "equity",
            "peak",
            "drawdown",
            "halted",
            "previous_close",
            "opening_fill_price",
        ]
    )
    previous_close = experiment.history[-1].close if experiment.history else None
    fills = {
        o.resolved_session: o.fill_price
        for o in experiment.base.run.orders
        if o.status == "FILLED"
        and o.trigger in ("FILLED", "STOP_GAP", "SIGNAL", "HALT")
    }
    for mark in experiment.base.run.marks:
        writer.writerow(
            [
                mark.session.isoformat(),
                mark.shares_before_open,
                mark.shares_after_open,
                _plain(mark.previous_equity),
                _plain(mark.capital_weight),
                _bool(mark.exposed),
                _plain(mark.cash),
                mark.closing_shares,
                _plain(mark.close),
                _plain(mark.equity),
                _plain(mark.peak),
                _plain(mark.drawdown),
                _bool(mark.halted),
                _na(previous_close),
                _na(fills.get(mark.session)),
            ]
        )
        previous_close = mark.close
    return buffer.getvalue()


def _rows_csv(rows: list[dict]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: _na(v) for k, v in row.items()})
    return buffer.getvalue()


def _periods(exp: BlockExperiment, pattern: str) -> list[dict]:
    run = exp.base.run

    def label(day):
        return day.strftime(pattern)

    periods = period_returns(
        exp.base.starting_cash, tuple(run.marks), exp.rules.monthly_target, label
    )
    rows = []
    for p in periods:
        realized = sum(
            (t.net_pnl for t in run.trades if label(t.exit_session) == p.label),
            Decimal(0),
        )
        row = {
            "label": p.label,
            "start_equity": p.start_equity,
            "end_equity": p.end_equity,
            "dollars": p.dollars,
            "percent": p.percent,
            "realized": realized,
        }
        if pattern == "%Y-%m":
            row.update(
                target_dollars=p.target_dollars,
                hit=p.hit,
                excess=p.dollars - p.target_dollars,
            )
        rows.append(row)
    return rows


def _sensitivity(exp: BlockExperiment):
    run = exp.base.run
    window = exp.history + exp.scored
    exits = {t.exit_session for t in run.trades}
    records = {}
    votes = {}
    pivotal = dict.fromkeys(FACTORS, 0)
    for i, (d, m) in enumerate(zip(run.decisions, run.marks, strict=True)):
        row = factors.votes(window[: len(exp.history) + i + 1], exp.rules)
        records[d.session] = row
        votes[d.session] = {v.factor: v.vote for v in row or ()}
        if not row or i == len(exp.scored) - 1:
            continue
        if sum(votes[d.session].values()) != d.score:
            raise ValueError("Decision score disagrees with votes")
        for f in FACTORS:
            alternate = policy.decision(
                neutralize_vote(row, f),
                d.state_before,
                m.halted,
                d.session in exits,
                exp.rules,
            )
            alternate = enforce_boundary(alternate, len(exp.scored) - 1 - i)
            pivotal[f] += alternate.action != d.action
    changes = []
    for scenario in exp.scenarios[1:6]:
        f = scenario.vote_neutralized
        active = sum(v.get(f, 0) != 0 for v in votes.values())
        changes.append(
            dict(
                factor=f,
                active=active,
                pivotal=pivotal[f],
                informative=bool(active and (exp.base.trades or scenario.trades)),
                exposure_pp=(exp.base.time_exposed - scenario.time_exposed) * 100,
                **full_minus_omitted(exp.base, scenario),
            )
        )
    return votes, changes, records


def _summary(s: ScenarioResult) -> dict:
    row = {f.name: getattr(s, f.name) for f in fields(s) if f.name != "run"}
    row.update(
        trades=str(s.trades),
        peak_session="INITIAL"
        if s.max_drawdown and not s.peak_session
        else _date(s.peak_session),
        trough_session=_date(s.trough_session),
    )
    return row


def _render(exp: BlockExperiment, folder: Path, label: str, provenance: dict) -> None:
    expected_votes = {(factor, vote) for factor in FACTORS for vote in (-1, 0, 1)}
    if (
        exp.block not in ("dev", "validation", "final")
        or len(exp.scenarios) != 10
        or len(exp.attribution) != 15
        or {(row.factor, row.vote) for row in exp.attribution} != expected_votes
        or tuple(s.vote_neutralized for s in exp.scenarios[1:6]) != FACTORS
        or exp.scenarios[-1].label != "buy and hold"
    ):
        raise ValueError("Expected complete experiment evidence")
    run = exp.base.run
    if not run or not exp.scored or len(run.marks) != len(exp.scored):
        raise ValueError("Incomplete experiment ledger")
    votes, changes, records = _sensitivity(exp)
    fixed = fixed_allocation_illustration(exp.scenarios[-1], exp.rules)
    months = _periods(exp, "%Y-%m")
    metrics = {
        "block": exp.block,
        "label": label,
        "symbol": exp.rules.symbol,
        "rules": asdict(exp.rules),
        "start": exp.scored[0].session,
        "end": exp.scored[-1].session,
        "scenarios": [_summary(s) for s in exp.scenarios],
        "attribution": [asdict(row) for row in exp.attribution],
        "sensitivity": changes,
        "positive_agreements": sum(
            v.get("F1") == v.get("F2") == 1 for v in votes.values()
        ),
        "opposing_votes": sum(
            v.get("F3") == -1 and v.get("F4") == 1 for v in votes.values()
        ),
        "fixed_allocation": {
            "weight": fixed_allocation_fraction(exp.rules),
            "net_return": fixed.net_return,
            "net_dollars": fixed.net_dollars,
        },
        "months": months,
        "years": _periods(exp, "%Y"),
        "hits": sum(p["hit"] for p in months),
        "worst_trade": min((t.net_pnl for t in run.trades), default=None),
        "breaches": sum(t.breached for t in run.trades),
        "halted_months": len(
            {m.session.strftime("%Y-%m") for m in run.marks if m.halted}
        ),
    }
    _write_staged(folder / "decisions.csv", _decisions_csv(exp, votes))
    _write_staged(folder / "orders.csv", _orders_csv(exp))
    _write_staged(folder / "trades.csv", _trades_csv(exp))
    _write_staged(folder / "equity.csv", _equity_csv(exp))
    _write_staged(folder / "periods.csv", _rows_csv(months))
    _write_staged(folder / "scenarios.csv", _rows_csv(metrics["scenarios"]))
    _write_staged(folder / "metrics.json", _json(metrics))
    _write_staged(folder / "index.html", _build_html(exp, metrics, records))
    hashes = {
        name: _sha256(folder / name) for name in ARTIFACTS if name != "manifest.json"
    }
    manifest = {
        "block": exp.block,
        "artifacts": list(ARTIFACTS),
        "hashes": hashes,
        "label": label,
        "provenance": provenance,
        "renderer_sha256": _sha256(Path(__file__)),
        "css_sha256": hashlib.sha256(_STYLE.encode()).hexdigest(),
        "algorithm": "SHA-256",
        "self_hash": "Hash sorted two-space UTF-8 JSON with LF, omitting hashes.manifest.json",
    }
    hashes["manifest.json"] = hashlib.sha256(_json(manifest).encode()).hexdigest()
    _write_staged(folder / "manifest.json", _json(manifest))
    if any(not (folder / name).stat().st_size for name in ARTIFACTS):
        raise ValueError("Empty report artifact")


def generate_report(
    experiment: BlockExperiment,
    out_dir: Path,
    *,
    label: str | None = None,
    provenance: dict | None = None,
    fresh: bool = False,
) -> None:
    """Build beside the destination. Restore the previous directory on swap failure."""
    out_dir = Path(out_dir)
    out_dir.parent.mkdir(parents=True, exist_ok=True)
    if out_dir.is_symlink() or (
        out_dir.exists()
        and any(
            p.name not in ARTIFACTS or not p.is_file() or p.is_symlink()
            for p in out_dir.iterdir()
        )
    ):
        raise ValueError("Refusing to replace unrelated report files")
    with TemporaryDirectory(dir=out_dir.parent, prefix=".replay-") as temp:
        stage = Path(temp) / "new"
        stage.mkdir()
        _render(experiment, stage, label or experiment.block, provenance or {})
        if fresh and out_dir.exists():
            raise FileExistsError(out_dir)
        if not out_dir.exists():
            stage.rename(out_dir)
            return
        backup = out_dir.with_name("." + out_dir.name + ".previous")
        if backup.exists():
            raise ValueError("Previous report backup exists")
        out_dir.rename(backup)
        try:
            stage.rename(out_dir)
        except BaseException:
            backup.rename(out_dir)
            raise
        backup.rename(Path(temp) / "old")


_STYLE = """
*{box-sizing:border-box}
body{margin:0;background:#080f1b;color:#edf5ff;font:15px/1.55 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1240px;margin:auto;padding:28px 4% 70px}
header,nav,.links{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:12px}
header{border-bottom:1px solid #31445b;padding-bottom:16px}
b,a,summary{color:#69e6ce}header b,small{font-size:12px;letter-spacing:.09em;font-weight:700}
a{padding:6px 0;text-underline-offset:4px}a:hover,summary:hover{color:white}
:focus-visible{outline:3px solid #ffca75;outline-offset:2px}
h1{font-size:clamp(26px,4vw,42px);letter-spacing:-.04em;margin:18px 0 0}
h2{font-size:21px;margin:32px 0 10px}h3{font-size:16px;margin:14px 0 6px}
p,small,figcaption,th{color:#bccce0}p{margin:6px 0 16px;max-width:95ch;overflow-wrap:anywhere}
.grid,.plots{display:grid;gap:10px;grid-template-columns:repeat(3,minmax(0,1fr))}
.plots{grid-template-columns:repeat(2,minmax(0,1fr))}
article,figure,.scroll,aside{background:#111e30;border:1px solid #283c55;border-radius:12px;padding:16px;margin:0}
article:first-child,aside{border-color:#458e8e}
strong{display:block;font-size:clamp(19px,2.2vw,29px);letter-spacing:-.03em}
svg{display:block;width:100%;margin:10px 0}
summary{cursor:pointer;padding:12px 2px;font-weight:600;overflow-wrap:anywhere}
details{border-bottom:1px solid #30445e}
.scroll{overflow:auto;padding:0;margin-bottom:14px;max-height:480px}
table{width:100%;border-spacing:0;font-size:14px;white-space:nowrap}
th,td{text-align:right;padding:10px;border-bottom:1px solid #2a3a51}
th:first-child,td:first-child{text-align:left}
th{position:sticky;top:0;background:#1a2c43}
tr:hover{background:#19324a}
.links{justify-content:flex-start;gap:18px}
@media(max-width:760px){
main{padding:16px 4% 40px}.grid{grid-template-columns:repeat(2,minmax(0,1fr))}
.plots{grid-template-columns:1fr}article,figure{padding:10px}small{letter-spacing:0}
}
@media print{
body,article,figure,.scroll,aside,th{background:white;color:black}
p,b,a,small,figcaption,summary{color:black}main{padding:0}
.scroll{max-height:none;overflow:visible}table{font-size:8pt;white-space:normal}
th,td{padding:3px;position:static}tr,figure,article{break-inside:avoid}nav{display:none}
}
"""


def _table(title, columns, rows):
    heads = "".join(f'<th scope="col">{_escape(h)}</th>' for h in columns.split("|"))
    body = "".join(
        "<tr>" + "".join(f"<td>{_escape(v)}</td>" for v in row) + "</tr>"
        for row in rows
    )
    label = _escape(title)
    return f'<div tabindex="0" role="region" aria-label="{label}" class="scroll"><table aria-label="{label}"><thead><tr>{heads}</tr></thead><tbody>{body}</tbody></table></div>'


def _chart(label, values, fmt, color, invert=False):
    low, high = min(values), max(values)
    span = high - low or Decimal(1)
    points = []
    for i, value in enumerate(values):
        x = Decimal(i * 500) / max(1, len(values) - 1)
        y = ((value - low) if invert else (high - value)) * 146 / span + 6
        points.append(f"{x:.2f},{y:.2f}")
    edge = 6 if invert else 152
    return f"""<figure><figcaption>{label} &middot; {fmt(low)} to {fmt(high)}</figcaption>
    <svg viewBox="-2 0 504 158" role="img" aria-label="{label}">
    <path d="M0 6H500 M0 79H500 M0 152H500" stroke="#49607d"/>
    <polygon points="0,{edge} {" ".join(points)} 500,{edge}" fill="{color}" opacity=".1"/>
    <polyline points="{" ".join(points)}" stroke="{color}" stroke-width="2" fill="none"/></svg></figure>"""


def _trades(run, records):
    decisions = {d.order_id: d for d in run.decisions if d.order_id}
    stay = next((d for d in run.decisions if d.action == "STAY OUT"), None)
    loss = next((t.trade_id for t in run.trades if t.net_pnl < 0), "none")
    parts = [
        f"<p>First loss &middot; {_escape(loss)}. First stay out &middot; "
        + (f"{stay.session} &mdash; {_escape(stay.reason)}" if stay else "none")
        + "</p>"
    ]
    for t in run.trades:
        d = decisions[t.entry_order_id]
        row = records[d.session]
        ballot = " &nbsp; ".join(f"{v.factor} {v.vote:+d}" for v in row)
        names = (
            "Trend",
            "Momentum",
            "Range stability",
            "Volume confirmation",
            "Rejected gaps",
        )
        evidence = "".join(
            f"<p><strong>{v.factor} &middot; {name} ({v.vote:+d})</strong>"
            f"Measurement {v.measure:f} &middot; Threshold {v.threshold:f}<br>{_escape(v.reason)}</p>"
            for name, v in zip(names, row, strict=True)
        )
        parts.append(f"""<details class="trade"><summary>{_escape(t.trade_id)} &middot; {t.entry_session} &rarr; {t.exit_session} &middot; {_money(t.net_pnl)}</summary>
        <p>{d.session} close &middot; {_escape(d.action)} &middot; {_escape(d.reason)}<br>
        <b>{ballot}</b> &middot; score {d.score}</p>{evidence}
        <p>Filled {t.entry_session} &middot; {_escape(t.entry_order_id)} &middot; {t.quantity} shares at {_money(t.entry_price)}.
        Exit {t.exit_session} &middot; {_escape(t.exit_order_id)} at {_money(t.exit_price)} &middot; {_escape(t.exit_reason)}.
        Entry / exit costs {_money(t.entry_cost)} / {_money(t.exit_cost)}. Budget breach &middot; {t.breached}.</p></details>""")
    if not run.trades:
        parts.append("<p>No closed trades. Win rate N/A.</p>")
    expired = [
        (o.order_id, o.status, o.resolved_session, _money(o.cap_price))
        for o in run.orders
        if o.status == "EXPIRED"
    ]
    parts.append("<h3>Expired orders</h3>")
    parts.append(
        _table("Expired orders", "Order|Status|Open date|Price cap", expired)
        if expired
        else "<p>None</p>"
    )
    return "".join(parts)


def _build_html(exp: BlockExperiment, m: dict, votes: dict) -> str:
    title = _escape(m["label"].replace("dev", "development").replace("-", " ").upper())
    b = exp.base
    run = b.run
    r = exp.rules
    a = m["fixed_allocation"]
    cards = [
        ("NET PROFIT", _money(b.net_dollars)),
        ("NET RETURN", _pct(b.net_return)),
        ("MAX DRAWDOWN", _rate(b.max_drawdown)),
        ("WIN RATE", f"{_rate(b.win_rate)} / {b.trades} trades"),
        ("MONTHS ON TARGET", f"{m['hits']} / {len(m['months'])}"),
        ("TOTAL COSTS", _money(b.total_costs)),
    ]
    tiles = "".join(
        f"<article><small>{k}</small><strong>{v}</strong></article>" for k, v in cards
    )
    marks = run.marks
    equity = _chart(
        "Closing equity (USD)", [x.equity for x in marks], _money, "#69e6ce"
    )
    dd = _chart(
        "Drawdown from peak", [x.drawdown for x in marks], _rate, "#ffad82", True
    )
    daily = _table(
        "Daily marks",
        "Session|Equity|Peak|Drawdown",
        [
            (x.session, _money(x.equity), _money(x.peak), _rate(x.drawdown))
            for x in marks
        ],
    )
    annual = _table(
        "Years",
        "Year|Marked|Return|Realized",
        [
            (
                p["label"],
                _money(p["dollars"]),
                _pct(p["percent"]),
                _money(p["realized"]),
            )
            for p in m["years"]
        ],
    )
    monthly = _table(
        "Months",
        "Month|Marked|Return|Target|Excess / gap|Result|Realized",
        [
            (
                p["label"],
                _money(p["dollars"]),
                _pct(p["percent"]),
                _money(p["target_dollars"]),
                _money(p["excess"]),
                "Hit" if p["hit"] else "Miss",
                _money(p["realized"]),
            )
            for p in m["months"]
        ],
    )
    scenarios = _table(
        "Scenarios",
        "Scenario|Return|Drawdown|Trades|Exposed|Weight held|Weight all|Return held|Costs",
        [
            (
                s.label,
                _pct(s.net_return),
                _rate(s.max_drawdown),
                s.trades,
                _rate(s.time_exposed),
                _rate(s.mean_weight_exposed),
                _rate(s.mean_weight_all),
                _rate(s.mean_return_exposed),
                _money(s.total_costs),
            )
            for s in exp.scenarios
        ],
    )

    def delta(v):
        return f"{v:+.4f}" if v else "Tie"

    sensitivity = _table(
        "Sensitivity",
        "Omitted|Active|Pivotal|Return pp|Drawdown pp|Exposed pp|Trades|Result",
        [
            (
                s["factor"],
                s["active"],
                s["pivotal"],
                delta(s["net_return_pp"]),
                delta(s["max_drawdown_pp"]),
                delta(s["exposure_pp"]),
                delta(s["trade_count_delta"]),
                "Uninformative"
                if not s["informative"]
                else "Tie"
                if not s["net_return_pp"]
                else "Full ahead"
                if s["net_return_pp"] > 0
                else "Full behind",
            )
            for s in m["sensitivity"]
        ],
    )
    attribution = _table(
        "Conditional returns",
        "Factor|Vote|1d count|1d mean|5d count|5d mean",
        [
            (
                v["factor"],
                v["vote"],
                v["count_h1"],
                _rate(v["mean_h1"]),
                v["count_h5"],
                _rate(v["mean_h5"]),
            )
            for v in m["attribution"]
        ],
    )
    links = "".join(
        f'<a download href="{name}">{name}</a>'
        for name in ARTIFACTS
        if name != "index.html"
    )
    worst = _money(m["worst_trade"]) if m["worst_trade"] is not None else "N/A"
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Five-Factor Replay | {_escape(r.symbol)} | {title}</title><style>{_STYLE}</style></head>
<body><main><header><b>FIVE-FACTOR REPLAY &nbsp; / &nbsp; {title} DATA</b>
<nav><a href="#months">Targets</a><a href="#factors">Factors</a><a href="#trades">Trades</a><a href="#exports">Exports</a></nav></header>
<h1>{_escape(r.symbol)} &middot; Portfolio performance</h1>
<p>{m["start"]} &mdash; {m["end"]} &nbsp; / &nbsp; {len(marks)} sessions &nbsp; / &nbsp; Simulated &middot; USD &middot; {title}</p>
<div class="grid">{tiles}</div>
<h2>Equity and drawdown</h2><div class="plots">{equity}{dd}</div>
<p>Daily closes from {m["start"]} to {m["end"]}. Maximum drawdown &middot; {m["scenarios"][0]["peak_session"]} to {m["scenarios"][0]["trough_session"]}.</p>
<details><summary>Daily chart values</summary>{daily}</details>
<h2>Capital and risk controls</h2>
<p>Starting cash {_money(b.starting_cash)} &middot; ending cash {_money(b.final_cash)} &middot; ending equity {_money(b.final_equity)}.
Exposed {_rate(b.time_exposed)} of sessions. Average capital deployed {_rate(b.mean_weight_all)} overall and {_rate(b.mean_weight_exposed)} while exposed.</p>
<p>Risk budget {_rate(r.risk_fraction)} per trade &middot; stop {_rate(r.stop_fraction)} &middot; halt at {_rate(r.halt_drawdown)} drawdown &middot; {r.cost_bps_per_side} bps each side.
Gaps can exceed stops. {m["breaches"]} budget breaches, {m["halted_months"]} halted months. Worst trade {worst}.
{b.wins} wins, {b.break_even} break-even trades. Only positive net trades count as wins.</p>
<h2 id="months">Monthly targets and actuals</h2><p>Goal {_pct(r.monthly_target)} of opening equity. Hit status uses unrounded returns. Marked gains include open holdings. Realized profit groups net trades by exit date.</p>
{monthly}<h3>Annual performance</h3>{annual}
<h2>Ten scenarios</h2>{scenarios}
<p>Exposure counts sessions holding shares before or after the open. Weights use prior equity. Held columns average only exposed sessions.
Cash earns zero. Buy and hold takes unequal risk without stops. The first session stays in cash. Buy and hold enters at the next open after the first scored close and exits at the final close. Its daily marks include costs. Benchmark trade counts exclude analytical positions.</p>
<aside><b>Fixed-allocation illustration &middot; {_rate(a["weight"])} initially</b><br>{_pct(a["net_return"])} &middot; {_money(a["net_dollars"])}. Scaled costed buy and hold with remaining cash idle. No extra fee, rebalancing or separate account.</aside>
<h2 id="factors">Five-factor sensitivity</h2>
<p>F1 trend &middot; F2 momentum &middot; F3 range stability &middot; F4 volume &middot; F5 rejected gaps.
Positive F1/F2 agreements &middot; {m["positive_agreements"]}. F3 negative with F4 positive &middot; {m["opposing_votes"]}.</p>
{sensitivity}<p>Full minus omitted rerun in percentage points (pp) or trades. Positive return favors full. Positive drawdown means worse losses from peak.
Pivotal counts action changes holding base state fixed. Removing a negative vote may enable entry. Exposure shifts and correlated votes limit causal interpretation.</p>
<details><summary>Conditional forward returns &middot; 15 vote groups</summary>
<p>Gross stock returns from the next open to one or five sessions later, within this block. Includes flat and halted days. Sparse counts, overlapping windows and correlated votes limit inference. Historical associations only, computed after simulation.</p>{attribution}</details>
<h2 id="trades">Trade explanations</h2>{_trades(run, votes)}
<h2 id="exports">Ledger and exports</h2><div class="links">{links}</div>
<p>Chrome may open JSON directly. Use Ctrl+S to save it and Back to return. CSV and JSON returns are fractions. Monetary values are USD. Display rounds to two decimals.</p>
<h2>Source and limitations</h2><p>GOOG &middot; Nasdaq &middot; unadjusted daily OHLCV. Source: Quandl WIKI via Bokeh sample data. History warms up the votes. One surviving stock, historical prices and simulated fills cannot establish future profitability. No live orders.</p>
</main></body></html>
"""
