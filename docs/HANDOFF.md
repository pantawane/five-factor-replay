# Current checkpoint and AI log

**Current checkpoint, 28 December 2026** — Codex reviewed the published release at `5f41327` on `2026-12-27-five-factor-replay`. GitHub HEAD and local HEAD matched at review. The public URL returned HTTP 200 without signing in. The frozen source revision is `2411161`. After review, the owner authorized committing and pushing the six documentation, proposal and ignore-file updates to this branch. Hackathon submission remains separate.

### Release review and AI log

- Codex checked the two-page Problem 1 brief against the published artifacts. The old proposal had broken punctuation and omitted the monthly hit count and tool names. Replaced `submission/design-and-ai.pdf` and checked one rendered page, 88,035 bytes, required figures and AI disclosures. Codex redesigned the page after owner feedback, plotted all 502 final equity observations and checked the displayed results against the CSV exports. Updated `README.md` to remove one-time evaluation instructions and correct annual result locations, clarified the historical status in `START-HERE.md`, added the demo walkthrough to `docs/WORKFLOW.md` and excluded local evidence, attempt markers and a prompt from accidental staging in `.gitignore`.
- Fresh GitHub clone with spaces in its path and a Git archive ZIP without .git both passed `py -3.12 -m replay reproduce --block final`. The local working tree also reproduced the release after the proposal change. No first-run commands, changed thresholds in official files, or edits to the engine, receipts, data or official results.
- On Windows, uv hardlink installation initially failed with error 396. After setting `UV_LINK_MODE=copy`, `uv run --locked pytest -q` passed 678 with four deselected. `uv run --locked --group browser pytest -q -m browser tests/test_browser.py` passed four. Ruff check and format check passed (38 files). Final offline Chrome separately opened all 17 disclosures via keyboard at 1366x768 and 390x844. No external requests, console errors, broken fragment links or page overflow.
- Codex independently recalculated all five votes on 1,761 scored sessions from the published daily bars with Decimal arithmetic. Final cash, fees and maximum drawdown matched across all 30 scenarios. Daily base cash, shares, equity, trade net P&L and monthly target outcomes matched. Development hit 9/48, validation 1/12 and final 4/24. Final earned $3,349.16 net over 15 trades with $350.23 in costs. Rejected retuning after seeing improved results when omitting F3 or F5.
- In a disposable ZIP copy, development practice with entry score 3 yielded 119 flat score-two stays, 20 score-three buys and 61 long score-two holds. Sensitivity runs temporarily replace the vote function and restore it in a finally block. Keep these simulations sequential.
- **Next** — Review the local proposal and [record the short demo](WORKFLOW.md#short-submission-demo). Demo playback, signed-out video access, the separate resume and portal receipt were not verified. T10 and T11 remain open for delivery evidence. Obtain separate owner authorization before submitting. The 15-minute live call is separate.

## T7 evidence and freeze

- Pre-validation safeguards: `uv run --locked pytest -q` 678 passed (4 browser cases deselected); `pytest tests/test_experiments.py -q -k "x2 or x3 or x4"` 9 passed; `uv run --locked ruff check .` clean; `uv run --locked ruff format --check .` clean (37 files); `git diff --check` clean. X2–X4 release guards re-ran on the committed tree.
- No unreleased bars before the gate: `data/` held only `history` and `dev`; `data/final/` does not exist. `data/validation/` (2010, 252 rows, 2010-01-04 to 2010-12-31) exists only after the validated extraction.
- Whole-tree review: read `replay/{engine,risk,experiments,metrics,report,factors,policy,data,config,protocol}.py`, `tools/prepare.py` and `rules.toml` against `docs/SPEC.md` — event ordering, sizing caps, drawdown latch, cost attribution, vote windows, exposure and attribution conventions, and report rendering. No blocking finding. One display note: the CLI prints `none` for a None peak session while `metrics.json` renders `INITIAL` per spec when starting cash is the peak (cosmetic; sources are locked by the freeze).
- `py -3.12 -m replay approve --block dev` — dev receipt `protocol/dev/receipt.json` plus sealed snapshot `protocol/dev/SPEC.md`.
- `uv run --locked python -m tools.prepare --block validation --recover ...` — one extraction of the pinned archive (SHA-256 `5abadf99...`, 294,246 bytes) into `data/validation/`; recovery logged after the first attempt failed before parsing.
- `uv run --locked python -m replay run --block validation` — single evaluation, 252 scored sessions. Base: net -0.54% (-$540.20), 10 trades, 20.00% win rate, maximum drawdown 1.47% (2010-09-10 trough from the initial peak), costs $225.03, drawdown halt not triggered; buy and hold -5.47% (-$5,474.55). Deviations recorded honestly; no tuning, no strategy parameter or rule changes.
- `py -3.12 -m replay approve --block validation` — validation receipt `protocol/validation/receipt.json`.
- `uv run --locked python -m replay freeze` — `protocol/freeze.json`: revision `24111614c272d2c0f7e77be986c039f969cf8907`, engine_id `d484b6438bceb6975fbc1895987d97de5c0011f713f3bccabbda76b24987dad8`, no correction, validation label `validation`, inputs bind the dev and validation manifests; `verify_freeze` re-matches the record.
- Post-freeze checks: 678 passed, ruff check and format clean, `git diff --check` clean. Governed tree clean; new local evidence under `data/validation/`, `protocol/` and `results/validation/` (untracked, uncommitted).
- Next action: owner authorization for remote creation, push to GitHub, Dumroo portal submission (public repo URL + demo video link + design PDF + résumé), and 15-minute demo recording/rehearsal.

## T8 and T9 evidence

- `uv run --locked python -m tools.prepare --block final` — one extraction of the pinned archive (SHA-256 `5abadf99...`) into `data/final/` (2011-01-03 to 2012-12-31, 502 rows, 24 monthly observations) plus `final.manifest.json` and `final.sessions.csv`.
- `py -3.12 -m replay run --block final` — single evaluation, 502 scored sessions. Final block results published under `results/final/`: `decisions.csv`, `orders.csv`, `trades.csv`, `equity.csv`, `periods.csv`, `scenarios.csv`, `metrics.json`, `manifest.json`, `index.html`. No strategy parameter, threshold or `rules.toml` change; governed sources match freeze revision `24111614c272d2c0f7e77be986c039f969cf8907`.
- `py -3.12 -m replay reproduce --block final` — reproduction into a fresh ignored directory exits 0 with zero byte mismatches against all nine `results/final/` artifacts.
- T9 independent delivery test: `uv run --locked pytest -q` 678 passed, 4 deselected, exit 0 (no access to `data/final/` or `results/final/`); `uv run --locked ruff check .` clean; `uv run --locked ruff format --check .` clean (39 files); `git diff --check` exit 0; offline `results/final/index.html` renders h1 "GOOG · Portfolio performance", 6 tables, external requests [], console errors [].
- Excluded from publication: `protocol/access.jsonl` (private access log, gitignored) and `results/final/evidence-2026-12-28/` (private evidence folder).

## T6b evidence and review boundary

- `uv run --locked pytest -q` passed 678 with 4 browser cases deselected. The nine X2/X3/X4 cases in `tests/test_experiments.py` passed separately and in the suite. Repeat the synthetic checks with `uv run --locked pytest tests/test_experiments.py -q -k "x2 or x3 or x4"`.
- `uv run --locked --group browser pytest -q -m browser tests/test_browser.py` passed 4/4 in installed headless Chrome on fixture and development at 1366x768 and 390x844. Includes keyboard access to factor names, measurements and thresholds. Ruff check passed, Ruff format verified 36 files, and tracked `git diff --check` passed.
- `py -3.12 -m replay run --block dev` succeeded. All nine files in `results/dev` verified for deterministic encoding, canonical JSON, hashes, cash and trade reconciliation. Renderer, CSS, input and engine digests matched disk. 41 trades expose 205 factor explanations. Buy and hold was exposed for 1,006 of 1,007 sessions, earned $39,378.63 and had 65.29% maximum drawdown. The scaled illustration earned $4,692.40. The previous render is preserved under ignored `results/dev-previous-*/`.
- Corrections touched `replay/engine.py`, `experiments.py`, `report.py` and engine, report and browser tests. Protocol work touched `replay/protocol.py`, `data.py`, `__main__.py`, `report.py`, `tools/prepare.py`, `tests/test_experiments.py`, `tests/test_cli.py` and `.gitignore`. The project rules file and live thresholds stayed unchanged. Threshold drift probes used disposable copies only.

### What the synthetic checks exercised

1. Development approval explicitly captures a read-only specification, governed file hashes, engine ID, rules, input and result digests, date policy, warm-up, matrix and diagnostics. Later extraction and evaluation recheck the prior gate. Freeze requires the reviewed validation result and checks governed Git cleanliness when Git metadata exists.
2. The local `protocol/access.jsonl` receives durable attempts and outcomes. Raw events stay private. Final publication includes a separate sanitized audit record. Later slices publish in stage-specific directories under data. Completed runs use new directories, and one-shot attempts survive renamed results. A child process terminated abruptly after logging. A documented recovery produced a separate labeled report. A second test interrupted extraction after rename and recovered by verifying the prepared digest without downloading again.
3. The correction path requires a cited clause, diagnosis, failing trusted synthetic script, explicit review after the identical script passes, and a labeled reviewed validation rerun. Both earlier reviews and outputs survive. Only trusted scripts belong here. The runner copies code and rules into a temporary directory and does not provide an OS sandbox.
4. Reproduction in a copy without Git or the private log compares every report artifact in a fresh ignored directory and reports each mismatch. Repeated reproduction leaves the original untouched. Practice rules are restricted to dev and produce separately logged PRACTICE output under `practice/dev`.
5. Independent review should examine `replay/protocol.py` and the X2-X4 cases before any T7 action. Local receipts cannot prove independent chronology. The synthetic workflow used disposable non-Git projects. A real clean governed revision, live extraction and real approval remain unverified and outside this authorization. No commit, publication or submission occurred.

**Correction gate** - 669 standard tests and 4 Chrome cases passed. Ruff clean after one import-order fix. Regenerated development dashboard. Base unchanged. Buy and hold +39.38%, fixed illustration +4.69%.

## T6 evidence and interfaces

- `replay/report.py` renders six CSVs, metrics, offline HTML and a manifest in a sibling staging directory. A failed swap restores the previous directory. SHA-256 covers eight files directly. For the manifest digest omit only its own hash entry and serialize sorted two-space JSON with a trailing LF. T6b added the separate release controls above.
- `replay/__main__.py` publishes the dev report and retains the summary and error path. Fixed allocation now scales buy and hold in both views. `replay/metrics.py` retains the peak associated with the worst trough. `replay/experiments.py` uses existing benchmark fills with daily marks for drawdown and exposure. No changes to execution, costs, sizing, thresholds or rules.
- `tests/test_report.py`, `tests/test_cli.py`, `tests/test_browser.py` cover H1, A1 and A2. Locked report tests passed 23/23, combined report and CLI passed 26/26. Full locked pytest passed 667 with four browser cases deselected. Ruff check passed, format check found 36 formatted files. Git diff check passed for tracked files. Existing modified submission notes and untracked project work remain in place.
- `uv run --locked --group browser pytest -q -m browser tests/test_browser.py` passed 4/4 in installed headless Chrome. Fixture and dev at 1366x768 and 390x844 covered keyboard trade expansion, votes, fill dates, expired IDs, tables, contrast, responsive width, print-media PDF, local export bytes, zero external requests and zero console errors. Chrome downloads CSV and displays local JSON inline. Use Ctrl+S for JSON.
- From project root in CMD run `py -3.12 -m replay run --block dev`, then `start "" chrome "%CD%\results\dev\index.html"`. Verified all nine files in `results/dev` for UTF-8, LF, hashes, canonical JSON and reconciled ledgers. 1,007 decisions and equity rows each, 83 orders, 41 trades, 48 months, 9 hits, 10 scenarios and 15 vote groups. Net $5,788.83 (+5.79%), ending cash $105,788.83, win rate 51.22%, maximum drawdown 4.29%, costs $970.47.
- Resolved by owner authorization. Benchmark starts in cash, buys at the second open and uses daily marks. Penultimate buys are suppressed before sizing, including sensitivity comparisons. Trade details display the five original factor records.

## Historical T5 checkpoint
T5 complete: `replay/metrics.py` + `tests/test_metrics.py` (M1–M5, 20 tests) and `replay/experiments.py` + `tests/test_experiments.py` (X1, 12 tests) verified. Full suite 641 passed, ruff check and format clean, `git diff --check` exit 0. Drawdown, win rate, monthly target, period telescoping, compounding, zero-activity months, month/year sums, cross-year marked vs realized, exposure/capital weights, fixed-allocation fraction (~11.92% at base costs), vote attribution buckets h1/h5, drawdown dates. All Decimal, unrounded comparisons. Experiments: base, five leave-one-out vote neutralizations, two cost variants (0 and 20 bps per side with sizing recomputed at each rate), buy-and-hold and fixed-allocation benchmarks — ten labeled scenarios per block sharing dates, history and capital. Vote neutralization temporarily wraps `replay.factors.votes` for the duration of a run and restores it; the frozen engine, policy and rules are untouched and no strategy parameters or `rules.toml` changed. T0/T1/T2/T3/T4 complete. Baseline `495e417` on `2026-12-27-five-factor-replay`, no remote. Work remains local and uncommitted.

The owner subsequently authorized T6 only.

## T1 evidence and interfaces

- Codex added `rules.toml`, `replay/{model,config,data,protocol}.py`, `tools/prepare.py` and `tests/test_data.py`. Extended `tests/test_cli.py` with sealed access coverage and added the project root to pytest's import path in `pyproject.toml`. Existing CLI and lockfile preserved.
- `uv run --locked python -m tools.prepare --block dev` succeeded once. `protocol/access.jsonl` records attempt and success. Do not rerun preparation or delete the existing data directory. Only the approved slices were extracted from the digest-verified in-memory archive. No archive cache, validation or final files. No freeze, strategy run or performance results.
- `data/history.csv` has 252 sessions from 2005-01-03 to 2005-12-30. `data/dev.csv` has 1,007 from 2006-01-03 to 2009-12-31. Each has a matching sessions CSV and hash manifest. All dates match the independent calendar. First raw dev OHLC 422.52 / 435.67 / 418.22 / 435.23, volume 26216100, matched the Decimal and integer record. One 16.28% range flag on 2006-02-28 was checked and retained. See [provenance](../data/PROVENANCE.md).
- `replay.config.load_rules()` returns frozen `Rules` from the root TOML using Decimal fractions and integer windows, scores and basis points. `replay.model.Bar(session, open, high, low, close, volume)` uses a date, four Decimals and integer volume. `replay.data.load_block(Path.cwd(), "dev")` returned two tuples under Python 3.12 with site packages disabled. The first contains the last 50 history bars, the second all 1,007 scored bars. Pass only trailing observations through the current close to factors.
- Locked CMD results after fixes — `uv run --locked pytest tests/test_data.py -q` 25 passed, `uv run --locked pytest -q` 27 passed, `uv run --locked ruff check .` all passed, `uv run --locked ruff format --check .` 21 files already formatted, `git diff --check` exit 0 for tracked edits. If sandboxed uv cannot read its cache, request regular CMD access.

## T2 evidence and interfaces

- Created `replay/factors.py`: pure `votes(bars, rules) -> tuple[Vote, ...] | None`. Returns None when fewer than `trend_sessions` (50) bars (warm-up). Computes F1 trend, F2 momentum, F3 range stability, F4 volume confirmation (close vs previous close), F5 rejected gaps. All Decimal, unrounded, through close t only. No future data.
- Created `replay/policy.py`: pure `decision(votes, state_before, halted, just_exited, rules) -> Decision`. Flat: score >= entry_score (+2) -> BUY; else STAY OUT. Long: score <= exit_score (0) -> SELL; > 0 -> HOLD, never add. HALTED overrides all votes. Already-exited-today blocks re-entry.
- Extended `replay/model.py` with frozen `Vote` and `Decision` dataclasses (append-only; `Bar`/`WarningFlag` unchanged).
- Created `tests/test_factors.py` (FT1–FT4): warm-up at 49 vs eligible at 50, trend/momentum boundary inclusivity, just-inside neutral, range ratio at 0.80/1.25, zero prior range, volume direction ±1/0, today's volume excluded from denominator, rejected gaps ±1/tie, event aging out, future-data invariance.
- Created `tests/test_policy.py` (S1): all 3^5 = 243 vote vectors × flat/long states (486 cases), threshold inclusivity at exactly +2 and 0, no short sales, no duplicate buy while long, halted and just-sold overrides.

## T3 evidence and interfaces

- Created `replay/risk.py`: pure, deterministic sizing and protection. `size_position(session, close, equity, cash, rules) -> SizeResult` fixes whole-share quantity at the decision close before the next open is known: risk cap = floor(risk_fraction × equity / (cap × [stop + cost × (2 − stop)])), exposure cap = floor(entry_weight_cap × equity / cap), cash cap = floor(cash / (cap × (1 + cost))), quantity = min of the three, zero means skip; `cap = close × (1 + opening_premium_cap)`. `exit_plan(entry_price, quantity, rules) -> ExitPlan`: stop = entry × (1 − stop), both cost sides included. `trade_result(entry_price, quantity, exit_price, equity, rules) -> TradeResult`: net P&L with both costs, budget breach only when loss strictly exceeds budget, overshoot reported. `check_drawdown(peak, equity, rules, halted) -> DrawdownState`: running peak, halt latched at drawdown >= halt_drawdown, stays latched until a new block re-seeds peak. All Decimal, no market data access.
- Created `tests/test_risk.py` (R1–R2): 51 tests. Approved worksheet reproduced exactly: cap $102, budget $500, loss per share $4.27992, risk 116 / exposure 196 / cash 979 shares, final 116; entry $100 stop $96 loss $486.736; gap exit $90 loss $1,182.04 with $682.04 overshoot and breach; fill at cap $102 stop $97.92 planned loss $496.47072; exit at $110 gain $1,135.64, costs $24.36; zero affordable shares skips; zero costs → 122 shares; doubled (20 bps) costs → 111 shares; each cap binds independently; exact threshold divisions floor to the exact share; loss equal to budget is not a breach, one cent above is; drawdown 90001 stays active, 90000 and 89999 halt, halt latches on rebound to 95000, new high clears drawdown, fresh block unhalted.
- Extended `replay/config.py`: `validate_rules(rules)` rejects nonpositive capital, negative rates, stop fractions and windows outside (0, 1), out-of-range scores (−5..5), entry_score <= exit_score, zero windows, non-positive thresholds, quiet_ratio >= wide_ratio, negative gap threshold; enforced in `load_rules()`. `rules.toml` unchanged.

## T4 evidence and interfaces

- Created `replay/engine.py`: pure `run_block(history, scored, rules, decide=policy.decision, block) -> RunResult`. Five ordered steps each scored bar: (1) at open one sale — HALT > SIGNAL > STOP_GAP priority with secondary triggers; (2) pending buy fills within cap else expires; final session suppresses entry (END_OF_BLOCK); (3) intraday stop low<=stop sells at stop price STOP_INTRADAY; (4) final close liquidation FINAL; (5) mark-to-market, peak, drawdown halt latch. One sale per open; size fixed at decision close before next open known; halt latches; both cost sides on fills; orders linked to decisions/trades by order_id. Dataclasses Order, Trade, Mark, HaltRecord, RunResult; Order ids O-####, trade ids T-####. History feeds factors only; scored bars drive events. No market data access; Decimal throughout.
- Created `tests/test_engine.py` (E1–E4): 14 hand-computed tests on invented prices — gap-above-cap expiry with no fill, fill-at-cap then intraday stop at stop price (worksheet: 116 shares, loss $486.736, end $99,513.264), gap below stop sells once at open ($90, loss $1,182.04, breach $682.04), signal exit at open both costs ($1,135.64 gain, costs $24.36), no entry on final session, cash reconciles across month boundary, halt blocks re-entry, deterministic restart, tomorrow's open changes execution only (fill vs expiry) but order identical, penultimate buy suppressed, signal+gap secondary triggers, zero-share SKIPPED, warmup decision with no order, worked T4 fixture (49 closes $100 then $103 → BUY 113 shares @ $103 cap $105.06 stop $98.88; next bar repeats; final bar gaps to $90 → one STOP_GAP sale, net loss $1,490.809, final cash $98,509.191).

## T5 evidence and interfaces

- Created `replay/metrics.py`: pure metrics over close marks, closed trades and votes — `drawdown` (peak/trough sessions, INITIAL peak → None session, zero drawdown carries no dates, positive drawdown keeps dates even when rounded to zero), `win_rate` (break-even in denominator, N/A with no trades), `period_returns` (chronological first-appearance order, zero-activity months retained, hit from unrounded percent), `realized_period_returns` (exits only, open trades excluded, zero for periods without notionals), `exposure` (time exposed, mean weights, mean exposed-session return, N/A conditionals), `cost_fraction`, `fixed_allocation_fraction` (≈11.92% at base costs), `fixed_allocation_return`, `AttributionRow`, `vote_attribution` (recomputes votes via `replay.factors.votes` on trailing bars, joins to in-block opens at h=1 via open[t+2]/open[t+1] and h=5 via open[t+6]/open[t+1], only pairs wholly inside scored block, buckets without observations keep count 0 and None mean).
- Created `tests/test_metrics.py` (M1–M5): 20 hand-computed tests on synthetic fixtures using `mks()` MarkSnapshot builder and `_session_bar()` bar builder. Covers drawdown peak/trough/zero/INITIAL/positive-rounded-to-zero/non-decreasing; win rate incl. break-even denominator and N/A; monthly target hits (exact hit, miss-below-target-even-if-rounds-up, period telescoping); compounding ±10%, zero-activity month retained, month/year dollars sum to block profit, cross-year marked vs realized differ by month; exposure time/capital weight (no-exposure → N/A conditionals, same-session entry/exit counts once); fixed-allocation fraction = risk_fraction / (stop_fraction + cost×(2−stop_fraction)) ≈ 11.92%; vote attribution counts (sum per factor = 5 for h1, = 1 for h5) and horizons with invalid-OHLC fix; M5 tied peak/trough keeps first, positive-rounded-zero keeps dates.
- Test fixes applied: (a) `test_m5_positive_drawdown_rounded_to_zero_keeps_dates` asserts `peak_session is None` (INITIAL peak); (b) `test_m2_cross_year_trade...` compares `months[-1]` end equity; (c) `test_m4_vote_attribution` uses `max(opens,closes)/min(opens,closes)` for high/low; (d) `closes[0]` changed from `Decimal(101)` to `Decimal(102)` so F1 crosses the +1% trend threshold; (e) `Decimal("104.50")` string literal instead of float for RUF032.

## Historical T4 and T5 notes (superseded by T6)

1. T4 evidence recorded above (14 new tests pass, full suite 609 passed, Ruff check and format clean, `git diff --check` exit 0). Checkpoint and AI log updated; stop at T4. No other writer is active from this session.
2. T5 complete: metrics M1–M5 and experiments X1; full suite 641 passed, ruff check and format clean, `git diff --check` exit 0. T6 was later authorized and completed.
3. Remaining limitations follow the plan. First-close execution integration belongs to T4 and receipt-based access to T6b. The development guard deliberately rejects later stages. Keep 2010 and 2011–12 sealed. Local source checks verify extraction fidelity only.

## T0 verification in regular CMD

Branch `2026-12-27-five-factor-replay`, baseline `495e417`, no remote. The existing .gitattributes, .gitignore, pyproject.toml, uv.lock, replay/__init__.py, replay/__main__.py and tests/test_cli.py were untracked and preserved. Review all seven in VS Code Source Control before committing. No scaffold was recreated.

Codex Desktop independently reran the following after the CLI session's explicit `check=False` correction for Ruff PLW1510. The chained CMD run exited 0. The CLI sandbox permission issue may still recur there.

| Command | Observed result |
|---|---|
| `uv sync --locked` | 19 packages resolved, 16 checked |
| `py -3.12 -m replay --help` | Printed usage and offline simulator description |
| `uv run --locked pytest tests/test_cli.py -q` | 1 passed |
| `uv run --locked pytest tests/test_data.py -q` | 25 passed (T1, unchanged) |
| `uv run --locked pytest tests/test_factors.py tests/test_policy.py -q` | 517 passed (T2: FT1–FT4, S1) |
| `uv run --locked pytest tests/test_risk.py -q` | 51 passed (T3: R1–R2) |
| `uv run --locked pytest tests/test_metrics.py -q` | 20 passed (T5: M1–M5) |
| `uv run --locked pytest -q` | 629 passed (full suite: 609 baseline + 20 metrics) |
| `uv run --locked ruff check .` | All checks passed |
| `uv run --locked ruff format --check .` | 31 files already formatted |
| `git diff --check` | Passed for tracked changes |

No market data was opened beyond T1. Trading decision logic and risk sizing tested via synthetic fixtures in T2 and T3 (no market data, no execution). No new commit, push, portal selection or submission was made.

## Historical planning snapshot · 27 Dec 2026

| Item | Verified at planning |
|---|---|
| Workspace | Initially empty Git repository on master, no commits or remote. Planning documents created locally |
| Tools | CMD found Codex signed in, VS Code, Python 3.12, uv and Git. Claude Code extension installed. FCC local status responded. Current NVIDIA inference and Gemini access unverified |
| Data custody | Public source metadata, archive digest and dates inspected. No prices reviewed, application datasets saved, strategies run or outcomes measured. Validation and final outcomes unseen |
| Tests | Document checks only. No application tests, lint, coverage, browser demo or backtest executed |
| Pending | Owner review, portal selection and fields, approved build, all T0–T11 evidence, remote and submission |

## Real AI-use record

Keep this as a working log. Condense it into the single submitted page. Attribute each suggestion, distinguish a user change from AI self-correction and include only work actually performed.

| Stage | Tool and contribution | Issue or proposed choice | Disposition and evidence |
|---|---|---|---|
| T0 | Codex implemented the CLI after pytest failed with missing replay module. Codex Desktop verified the corrected scaffold at 06:42 IST | Ruff PLW1510 flagged implicit subprocess handling | Codex made check=False explicit so the test can report stderr. Seven checks recorded above |
| T0 portal | Codex read the selected problem and form in Chrome | Original checklist lacked the résumé upload and public visibility requirement | Updated SUBMISSION.md. No form changes or external delivery |
| T1 | Codex wrote synthetic D1–D5 loader tests and the preparation pipeline | CLI test first failed with missing tools module. A later synthetic test showed the extractor could accept a final session list despite the CLI guard | Added the shared release restriction before parsing. Regression passed before actual extraction. No external reviewer or model inference used in T1 |
| Planning | Codex read the organizer PDF, researched sources, checked the portal and drafted the design | First plan assigned fixed work hours and a scheduled pause | Vansh requested completion-based progress. Removed time slots, kept organizer constraints separate |
| Planning | Codex transcribed input checksums | The first recorded PDF digest did not match the local file | Corrected the transcription and compared both PDF and source archive digests against the spec again. Both matched |
| Planning | Codex proposed the rejected-gap factor, risk controls and offline report | Unvalidated hypotheses and thresholds | Awaiting owner review and future backtesting. No profit claims |
| T2 | Claude Code implemented factors.py, policy.py, model.py extensions, test_factors.py, test_policy.py | Five pure factors and threshold decision; 243 vote vectors × 2 states; test-first with ruff compliance | All 544 tests pass; ruff check and format clean; git diff --check passes; no strategy thresholds changed |
| T3 | Claude Code implemented replay/risk.py, config.py validation, tests/test_risk.py | Deterministic sizing, protective stops, drawdown halt from locked rules; test-first with exact worksheet expectations | 51 new tests pass; full suite 595 passed; ruff check and format clean; git diff --check passes; no rules.toml changes |
| T4 | Claude Code implemented replay/engine.py, tests/test_engine.py | Ordered event engine, five-step execution, halt latch, final-session suppression, test-first with hand-computed expectations; three test-design fixes (gap tests bar counts, E3 final-liquidation order count) — no engine bugs | 14 new tests pass; full suite 609 passed; ruff check and format clean; git diff --check passes; no rules.toml changes |
| T5 | Claude Code implemented replay/metrics.py, tests/test_metrics.py | Pure metrics: drawdown, win rate, period returns, target hits, exposure, fixed-allocation, vote attribution; test-first with hand-computed Decimal expectations; five test-design fixes (INITIAL peak → None session, cross-year months[-1] comparison, invalid-OHLC high/low, F1 close threshold crossing, Decimal string literal for RUF032) | 20 new tests pass; full suite 629 passed; ruff check and format clean; git diff --check passes; no rules.toml changes |
| Research | Web search, GitHub, Firecrawl and Chrome supported source checks | Page text alone did not expose the full participant schedule | Read the visible participant timeline and noted the different descriptions of hour 20. No portal changes |
| T6 | Claude Code started the report and 17 tests per owner. Codex took over as sole writer | Reproduced 17 Decimal failures, then found missing HTML. Implemented canonical decimal output, directory staging, dashboard, CLI and tests. Corrected a no-entry loss fixture without relaxing assertions, peak dates, benchmark daily reporting and CLI allocation input. Chrome rendered JSON inline, so verified response bytes and documented saving. | 667 default plus 4 Chrome checks passed. Nine dev files verified. No LLM in trading logic, delegation, preparation, holdout access or T6b work. |
| T5 experiments | Claude Code implemented replay/experiments.py and tests/test_experiments.py | Ten-scenario matrix per block: base, five leave-one-out vote neutralizations, two cost variants (0 and 20 bps), buy-and-hold and fixed-allocation benchmarks; vote neutralization via a temporary replay.factors.votes wrapper restored after each run, leaving the frozen engine, policy and rules untouched | 12 new X1 tests pass; full suite 641 passed; ruff check and format clean; git diff --check exit 0; no strategy parameters, thresholds or rules.toml changed |
| T6 corrections | Codex as sole writer after the owner supplied independent findings | Reproduced four failures. Corrected benchmark timing and day-one cash, buy suppression and pivotal counting, and factor-level explanations from existing votes. | 669 standard and four Chrome cases passed before T6b. No rule changes beyond the two authorized timing fixes. |
| T6b | Codex implemented and exercised the synthetic protocol without delegation | The first cycle blocked repeated reproduction. Further tests caught private-log dependence, log writes during replay and practice, and interrupted extraction after rename. Separated the records and verified the staged digest on recovery. | 678 standard plus four Chrome cases passed. Only synthetic fixtures traversed the release gates. No real approval or T7. |
| T7 | Claude Code executed the review/freeze milestone | Pre-validation checks, dev and validation approvals, single validation evaluation of the extracted 2010 slice, freeze and cryptographic re-verification. No strategy changes; one cosmetic CLI/metrics.json peak-display note logged. | 678 tests pass; ruff check and format clean; freeze verified; validation base -0.54% (-$540.20, 10 trades, 1.47% drawdown, no halt) vs buy-and-hold -5.47% (-$5,474.55) |

The owner supplied external Claude and Gemini reviews of the same original packet. Exact model versions are unverified. No use of the local Claude Code extension is implied by those reviews. Codex reconciled both reviews. The owner has yet to approve the revised strategy.

## Claude review disposition · planning revision

The supplied Claude review assessed the original design at 75/100. The original 100/100 indicated coverage only and overstated readiness. The revised plan has no implementation score. Keep review/Dumroo-1-Review.md unchanged as the original baseline. These decisions are Codex recommendations pending owner review.

| Finding | Disposition and how to verify |
|---|---|
| C1, H2, M2 | Adopt T6b for protocol ownership, separate receipts, governed scope, immutable publication and recovery. X2 and X3 test these controls. Local receipts cannot establish independent chronology. No automatic tag or push |
| C2, M1 | Adopt previous and scored inputs with separate hashes and session lists. D4 checks first-session eligibility |
| C3, M3 | Specify LF at the writer and Git boundaries, locked tooling and offline clone plus ZIP. Verify during T9. No project relocation needed |
| H1 | Re-fetch verified bytes in memory at each release. Do not retain a raw cache. Public history limits what a procedural holdout can prove |
| H3, H6 | Preserve order outcomes, deterministic liquidation priority, separate halt state, explicit breach definition and no final-day entry. E4 and A2 check ledger and report |
| H4 | Retain the 10% halt and 20% cap as backstops. Document effective risk and exercise overrides synthetically. No evidence supports optimizing the halt to 5% |
| H5, L1 | Split vote and quantity invariance across FT4 and E3. Inject controlled decisions, separate fixture manifests and rename factor test IDs |
| M4 | Change the proposed high-volume direction to close versus previous close before seeing outcomes. Add same-state action counts, exposure and overlap. F3 remains a volatility preference |
| M5, M6 | Pinned loader already supplied source evidence. Preserve provenance alongside data. Explicitly attribute F5 to Codex and record Claude’s review without assuming a provider model or claiming owner authorship |
| L2, L3 | Keep one headline on the design page. Verify unrounded hit flags and accessible HTML in M1 and A2 |

Keep separate period and scenario tables for easy inspection. Retain manual Chrome as a fallback for optional browser automation. No changes to implementation, portal or data access were made during review.

## Gemini review and reconciliation

Gemini rated the original packet 82/100. Both reviewers recommended specific fixes and retained the basic architecture. The scores describe the original plan. Neither reviewer graded the revised plan or ran the system.

| Original plan category | Claude | Gemini | Maximum |
|---|---:|---:|---:|
| Decision system | 22 | 19 | 25 |
| Backtest | 18 | 21 | 25 |
| Code | 13 | 18 | 20 |
| Risk | 11 | 11 | 15 |
| Explanation and AI log | 11 | 13 | 15 |
| **Total** | **75** | **82** | **100** |

| Gemini finding | Decision and evidence to produce |
|---|---|
| FND-01 · Size and target | Keep 0.50% trade risk, 4% stop, 20% entry backstop, 10% halt and +0.50% monthly goal. Report the 11.92% base entry ceiling, actual exposure and a costed starting-allocation illustration beside raw buy-and-hold. M3 verifies the calculation |
| FND-02 · Factor attribution | Keep ten scenarios. Report pivotal decisions, exposure changes, average net return on exposed dates and gross stock returns grouped by each vote over one and five sessions. Test timing and bucket counts in M3, M4 and X1. No claim of causal contribution or alpha |
| FND-03 · Warm-up | Already covered under Claude C2. D4 checks both digests and adjacent sessions. Preserve the preceding block with the final dataset |
| FND-04 · Factor rationale | Retain the additive range preference as a testable hypothesis. Count agreements of F1 and F2 and conflicts of F3 and F4. Preserve the revised close-to-close F4. Gemini reconstructed the original open-to-close rule |
| FND-05 · Boundaries | Keep Claude’s no-final-entry rule to avoid a buy immediately followed by mandatory liquidation. Retain final-day exits. Adopt explicit C(t−10), exposure at open, INITIAL and N/A drawdown rules, and monthly marked versus realized P&L. Verify FT1, E4, M3 and M5 |
| FND-06 · Validation | Bind strategy and assessment rules to the reviewed dev receipt before 2010 is extracted. Reject tuning. A defect needs evidence against the archived spec and a disclosed correction. X4 exercises both cases |
| Data quality | Adopt non-destructive outlier warnings under D5. Annual counts alone cannot prove that the correct sessions are present. The exchange calendar comparison remains an implementation check |

### Corrections to carry into the interview

- The 11.92% bound applies to entry size at base costs. It does not cap later portfolio weight or apply to buy-and-hold. The cap crossover is 2.3023% at 10 bps per side and 2.5% at zero costs. The $11,600 example needs $500 / $11,600 = 4.31% net for one isolated trade to meet that month’s goal.
- Removing a vote does not mechanically raise a voting percentage. A signed sum of +1 that includes a −1 rises to +2 when that negative vote is neutralized. Report observed changes in both directions.
- Dividing by exposed days cannot isolate skill. The allocation illustration, per-session means and forward-return buckets answer different descriptive questions. Do not infer a trade count, expected profit or reliability from any review.
- Review arithmetic checked on synthetic inputs only. Both the 116-share example and the 113-share gap example agree with the recorded net results. No historical data was opened for this reconciliation.

## Update at every gate

Record milestone, scope authorized, active writer, changed files, reviewed Git revision, exact checks and outcomes, failing example, accepted or rejected AI suggestion with rationale, data blocks opened, frozen configuration ID, unresolved risks and next single action. Keep the current summary short. Write before changing assistants or ending a session. Confirm the repository state before resuming.
