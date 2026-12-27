# Five-Factor Replay Implementation Plan

> **For agentic workers** — use superpowers:executing-plans after the user starts implementation. Native execution with one writer is recommended. This document is a plan, not authorization to begin.

**Goal** — Deliver a reproducible historical decision system whose individual trades and aggregate results a recruiter can independently verify.

**Architecture** — A Python CLI validates local daily bars and streams them through pure factor calculations, a stateful trading simulation and an append-only event ledger. A separate reporting layer reads the ledger once and produces static HTML and CSV. Keep the engine independent of the network, browser and AI providers.

**Tech stack** — Python 3.12 standard library at runtime, Decimal, dataclasses, csv, json, tomllib, argparse, html and pathlib. Development tools include uv, pytest, Ruff, a session calendar and optional Playwright. [Workflow](../../WORKFLOW.md) gives repositories and modes.

**Spec** — [Experiment contract and source](../../SPEC.md) and [test oracles](../../VERIFICATION.md). Read both. Proposed paths below do not exist yet.

## Global constraints

Historical or simulated data only. One stock on one market, five votes. Preserve the split, explicit costs, overnight gap handling and complete disclosure of mistakes. No real money, live endpoints, secrets or AI in the decision path. Keep final prices unavailable to the build and review sessions before freeze. One short demo and a single design/limitations/AI-log page. Keep the owner informed of each milestone.

## Review focus

1. Tomorrow's open leaks into position size — R1 and E1.
2. A split-adjusted value gets mixed into raw bars — D2.
3. A scheduled sale and gap stop sell twice — E1.
4. A stopped or halted period disappears from the target denominator — R2 and M2.
5. Empty trades make the report fail or display fictitious wins — M1 and H1.

## Architecture and ownership

| Planned path | Consumes → produces | Boundary |
|---|---|---|
| `replay/model.py`, `replay/config.py`, `rules.toml` | Validated settings → immutable Rules, Bar, Vote, Decision, Order, Fill, Trade, Mark and Run | One definition of values, units, threshold inclusivity and reason codes |
| `tools/prepare.py`, `data/<slice>.manifest.json`, `data/<slice>.sessions.csv`, `data/PROVENANCE.md` | Pinned archive plus requested block → one dated CSV and provenance | Only preparation may fetch data. Enforce release stage before extracting |
| `replay/data.py` | Previous and scored files, manifests and expected sessions → ordered validated bars | No fetching, sorting fixes or feature math |
| `replay/factors.py` | Trailing history through close → ordered five votes or warm-up | No position, order or future data |
| `replay/policy.py` | Votes, current state and rules → decision and reasons | No fill prices or cash mutation |
| `replay/risk.py` | Close, equity, cash and rules → size, cap, planned loss. Mark and peak → halt state | No data access. Keep share and currency units explicit |
| `replay/engine.py` | Bars, rules, state and injected decision function → chronological orders, fills, trades, marks and decisions | Only owner of cash, shares and event ordering |
| `replay/metrics.py`, `replay/experiments.py` | Run → metrics. Block and frozen rules → ten labeled runs and comparisons | Metrics never change trades. Benchmarks are explicitly separate |
| `replay/report.py`, `replay/report.css` | Base ledger, comparison summaries and provenance → offline HTML, CSV and JSON | Presentation never reruns policy or invents metrics |
| `replay/protocol.py` | Access attempts, reviewed inputs and run hashes → gate receipts, freeze, replay comparison | Own stage transitions and refuse duplicate final runs |
| `replay/__main__.py` | CLI arguments → calls to prepare-independent stages and exit status | Thin orchestration. No click-dependent calculations |
| `tests/`, `tests/fixtures/` | Hand-labeled inputs → isolated and end-to-end assertions | No network, secrets or hidden test prices |
| `README.md`, `submission/` | Verified outputs → setup and judging package | Verify a clean clone, document exact versions and limitations |

