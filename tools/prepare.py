"""Prepare only the authorized slices from the pinned archive."""

import argparse
import csv
import gzip
import io
from datetime import UTC, datetime
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

from replay import data, protocol
from replay.config import SYMBOL, load_rules
from replay.model import Bar

REVISION = "d15511fb06b9bad0278af177bbcb82648764334c"
SOURCE = f"https://raw.githubusercontent.com/bokeh/bokeh_sampledata/{REVISION}/src/bokeh_sampledata/_data/stocks.csv.gz"
LOADER = f"https://github.com/bokeh/bokeh_sampledata/blob/{REVISION}/src/bokeh_sampledata/stocks.py#L7-L20"
Sessions = dict[str, tuple[str, ...]]


def calendar() -> Sessions:
    import pandas_market_calendars as calendars

    market = calendars.get_calendar("NASDAQ")
    days = market.valid_days("2005-01-01", "2009-12-31").strftime("%Y-%m-%d").tolist()
    by_year = [
        sum(day.startswith(str(year)) for day in days) for year in range(2005, 2010)
    ]
    if by_year != [252, 251, 251, 253, 252] or "2007-01-02" in days:
        raise ValueError("Unexpected US equity calendar")
    return {"history": tuple(days[: by_year[0]]), "dev": tuple(days[by_year[0] :])}


def fetch() -> bytes:
    with urlopen(SOURCE, timeout=45) as response:
        return response.read()


def extract(
    payload: bytes, digest: str, sessions: Sessions, *, show_example: bool = False
) -> dict[str, list[Bar]]:
    if any(not protocol.available(name) for name in sessions):
        raise ValueError("Requested sessions are sealed")
    if sha256(payload).hexdigest() != digest:
        raise ValueError("Archive SHA-256 mismatch")
    slices = {name: [] for name in sessions}
    with gzip.open(io.BytesIO(payload), "rt", encoding="utf-8", newline="") as source:
        rows = csv.DictReader(source, strict=True)
        if not set(data.FIELDS).issubset(rows.fieldnames or []):
            raise ValueError("Unexpected archive header")
        for row in rows:
            if row["Ticker"] != SYMBOL:
                continue
            day = row["Date"]
            for name, selected in slices.items():
                first, last, _ = data.PERIODS[name]
                if first[:4] <= day[:4] <= last[:4]:
                    bar = data.parse_bar(row)
                    if show_example and name == "dev" and not selected:
                        print("Raw development bar", [row[k] for k in data.FIELDS])
                        print("Normalized", bar)
                    selected.append(bar)
                    break
    for name, bars in slices.items():
        data.check_dates([b.session.isoformat() for b in bars], sessions[name])
    return slices


def plain(value: Decimal) -> str:
    result = format(value, "f")
    return result.rstrip("0").rstrip(".") if "." in result else result


