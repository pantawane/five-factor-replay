import subprocess
import sys
from pathlib import Path


def test_help_works_without_third_party_packages() -> None:
    # -S keeps the development environment's site-packages off the import path.
    result = subprocess.run(
        [sys.executable, "-S", "-m", "replay", "--help"],
        cwd=Path(__file__).resolve().parents[1],
        check=False,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode == 0, result.stderr
    assert "python -m replay" in result.stdout
    assert "Five-Factor Replay" in result.stdout
    assert "--help" in result.stdout


def test_preparation_rejects_unreleased_blocks_before_data_access(tmp_path) -> None:
    import os

    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [sys.executable, "-S", "-m", "tools.prepare", "--block", "final"],
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(root)},
        text=True,
        capture_output=True,
        check=False,
        timeout=10,
    )
    assert result.returncode != 0
    assert "sealed" in result.stderr
    assert not list(tmp_path.iterdir())


def test_dev_cli_offline_reproduction_and_corruption(tmp_path):
    import hashlib
    import json
    import os
    import shutil
    from datetime import date, timedelta

    from replay import data
    from replay.report import ARTIFACTS

    source = Path(__file__).resolve().parents[1]
    root = tmp_path / "offline project with spaces"
    shutil.copytree(
        source / "replay", root / "replay", ignore=shutil.ignore_patterns("__pycache__")
    )
    shutil.copyfile(source / "rules.toml", root / "rules.toml")
    for file in ("docs/SPEC.md", "tools/prepare.py", "uv.lock", "pyproject.toml"):
        (root / file).parent.mkdir(exist_ok=True)
        shutil.copyfile(source / file, root / file)
    inputs = root / "data"
    inputs.mkdir()
    for block in ("history", "dev"):
        first, last, n = data.PERIODS[block]
        start = date.fromisoformat(first)
        days = [(start + timedelta(days=i)).isoformat() for i in range(n - 1)] + [last]
        prices = [100] * n
        if block == "dev":
            prices[-3:] = [102, 102, 103]
        bars = (
            ",".join(data.FIELDS)
            + "\n"
            + "".join(
                f"GOOG,{d},{p},{p},{p},{p},1000000\n"
                for d, p in zip(days, prices, strict=True)
            )
        )
        sessions = "Date\n" + "\n".join(days) + "\n"
        (inputs / f"{block}.csv").write_bytes(bars.encode())
        (inputs / f"{block}.sessions.csv").write_bytes(sessions.encode())
        meta = {
            "block": block,
            "symbol": "GOOG",
            "start": first,
            "end": last,
            "rows": n,
            "source_sha256": data.SOURCE_HASH,
            "version": data.VERSION,
            "csv_sha256": hashlib.sha256(bars.encode()).hexdigest(),
            "sessions_sha256": hashlib.sha256(sessions.encode()).hexdigest(),
        }
        (inputs / f"{block}.manifest.json").write_bytes(json.dumps(meta).encode())

    (root / "sitecustomize.py").write_text(
        "import sys\ndef audit(event,args):\n"
        "    if event.startswith('socket.'): raise RuntimeError('network disabled')\n"
        "sys.addaudithook(audit)\n",
        encoding="utf8",
    )

    def run():
        return subprocess.run(
            [sys.executable, "-m", "replay", "run", "--block", "dev"],
            env={**os.environ, "PYTHONPATH": str(root), "PYTHONIOENCODING": "utf-8"},
            cwd=root,
            capture_output=True,
            encoding="utf8",
            check=False,
            timeout=45,
        )

    out = root / "results" / "dev"

    def snapshot():
        return {name: (out / name).read_bytes() for name in ARTIFACTS}

    result = run()
    assert result.returncode == 0, result.stderr
    assert "net profit: $90.63" in result.stdout
    baseline = snapshot()
    base = json.loads(baseline["metrics.json"])["scenarios"][0]
    assert (base["final_cash"], base["total_costs"], base["trades"]) == (
        "100090.63",
        "23.37",
        "1",
    )
    result = run()
    assert result.returncode == 0, result.stderr
    assert snapshot() == baseline
    (inputs / "dev.csv").write_bytes(b"bad")
    result = run()
    assert result.returncode != 0 and "SHA-256 mismatch" in result.stderr
    assert snapshot() == baseline
    out.rename(root / "previous")
    assert run().returncode != 0
    assert not out.exists()