**Traceability.** A decision carries session, state, each vote and measure, score, action, reason and order ID if present. Keep decisions immutable. Emit one terminal order row per intent with ID, originating decision, trigger and secondary reasons, submitted and resolved sessions, side, quantity, cap, budget and status FILLED, EXPIRED or SKIPPED. Only FILLED rows include execution price, cost and cash after fill. Zero size means SKIPPED. A suppressed action without an order has the reason on its decision. Protective and final exits get their own order IDs and link to the opening trade. A trade carries both fills, budget, net result, breach and exit reason. A daily mark carries shares before and after opening execution, previous equity, capital weight, exposure flag, cash, closing shares, close, equity, peak, drawdown and halt flag. Link to the opening fill when applicable. All IDs are deterministic within block and scenario. Save schema version, source and input digests, rule digest, engine revision and scenario in the manifest.

## Proposed command contract

These are future acceptance criteria. No commands below are implemented yet.

| Command in CMD | Successful behavior |
|---|---|
| `uv run --locked python -m tools.prepare --block dev` | Fetch the pinned archive into memory, verify it and extract history and development data only |
| `uv run --locked python -m tools.prepare --block validation` | Use the same verified source and extract 2010 after the development gate |
| `py -3.12 -m replay run --block dev` or `py -3.12 -m replay run --block validation` | Validate input and write that block's ledger, ten scenario summaries and report |
| `py -3.12 -m replay freeze` | Require the validation receipt and a clean governed source tree, then create the immutable protocol record |
| `uv run --locked python -m tools.prepare --block final` | Verify the freeze before extracting the two reserved years. Use the pinned source hash and predefined date policy |
| `py -3.12 -m replay run --block final` | Verify protocol and data. Refuse reuse of the original output. Write the complete first batch |
| `py -3.12 -m replay reproduce --block final` | Offline replay of published inputs to a separate directory with canonical file comparisons. Return nonzero on disagreement |
| `py -3.12 -m replay run --block dev --rules practice.toml` | Keep interview practice in a separate output folder. Refuse alternate rules for validation and final |

Use the default repo root as the working directory. A fresh judge can open `results/final/index.html` directly after extracting the repo. Reproduction should work from the same checkout without Git metadata, developer dependencies, network or the external archive. Check governed files against the saved hashes.

## Completion gates

After build approval, progress as soon as evidence passes and the next step is authorized. Finish early whenever possible. No waiting periods, time quotas or scheduled pauses. Give Vansh a short review summary at each gate. A failed financial or data-integrity check blocks dependent work. Independent preparation such as demo structure can continue. Use the [submission note](../../SUBMISSION.md) only for organizer constraints.

| Task | Evidence to show Vansh |
|---|---|
| T0 | Scope, portal requirements, CLI help and Git destination |
| T1 | Dataset receipt and rejection of a bad input |
| T2 | Five votes and one threshold decision explained aloud |
| T3 | Hand-sized trade, limit expiry and loss math |
| T4 | One complete fixture trade, gap and halt in the ledger |
| T5 | Development results, all five comparisons and benchmark |
| T6 | Offline report and keyboard walkthrough |
| T6b | Synthetic release, crash recovery and byte-for-byte reproduction |
| T7 | Independent review, validation and frozen protocol before final access |
| T8 | First final report including losses and missed targets |
| T9 | Clean checkout, documented reproduction and disposition of findings |
| T10 | One page, recording and mock interview |
| T11 | Verified deliverables, authorized push, remote access and submission receipt |

## Working loop

For each T1–T9 test group use the named files and exact assertions in [verification](../../VERIFICATION.md). Add a failing test, run the focused command and confirm the failure is for the expected reason. Implement only that behavior. Run the focused checks again, then the full non-final suite. Inspect the diff with the user, record what changed, evidence and risks, and checkpoint only reviewed files. Use local commits during the approved build if permitted. Never publish from a review task. Future commands below describe the proposed interface and have not been run.

### T0 · Confirm scope and scaffold