def write_slice(
    folder: Path, name: str, bars: list[Bar], days: tuple[str, ...]
) -> None:
    path = folder / f"{name}.csv"
    dates = folder / f"{name}.sessions.csv"
    with path.open("x", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(data.FIELDS)
        for b in bars:
            writer.writerow(
                [
                    SYMBOL,
                    b.session,
                    plain(b.open),
                    plain(b.high),
                    plain(b.low),
                    plain(b.close),
                    b.volume,
                ]
            )
    with dates.open("x", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["Date"])
        writer.writerows((day,) for day in days)
    meta = {
        "block": name,
        "symbol": SYMBOL,
        "version": data.VERSION,
        "rows": len(bars),
        "start": days[0],
        "end": days[-1],
        "source_sha256": data.SOURCE_HASH,
        "csv_sha256": sha256(path.read_bytes()).hexdigest(),
        "sessions_sha256": sha256(dates.read_bytes()).hexdigest(),
    }
    (folder / f"{name}.manifest.json").write_bytes(protocol.canonical_json(meta))


def provenance(folder: Path, bars: list[Bar]) -> None:
    from pandas_market_calendars import __version__

    lines = [
        "# Historical GOOG · Nasdaq · USD",
        "",
        f"Retrieved {datetime.now(UTC).date()} UTC from the [pinned Bokeh sample archive]({SOURCE}).",
        f"The [loader]({LOADER}) and [Bokeh documentation](https://docs.bokeh.org/en/latest/docs/reference/sampledata.html#stocks) identify the public-domain Quandl WIKI history.",
        "Only raw daily Open, High, Low, Close and Volume for GOOG are retained. Adjusted Close is excluded.",
        f"Source SHA-256 `{data.SOURCE_HASH}`. Each manifest binds the raw-price CSV and expected session list.",
        "",
        f"pandas_market_calendars {__version__} maps NASDAQ to its NYSE US equities calendar. Both slices passed exact ordered date comparison.",
        "The calendar excludes [January 2, 2007](https://www.nasdaqtrader.com/content/newsalerts/2006/upcnotices/068-06.pdf), a Nasdaq closure.",
        "",
        "## Data review",
        "",
        "Flags cover ranges above 15% and absolute close changes above 20%, including the history to development boundary.",
        "Each flagged bar below matches the verified archive after numeric round trip. This checks extraction accuracy only. Source errors remain possible.",
        "",
    ]
    flags = data.warnings(bars)
    lines.extend(
        f"- {w.session} · {w.measure} · {plain(w.value * 100)}% · source match, retained"
        for w in flags
    )
    if not flags:
        lines.append("No flags.")
    (folder / "PROVENANCE.md").write_bytes(("\n".join(lines) + "\n").encode())


def stage_calendar(block: str) -> Sessions:
    import pandas_market_calendars as calendars

    first, last, count = data.PERIODS[block]
    days = tuple(
        calendars.get_calendar("NASDAQ").valid_days(first, last).strftime("%Y-%m-%d")
    )
    if len(days) != count or (days[0], days[-1]) != (first, last):
        raise ValueError("Unexpected NASDAQ calendar")
    return {block: days}


def release(root: Path, block: str, *, recovery: str | None = None) -> None:
    protocol.gate(root, block, extraction=True)
    target = data.input_folder(root, block)
    if target.exists():
        if recovery and block != "dev":
            protocol.resume_extraction(root, block, recovery)
            return
        raise FileExistsError("Refusing to replace existing data directory")
    load_rules(
        root / "rules.toml"
        if (root / "rules.toml").is_file()
        else Path(__file__).resolve().parents[1] / "rules.toml"
    )
    with protocol._access(root, block, "extract", recovery=recovery) as evidence:
        sessions = calendar() if block == "dev" else stage_calendar(block)
        slices = extract(
            fetch(), data.SOURCE_HASH, sessions, show_example=block == "dev"
        )
        with TemporaryDirectory(dir=root) as staging:
            folder = Path(staging) / "data"
            folder.mkdir()
            for name, bars in slices.items():
                write_slice(folder, name, bars, sessions[name])
                if data._load(folder, name) != tuple(bars):
                    raise ValueError(f"{name} failed numeric round trip")
            if block == "dev":
                data.load_block(Path(staging), block)
                provenance(folder, slices["history"] + slices["dev"])
            evidence["manifests"] = {
                name: protocol.digest(folder / f"{name}.manifest.json")
                for name in slices
            }
            if target.exists():
                raise FileExistsError(target)
            if block != "dev":
                protocol.prepare_publication(
                    root, block, evidence, recovery=recovery is not None
                )
            folder.rename(target)
    for name, bars in slices.items():
        print(name, len(bars), bars[0].session, bars[-1].session)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--block", required=True)
    parser.add_argument("--recover", metavar="REASON")
    args = parser.parse_args()
    try:
        release(Path.cwd(), args.block, recovery=args.recover)
    except (ValueError, OSError, csv.Error) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
