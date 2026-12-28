"""Local release gates. These attest to consistency, not independent chronology."""

import hashlib
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

RELEASED_INPUTS = ("history", "dev")


def canonical_json(record: dict) -> bytes:
    return (
        json.dumps(record, sort_keys=True, separators=(",", ":"), allow_nan=False)
        + "\n"
    ).encode()


STAGES = ("dev", "validation", "final")
MODULES = (
    "__init__",
    "__main__",
    "model",
    "config",
    "data",
    "factors",
    "policy",
    "risk",
    "engine",
    "metrics",
    "experiments",
    "protocol",
)
GOVERNED = tuple(
    sorted(
        [f"replay/{m}.py" for m in MODULES]
        + ["tools/prepare.py", "rules.toml", "pyproject.toml", "uv.lock"]
    )
)
_open = ContextVar("open_blocks", default=RELEASED_INPUTS)


def available(name: str) -> bool:
    return name in _open.get()


def digest(path: Path) -> str:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Missing or unsafe file: {path.name}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _id(record: dict) -> str:
    return hashlib.sha256(canonical_json(record)).hexdigest()


def _match(expected: dict, actual: dict) -> None:
    changed = [
        key
        for key in sorted(set(expected) | set(actual))
        if expected.get(key) != actual.get(key)
    ]
    if changed:
        raise ValueError("Mismatch: " + ", ".join(changed))


