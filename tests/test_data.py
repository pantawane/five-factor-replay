"""D1–D5 use invented prices and temporary files exclusively."""

import gzip
import json
from datetime import date, timedelta
from decimal import Decimal
from hashlib import sha256
from pathlib import Path

import pytest

from replay import data
from replay.config import load_rules
from tools import prepare

HEADER = "Ticker,Date,Open,High,Low,Close,Volume,Adj Close\n"
ROW = "GOOG,2006-01-03,100,110,90,101,42,999\n"


def archive(text):
    return gzip.compress((HEADER + text).encode(), mtime=0)


def test_d1_source_hash_before_parsing():
    with pytest.raises(ValueError, match="SHA-256"):
        prepare.extract(b"not gzip", "0" * 64, {"dev": ("2006-01-03",)})


@pytest.mark.parametrize(
    "bad,field",
    [
        ("OTHER,2006-01-03,100,110,90,101,42", "Ticker"),
        ("GOOG,2006-01-03,0,110,90,101,42", "Open"),
        ("GOOG,2006-01-03,100,NaN,90,101,42", "High"),
        ("GOOG,2006-01-03,100,110,90,Infinity,42", "Close"),
        ("GOOG,2006-01-03,100,110,101,101,42", "Low"),
        ("GOOG,2006-01-03,100,100,90,101,42", "High"),
        ("GOOG,2006-01-03,100,110,90,101,", "Volume"),
        ("GOOG,2006-01-03,100,110,90,101,1.2", "Volume"),
        ("GOOG,2006-01-03,100,110,90,101,0", "Volume"),
    ],
)
def test_d1_invalid_bar(bad, field):
    record = dict(zip(HEADER.strip().split(","), bad.split(",")))
    with pytest.raises(ValueError, match="2006-01-03.*" + field):
        data.parse_bar(record)


@pytest.mark.parametrize(
    "days,problem",
    [
        (["03", "03"], "duplicate"),
        (["04", "03"], "order"),
        (["03"], "missing"),
        (["03", "05"], "unexpected"),
    ],
)
def test_d1_exact_session_order(days, problem):
    payload = archive("".join(ROW.replace("01-03", "01-" + d) for d in days))
    with pytest.raises(ValueError, match=problem):
        prepare.extract(
            payload, sha256(payload).hexdigest(), {"dev": ("2006-01-03", "2006-01-04")}
        )


def test_d2_only_raw_in_scope():
    payload = archive(ROW.replace("GOOG", "AAPL") + ROW + ROW.replace("2006", "2011"))
    bars = prepare.extract(
        payload, sha256(payload).hexdigest(), {"dev": ("2006-01-03",)}
    )
    assert len(bars["dev"]) == 1
    bar = bars["dev"][0]
    assert (bar.session, bar.close, bar.volume) == (
        date(2006, 1, 3),
        Decimal(101),
        42,
    )
    assert load_rules().symbol == "GOOG"


def test_d3_sealed_paths_never_opened(monkeypatch, tmp_path):
    opened = []
    original = Path.open

    def spy(path, *args, **kwargs):
        opened.append(path)
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", spy)
    for block in ("validation", "final", "../final"):
        with pytest.raises(ValueError, match="sealed"):
            data.load_block(tmp_path, block)
        with pytest.raises(ValueError, match="sealed"):
            prepare.release(tmp_path, block)
    assert not opened


def test_d3_extract_rejects_sealed_session_lists():
    payload = archive(ROW.replace("2006", "2011"))
    with pytest.raises(ValueError, match="sealed"):
        prepare.extract(
            payload, sha256(payload).hexdigest(), {"final": ("2011-01-03",)}
        )


def test_d1_cli_corrupt_source(monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["tools.prepare", "--block", "dev"])
    monkeypatch.setattr(prepare, "fetch", lambda: b"corrupt")
    monkeypatch.setattr(prepare, "calendar", lambda: {"dev": ("2006-01-03",)})
    with pytest.raises(SystemExit) as result:
        prepare.main()
    assert result.value.code == 2
    assert "SHA-256 mismatch" in capsys.readouterr().err
    assert not (tmp_path / "data").exists()