- [ ] Read the portal fields after the owner selects #1. Check starter repo or required branch, visibility, demo method, deadline and AI disclosure. Record only non-private constraints. Resolve conflicts before coding.
- [ ] Inspect Git status and remotes. Prefer this existing repository, provisionally named five-factor-replay. Respect any organizer-supplied repo instead. Establish a baseline local commit for later comparisons when authorized.
- [ ] Add `pyproject.toml`, `uv.lock`, `.gitignore`, `.gitattributes`, `replay/__init__.py`, `replay/__main__.py`, `tests/test_cli.py`. Protect credentials, caches, virtual environment, private data and draft recordings. Put the calendar package, pytest and Ruff in the default dev group and Playwright in the optional browser group. Enforce LF for source, configuration, locks and generated text via Git attributes. Write UTF-8 without BOM, newline translation disabled, CSV with explicit LF terminator and fixed column order. Sort JSON keys, use fixed compact separators and one final LF. Serialize Decimal values in canonical plain notation without insignificant fractional zeros. Use stable row order and relative paths.
- [ ] Start with a failing CLI help smoke test. Verify `uv sync --locked` after creating the lock, then `py -3.12 -m replay --help` shows supported modes. Add subcommands as they become functional. Keep runtime dependencies empty.

### T1 · Establish data and rules

- [ ] Create model, config, rules, preparation and data files from the map. Start with D1–D3, D5 and the loader-only checks of D4 in `tests/test_data.py`. Run `uv run --locked pytest tests/test_data.py -q`.
- [ ] Implement pre-read logging and the preparation command and stage checks in protocol.py, defaulting to refusal for unopened stages. Fetch the pinned archive into memory, verify SHA-256 before parsing and compare dates with the independent calendar. Keep `data/history.csv` for 2005 and `data/dev.csv` for 2006–09. Generate separate manifests and expected session files. Separate later `validation.csv` and `final.csv` at their gates.
- [ ] Verify 252 history and 1,007 development rows. Generate the range and closing-move warnings in data.py with dated reasons and no automatic changes to observations. Check CLI errors on corrupted synthetic input. Show one raw development bar next to its normalized record. Stop on any discrepancy and reconcile it explicitly.

### T2 · Explain a decision without trading

- [ ] Add FT1–FT4 and S1 in `tests/test_factors.py` and `tests/test_policy.py`. Run `uv run --locked pytest tests/test_factors.py tests/test_policy.py -q`.
- [ ] Implement factors and policy. Display measure, threshold and reason per factor. Exercise warm-up, every score boundary, the +2 example and today's exit lockout. Verify the two position states over 486 combinations. Ask the owner to predict one result before showing it.

### T3 · Size before seeing the next bar

- [ ] Add R1–R2 in `tests/test_risk.py`. Run `uv run --locked pytest tests/test_risk.py -q`. Implement risk calculations and rule validation.
- [ ] Compare unrounded loss, fees, cap, quantity and drawdown triggers with the hand worksheet. Reject negative rates or nonpositive capital, nonsensical stop fractions, invalid windows, out-of-range votes and overlapping entry/exit settings.

### T4 · Prove the complete event sequence

- [ ] Complete the D4 first-close integration check in tests/test_data.py and rerun that file. Add E1–E4 to `tests/test_engine.py` using small synthetic bars and injected decisions. Pass the trailing window, state and rules to a decision function. Production uses the policy with an optional neutralized vote, tests may supply a fixed action. Run `uv run --locked pytest tests/test_engine.py -q`. Implement the engine in the five ordered steps from the spec.
- [ ] Run one fixture through the real factors and policy too. Use 49 closes at $100 followed by a $103 close. Set opens equal to closes, equal volumes and highs and lows 1% above and below each close. Votes must be +1, +1, 0, 0, 0. The next bar repeats the $103 bar and fills 113 shares at $103 with a $98.88 stop. The final bar opens and closes at $90. The gap exits once at $90 for a net loss of $1,490.809 and final cash $98,509.191. No further order should be placed.
- [ ] Check invariants after every fill and mark. Demonstrate recovery from a failed run with no partial success output. Save the checkpoint and proceed when checks pass.

### T5 · Measure and compare