def _save(path: Path, record: dict) -> None:
    """Create once. A hard link exposes only the complete, flushed record."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / path.name
        with staged.open("xb") as f:
            f.write(canonical_json({**record, "record_sha256": _id(record)}))
            f.flush()
            os.fsync(f.fileno())
        os.link(staged, path)


def _read(path: Path) -> dict:
    if not path.is_file() or path.is_symlink():
        raise ValueError(f"Block sealed: missing {path.parent.name}/{path.name}")
    raw = path.read_bytes()
    try:
        doc = json.loads(raw)
        if canonical_json(doc) != raw or doc.pop("record_sha256") != _id(doc):
            raise ValueError
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise ValueError(f"Invalid record: {path.name}") from exc
    return doc


def _source(root: Path) -> dict:
    return {name: digest(root / name) for name in GOVERNED}


def _policy() -> dict:
    from replay import data
    from replay.experiments import FACTORS

    return {
        "periods": {k: list(v) for k, v in data.PERIODS.items()},
        "calendar": "NASDAQ exact ordered sessions, pinned counts and endpoints",
        "archive_sha256": data.SOURCE_HASH,
        "warmup": data.WARMUP,
        "previous": data.PREVIOUS,
        "scenarios": [
            "base",
            *[f"no {f}" for f in FACTORS],
            "cost 0 bps",
            "cost 20 bps",
            "cash",
            "buy and hold",
        ],
        "benchmark": "whole shares at second open, sell at last close",
        "exposure": "before or after opening fills, prior mark or entry notional over previous equity",
        "forward_open_horizons": [1, 5],
        "attribution": "next open, gross, within block only",
    }


def _inputs(root: Path, stage: str) -> dict:
    from replay.data import input_folder

    paths = {}
    for name in ("history", *STAGES[: STAGES.index(stage) + 1]):
        folder = input_folder(root, name)
        for suffix in (".manifest.json", ".sessions.csv", ".csv"):
            path = folder / (name + suffix)
            paths[path.relative_to(root).as_posix()] = digest(path)
    return paths


def _events(root: Path) -> list[dict]:
    log = root / "protocol/access.jsonl"
    if not log.exists():
        return []
    return [json.loads(line) for line in log.read_bytes().splitlines()]


def _success(root: Path, label: str, operation: str) -> dict:
    if label != "dev":
        return _read(root / "protocol" / f"{label}.{operation}.json")
    for event in reversed(_events(root)):
        if (
            event.get("label", event["stage"]) == label
            and event["operation"] == operation
            and event["status"] == "success"
        ):
            return event["evidence"]
    raise ValueError(f"Block sealed: no successful {operation} for {label}")


@contextmanager
def _access(
    root: Path,
    stage: str,
    operation: str,
    *,
    recovery: str | None = None,
    corrected: bool = False,
    practice: bool = False,
) -> Iterator[dict]:
    """Consume the one-shot slot before opening any new data, even on a crash."""
    folder = root / ("practice" if practice else "protocol")
    folder.mkdir(exist_ok=True)
    label = (
        "practice"
        if practice
        else stage + ("-corrected" if corrected else "-recovery" if recovery else "")
    )
    prior = (
        []
        if practice
        else [
            e
            for e in _events(root)
            if e["stage"] == stage
            and e["operation"] == operation
            and e.get("label", stage) == stage
        ]
    )
    if recovery is not None and (
        not recovery.strip()
        or not prior
        or any(e["status"] == "success" for e in prior)
    ):
        raise ValueError("Recovery needs a failed or interrupted attempt and a reason")
    if stage != "dev":
        if (folder / f"{label}.{operation}.json").exists():
            raise ValueError(f"{label} {operation} attempt already completed")
        if prior and not recovery and not corrected:
            raise ValueError(f"{stage} {operation} attempt already recorded")
        # Exclusive claim also protects against simultaneous initial requests.
        ticket = folder / f"{label}.{operation}.attempt"
        try:
            ticket.touch(exist_ok=False)
        except FileExistsError as exc:
            raise ValueError(f"{label} {operation} attempt already recorded") from exc
    evidence = {}
    event = {
        "stage": stage,
        "operation": operation,
        "label": label,
        "attempt": uuid4().hex,
        "reason": recovery
        or ("reviewed correction" if corrected else f"{operation} {label}"),
    }

    def append(status):
        item = {**event, "status": status, "utc": datetime.now(UTC).isoformat()}
        if status == "success":
            item["evidence"] = evidence
        with (folder / "access.jsonl").open("ab") as log:
            log.write(canonical_json(item))
            log.flush()
            os.fsync(log.fileno())

    append("attempt")
    allowed = (
        (stage,)
        if operation == "extract" and stage != "dev"
        else ("history", *STAGES[: STAGES.index(stage) + 1])
    )
    token = _open.set(allowed)
    try:
        yield evidence
        if stage != "dev":
            _save(folder / f"{label}.{operation}.json", evidence)
    except BaseException:
        append("failure")
        raise
    else:
        append("success")
    finally:
        _open.reset(token)


def _outputs(folder: Path) -> dict:
    from replay.report import ARTIFACTS

    return {name: digest(folder / name) for name in ARTIFACTS}


def _evidence(root: Path, label: str) -> dict:
    stage = label.split("-")[0]
    record = _success(root, label, "evaluate")
    _match(record["inputs"], _inputs(root, stage))
    _match(record["outputs"], _outputs(root / "results" / label))
    return record


def _receipt(root: Path, label: str) -> dict:
    path = root / "protocol" / label / "receipt.json"
    receipt = _read(path)
    if receipt.get("review") != "approved" or receipt.get("label") != label:
        raise ValueError("Block sealed: unapproved " + label)
    proof = receipt["evidence"]
    if label == "dev":
        _match(proof["inputs"], _inputs(root, "dev"))
        _match(proof["outputs"], _outputs(root / "results/dev"))
    else:
        _match(proof, _evidence(root, label))
    return receipt


def _development(root: Path, *, original: bool = True) -> dict:
    receipt = _receipt(root, "dev")
    _match(
        {"docs/SPEC.md": receipt["spec_sha256"]},
        {"docs/SPEC.md": digest(root / "docs/SPEC.md")},
    )
    if digest(root / "protocol/dev/SPEC.md") != receipt["spec_sha256"]:
        raise ValueError("Snapshot mismatch: SPEC.md")
    _match(receipt["policy"], _policy())
    if original:
        _match(receipt["evidence"]["sources"], _source(root))
    elif receipt["rules_sha256"] != digest(root / "rules.toml"):
        raise ValueError("Mismatch: rules.toml")
    return receipt


def approve(root: Path, label: str) -> None:
    """Explicit human review action. Never called as part of an evaluation."""
    if label not in (
        "dev",
        "validation",
        "validation-corrected",
        "validation-recovery",
    ):
        raise ValueError("Invalid review label")
    folder = root / "protocol" / label
    if folder.exists():
        raise FileExistsError(folder)
    if label != "dev":
        gate(root, "validation", corrected=label == "validation-corrected")
    proof = _evidence(root, label)
    _match(proof["sources"], _source(root))
    spec = digest(root / "docs/SPEC.md")
    if spec != proof["spec_sha256"]:
        raise ValueError("Mismatch: SPEC.md")
    receipt = {
        "stage": label.split("-")[0],
        "label": label,
        "review": "approved",
        "evidence": proof,
        "rules_sha256": digest(root / "rules.toml"),
        "spec_sha256": spec,
        "policy": _policy(),
    }
    if label != "dev":
        receipt["dev_receipt"] = digest(root / "protocol/dev/receipt.json")
    with TemporaryDirectory(dir=folder.parent) as temp:
        stage = Path(temp) / label
        _save(stage / "receipt.json", receipt)
        if label == "dev":
            shutil.copyfile(root / "docs/SPEC.md", stage / "SPEC.md")
        stage.rename(folder)
    if label == "dev":
        (folder / "SPEC.md").chmod(0o444)


def _regression(root: Path, test: Path, *, expect_failure: bool) -> str:
    """Run the explicitly selected synthetic script in a data-free project copy."""
    with TemporaryDirectory() as temp:
        work = Path(temp)
        shutil.copytree(
            root / "replay",
            work / "replay",
            ignore=shutil.ignore_patterns("__pycache__"),
        )
        shutil.copyfile(root / "rules.toml", work / "rules.toml")
        shutil.copyfile(test, work / "case.py")
        result = subprocess.run(
            [sys.executable, "-E", "-S", "case.py"],
            cwd=work,
            capture_output=True,
            timeout=30,
            check=False,
        )
        if expect_failure:
            if result.returncode != 1 or b"AssertionError" not in result.stderr:
                raise ValueError(
                    "Synthetic regression must fail an assertion before correction"
                )
            return "AssertionError"
        if result.returncode:
            raise ValueError("Synthetic regression still fails")
        return "passed"


def record_defect(root: Path, clause: str, diagnosis: str, test: Path) -> None:
    if (root / "protocol/freeze.json").exists():
        raise ValueError("Already frozen")
    dev = _development(root)
    validation = _receipt(root, "validation")
    if (
        not clause.strip()
        or clause not in (root / "protocol/dev/SPEC.md").read_text(encoding="utf8")
        or not diagnosis.strip()
    ):
        raise ValueError("Cite the approved specification and diagnosis")
    relative = test.resolve().relative_to(root.resolve())
    if test.suffix != ".py" or relative.parts[0] in ("data", "results", "protocol"):
        raise ValueError("Expected a local synthetic regression script")
    record = {
        "clause": clause,
        "diagnosis": diagnosis,
        "test": relative.as_posix(),
        "test_sha256": digest(test),
        "original_engine": dev["evidence"]["engine_id"],
        "original_review": _id(validation),
        "failure": _regression(root, test, expect_failure=True),
    }
    _save(root / "protocol/defect.json", record)


def _correction(root: Path) -> dict:
    dev = _development(root, original=False)
    issue = _read(root / "protocol/defect.json")
    if (
        issue["original_review"] != _id(_receipt(root, "validation"))
        or issue["original_engine"] != dev["evidence"]["engine_id"]
    ):
        raise ValueError("Original review changed")
    if digest(root / issue["test"]) != issue["test_sha256"]:
        raise ValueError("Regression changed: " + issue["test"])
    sources = _source(root)
    changes = [
        name for name in GOVERNED if sources[name] != dev["evidence"]["sources"][name]
    ]
    if not changes or any(
        not name.startswith("replay/")
        or name in ("replay/protocol.py", "replay/config.py", "replay/__main__.py")
        for name in changes
    ):
        raise ValueError("Only a documented computation correction is allowed")
    return {
        "review": "approved",
        "defect": _id(issue),
        "changes": changes,
        "sources": sources,
        "engine_id": _id(sources),
        "rules_sha256": dev["rules_sha256"],
        "spec_sha256": dev["spec_sha256"],
    }


def review_correction(root: Path) -> None:
    if (root / "protocol/freeze.json").exists():
        raise ValueError("Already frozen")
    record = _correction(root)
    issue = _read(root / "protocol/defect.json")
    _regression(root, root / issue["test"], expect_failure=False)
    _save(root / "protocol/correction.json", record)


def _verify_correction(root: Path) -> dict:
    record = _read(root / "protocol/correction.json")
    _match(record["sources"], _source(root))
    _match(record, _correction(root))
    return record


def _freeze_record(root: Path) -> dict:
    folder = root / "protocol"
    corrected = (folder / "correction.json").exists()
    dev = _development(root, original=not corrected)
    if (folder / "defect.json").exists() and not corrected:
        raise ValueError("Unresolved implementation defect")
    correction = _verify_correction(root) if corrected else None
    label = (
        "validation-corrected"
        if corrected
        else "validation-recovery"
        if (folder / "validation-recovery").exists()
        else "validation"
    )
    valid = _receipt(root, label)
    sources = _source(root)
    _match(valid["evidence"]["sources"], sources)
    if corrected and valid["evidence"]["correction_sha256"] != digest(
        folder / "correction.json"
    ):
        raise ValueError("Mismatch: correction.json")
    if valid["dev_receipt"] != digest(folder / "dev/receipt.json"):
        raise ValueError("Development receipt changed")
    return {
        "stage": "freeze",
        "sources": sources,
        "engine_id": _id(sources),
        "rules_sha256": dev["rules_sha256"],
        "spec_sha256": dev["spec_sha256"],
        "dev_receipt": valid["dev_receipt"],
        "validation_receipt": digest(folder / label / "receipt.json"),
        "validation_label": label,
        "inputs": valid["evidence"]["inputs"],
        "policy": _policy(),
        "correction": _id(correction) if correction else None,
    }


def freeze(root: Path) -> None:
    record = _freeze_record(root)
    revision = None
    if (root / ".git").exists():

        def git(*args):
            result = subprocess.run(
                ["git", *args], cwd=root, capture_output=True, text=True, check=False
            )
            if result.returncode:
                raise ValueError("Cannot verify Git revision")
            return result.stdout.strip()

        if git("status", "--porcelain", "--untracked-files=all", "--", *GOVERNED):
            raise ValueError("Dirty governed source tree")
        git("ls-files", "--error-unmatch", "--", *GOVERNED)
        revision = git("rev-parse", "HEAD")
    _save(root / "protocol/freeze.json", {**record, "revision": revision})


def verify_freeze(root: Path) -> dict:
    frozen = _read(root / "protocol/freeze.json")
    expected = _freeze_record(root)
    _match(frozen, {**expected, "revision": frozen.get("revision")})
    return frozen


def gate(
    root: Path, stage: str, *, extraction: bool = False, corrected: bool = False
) -> None:
    if stage == "dev":
        if (root / "protocol/dev").exists():
            raise ValueError("Development review is sealed")
    elif stage == "validation":
        if (root / "protocol/freeze.json").exists():
            raise ValueError("Validation sealed by freeze")
        if corrected and not extraction:
            _verify_correction(root)
        else:
            _development(root)
    elif stage == "final":
        verify_freeze(root)
    else:
        raise ValueError("Block sealed")


def prepare_publication(
    root: Path, stage: str, evidence: dict, *, recovery: bool
) -> None:
    """Persist the verified archive's slice digest before exposing its directory."""
    label = stage + "-recovery" if recovery else stage
    _save(root / "protocol" / f"{label}.prepared.json", evidence)


