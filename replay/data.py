"""Offline validation of unadjusted daily bars and their session manifests."""

import csv
import io
import json
from collections.abc import Sequence
from datetime import date
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from pathlib import Path

from replay import protocol
from replay.config import SYMBOL
from replay.model import Bar, WarningFlag

SOURCE_HASH = "5abadf99b2d394f920120a27de6f0df129859d71d4cfb0bf661bcc99446ab1fd"
VERSION = 1
FIELDS = ("Ticker", "Date", "Open", "High", "Low", "Close", "Volume")
PERIODS = {
    "history": ("2005-01-03", "2005-12-30", 252),
    "dev": ("2006-01-03", "2009-12-31", 1007),
    "validation": ("2010-01-04", "2010-12-31", 252),
    "final": ("2011-01-03", "2012-12-31", 502),
}
PREVIOUS = {"dev": "history", "validation": "dev", "final": "validation"}
WARMUP = 50


def parse_bar(row: dict[str, str]) -> Bar:
    day = row.get("Date") or ""
    try:
        session = date.fromisoformat(day)
    except ValueError as exc:
        raise ValueError(f"{day!r} invalid Date") from exc
    if session.isoformat() != day or None in row:
        raise ValueError(f"{day} invalid Date or extra fields")
    if row.get("Ticker") != SYMBOL:
        raise ValueError(f"{day} expected Ticker {SYMBOL}")

    def positive(field: str) -> Decimal:
        try:
            value = Decimal(row.get(field) or "")
        except InvalidOperation as exc:
            raise ValueError(f"{day} invalid {field}") from exc
        if not value.is_finite() or value <= 0:
            raise ValueError(f"{day} invalid {field}")
        return value

    opening, high, low, close, volume = map(positive, FIELDS[2:])
    if volume != volume.to_integral_value():
        raise ValueError(f"{day} fractional Volume")
    if low > min(opening, close):
        raise ValueError(f"{day} Low above Open or Close")
    if high < max(opening, close):
        raise ValueError(f"{day} High below Open or Close")
    return Bar(session, opening, high, low, close, int(volume))


def check_dates(actual: Sequence[str], expected: Sequence[str]) -> None:
    seen = set()
    for i, day in enumerate(actual):
        if day in seen:
            raise ValueError(f"{day} duplicate Date")
        if i and day < actual[i - 1]:
            raise ValueError(f"{day} Date out of order")
        seen.add(day)
    unexpected = seen.difference(expected)
    if unexpected:
        raise ValueError(f"{min(unexpected)} unexpected Date")
    missing = set(expected) - seen
    if missing:
        raise ValueError(f"{min(missing)} missing Date")


def warnings(bars: Sequence[Bar]) -> list[WarningFlag]:
    flags = []
    previous = None
    for bar in bars:
        spread = (bar.high - bar.low) / bar.close
        if spread > Decimal("0.15"):
            flags.append(WarningFlag(bar.session, "range", spread))
        if previous is not None:
            move = abs(bar.close / previous - 1)
            if move > Decimal("0.20"):
                flags.append(WarningFlag(bar.session, "absolute_return", move))
        previous = bar.close
    return flags


def pair(
    prior: str, previous: Sequence[Bar], current: str, bars: Sequence[Bar]
) -> tuple[tuple[Bar, ...], tuple[Bar, ...]]:
    if len(previous) < WARMUP:
        raise ValueError("Need 50 prior sessions")
    if (
        PREVIOUS.get(current) != prior
        or not bars
        or previous[-1].session.isoformat() != PERIODS[prior][1]
        or bars[0].session.isoformat() != PERIODS[current][0]
    ):
        raise ValueError("Nonadjacent block boundary")
    return tuple(previous[-WARMUP:]), tuple(bars)


def _load(folder: Path, name: str) -> tuple[Bar, ...]:
    if not protocol.available(name):
        raise ValueError("Block sealed")
    first, last, count = PERIODS[name]
    manifest = folder / f"{name}.manifest.json"
    meta = json.loads(manifest.read_bytes())
    expected = {
        "block": name,
        "symbol": SYMBOL,
        "start": first,
        "end": last,
        "rows": count,
        "source_sha256": SOURCE_HASH,
        "version": VERSION,
    }
    for key, value in expected.items():
        if meta.get(key) != value:
            raise ValueError(f"{manifest.name} incorrect {key}")

    def verified(suffix: str, key: str) -> io.StringIO:
        path = folder / f"{name}{suffix}"
        content = path.read_bytes()
        if sha256(content).hexdigest() != meta.get(key):
            raise ValueError(f"{path.name} SHA-256 mismatch")
        return io.StringIO(content.decode("utf-8"), newline="")

    sessions = csv.reader(verified(".sessions.csv", "sessions_sha256"), strict=True)
    if next(sessions, None) != ["Date"]:
        raise ValueError(f"{name} invalid session header")
    days = [day for (day,) in sessions]
    check_dates(days, days)
    if len(days) != count or days[0] != first or days[-1] != last:
        raise ValueError(f"{name} invalid session count or endpoints")
    reader = csv.DictReader(verified(".csv", "csv_sha256"), strict=True)
    if reader.fieldnames != list(FIELDS):
        raise ValueError(f"{name} invalid bar header")
    bars = tuple(parse_bar(row) for row in reader)
    check_dates([b.session.isoformat() for b in bars], days)
    return bars


def load_block(root: Path, block: str) -> tuple[tuple[Bar, ...], tuple[Bar, ...]]:
    if block not in PREVIOUS or not protocol.available(block):
        raise ValueError("Block sealed")
    prior = PREVIOUS[block]
    return pair(
        prior,
        _load(input_folder(root, prior), prior),
        block,
        _load(input_folder(root, block), block),
    )


def input_folder(root: Path, name: str) -> Path:
    return root / "data" if name in protocol.RELEASED_INPUTS else root / "data" / name