- [ ] Write M1–M5 and X1 in `tests/test_metrics.py` and `tests/test_experiments.py`. Run `uv run --locked pytest tests/test_metrics.py tests/test_experiments.py -q`.
- [ ] Wire the development run command to produce a console summary. Implement metrics, neutralized-factor experiments, fee stress, cash and buy-and-hold. Verify exactly ten distinct scenario IDs. Confirm only the intended intervention differs. In metrics.py compute session exposure, capital weights, mean exposed-day returns and the fixed-allocation illustration. After all decisions are complete, join dated base votes to in-block opens for the two descriptive horizons. The engine must have no dependency on this calculation.
- [ ] Run `py -3.12 -m replay run --block dev` offline. Inspect monthly and yearly totals, exposure, nonzero counts, benchmark, worst loss and target misses. Document dev changes with reasons, including failed ideas. No performance-driven tuning of the reserved periods.

### T6 · Make the evidence readable

- [ ] Add H1, A1 and A2. Run `uv run --locked pytest tests/test_report.py tests/test_cli.py -q` and the separate browser check in the workflow. Implement report generation, then rerun development.
- [ ] Write `results/<block>/index.html`, `decisions.csv`, `orders.csv`, `trades.csv`, `equity.csv`, `periods.csv`, `scenarios.csv`, `metrics.json` and `manifest.json` for the base ledger and comparison summaries. Compute costs in one shared function and derive metrics once. Render offline HTML from the stored ledgers and summaries. Show scenario exposure columns and monthly marked equity versus realized results. Label the allocation illustration and include the 15-row vote table in metrics.json and HTML with counts and limitations. Keep scenario-specific detail reproducible by ID. Write into a temporary output location and publish only a complete run.
- [ ] First screen shows symbol, dates, test status, net return, drawdown, win rate with count, goal hits and costs. Add labeled equity and drawdown charts with an accessible table, monthly target table, factor comparisons and expandable trade explanations. Use inline SVG, bundled CSS, native details and relative file links. Include a losing example and explicit limitations. Verify file access with Wi-Fi unnecessary.

### T6b · Prove the release process on fixtures

- [ ] Start with X2, X3 and X4 in tests/test_experiments.py. Implement protocol.py receipts, freeze, access logging, final-run guard and offline reproduction. Wire the CLI for validation, freeze, final and reproduce. Add development-only --rules support for practice.toml, with output isolated under ignored practice/ and stamped PRACTICE. Refuse alternate rules elsewhere.
- [ ] After review, issue a development receipt. Before fetching validation, store a read-only snapshot of the approved specification and its digest alongside the dev receipt. Bind rule and computation hashes, warm-up mapping, scenario definitions, exposure conventions and forward horizons to that receipt. Verify it at validation preparation, execution and freeze. Each receipt identifies stage, input manifests, rules, computation digest, output hashes and review disposition. Validation preparation requires the approved dev receipt. Freeze requires the approved validation receipt. Verify all referenced digests. Test the complete sequence with disposable inputs before any real validation.
- [ ] Govern replay/{__init__,__main__,model,config,data,factors,policy,risk,engine,metrics,experiments,protocol}.py, tools/prepare.py, rules.toml, pyproject.toml and uv.lock. Derive the engine ID from a sorted table of relative paths and SHA-256 values. Bind history, dev and validation manifests, calendar policy, archive hash, evaluation dates and scenarios separately in protocol/freeze.json. Exclude the freeze itself, mutable logs, future final manifest, README and presentation files. Record renderer and CSS hashes in the results manifest. Read engine ID from verified contents even without Git.
- [ ] Append an attempt to protocol/access.jsonl before each extraction or initial evaluation, flush before reading data, then record success or failure. Separate extraction from evaluation. An earlier final evaluation attempt blocks a second initial run even if outputs vanished. Include a sanitized record in the release. A failed attempt requires documented recovery with a separately labeled result. Publish complete directories by same-volume rename to unused paths. Never silently replace files. Reproduction writes only to fresh ignored replay output and compares every deterministic CSV, JSON and HTML byte, excluding the separate audit log. Name each mismatch.
- [ ] Confirm the full synthetic cycle works before signing off development. The freeze is locally self-attested. Record its Git revision separately in the handoff after committing. An independently timestamped remote record requires separate publication authorization.