def resume_extraction(root: Path, stage: str, reason: str) -> None:
    """Finish an interrupted receipt without trusting or replacing unknown inputs."""
    from replay import data

    if stage not in ("validation", "final"):
        raise ValueError("Expected a gated input")
    gate(root, stage, extraction=True)
    prepared = _read(root / "protocol" / f"{stage}.prepared.json")
    with _access(root, stage, "extract", recovery=reason) as evidence:
        folder = data.input_folder(root, stage)
        name = stage + ".manifest.json"
        if digest(folder / name) != prepared["manifests"][stage]:
            raise ValueError("Mismatch: " + name)
        data._load(folder, stage)
        evidence.update(prepared)


def _extracted(root: Path, stage: str) -> dict:
    label = (
        stage + "-recovery"
        if (root / "protocol" / f"{stage}-recovery.extract.json").exists()
        else stage
    )
    return _success(root, label, "extract")


def _compute(
    root: Path, stage: str, label: str, output: Path, *, practice: bool = False
):
    from replay import data
    from replay.config import load_rules
    from replay.experiments import run_matrix
    from replay.report import generate_report

    if stage != "dev":
        extraction = _extracted(root, stage)
        name = stage + ".manifest.json"
        _match(
            {name: extraction["manifests"][stage]},
            {name: digest(data.input_folder(root, stage) / name)},
        )
    sources = _source(root)
    inputs = _inputs(root, stage)
    spec = digest(root / "docs/SPEC.md")
    rules = root / ("practice.toml" if practice else "rules.toml")
    metadata = {
        "engine_id": _id(sources),
        "inputs": inputs,
        "rules_sha256": digest(rules),
        "spec_sha256": spec,
    }
    if label == "validation-corrected":
        metadata["correction_sha256"] = digest(root / "protocol/correction.json")
    if stage == "final":
        metadata["freeze_sha256"] = digest(root / "protocol/freeze.json")
    history, scored = data.load_block(root, stage)
    experiment = run_matrix(history, scored, load_rules(rules), block=stage)
    generate_report(experiment, output, label=label, provenance=metadata, fresh=True)
    proof = {**metadata, "sources": sources, "outputs": _outputs(output)}
    return experiment, proof


