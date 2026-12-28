"""Command-line entry point for Five-Factor Replay.

Commands
--------
run --block dev
    Validate the released development inputs, run the ten-scenario
    experiment, write results/dev and print the offline summary.
"""

from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from decimal import Decimal
from pathlib import Path

from replay import protocol
from replay.experiments import fixed_allocation_illustration

EXIT_OK = 0
EXIT_ERROR = 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m replay",
        description="Five-Factor Replay simulates historical trading decisions offline.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    run = subparsers.add_parser(
        "run", help="Evaluate a gated block and write offline evidence"
    )
    run.add_argument("--block", required=True, choices=protocol.STAGES)
    mode = run.add_mutually_exclusive_group()
    mode.add_argument("--rules", help="dev only: practice.toml")
    mode.add_argument("--recover", metavar="REASON")
    mode.add_argument("--corrected", action="store_true")
    review = subparsers.add_parser("approve", help="Record completed human review")
    review.add_argument(
        "--block",
        required=True,
        choices=("dev", "validation", "validation-recovery", "validation-corrected"),
    )
    defect = subparsers.add_parser(
        "record-defect",
        help="Record an assertion failure from a trusted synthetic Python script",
    )
    defect.add_argument("--clause", required=True)
    defect.add_argument("--diagnosis", required=True)
    defect.add_argument("--test", type=Path, required=True)
    subparsers.add_parser(
        "approve-correction", help="Verify the synthetic fix after human review"
    )
    subparsers.add_parser(
        "freeze", help="Freeze reviewed validation and governed files"
    )
    reproduce = subparsers.add_parser(
        "reproduce", help="Compare a fresh offline run with the published result"
    )
    reproduce.add_argument(
        "--block", required=True, choices=("final", "final-recovery")
    )
    return parser


def _money(value: Decimal) -> str:
    sign = "-" if value < 0 else ""
    return f"{sign}${abs(value):,.2f}"


def _pct(value: Decimal) -> str:
    return f"{value * Decimal(100):+.2f}%"


def _rate(value: Decimal | None) -> str:
    return "N/A" if value is None else f"{value * Decimal(100):.2f}%"


def _dates(value) -> str:
    return "none" if value is None else value.isoformat()


def print_summary(experiment) -> None:
    rules = experiment.rules
    base = experiment.base
    sessions = experiment.scored
    first = sessions[0].session.isoformat()
    last = sessions[-1].session.isoformat()

    print("Five-Factor Replay · GOOG (Nasdaq, USD) · offline simulation")
    print(
        f"Block: {experiment.block} · {first} to {last} · "
        f"{len(sessions)} scored sessions · initial cash {_money(rules.initial_cash_usd)}"
    )
    print(
        f"Cost: {rules.cost_bps_per_side} bps per side · monthly target +{rules.monthly_target * Decimal(100):.2f}% · "
        f"risk {rules.risk_fraction * Decimal(100):.2f}% per trade · stop {rules.stop_fraction * Decimal(100):.2f}%"
    )
    print()
    print(
        "Ten scenarios: base, five leave-one-out vote neutralizations, cost 0 bps, "
        "cost 20 bps, cash benchmark, buy-and-hold benchmark."
    )
    print()
    print(
        f"{'Scenario':<16} {'Kind':<18} {'Net return':>11} {'Net profit':>12} "
        f"{'Max drawdown':>12} {'Trades':>7} {'Win rate':>9} {'Costs':>10}"
    )
    print("-" * 96)
    for scenario in experiment.scenarios:
        print(
            f"{scenario.label:<16} {scenario.kind:<18} "
            f"{_pct(scenario.net_return):>11} {_money(scenario.net_dollars):>12} "
            f"{_pct(scenario.max_drawdown):>12} {scenario.trades:>7} "
            f"{_rate(scenario.win_rate):>9} {_money(scenario.total_costs):>10}"
        )
    print()

    fixed = fixed_allocation_illustration(experiment.scenarios[-1], rules)
    print(
        "Illustrative (not one of the ten scenarios): fixed allocation "
        f"{_pct(fixed.net_return)} net = {_money(fixed.net_dollars)} "
        f"({_money(rules.initial_cash_usd)} x {_pct(fixed.net_return)} after scaling buy and hold)."
    )
    print()

    filled = sum(1 for order in base.run.orders if order.status == "FILLED")
    expired = sum(1 for order in base.run.orders if order.status == "EXPIRED")
    skipped = sum(1 for order in base.run.orders if order.status == "SKIPPED")
    halt = base.run.halt
    print("Base strategy ledger:")
    print(
        f"  decisions: {len(base.run.decisions)}  orders: {len(base.run.orders)} "
        f"(filled {filled}, expired {expired}, skipped {skipped})  trades: {len(base.run.trades)}"
    )
    print(
        f"  final cash: {_money(base.final_cash)}  final equity: {_money(base.final_equity)}"
    )
    print(
        f"  net profit: {_money(base.net_dollars)}  net return: {_pct(base.net_return)}"
    )
    print(
        f"  win rate: {_rate(base.win_rate)}  total costs: {_money(base.total_costs)}"
    )
    print(
        f"  max drawdown: {_pct(base.max_drawdown)} ({_dates(base.peak_session)} to {_dates(base.trough_session)})"
    )
    if halt is None:
        print("  drawdown halt: not triggered")
    else:
        print(
            f"  drawdown halt: triggered {halt.triggered_session} at {_money(halt.equity_then)}, "
            f"liquidated {_dates(halt.liquidated_session)}, worst overshoot {_money(halt.worst_overshoot)}"
        )


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = Path.cwd()
    try:
        if args.command == "run":
            experiment = protocol.evaluate(
                root,
                args.block,
                rules_path=args.rules,
                recovery=args.recover,
                corrected=args.corrected,
            )
            if args.rules or args.recover or args.corrected:
                print(
                    "PRACTICE"
                    if args.rules
                    else "RECOVERY"
                    if args.recover
                    else "CORRECTED"
                )
            print_summary(experiment)
        elif args.command == "approve":
            protocol.approve(root, args.block)
        elif args.command == "record-defect":
            protocol.record_defect(root, args.clause, args.diagnosis, args.test)
        elif args.command == "approve-correction":
            protocol.review_correction(root)
        elif args.command == "freeze":
            protocol.freeze(root)
        elif args.command == "reproduce":
            print(
                "Verified", protocol.reproduce(root, label=args.block).relative_to(root)
            )
    except (ValueError, OSError, csv.Error, subprocess.TimeoutExpired) as exc:
        print(f"replay: error: {exc}", file=sys.stderr)
        return EXIT_ERROR
    return EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