### T7 · Review and freeze

- [ ] Rerun X2–X4 guards. Ensure no unreleased bars exist in project data directories. Run all default tests, lint, formatting and browser checks. Review the whole diff for timing, accounting, hidden leakage, unclear names and repeated rules. Resolve blocking findings with a regression test.
- [ ] Release 2010 only. Run `py -3.12 -m replay run --block validation` once. Compare report to ledger. Record deviations, including no trades, without tuning. Reject changes to thresholds, votes, position rules or evaluation methods after validation opens, including attempts to improve a disappointing result. For an implementation defect cite the pre-validation spec clause, add a failing synthetic case and record original and corrected computation digests. Preserve the original receipt and outputs. Require a reviewed correction record linking the two revisions, unchanged rules and a labeled validation rerun before final access. Never regenerate the original development approval to conceal drift.
- [ ] Run `py -3.12 -m replay freeze` to save `protocol/freeze.json` with source revision, hash of governed source files, rules, lock, data policy, split dates, matrix, pre-validation rules digest, development receipt and validation receipt. Refuse undocumented differences. Record frozen local commit separately to avoid a self-referential hash. Demonstrate final mode rejects an altered rule. Show the freeze record to Vansh before opening final prices.

### T8 · Final evaluation

- [ ] Extract 2011–12 from the verified archive, validate the 502 dates and record normalized hash. Require intact frozen inputs. Run `py -3.12 -m replay run --block final` once as a batch. Archive first-run evidence and prohibit overwrite. Use no model suggestions or additional variants after seeing results.
- [ ] Confirm 24 monthly rows, two annual rows, ten scenarios, all decision explanations and exact cash reconciliation. Verify 500 one-session pairs and 496 five-session pairs per factor for the 502-session final block. Review flagged bars only after the batch is preserved. Preserve negative outcomes. Record any defect and apply the rerun disclosure in verification.

### T9 · Independent delivery test

- [ ] Write README for a fresh judge. Give Python version, setup, data provenance, example commands, latest report path, limitation, tests and reproduction steps. Put the two most useful commands first.
- [ ] In a fresh local clone with core.autocrlf=true at a path containing spaces and again from a ZIP without .git run `py -3.12 -m replay reproduce --block final` to a different directory with the official local data. Compare canonical results and verify offline HTML. Keep normal tests independent of the holdout. Confirm no private paths or credentials entered deliverables.
- [ ] Run the final code review and record actual command outcomes. Verify a copy of rules.toml named practice.toml changes the entry threshold to +3 only in practice. Score +2 now stays flat, +3 enters, and a long at +2 holds. Check frozen files are unchanged. Rehearse a small source change such as adding a displayed exit reason in a disposable development copy.

### T10 · Present the result

- [ ] Create `submission/design-and-ai.pdf` from the real log and evidence. One page, including architecture, five votes, risks, target, limitations, omissions, AI mistakes and what the owner rejected or changed.
- [ ] Record a short demo using the [shot list](../../WORKFLOW.md), verify playback and rehearse the live call. Use the portal's specified format when known. Keep a local backup.

### T11 · Release without surprises

- [ ] Check intended branch, reviewed file list, test receipt, demo access and no personal tracking link. Obtain explicit authorization for any remote creation, publication or submission that the owner has not already authorized.
- [ ] Verify remote head matches the reviewed commit after push. Test access as a judge, use the exact submission fields and retain the portal receipt privately. Never assume that pushing alone submits the entry.

## Recovery if a component fails

Preserve one complete run, five comparisons, costs, risk cases, protected final data, setup, report, recording and one page. Use plain HTML tables plus native expanders if charts fail. Use manual Chrome evidence if browser automation fails. If the pinned source fails, retry the same revision via GitHub or another download of the identical pinned bytes. Verify the identical checksum. A new source or synthetic-only fallback requires a new documented split and owner review before any evaluation. Never fill data holes with invented prices.