def test_d3_before_fetch_and_failure(tmp_path, monkeypatch):
    log = tmp_path / "protocol/access.jsonl"

    def fetch():
        assert json.loads(log.read_text())["status"] == "attempt"
        return b"corrupt"

    monkeypatch.setattr(prepare, "fetch", fetch)
    monkeypatch.setattr(prepare, "calendar", lambda: {"dev": ("2006-01-03",)})
    with pytest.raises(ValueError, match="SHA-256"):
        prepare.release(tmp_path, "dev")
    assert [json.loads(line)["status"] for line in log.read_text().splitlines()] == [
        "attempt",
        "failure",
    ]
    assert not (tmp_path / "data").exists()


def artificial(day, close="100", high=None, low=None):
    return data.parse_bar(
        {
            "Ticker": "GOOG",
            "Date": day,
            "Open": close,
            "High": high or close,
            "Low": low or close,
            "Close": close,
            "Volume": "10",
        }
    )


def test_d5_strict_warnings_keep_originals():
    bars = [
        artificial("2006-01-03", "100", "110", "95"),
        artificial("2006-01-04", "120"),
        artificial("2006-01-05", "90", "104", "90"),
    ]
    assert [(w.session, w.measure) for w in data.warnings(bars)] == [
        (date(2006, 1, 5), "range"),
        (date(2006, 1, 5), "absolute_return"),
    ]
    assert bars[-1].close == 90


@pytest.mark.parametrize(
    "prior,current,boundary,first",
    [
        ("history", "dev", "2005-12-30", "2006-01-03"),
        ("dev", "validation", "2009-12-31", "2010-01-04"),
        ("validation", "final", "2010-12-31", "2011-01-03"),
    ],
)
def test_d4_loader_only(tmp_path, prior, current, boundary, first):
    end = date.fromisoformat(boundary)
    previous = [
        artificial((end - timedelta(days=i)).isoformat()) for i in reversed(range(52))
    ]
    bars = [artificial(first)]
    # Only the pure pairing calculation uses invented later dates.
    history, scored = data.pair(prior, previous, current, bars)
    assert history == tuple(previous[-50:]) and scored == tuple(bars)
    with pytest.raises(ValueError, match="50"):
        data.pair(prior, previous[-49:], current, bars)
    with pytest.raises(ValueError, match="boundary"):
        data.pair(prior, previous[:-1], current, bars)


def test_d4_calendar():
    days = prepare.calendar()
    assert len(days["history"]) == 252
    assert len(days["dev"]) == 1007
    assert "2007-01-02" not in days["dev"]
    assert "2007-01-03" in days["dev"]


def test_d2_release_and_integrity(tmp_path, monkeypatch):
    days = prepare.calendar()
    payload = archive(
        "".join(ROW.replace("2006-01-03", d) for group in days.values() for d in group)
    )
    monkeypatch.setattr(prepare, "fetch", lambda: payload)
    monkeypatch.setattr(data, "SOURCE_HASH", sha256(payload).hexdigest())
    prepare.release(tmp_path, "dev")
    folder = tmp_path / "data"
    history, bars = data.load_block(tmp_path, "dev")
    assert len(history) == 50 and len(bars) == 1007
    with pytest.raises(FileExistsError):
        prepare.release(tmp_path, "dev")
    for name in ("history.csv", "dev.csv", "history.sessions.csv", "dev.sessions.csv"):
        path = folder / name
        raw = path.read_bytes()
        assert b"\r" not in raw
        path.write_bytes(raw + b"\n")
        with pytest.raises(ValueError, match=name):
            data.load_block(tmp_path, "dev")
        path.write_bytes(raw)
    manifest = folder / "dev.manifest.json"
    meta = json.loads(manifest.read_bytes())
    assert meta["rows"] == 1007 and meta["symbol"] == "GOOG"
    path = folder / "dev.csv"
    raw = path.read_bytes().replace(b"2009-12-31", b"2010-01-04")
    path.write_bytes(raw)
    meta["csv_sha256"] = sha256(raw).hexdigest()
    manifest.write_text(json.dumps(meta))
    with pytest.raises(ValueError, match="2010-01-04"):
        data.load_block(tmp_path, "dev")