def _audit(root: Path, label: str) -> None:
    # Keep volatile audit metadata outside the deterministic report.
    keys = ("attempt", "stage", "operation", "label", "status", "utc")
    events = [
        {k: event[k] for k in keys if k in event}
        for event in _events(root)
        if event.get("label") != "practice"
    ]
    _save(root / "protocol" / f"{label}.audit.json", {"events": events})


def evaluate(
    root: Path,
    stage: str,
    *,
    rules_path: str | None = None,
    recovery: str | None = None,
    corrected: bool = False,
):
    practice = rules_path is not None
    if practice and (
        stage != "dev"
        or rules_path != "practice.toml"
        or (root / rules_path).is_symlink()
    ):
        raise ValueError("Only dev --rules practice.toml is permitted")
    if (corrected and (stage != "validation" or recovery is not None)) or (
        recovery is not None and stage == "dev"
    ):
        raise ValueError("Invalid rerun mode")
    if not practice:
        gate(root, stage, corrected=corrected)
        if stage != "dev":
            _extracted(root, stage)
    label = (
        "practice"
        if practice
        else stage + ("-corrected" if corrected else "-recovery" if recovery else "")
    )
    target = (
        root / ("practice" if practice else "results") / ("dev" if practice else label)
    )
    if stage != "dev" and target.exists():
        raise ValueError(f"Refusing another {label} attempt")
    with _access(
        root,
        stage,
        "evaluate",
        recovery=recovery,
        corrected=corrected,
        practice=practice,
    ) as evidence:
        target.parent.mkdir(exist_ok=True)
        with TemporaryDirectory(dir=target.parent) as temp:
            staged = Path(temp) / label
            experiment, proof = _compute(root, stage, label, staged, practice=practice)
            evidence.update(proof)
            if target.exists():
                if stage != "dev" or target.is_symlink():
                    raise FileExistsError(target)
                if _outputs(target) == proof["outputs"]:
                    return experiment
                # Retain prior development evidence, even across renderer changes.
                previous = target.with_name(f"{target.name}-previous-{uuid4().hex}")
                target.rename(previous)
                try:
                    staged.rename(target)
                except BaseException:
                    previous.rename(target)
                    raise
                print(f"Previous development report retained in {previous.name}")
            else:
                staged.rename(target)
    if stage == "final":
        _audit(root, label)
    return experiment


def reproduce(root: Path, *, label: str = "final") -> Path:
    if label not in ("final", "final-recovery"):
        raise ValueError("Expected a published final result")
    verify_freeze(root)
    original = _success(root, label, "evaluate")
    # Reproduction opens already published inputs and never writes to the release.
    token = _open.set(("history", *STAGES))
    try:
        _match(original["inputs"], _inputs(root, "final"))
        clone = root / "reproductions" / uuid4().hex
        _, proof = _compute(root, "final", label, clone)
        published = root / "results" / label
        changed = []
        for name, expected in original["outputs"].items():
            path = published / name
            if (
                not path.is_file()
                or digest(path) != expected
                or proof["outputs"][name] != expected
                or path.read_bytes() != (clone / name).read_bytes()
            ):
                changed.append(name)
        if changed:
            raise ValueError("Reproduction mismatch: " + ", ".join(changed))
    finally:
        _open.reset(token)
    return clone
