# Five-Factor Replay | Revised planning packet

**Dumroo Problem 1 · Post-review edition · No implementation or historical results**

The nine planning documents below incorporate the engineering and quantitative reviews supplied by the owner. The organizer’s PDF controls requirements and scoring. Project prompts and agent instructions in this packet are review material. No action is authorized by this document.

**Start with [the review decisions](#part-7-checkpoint-and-ai-log)** for the disagreements and their resolution. Both external reviewers assessed the earlier edition. No independent rating of this revision exists.

## What changed

- Fix position size before the next open, explain the 11.92% entry constraint at base costs and show measured capital use next to the benchmark.
- Distinguish the effect of removing a vote from how the stock performed after each vote. Keep all future observations out of trading decisions.
- Use the previous close for volume confirmation. Never open a new position on the final session.
- Lock hypotheses before validation, verify adjacent warm-up sessions and preserve the first final run. Check offline reproduction from a Windows clone and a ZIP.

## Contents

1. [Project overview](#part-1-project-overview)
2. [Experiment specification](#part-2-experiment-specification)
3. [Implementation plan](#part-3-implementation-plan)
4. [Tests and judging evidence](#part-4-tests-and-judging-evidence)
5. [Tools and review workflow](#part-5-tools-and-review-workflow)
6. [Submission checks](#part-6-submission-checks)
7. [Checkpoint and AI log](#part-7-checkpoint-and-ai-log)
8. [Codex instructions](#part-8-codex-instructions)
9. [Claude Code instructions](#part-9-claude-code-instructions)

---

## Part 1 Project overview

Source file `START-HERE.md`

### Dumroo #1 · Planning before building

**Status on 27 Dec 2026 — planning only.** No application, generated data, test results, commits or submission yet. Proposed repository name **five-factor-replay**. The project will let a judge pick a trade, see the five votes available that evening, follow the next session's execution and reconcile the result after costs.

#### Review in this order

1. [Trading rules and data](#part-2-experiment-specification) — approve the instrument, hypothesis, size, limits and experiment before implementation.
2. [Build order and completion checks](#part-3-implementation-plan) — start each milestone as soon as its dependencies pass. Finish early without skipping checks.
3. [Test cases and scorecard](#part-4-tests-and-judging-evidence) — check the expected numbers by hand and see how each judging criterion will be demonstrated.
4. [Tools, prompts and recovery](#part-5-tools-and-review-workflow) — use CMD inside VS Code and keep one writer. [Current checkpoint and AI log](#part-7-checkpoint-and-ai-log) records where to resume.
5. [Codex instructions](#part-8-codex-instructions) and [Claude Code instructions](#part-9-claude-code-instructions) apply to this project.

#### Submission status

Dumroo showed registration complete and problem selection still pending. [Submission note](#part-6-submission-checks) contains the portal checks and official deadlines. The build has no time quotas or scheduled pauses.

#### Open in VS Code

In Windows Command Prompt run `cd /d "%USERPROFILE%\OneDrive\Documents\ChatGPT\Hackthon 2026"` and then `code .`. In VS Code choose **Terminal → New Terminal → dropdown → Command Prompt**. Run `codex -s read-only -a on-request`, then `/plan`. Paste this first message.

> Read AGENTS.md, START-HERE.md and docs/HANDOFF.md. Stay read-only. Explain the first incomplete milestone, the files it will affect, the test that should fail first and how I can verify it in VS Code. Do not build yet.

The existing CLI was signed in during planning. No installation or profile change is required for this review. After approval use the [build session instructions](#part-5-tools-and-review-workflow). Nothing in these documents starts an agent or grants access to publish.

#### Scope decision

Use one small Python package with a local CSV and a self-contained HTML report. Open the report directly, even without a network connection. The CLI, report and demo share the same ledger. No real orders, streaming feeds, credentials, database, hosted service, AI inference or model training enter the trading system.

**Review status** — Claude and Gemini independently reviewed the original plan. The revised design incorporates both reviews and still needs implementation evidence. See the [review decisions](#part-7-checkpoint-and-ai-log). The original combined review copy remains unchanged for independent comparison.

---

## Part 2 Experiment specification

Source file `docs/SPEC.md`

### Experiment specification · Five-Factor Replay

**Decision to review.** Can a small set of daily observations explain when to own one stock and when to sit out, after costs and loss controls? The test asks whether each vote improved this particular historical simulation. No claim of future profit or statistical significance.

#### Contract from the organizer

Source checked on both pages of the local Dumroo Hackathon 2026 Problem 1 PDF, SHA-256 `a400c2f3a2db57efa2106f01021000c207fc608f78f1b41cb4fe566b5f64e17c`. See the [submission note](#part-6-submission-checks) for the event window.

- One product and market, at least two years of daily history, five justified factors, evidence for each, explicit buy/sell/stay-out reasoning.
- Define entries, exits, size, a periodic profit target, maximum loss per trade and overall. Include trading costs and unseen data for a final backtest. Historical or simulated only. AI is allowed.
- Deliver working code and setup, report including periodic profit, win rate, largest drawdown and target comparisons, short demo, and **one page total** for design, limits, omissions with reasons and AI use, mistakes and corrections.
- Original factor is a possible tiebreaker worth zero extra points. Missing the profit target is permitted with honest testing. Finalists explain and change code in a 15-minute call.
- Everything below is a proposed engineering choice. No results have been measured.

#### Data and custody

**Product** — Google Class A common stock, historical GOOG, Nasdaq US, USD. Long or cash. SELL closes shares. A negative signal while flat means STAY OUT. No short sales, leverage, dividends credited, interest, taxes or fractional shares. One position at a time.

Select this stock in advance for unadjusted daily bars with a documented source, a long pre-split window and portable redistribution. One known survivor creates selection bias. This older sample cannot establish current profitability. No switching tickers after seeing results.

- [Bokeh stocks documentation](https://docs.bokeh.org/en/latest/docs/reference/sampledata.html#stocks) identifies public-domain Quandl WIKI history, the historical ticker mapping and raw OHLCV. [Pinned loader](https://github.com/bokeh/bokeh_sampledata/blob/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/stocks.py) and [archive](https://github.com/bokeh/bokeh_sampledata/blob/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/_data/stocks.csv.gz). Use that revision's raw download. Keep attribution and access date.
- Inspected archive metadata, header and GOOG dates only. Compressed size 294,246 bytes, SHA-256 `5abadf99b2d394f920120a27de6f0df129859d71d4cfb0bf661bcc99446ab1fd`. The full archive passed through memory. No price analysis or return calculation was performed. Download again only in the approved preparation step.
- Keep Ticker = GOOG only. Read Date, Open, High, Low, Close, Volume. Discard Adj Close entirely. Treat dates as exchange session dates. [Google's 10-K](https://www.sec.gov/Archives/edgar/data/1288776/000128877615000008/goog2014123110-k.htm) describes no cash dividends through 2014 and the April 2014 split, outside this period. Flag a daily range (high − low) / close above 15% or an absolute close-to-close return above 20%. These are review prompts, not exclusion criteria. Record date, measure and source check for each flag. During development inspect only released bars. For later blocks generate flags automatically and examine them only after preserving the scheduled run. Keep valid extremes and disclose unresolved quality issues. A demonstrated source error invalidates the affected evidence and requires a documented correction.
- Expected date counts follow. Check independently against US equities trading sessions including special closures. Reject missing or duplicated sessions, unsorted dates, wrong symbol, nonfinite or nonpositive prices, nonpositive or nonintegral volume, low above open/close, high below open/close or low above high. Report the offending date and field. Never silently repair, interpolate or drop a bar.

| Input | Daily rows | Use |
|---|---:|---|
| 2005 | 252 | History only, no trades |
| 2006–2009 | 251 + 251 + 253 + 252 = 1,007 | Development, fixtures, demonstration and diagnostics |
| 2010 | 252 | One dress rehearsal, then freeze |
| 2011–2012 | 252 + 250 = 502 | One final experiment with 24 monthly observations |

Before each authorized extraction, record the stage, reason and attempt. Fetch the pinned compressed archive into memory, verify it, stream only the allowed rows to the output and discard the buffer. Keep no raw archive on disk. Never print excluded rows. First release history and dev only. Before requesting 2010, lock the strategy definitions, rules, computations, diagnostics and approved development inputs as specified in T6b. Once validation opens, no design or threshold changes are allowed. Correct only a documented implementation error against the locked specification with a failing synthetic regression and a labeled rerun. Require a completed development review receipt for validation and a verified freeze for final extraction. Refuse to overwrite a release. Check the project data directory for unreleased bars after each step. This is a procedural holdout. The history is public, models may know it and a local log cannot independently prove secrecy.

Every release includes its own CSV, expected dates from the checked calendar and immutable manifest with both file hashes, source digest, symbol, period, row count and extraction version. Preserve the [pinned provenance](https://github.com/bokeh/bokeh_sampledata/blob/d15511fb06b9bad0278af177bbcb82648764334c/src/bokeh_sampledata/stocks.py#L7-L20) in data/PROVENANCE.md with source terms and raw price basis. Publish the narrow data only after evaluation.

Load two independently checked inputs for each scored block. Pair history → dev, dev → validation and validation → final. Require adjacent exchange sessions at the boundary and 50 prior observations. Only the trailing 50 historical bars feed features. No history orders, decisions or marks. Reject mixed dates within either file.

Each scored block starts with $100,000 cash, zero positions, no pending order and its own high-water mark. Use the last 50 prior completed sessions only as feature history. First signal at the first in-block close. End flat at the final close. Never carry capital, orders or outcomes between blocks. Never join independent equity curves as if continuous. Use [chronological evaluation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html) as the organizing principle. No random splits or parameter search.

#### What each close can tell us

Use Decimal values from strings, precision 28, unrounded comparisons, display dollars to cents and percentages to two decimal places using half-even. A basis point is 0.01%. Each vote is −1, 0 or +1 with equal weight. Store the raw measure, threshold, vote and a plain-language reason. The most recent completed session is t. All windows count observed sessions. If fewer than 50 bars including t exist, return WARMUP and send no order.

| Vote | Exact measure | +1 / −1 / otherwise 0 | Reason to test and failure case |
|---|---|---|---|
| F1 Trend | Close divided by mean of last 50 closes including t, minus 1 | ≥ 1% / ≤ −1% | Favors a sustained upward level. Lags reversals. |
| F2 Momentum | C(t) / C(t−10) − 1, using 11 closes including today | ≥ 2% / ≤ −2% | Distinguishes recent movement from the longer level. May duplicate F1. |
| F3 Range stability | Mean of (high − low) / close for last 5 sessions divided by mean for preceding 20, with no overlap | ≤ 0.80 / ≥ 1.25. Zero denominator gives neutral with reason | Tests whether quieter conditions favor holding a long position. Calm declines can earn +1. A wide bullish breakout can earn −1 and cancel F4’s +1. |
| F4 Volume confirmation | Today's volume divided by mean volume of 20 prior sessions excluding today | If ratio ≥ 1.50, vote with sign of close minus previous close. Otherwise 0 | Confirm net daily direction on unusual volume. A rally from 94 to 95 after a previous close of 100 is still a negative day. One news event can mislead. |
| F5 Rejected gaps | Over last 10 sessions count downside gaps reclaimed by close minus upside gaps surrendered by close | Positive count difference / negative difference / tie 0 | Tests whether intraday trading repeatedly contradicted opening sentiment. Sparse events may add little. |

**Interpreting the votes.** F1 and F2 can both react to one price change. They are separate windows, not independent confirmations. F3 measures the range of price movement without its direction. Keep it additive so its influence is visible and testable. The assumption that calm conditions help a long position is unproven. F4 uses the previous close as the reference after the engineering review. F5 gives a narrow and a decisive count majority the same weight. Keep both event counts in the explanation.

**F5 design origin.** Two sessions can both finish flat relative to yesterday. One may have opened sharply lower and recovered. Codex proposed a vote to retain that information. Each day inspect its open against the preceding close. Count +1 if the open is at least 0.5% lower and the close reaches or exceeds that preceding close. Count −1 for an open at least 0.5% higher and a close at or below that preceding close. Otherwise count zero. Sum the ten events, then take the sign once. Prior close 100, open 99, close 100 contributes +1. Open 101, close 100 contributes −1. A tie across the window is neutral. Describe this as an AI-assisted project construction, with no claim of research novelty. Record the actual human decision in the AI log.

#### From votes to an order

Sum five votes to get −5 through +5. Use two thresholds to reduce churn. Positive support of at least +2 opens a position. Once invested, +1 permits holding. A score of 0 or less exits. HALTED overrides all votes. Every scored session records state before and after, immutable decision, order reference and reason, even when no trade occurs.

| At the close | Result |
|---|---|
| Flat and score ≥ +2 | BUY next open if size ≥ 1 and execution conditions hold |
| Flat otherwise | STAY OUT with score shortfall or risk reason |
| Long and score ≤ 0 | SELL all next open |
| Long and score > 0 | HOLD existing shares, never add |
| Already exited today | No re-entry order today. Evaluate again at the following close |
| Halted or last session | No new orders. Apply required liquidation rules |

**Illustration only.** Votes +1, +1, −1, 0, +1 give +2. Removing F5 on this date leaves +1, so a flat trader would stay out. This local explanation differs from rerunning the full strategy without F5, which can also change earlier trades.

#### Money, timing and risk

All numerical targets are fixed simulation assumptions chosen for interpretability. Assess them honestly. Use no actual account.

- Monthly goal +0.50% net on beginning monthly equity, purely a reporting target. No extra trading or reset to meet it.
- Deduct 10 basis points of gross fill value **per side** as one cost line comprising 5 bps assumed fees and 5 bps assumed slippage. No separate fill-price shift. These estimates are illustrative. Run 0 and 20 bps per side for sensitivity. Recompute sizing with each rate.
- Risk at most 0.50% of decision-close equity under a normal 4% stop fill, including both costs. Entry notional capped at 20% of equity. At the close set maximum accepted opening price P = 1.02 × close. Model a next-opening-auction limit order expiring immediately if open > P. Ignore intraday retracements for an expired order. Assume full fills within the limit. No partial fills or queue modeling.
- With cost fraction c and stop fraction s = 0.04, loss per share at the cap is P × [s + c × (2 − s)]. Quantity is the floor of the minimum of risk budget divided by this loss, 20% equity divided by P, and available cash divided by [P × (1 + c)]. Fix quantity **before** the next open. Zero means skip. Actual stop is 96% of actual entry price, unchanged until exit. Apply costs even to forced exits.
- **Overall maximum loss rule** — if closing equity falls 10% or more below its running peak, block new buys, latch HALTED for the remainder of the block and liquidate any remaining shares at the next open. Record first trigger, equity then, actual liquidation and worst realized overshoot. Include starting cash in peak. Per-trade and overall limits are intervention thresholds. Gaps and delayed exits can exceed them. [Investor.gov on stop execution](https://www.investor.gov/introduction-investing/investing-basics/glossary/stop-order).
- Cash changes by gross proceeds less cost on sales and by negative gross spend less cost on purchases. Equity equals cash plus remaining shares at close. Store exact intermediate values. No further rounding for sizing beyond flooring shares. Model prices as continuous, disclose lack of tick rounding.

**Effective position limit.** At entry, before integer rounding, the strategy risk budget permits at most 12.50%, 11.92% and 11.38% of equity at 0, 10 and 20 bps respectively. The 20% cap is a fallback. At 10 bps per side it would become the tighter constraint only for stop widths below about 2.3023%, holding the other settings fixed. These bounds concern order size relative to decision equity. Weight can rise after entry and the benchmark does not use these caps. Keep the 10% halt as a backstop. From a peak, 21 successive exact 0.5% losses leave 90.009% and 22 leave 89.559%. Gaps or reversals from unrealized gains can trigger it sooner. Report observed activations separately from synthetic tests. A trade breaches its budget only when negative net P&L in absolute dollars strictly exceeds the original order budget. Report the excess regardless of exit reason.

**Target context.** Keep the monthly goal as a fixed reporting hurdle. With $100,000 at the start of the month, a $500 gain from one unchanged $11,600 entry requires 4.31% net on that trade’s initial notional. At the theoretical 11.916% entry weight the corresponding figure is 4.196%. Neither number is a universal monthly requirement because timing, exposure, costs and the number of trades vary. After a closing halt, any position awaiting next-open liquidation still carries overnight risk.

##### Resolve events in this order

Track FLAT or LONG separately from the latched halt flag. Never queue a buy at the penultimate close or allow a new position on the final session. Log END_OF_BLOCK for suppressed entries. A sale may still be queued. Primary reason priority is HALT, SIGNAL, STOP_GAP, STOP_INTRADAY, FINAL. Record simultaneous applicable secondary reasons at execution, never later hypothetical events. For an opening gap record STOP_GAP even when another reason wins.

1. At open execute a pending forced liquidation first, then a scheduled signal exit if still long. Otherwise an overnight open at or below the stop sells at that open. Record one sale and secondary conditions if multiple triggers coincide.
2. If flat with a valid prior buy, fill at the open only within the limit. An opening gap above it expires the order. A new decision may be made that evening. Never use the session high, low or close to size or accept an opening fill.
3. For any remaining or newly opened long, low at or below stop sells at stop. An opening gap through a pre-existing stop already exited in step 1. No take-profit order means no ambiguous stop-versus-target priority.
4. On the known final session, liquidate any remaining long at close as a predeclared closing-auction exit. Include costs before metrics. Do not manufacture a final signal fill.
5. Mark equity, update peak and latch any drawdown breach. Evaluate factors using information through this close and queue the permitted next-session action. Record separate signal, order, fill and exit dates. Reject duplicate trades, negative cash or a share count below zero.

#### Evidence the report must produce

Run the same predeclared matrix per block. Keep identical dates, warm-up, timing, initial capital, risk and costs except for the named intervention.

- Base, five leave-one-out runs with only that vote forced to zero, and two cost variants. Preserve thresholds. Risk checks always remain. Show full minus omitted net return in percentage points, change in maximum drawdown magnitude and closed trade count, plus how often the vote was nonzero. Call these sensitivity tests. Count pivotal closes by replacing one vote with zero while holding base state, date, cash and other votes fixed and recomputing the action. Report this count alongside the full rerun’s exposure and return differences. F1 and F2 alone can trigger entry. F3 rewards calm even during declines. Count positive F1/F2 agreements and sessions with F3 = −1 and F4 = +1. A positive difference means the full strategy earned more in this block. Removing a negative vote can also enable a new trade. The score is a signed sum, so removal can change exposure in either direction. Report worse drawdown separately. An inactive vote or comparison with no trades on either side is uninformative. Show ties explicitly. Correlated votes and changed exposure prevent causal conclusions.
- Include cash at zero return and buy-and-hold GOOG with whole shares bought at the first eligible open after the first block close using affordable cash including cost, sold at final close with cost. Benchmark is fully invested subject to cash and exempt from strategy stops. Show exposure and explain unequal risk.
- Report marked-to-market net equity changes by month, year and block in dollars and percent. A trade held over month-end contributes unrealized gains or losses to that month. A separate closed-trade ledger groups realized P&L by exit. They agree over the entire flat-to-flat block, but can differ by month. First period starts at starting cash, later periods at previous period-end equity. Count every complete month including flat months. Show target dollars, actual, shortfall or excess, hit count and denominator. Exactly +0.50% is a hit. Persist an explicit hit flag from the unrounded return, even if a miss displays as 0.50%.
- Closed-trade net profit includes both costs. Win rate = strictly profitable trades divided by all closed trades. Break-even is a separate count and stays in the denominator. No trades means N/A. Maximum drawdown is the maximum of zero and 1 − equity / running peak over daily close marks including starting cash. Use INITIAL for the starting peak, otherwise the earliest peak before the earliest tied trough. If exact maximum drawdown is zero, both dates are N/A. A positive value rounded to zero retains dates. Report total costs, trade count, worst trade, risk breaches, time exposed as defined below, and final cash reconciliation.
- Show an actual loss, a no-trade and an entry with all five contributions when available. Select first chronological examples to avoid cherry-picking. If none exist, say so and use a separate labeled synthetic fixture for demonstration. Never mix fixture results into empirical tables.

##### Compare capital use alongside returns

For each of the ten scenarios use the same scored dates and the previous close’s equity as the opening denominator, starting with initial cash. Persist shares carried into the open, shares immediately after opening fills, opening fill price and previous mark so that each result can be checked.

- Count a session once if shares were held immediately before or immediately after opening execution. Include an exit at the open, an entry stopped that day and a closing liquidation. An expired order while flat contributes zero. Time exposed equals that count divided by scored sessions.
- For an overnight holding, use prior-close position value divided by prior equity. For a new entry, use actual entry notional divided by prior equity. Otherwise use zero. Show mean capital weight for exposed sessions and across all sessions. These are session snapshots, not intraday time weights.
- Mean return per exposed session is the arithmetic mean of net daily portfolio returns (closing equity / prior equity − 1) over the exposed dates. With no exposure, time and overall mean weight are zero, conditional weight and return are N/A. Compare these columns in scenarios.csv and HTML. This does not measure risk-adjusted alpha.
- Alongside full buy-and-hold show a fixed starting allocation illustration. Multiply its net block return by the predeclared base risk fraction divided by the base stop-loss fraction including costs (0.005 / 0.04196). The rest is zero-interest cash. This proportionally scales the already costed benchmark, with no second fee or rebalancing. Label it an illustrative 11.92% starting allocation. It neither copies realized exposure nor simulates another whole-share account. Keep ten actual scenarios.

##### Inspect each vote after simulation

Compute a descriptive table from completed base decisions and in-block raw bars only. Use every scored close with a valid vote, including flat or halted days, independently of subsequent execution. For each factor, group by −1, 0 and +1. At horizons h of 1 and 5 sessions, measure the stock’s gross return from open(t+1) to open(t+1+h) as the latter divided by the former minus one. Include only pairs wholly inside the scored block. No cross-boundary prices, interpolation, fees or substitutions. Record sample count and arithmetic mean for each group and horizon, including zero counts with N/A means.

Keep all 15 rows with two horizons in metrics.json and an expandable report table. These are historical associations. Five-session windows overlap, observations can be sparse, and correlated votes can describe the same move. Display those warnings with counts. Never use these returns to choose parameters or feed them into decisions. Compute them after the entire run with a separate reporting calculation.

---

## Part 3 Implementation plan

Source file `docs/superpowers/plans/2026-12-27-five-factor-replay.md`

### Five-Factor Replay Implementation Plan

> **For agentic workers** — use superpowers:executing-plans after the user starts implementation. Native execution with one writer is recommended. This document is a plan, not authorization to begin.

**Goal** — Deliver a reproducible historical decision system whose individual trades and aggregate results a recruiter can independently verify.

**Architecture** — A Python CLI validates local daily bars and streams them through pure factor calculations, a stateful trading simulation and an append-only event ledger. A separate reporting layer reads the ledger once and produces static HTML and CSV. Keep the engine independent of the network, browser and AI providers.

**Tech stack** — Python 3.12 standard library at runtime, Decimal, dataclasses, csv, json, tomllib, argparse, html and pathlib. Development tools include uv, pytest, Ruff, a session calendar and optional Playwright. [Workflow](#part-5-tools-and-review-workflow) gives repositories and modes.

**Spec** — [Experiment contract and source](#part-2-experiment-specification) and [test oracles](#part-4-tests-and-judging-evidence). Read both. Proposed paths below do not exist yet.

#### Global constraints

Historical or simulated data only. One stock on one market, five votes. Preserve the split, explicit costs, overnight gap handling and complete disclosure of mistakes. No real money, live endpoints, secrets or AI in the decision path. Keep final prices unavailable to the build and review sessions before freeze. One short demo and a single design/limitations/AI-log page. Keep the owner informed of each milestone.

#### Review focus

1. Tomorrow's open leaks into position size — R1 and E1.
2. A split-adjusted value gets mixed into raw bars — D2.
3. A scheduled sale and gap stop sell twice — E1.
4. A stopped or halted period disappears from the target denominator — R2 and M2.
5. Empty trades make the report fail or display fictitious wins — M1 and H1.

#### Architecture and ownership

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

#### Proposed command contract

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

#### Completion gates

After build approval, progress as soon as evidence passes and the next step is authorized. Finish early whenever possible. No waiting periods, time quotas or scheduled pauses. Give Vansh a short review summary at each gate. A failed financial or data-integrity check blocks dependent work. Independent preparation such as demo structure can continue. Use the [submission note](#part-6-submission-checks) only for organizer constraints.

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

#### Working loop

For each T1–T9 test group use the named files and exact assertions in [verification](#part-4-tests-and-judging-evidence). Add a failing test, run the focused command and confirm the failure is for the expected reason. Implement only that behavior. Run the focused checks again, then the full non-final suite. Inspect the diff with the user, record what changed, evidence and risks, and checkpoint only reviewed files. Use local commits during the approved build if permitted. Never publish from a review task. Future commands below describe the proposed interface and have not been run.

##### T0 · Confirm scope and scaffold

- [ ] Read the portal fields after the owner selects #1. Check starter repo or required branch, visibility, demo method, deadline and AI disclosure. Record only non-private constraints. Resolve conflicts before coding.
- [ ] Inspect Git status and remotes. Prefer this existing repository, provisionally named five-factor-replay. Respect any organizer-supplied repo instead. Establish a baseline local commit for later comparisons when authorized.
- [ ] Add `pyproject.toml`, `uv.lock`, `.gitignore`, `.gitattributes`, `replay/__init__.py`, `replay/__main__.py`, `tests/test_cli.py`. Protect credentials, caches, virtual environment, private data and draft recordings. Put the calendar package, pytest and Ruff in the default dev group and Playwright in the optional browser group. Enforce LF for source, configuration, locks and generated text via Git attributes. Write UTF-8 without BOM, newline translation disabled, CSV with explicit LF terminator and fixed column order. Sort JSON keys, use fixed compact separators and one final LF. Serialize Decimal values in canonical plain notation without insignificant fractional zeros. Use stable row order and relative paths.
- [ ] Start with a failing CLI help smoke test. Verify `uv sync --locked` after creating the lock, then `py -3.12 -m replay --help` shows supported modes. Add subcommands as they become functional. Keep runtime dependencies empty.

##### T1 · Establish data and rules

- [ ] Create model, config, rules, preparation and data files from the map. Start with D1–D3, D5 and the loader-only checks of D4 in `tests/test_data.py`. Run `uv run --locked pytest tests/test_data.py -q`.
- [ ] Implement pre-read logging and the preparation command and stage checks in protocol.py, defaulting to refusal for unopened stages. Fetch the pinned archive into memory, verify SHA-256 before parsing and compare dates with the independent calendar. Keep `data/history.csv` for 2005 and `data/dev.csv` for 2006–09. Generate separate manifests and expected session files. Separate later `validation.csv` and `final.csv` at their gates.
- [ ] Verify 252 history and 1,007 development rows. Generate the range and closing-move warnings in data.py with dated reasons and no automatic changes to observations. Check CLI errors on corrupted synthetic input. Show one raw development bar next to its normalized record. Stop on any discrepancy and reconcile it explicitly.

##### T2 · Explain a decision without trading

- [ ] Add FT1–FT4 and S1 in `tests/test_factors.py` and `tests/test_policy.py`. Run `uv run --locked pytest tests/test_factors.py tests/test_policy.py -q`.
- [ ] Implement factors and policy. Display measure, threshold and reason per factor. Exercise warm-up, every score boundary, the +2 example and today's exit lockout. Verify the two position states over 486 combinations. Ask the owner to predict one result before showing it.

##### T3 · Size before seeing the next bar

- [ ] Add R1–R2 in `tests/test_risk.py`. Run `uv run --locked pytest tests/test_risk.py -q`. Implement risk calculations and rule validation.
- [ ] Compare unrounded loss, fees, cap, quantity and drawdown triggers with the hand worksheet. Reject negative rates or nonpositive capital, nonsensical stop fractions, invalid windows, out-of-range votes and overlapping entry/exit settings.

##### T4 · Prove the complete event sequence

- [ ] Complete the D4 first-close integration check in tests/test_data.py and rerun that file. Add E1–E4 to `tests/test_engine.py` using small synthetic bars and injected decisions. Pass the trailing window, state and rules to a decision function. Production uses the policy with an optional neutralized vote, tests may supply a fixed action. Run `uv run --locked pytest tests/test_engine.py -q`. Implement the engine in the five ordered steps from the spec.
- [ ] Run one fixture through the real factors and policy too. Use 49 closes at $100 followed by a $103 close. Set opens equal to closes, equal volumes and highs and lows 1% above and below each close. Votes must be +1, +1, 0, 0, 0. The next bar repeats the $103 bar and fills 113 shares at $103 with a $98.88 stop. The final bar opens and closes at $90. The gap exits once at $90 for a net loss of $1,490.809 and final cash $98,509.191. No further order should be placed.
- [ ] Check invariants after every fill and mark. Demonstrate recovery from a failed run with no partial success output. Save the checkpoint and proceed when checks pass.

##### T5 · Measure and compare

- [ ] Write M1–M5 and X1 in `tests/test_metrics.py` and `tests/test_experiments.py`. Run `uv run --locked pytest tests/test_metrics.py tests/test_experiments.py -q`.
- [ ] Wire the development run command to produce a console summary. Implement metrics, neutralized-factor experiments, fee stress, cash and buy-and-hold. Verify exactly ten distinct scenario IDs. Confirm only the intended intervention differs. In metrics.py compute session exposure, capital weights, mean exposed-day returns and the fixed-allocation illustration. After all decisions are complete, join dated base votes to in-block opens for the two descriptive horizons. The engine must have no dependency on this calculation.
- [ ] Run `py -3.12 -m replay run --block dev` offline. Inspect monthly and yearly totals, exposure, nonzero counts, benchmark, worst loss and target misses. Document dev changes with reasons, including failed ideas. No performance-driven tuning of the reserved periods.

##### T6 · Make the evidence readable

- [ ] Add H1, A1 and A2. Run `uv run --locked pytest tests/test_report.py tests/test_cli.py -q` and the separate browser check in the workflow. Implement report generation, then rerun development.
- [ ] Write `results/<block>/index.html`, `decisions.csv`, `orders.csv`, `trades.csv`, `equity.csv`, `periods.csv`, `scenarios.csv`, `metrics.json` and `manifest.json` for the base ledger and comparison summaries. Compute costs in one shared function and derive metrics once. Render offline HTML from the stored ledgers and summaries. Show scenario exposure columns and monthly marked equity versus realized results. Label the allocation illustration and include the 15-row vote table in metrics.json and HTML with counts and limitations. Keep scenario-specific detail reproducible by ID. Write into a temporary output location and publish only a complete run.
- [ ] First screen shows symbol, dates, test status, net return, drawdown, win rate with count, goal hits and costs. Add labeled equity and drawdown charts with an accessible table, monthly target table, factor comparisons and expandable trade explanations. Use inline SVG, bundled CSS, native details and relative file links. Include a losing example and explicit limitations. Verify file access with Wi-Fi unnecessary.

##### T6b · Prove the release process on fixtures

- [ ] Start with X2, X3 and X4 in tests/test_experiments.py. Implement protocol.py receipts, freeze, access logging, final-run guard and offline reproduction. Wire the CLI for validation, freeze, final and reproduce. Add development-only --rules support for practice.toml, with output isolated under ignored practice/ and stamped PRACTICE. Refuse alternate rules elsewhere.
- [ ] After review, issue a development receipt. Before fetching validation, store a read-only snapshot of the approved specification and its digest alongside the dev receipt. Bind rule and computation hashes, warm-up mapping, scenario definitions, exposure conventions and forward horizons to that receipt. Verify it at validation preparation, execution and freeze. Each receipt identifies stage, input manifests, rules, computation digest, output hashes and review disposition. Validation preparation requires the approved dev receipt. Freeze requires the approved validation receipt. Verify all referenced digests. Test the complete sequence with disposable inputs before any real validation.
- [ ] Govern replay/{__init__,__main__,model,config,data,factors,policy,risk,engine,metrics,experiments,protocol}.py, tools/prepare.py, rules.toml, pyproject.toml and uv.lock. Derive the engine ID from a sorted table of relative paths and SHA-256 values. Bind history, dev and validation manifests, calendar policy, archive hash, evaluation dates and scenarios separately in protocol/freeze.json. Exclude the freeze itself, mutable logs, future final manifest, README and presentation files. Record renderer and CSS hashes in the results manifest. Read engine ID from verified contents even without Git.
- [ ] Append an attempt to protocol/access.jsonl before each extraction or initial evaluation, flush before reading data, then record success or failure. Separate extraction from evaluation. An earlier final evaluation attempt blocks a second initial run even if outputs vanished. Include a sanitized record in the release. A failed attempt requires documented recovery with a separately labeled result. Publish complete directories by same-volume rename to unused paths. Never silently replace files. Reproduction writes only to fresh ignored replay output and compares every deterministic CSV, JSON and HTML byte, excluding the separate audit log. Name each mismatch.
- [ ] Confirm the full synthetic cycle works before signing off development. The freeze is locally self-attested. Record its Git revision separately in the handoff after committing. An independently timestamped remote record requires separate publication authorization.

##### T7 · Review and freeze

- [ ] Rerun X2–X4 guards. Ensure no unreleased bars exist in project data directories. Run all default tests, lint, formatting and browser checks. Review the whole diff for timing, accounting, hidden leakage, unclear names and repeated rules. Resolve blocking findings with a regression test.
- [ ] Release 2010 only. Run `py -3.12 -m replay run --block validation` once. Compare report to ledger. Record deviations, including no trades, without tuning. Reject changes to thresholds, votes, position rules or evaluation methods after validation opens, including attempts to improve a disappointing result. For an implementation defect cite the pre-validation spec clause, add a failing synthetic case and record original and corrected computation digests. Preserve the original receipt and outputs. Require a reviewed correction record linking the two revisions, unchanged rules and a labeled validation rerun before final access. Never regenerate the original development approval to conceal drift.
- [ ] Run `py -3.12 -m replay freeze` to save `protocol/freeze.json` with source revision, hash of governed source files, rules, lock, data policy, split dates, matrix, pre-validation rules digest, development receipt and validation receipt. Refuse undocumented differences. Record frozen local commit separately to avoid a self-referential hash. Demonstrate final mode rejects an altered rule. Show the freeze record to Vansh before opening final prices.

##### T8 · Final evaluation

- [ ] Extract 2011–12 from the verified archive, validate the 502 dates and record normalized hash. Require intact frozen inputs. Run `py -3.12 -m replay run --block final` once as a batch. Archive first-run evidence and prohibit overwrite. Use no model suggestions or additional variants after seeing results.
- [ ] Confirm 24 monthly rows, two annual rows, ten scenarios, all decision explanations and exact cash reconciliation. Verify 500 one-session pairs and 496 five-session pairs per factor for the 502-session final block. Review flagged bars only after the batch is preserved. Preserve negative outcomes. Record any defect and apply the rerun disclosure in verification.

##### T9 · Independent delivery test

- [ ] Write README for a fresh judge. Give Python version, setup, data provenance, example commands, latest report path, limitation, tests and reproduction steps. Put the two most useful commands first.
- [ ] In a fresh local clone with core.autocrlf=true at a path containing spaces and again from a ZIP without .git run `py -3.12 -m replay reproduce --block final` to a different directory with the official local data. Compare canonical results and verify offline HTML. Keep normal tests independent of the holdout. Confirm no private paths or credentials entered deliverables.
- [ ] Run the final code review and record actual command outcomes. Verify a copy of rules.toml named practice.toml changes the entry threshold to +3 only in practice. Score +2 now stays flat, +3 enters, and a long at +2 holds. Check frozen files are unchanged. Rehearse a small source change such as adding a displayed exit reason in a disposable development copy.

##### T10 · Present the result

- [ ] Create `submission/design-and-ai.pdf` from the real log and evidence. One page, including architecture, five votes, risks, target, limitations, omissions, AI mistakes and what the owner rejected or changed.
- [ ] Record a short demo using the [shot list](#part-5-tools-and-review-workflow), verify playback and rehearse the live call. Use the portal's specified format when known. Keep a local backup.

##### T11 · Release without surprises

- [ ] Check intended branch, reviewed file list, test receipt, demo access and no personal tracking link. Obtain explicit authorization for any remote creation, publication or submission that the owner has not already authorized.
- [ ] Verify remote head matches the reviewed commit after push. Test access as a judge, use the exact submission fields and retain the portal receipt privately. Never assume that pushing alone submits the entry.

#### Recovery if a component fails

Preserve one complete run, five comparisons, costs, risk cases, protected final data, setup, report, recording and one page. Use plain HTML tables plus native expanders if charts fail. Use manual Chrome evidence if browser automation fails. If the pinned source fails, retry the same revision via GitHub or another download of the identical pinned bytes. Verify the identical checksum. A new source or synthetic-only fallback requires a new documented split and owner review before any evaluation. Never fill data holes with invented prices.

---

## Part 4 Tests and judging evidence

Source file `docs/VERIFICATION.md`

### Acceptance tests and judging evidence

All numbers here are **synthetic expectations**. No implementation or empirical result exists at planning time. [Rules](#part-2-experiment-specification) govern the calculations. Use deliberately small fixtures whose expected values are computed separately from the implementation.

#### Hand-check before trusting a chart

Start flat with $100,000. Signal close $100, score +2, 10 bps per side. Cap $102. Budget $500. Normal loss at cap $4.27992 per share. Risk permits 116 shares, exposure 196 and cash 979. Choose 116. At opening price $100, cost is $11.60 and available cash is $88,388.40. Verify each independent exit below.

| Next event | Expected result |
|---|---|
| Open $102.01 instead of $100, later low $99 | Expire. Zero shares, zero fees, log limit exceeded |
| Open exactly $102 | Fill 116. Stop $97.92. Planned loss $496.47072 |
| Entry $100, low touches $96 that day | Sell 116 at $96. Exit cost $11.136. Loss $486.736. End $99,513.264 |
| Entry $100, prior low above $96, next open $90 | Sell at $90. Loss $1,182.04. Flag $682.04 above budget, no second sale |
| Entry $100, later ordinary exit $110 | Gain $1,135.64. Total costs $24.36. End $101,135.64 |
| All capital controls allow zero whole shares | Log skipped order. No cost, no position, no win |

Use exact Decimal comparisons before display rounding. Keep these checks in automated tests so a visually plausible chart cannot conceal accounting errors.

#### Test catalogue

| ID · owner file under tests/ | Exercise | Required observation |
|---|---|---|
| D1 · test_data.py | Wrong hash, duplicate, missing exchange date, unexpected date, reversed row, wrong symbol, zero/NaN, impossible OHLC, missing volume | Refuse input before simulation, identify problem, no partial report |
| D2 · test_data.py | Include misleading adjusted close, extra ticker and out-of-block rows in archive | Extract only declared raw series and allowed dates. Simulation loader rejects mixed files. Verify manifest counts and digest |
| D3 · test_data.py | Ask development mode for final data or supply a file spanning cutoff | Fail closed. Check with a file access spy that ordinary tests never open final inputs |
| D5 · test_data.py | Daily range exactly 15% and above, absolute close return exactly 20% and above | Flag only strictly larger moves, preserve row values and dates, never flag an unreleased block |
| FT1 · test_factors.py | 49 versus 50 observations. Trend exactly ±1%, momentum exactly ±2%, just inside both, change only C(t−10) while C(t−9) stays fixed | Warm-up then eligible. Exact boundaries directional, inside neutral |
| FT2 · test_factors.py | Recent range ratios 0.80, 1, 1.25 and zero prior range. Volume ratio 1.50 with positive, unchanged and negative close-to-close returns | +1, 0, −1, neutral with warning. Volume +1, 0, −1. Previous close 100, open 94, close 95 on double volume gives −1. Verify exclusion of today's volume from its denominator |
| FT3 · test_factors.py | Prior 100, openings 99.50 and 100.50, closes 100. Inside threshold, unfilled gap, equal opposite counts, event aging out | +1 and −1 events at boundaries. Other cases neutral. Count slides exactly one session |
| FT4 · test_factors.py | Replace every bar after day t with extreme but valid data | Votes and policy decisions through t unchanged for identical states |
| D4 · test_data.py | Pair history/dev, dev/validation and validation/final using synthetic slices with checked sessions | First eligible close has five votes. No marks or orders from history. Reject stale hashes, boundary gaps and insufficient prior bars |
| S1 · test_policy.py | Every combination of five ternary votes across flat and long states | 243 vectors per state. Correct threshold, no averaging, no short and no duplicate buy. Include halted and just-sold overrides |
| R1 · test_risk.py | Hand calculation above, zero affordable shares, exact price cap, zero costs, doubled costs, invalid settings | All three caps hold independently with synthetic configurable inputs. Reject incoherent rules. Fixed order size never depends on next open |
| R2 · test_risk.py | Peak $100,000 then $90,001 / $90,000 / $89,999. Trigger while long, then gap and later rebound | First stays active, other two halt. Exit once next open even on rebound. No further buys. Report overshoot. Reset only for independent block |
| E1 · test_engine.py | Friday close to next valid session after holiday, opening gap, intraday touch, same-day stop, scheduled exit plus gap, final-day stop or liquidation | Exact dates and priority from spec, one fill per exit, both costs, no entry after end |
| E2 · test_engine.py | Orders across month end, HALTED plus pending exit, open long on penultimate day, independent restart | Mark open P&L each close, charge only at actual fills. Final cash equals starting cash plus net closed P&L. No state leaks |
| E3 · test_engine.py | Change tomorrow’s opening and all later bars with a fixed horizon | Orders queued through today including quantity are identical. A changed opening can alter execution only |
| E4 · test_engine.py | Penultimate buy signal, simultaneous halt/signal/gap, zero quantity, expired cap and losses equal to or above budget | No final entry. One HALT sale, secondary triggers captured. SKIPPED and EXPIRED rows each link to the original decision. Only strictly excessive losses breach |
| M1 · test_metrics.py | Equity 100, 120, 90, 108. Trades +5, 0, −1. No trades. Monthly 100 to 100.50 then unchanged | Drawdown 25% from 120 to 90. 1/3 win rate or N/A. One hit in two months. Separately 0.499996% is a miss even if rounded to 0.50%. Period profits telescope |
| M2 · test_metrics.py | Compound +10% then −10%, cross-year trade, halted months, exact fee totals | −1% compounded. Zero-activity months retained. Costs counted once. Month and year dollars sum to block profit |
| M3 · test_metrics.py | Zero costs. Start $1,000. Four sessions, flat, one share bought at $100 and marked at $100, sold at next open for $110, then flat. Separately test same-day stop and zero trades | Exposure 2/4, 10% mean exposed weight, 5% across all dates, 0.5% mean exposed portfolio return. Same-day stop counts once. Empty conditional means N/A. With a hypothetical net benchmark return of 10%, default fixed-allocation return is about 1.1916% |
| M4 · test_metrics.py | Seven scored dates with opens 90, 100, 102, 103, 104, 105, 110. Put the first close alone in the +1 bucket for a controlled vote. Supply a large price outside the block in an adjacent fixture | First +1 row gives 2% over one session and 10% over five. Counts across buckets per factor sum to 5 and 1. Empty buckets N/A. No external price used. Future changes can alter diagnostics but never earlier orders |
| M5 · test_metrics.py | Initial equity 100 then 120, 120, 90, 90, 108. Separately test initial 100 then 95, and non-decreasing equity. A zero-cost share bought at 100, marked at month-end at 110 and sold next month at 105 | 25% drawdown, first 120 to first 90. Initial loss has peak INITIAL. Zero drawdown has no dates. Monthly marked changes +10 and −5 versus realized 0 and +5 |
| X1 · test_experiments.py | Neutralize each vote separately. Use inactive vote and pivotal vote fixtures. Exercise benchmark with cash remainder | Only named vote changes on same histories. Inactive variant identical. Pivotal +2 becomes +1, one changed action if flat and zero if long. Two benchmark costs. Ten labeled scenarios per block |
| X2 · test_experiments.py | Mutate one parameter or input after freeze, request final twice, replay a published run | Reject mismatch and duplicate initial evaluation. Explicit reproduction in a separate output preserves original evidence |
| X3 · test_experiments.py | Run temporary synthetic blocks through dev approval, validation receipt, freeze and final. Crash after access, rename completed output, alter README, then independently edit a rule, order or HTML cell | Missing receipt refuses access. No partial publication. Attempt survives a missing directory. README allowed. Every governed or output edit fails with filename |
| X4 · test_experiments.py | Change a threshold before validation extraction and after validation. Try an undocumented logic change, then a proven implementation defect with a failing synthetic test | Reject drift before reading the next block. Accept only documented implementation corrections, preserving the original records, approved specification and rule hash |
| H1 · test_report.py | Loss, no trades, no target hits, escaped text, long reason, zero drawdown, missing mandatory artifact | Accessible labels, correct units, N/A instead of invented values. All 15 vote rows, both counts per row and exposure columns match stored metrics. No script injection or network reference. Fail visibly if evidence missing |
| A1 · test_cli.py | Run dev CLI via subprocess in a temporary project copy with synthetic history, dev, sessions and matching manifests in a path with spaces, network unavailable. Repeat with same input and corrupt input | Exit zero twice, identical canonical CSV/JSON bytes and expected hand totals. Invalid input exits nonzero with useful error and no successful report |
| A2 · test_browser.py | Open local HTML, expand first trade by keyboard, inspect reasons and exports at 1366×768 and 390×844, print preview | All five votes and fill date visible. Verify heading order, table headers and text contrast. EXPIRED order ID matches CSV. Links resolve. No external requests or console errors. No clipped text or color-only state. Tables may scroll locally |

##### Integration and release checks

- [ ] Run the non-browser catalogue through A1 before unlocking validation. Exercise A2 in Chrome against the fixture and development report. Save failure screenshots without account data. If Playwright setup fails use the same recorded manual Chrome steps and disclose the missing automation.
- [ ] Independently recompute a winning or losing trade from fills and the largest drawdown from daily equity. Compare to report. Verify every buy is preceded by an eligible decision, every exit links to its entry and no order uses a future close.
- [ ] Test the real development data offline. Ensure every factor has an activity count, explanatory text and a comparison even when its contribution is zero. Flag weak sample sizes. No minimum profit or trade count to pass.
- [ ] Before final access, freeze the input policy and ten scenarios. Once released, preserve the first result even if disappointing. On a real defect log original result, diagnosis, failing test, fix and labeled rerun. A corrected rerun is no longer blind.
- [ ] In a fresh checkout follow only README with Python 3.12. Reproduce saved final results separately and compare hashes of canonical ledgers, configuration and metrics. Exclude timestamps and machine paths from these artifacts. Open the saved report offline. Verify all links and final commit visibility as the intended judge.
- [ ] Review the single-page PDF at normal zoom, replay the short demo from start to end, and prove a development-only rule change can be explained and reversed. No changes to the submitted evidence.

#### Internal planning scorecard

These are the organizer’s maximum weights. Evidence must be produced and checked before any delivery score can be assigned.

| Judging area | Maximum points | Proof required before claiming delivery |
|---|---:|---|
| Decision system and factors | 25 | FT1–FT4, S1, X1. Five rationales, custom gap example, decision ledger and all five removal comparisons |
| Backtest quality | 25 | D1–D5, E1–E4, M1–M5, X1–X4. Dated split, frozen run, cost sensitivity, benchmark, monthly and yearly results, drawdown and target table |
| Code quality | 20 | A1, review of named modules, passing lint and formatting, clean setup and reproducible artifacts, live-change rehearsal |
| Risk management | 15 | R1–R2, E1–E2. Sizing worksheet, risk events, gap overshoots, total halt, target misses and exact net ledger |
| Demo, explanation and AI log | 15 | H1, A2, playable recording, legible one-page design and actual AI corrections, finalist drill |
| **Available points** | **100** | **No tests executed. Recruiter score unknown.** |

##### Self-review findings resolved in the plan

1. Using the observed opening price to choose quantity would give the order information it did not yet have. Size against a cap the night before and test opening expiry.
2. A stop alone cannot promise a cash loss ceiling. Fill gaps at open and report breaches. Count every halted month.
3. A useful-looking vote can duplicate another. Keep weights fixed and show both the local decision difference and full path comparison.
4. A website with a separate calculation engine could disagree with the report. Render everything from one ledger and test offline.
5. Locked submission fields can hide a repository or demo requirement. Check them after selection and verify access before declaring delivery. Advance on evidence and finish early.
6. Restricting the final test to a single year would leave room for doubt about two years of testing. Reserve two complete years for final evaluation alone.

---

## Part 5 Tools and review workflow

Source file `docs/WORKFLOW.md`

### Operator guide · CMD, VS Code and AI review

#### Local checks on 27 Dec 2026

CMD resolved Codex CLI 0.180.0, signed in with ChatGPT, VS Code, Git 2.52.0, Python 3.12.0 and uv 0.11.5. The ordinary VS Code extension list includes Anthropic Claude Code. The local FCC listener on 127.0.0.1 port 8082 answered its status check with HTTP 200. Yesterday's setup record reported NVIDIA NIM serving Nemotron through that extension. Today's status check does not establish fresh inference or the active model. No paid prompt was sent to either external assistant. No Claude, Gemini or GitHub CLI was found on CMD PATH. The workflow does not require them. Gemini AI Pro availability is user-reported.

#### CMD workflow

1. Follow [Start here](#part-1-project-overview) in normal VS Code. Keep the Explorer open and put the terminal below the editor. Use a second Command Prompt for independent checks. Open Markdown Preview with Ctrl+Shift+V. VS Code Source Control shows the pending changes. Before the first commit, open untracked files directly because ordinary Git diff omits them.
2. For read-only analysis run `codex -s read-only -a on-request`. Enter `/plan` **inside Codex**. Review assumptions, scope, expected failures and review gates. A chat mode and filesystem permissions are separate controls. Check [Codex commands](https://developers.openai.com/codex/cli/slash-commands/) if the menu changes.
3. After the owner explicitly starts the build, exit the read-only session and run `codex -s workspace-write -a on-request` from the same directory. Use normal implementation mode. Prompt for one approved milestone. Keep terminal approvals visible. Never run two writers in the same tree. This guide does not change user-level configuration.
4. In the second CMD run `git status --short`, `git diff --stat` and `git diff --check`. Inspect new files separately. After a baseline commit use `codex review --uncommitted` for pending changes or `codex review --commit HEAD` for the latest checkpoint. For a final local branch review use `codex review --base BASE_SHA` with the actual baseline ID substituted. Exclude reserved prices by keeping them outside the tree until the release gate. Review access to data after release should be deliberate.
5. If a session ends, inspect the checkpoint and current Git status first. Use `codex resume` to choose the right session or start fresh with the recovery prompt. Never assume the prior terminal's working directory, unsaved choices or access mode survived.

##### Copyable requests

**Plan mode before a change**

> Read AGENTS.md and the current checkpoint. In read-only mode, explain the next milestone, its file boundaries, a likely failure and the exact acceptance check. Identify any conflict with the official brief. Wait before editing.

**Implementation after authorization**

> Implement only the approved milestone named in docs/HANDOFF.md. Show me the failing test, the smallest change, then passing evidence. Explain the data flow and the diff in plain language. Update the checkpoint and AI log. Stop before opening a reserved block, publishing or changing scope.

**Independent audit**

> Review only the supplied diff and synthetic examples. Trace one normal fill and one opening gap by hand. Prioritize future information, duplicate exits, risk limits and accounting. For every issue give severity, file and line, counterexample, expected behavior and a regression test. Separate verified defects from questions. Make no edits.

**After a token limit or interrupted session**

> Read AGENTS.md, docs/HANDOFF.md and the referenced milestone only. Check the working tree and last test receipt. State what is verified, what remains unverified, which data blocks are sealed and the smallest safe next action. Do not replay the first final run or overwrite evidence.

#### Who does what

| Stage | Mode and skill | Responsibility and handoff |
|---|---|---|
| Brief and design | Codex Plan, writing-plans, PDF, web research | Map requirements to named tests. Use original docs for uncertain claims. Log assumptions and tradeoffs |
| Build | Codex normal mode, executing-plans and test-driven-development | Own code and integration. One task at a time. Keep financial logic together and changes small |
| Failure | Codex analysis, systematic-debugging | Reproduce with a minimal fixture, isolate cause, add failing regression, fix and rerun |
| At T4 | Claude Code extension through FCC, Plan or read-only review if available | Independently calculate the hand worksheet and look for ordering defects. Return findings only. Use synthetic inputs, no release data |
| At T6 | Gemini web, reasoning or ordinary text chat | Review a sanitized rubric and draft walkthrough as a skeptical interviewer. Identify missing evidence and ask three hard questions. No CLI or API key assumed |
| At T7 and T9 | Codex review, receiving-code-review and verification-before-completion | Reproduce each finding. Record accepted/rejected suggestions and why. Check the whole branch and fresh run |
| At T10 | Computer Use in Chrome and PDF skill | Check keyboard navigation, offline report, single printed page and recording playback |
| At T11 | Git and GitHub connector if authorized | Verify exact destination, accessible commit and links. Preserve submission evidence privately |

**When assistants are limited.** Codex can complete the whole project. If usage becomes scarce, reserve Codex for execution order, risk and final checks. Give Claude Code only a bounded synthetic review. If an implementation handoff is explicitly approved, pause Codex writing, assign only one test file such as tests/test_metrics.py, inspect the diff before resuming, and never let both write. Gemini can explain confusing formulas or challenge the demo in a short chat. A subscription does not establish API credits or CLI availability. No automatic delegation, switching or background agent is configured.

Before crediting NVIDIA in the final log, send a harmless unique test in the extension during the approved workflow and check that the matching local FCC request reports the NVIDIA provider and model. Record only provider, model and outcome. The extension's model label alone is insufficient. If it fails, skip it. Never share full logs, environment variables, private links, tokens or reserved prices with any reviewer. Use only sanitized material authorized for that service.

##### Suggested reviewer prompts

**Claude Code / NVIDIA**

> Work from this synthetic example only. Capital 100000, decision close 100, cap 102, four percent stop, 0.5 percent trade risk, 20 percent exposure and 10 bps per side. Derive integer size, net loss for a touch at 96, and net loss if the next session opens at 90. Explain how a pending signal exit changes the sale count. Give no code.

**Gemini**

> Act as a recruiter reviewing a five-vote historical backtest. Challenge this sanitized presentation on factor overlap, the unseen test, gap losses and missing target months. Return the three hardest questions, the exact evidence needed and any unsupported wording. Do not invent results.

#### Repositories, plugins and dependencies

Use a new original project in the current Git folder. At inspection it had no commits or remote. Use an organizer-provided destination if required. No existing trading bot or hackathon solution is needed.

| Source | Use | Included in normal execution? |
|---|---|---|
| [bokeh/bokeh_sampledata](https://github.com/bokeh/bokeh_sampledata/tree/d15511fb06b9bad0278af177bbcb82648764334c) | Pinned historical input plus attribution. Extract narrow raw CSV once | CSV only |
| [Python Decimal](https://docs.python.org/3/library/decimal.html) | Money, rates, flooring and reproducible displays | Built in |
| [astral-sh/uv](https://github.com/astral-sh/uv) and [locked sync](https://docs.astral.sh/uv/concepts/projects/sync/) | Record a reproducible developer environment. Never modify the FCC environment | Development only |
| [pytest-dev/pytest](https://github.com/pytest-dev/pytest) and [astral-sh/ruff](https://github.com/astral-sh/ruff) | Tests, lint and formatting | Development only |
| [rsheftel/pandas_market_calendars](https://github.com/rsheftel/pandas_market_calendars) | Independently check the session set in preparation. Verify the selected US calendar covers this historical Nasdaq window and unusual closures. Save checked dates and source | Preparation only |
| [microsoft/playwright-python](https://github.com/microsoft/playwright-python) | Exercise saved HTML in local Chrome and take failure screenshots | Optional test group |
| [Alishahryar1/free-claude-code](https://github.com/Alishahryar1/free-claude-code) | Existing local reviewer transport, independently optional | Never |

Existing Codex terminal, browser, PDF and GitHub capabilities suffice. Web search and Firecrawl are research aids. No extra plugin installation, broker API, model API, cloud database or deployment service is planned. Public web retrieval did not expose complete organizer timings. The participant timeline was checked in Chrome. Inspect locked form requirements after selection.

#### Engineering review standard

- Use precise nouns for values such as entry price, cost rate, cost paid and equity. Keep basis points, fractions and percentages distinct. Use typed immutable records at module boundaries and named settings with one source of truth.
- Pass a trailing window into factors, never the whole future series. One owner mutates account state. Keep pure functions for numerical rules. Prefer direct branches over framework abstractions. Comments explain a timing or market assumption. No hidden global state, broad exception suppression or duplicated formulas in templates.
- Make CSV/JSON outputs deterministic. Escape all rendered text. No secrets, private links, account data, machine-specific paths, logs or the organizer PDF in the release. Runtime works offline against published inputs.
- Future gate commands in CMD are `uv run --locked ruff check .`, `uv run --locked ruff format --check .`, `uv run --locked pytest -q` and `uv run --locked --group browser pytest -q -m browser tests/test_browser.py`. Configure the default suite to exclude browser tests and import optional dependencies only inside browser fixtures. Use installed Chrome. Judge reproduction must work with stock Python 3.12 and bundled data.
- Block release for incorrect money, any future leakage, inconsistent inputs, lost evidence, failed clean setup, missing mandatory outputs or inaccessible deliverables. Fix with a reproducer and rerun. Resolve readability issues before release. Never treat a positive equity curve as a passing test.

#### Explain it to a recruiter

**Short demo proposal, 100 seconds unless the portal specifies otherwise**

| Time | On screen and spoken point |
|---|---|
| 0–12 s | State the question, stock, historical dates, split and simulation-only scope |
| 12–35 s | Expand one entry. Explain all five votes, why the gap matters, score and next-open timing |
| 35–52 s | Trace quantity, both costs, actual exit and a loss. Explain why an opening gap can exceed the budget |
| 52–76 s | Show net results, time and capital invested versus buy-and-hold, win count, drawdown and monthly target misses. Explain month-end marks |
| 76–92 s | Show one pivotal vote, how exposure changed when removed and the doubled-cost result. Identify ties and avoid causal claims |
| 92–100 s | State one limitation, one actual AI correction and where to reproduce the run |

**One-page allocation** — top quarter for question, data and design. Next quarter for votes and risk, including F1/F2 overlap and how a quiet decline can earn a positive F3 or a wide breakout can offset F4. Next quarter for one headline result, effective exposure, halt arithmetic and weaknesses. Last quarter for exclusions and the real AI log. Omit live trading because the brief forbids real money, shorting due to borrow assumptions, ML because a short historical series makes tuning difficult to defend, and a server because the evidence can run offline. Verify a single legible page.

For clean replay verify `py -3.12 --version` in CMD, then test both a Windows clone and a ZIP outside the synchronized workspace. Allow network only for authorized preparation and dependency setup. Confirm replay leaves Git status clean.

**15-minute rehearsal** — 2 minutes to explain the system, 3 to follow one order through source files, 3 to defend time separation and costs, 4 to change the entry threshold from +2 to +3 in a disposable development configuration with an updated boundary test, 2 to compare development decisions and 1 to explain limitations. Keep the submitted configuration, report and test period unchanged. Practice answering why a negative result can still support a sound engineering submission.

---

## Part 6 Submission checks

Source file `docs/SUBMISSION.md`

### Organizer constraints and submission checks

The owner prefers completion as soon as the quality checks pass. No reason to wait until a deadline. This note records organizer requirements only.

#### What was visible on 27 December 2026

The [Dumroo Hackathon](https://dumroo.ai/hackathon/) and the two-page Problem 1 brief place kickoff at 19:00 IST on 27 December and closing at **19:00 IST on 28 December 2026**. The public schedule calls hour 20, **15:00 IST on 28 December**, code freeze. The registered participant timeline describes hour 20 as the early-bonus cutoff, permits continued building and says only code pushed by hour 24 counts. Treat the earlier cutoff conservatively and check current organizer guidance if it matters. No bonus amount assumed.

Registration was shown as complete. No problem had been selected. Submission was disabled. No registration, selection, repository, push or submission action was taken.

#### Portal checklist

- [ ] Confirm the owner's intended choice, **Build a 5-Factor Trading Decision System**, and check whether it locks. Complete selection with authorization. Do not share the personal tracking link.
- [ ] Capture required destination, repository visibility and branch, format, video length and access, attachments, size limits, required disclosures and resubmission rules from the unlocked form. Currently unknown. Do not assume public visibility or a hosted app is required.
- [ ] Confirm working code, setup instructions, historical data provenance and an offline report for the exact reviewed revision. Verify profit by period, win rate, largest drawdown, target results and reasoning per trade.
- [ ] Confirm a short playable demo and exactly one page with design, limits, what was excluded and why, and the truthful AI log. Check readability, subtitles or audible narration and file permissions.
- [ ] Verify no secrets, personal URLs, private logs, unreviewed data or local-only file links appear. Confirm judge access through the required sharing model. Check the remote commit after an authorized push.
- [ ] Present destination, final revision, files and links to the owner. Once authorized, submit as soon as everything passes. Verify actual confirmation and retain receipt privately. A disabled form, local commit or successful push alone is incomplete.

---

## Part 7 Checkpoint and AI log

Source file `docs/HANDOFF.md`

### Current checkpoint and AI log

**Phase** — Planning complete. Implementation has not started. No execution permission yet. No scheduled waits once authorized.

**Next** — Read [Start here](#part-1-project-overview) in CMD and VS Code. Review the proposed stock, five rules, thresholds, costs and risk policy. Portal selection is pending. If the owner authorizes implementation, start [T0](#part-3-implementation-plan). Do not assume the portal's locked requirements.

| Item | Verified at planning |
|---|---|
| Workspace | Initially empty Git repository on master, no commits or remote. Planning documents created locally |
| Tools | CMD found Codex signed in, VS Code, Python 3.12, uv and Git. Claude Code extension installed. FCC local status responded. Current NVIDIA inference and Gemini access unverified |
| Data custody | Public source metadata, archive digest and dates inspected. No prices reviewed, application datasets saved, strategies run or outcomes measured. Validation and final outcomes unseen |
| Tests | Document checks only. No application tests, lint, coverage, browser demo or backtest executed |
| Pending | Owner review, portal selection and fields, approved build, all T0–T11 evidence, remote and submission |

#### Real AI-use record

Keep this as a working log. Condense it into the single submitted page. Attribute each suggestion, distinguish a user change from AI self-correction and include only work actually performed.

| Stage | Tool and contribution | Issue or proposed choice | Disposition and evidence |
|---|---|---|---|
| Planning | Codex read the organizer PDF, researched sources, checked the portal and drafted the design | First plan assigned fixed work hours and a scheduled pause | Vansh requested completion-based progress. Removed time slots, kept organizer constraints separate |
| Planning | Codex transcribed input checksums | The first recorded PDF digest did not match the local file | Corrected the transcription and compared both PDF and source archive digests against the spec again. Both matched |
| Planning | Codex proposed the rejected-gap factor, risk controls and offline report | Unvalidated hypotheses and thresholds | Awaiting owner review and future backtesting. No profit claims |
| Research | Web search, GitHub, Firecrawl and Chrome supported source checks | Page text alone did not expose the full participant schedule | Read the visible participant timeline and noted the different descriptions of hour 20. No portal changes |

The owner supplied external Claude and Gemini reviews of the same original packet. Exact model versions are unverified. No use of the local Claude Code extension is implied by those reviews. Codex reconciled both reviews. The owner has yet to approve the revised strategy.

#### Claude review disposition · planning revision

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

#### Gemini review and reconciliation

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

##### Corrections to carry into the interview

- The 11.92% bound applies to entry size at base costs. It does not cap later portfolio weight or apply to buy-and-hold. The cap crossover is 2.3023% at 10 bps per side and 2.5% at zero costs. The $11,600 example needs $500 / $11,600 = 4.31% net for one isolated trade to meet that month’s goal.
- Removing a vote does not mechanically raise a voting percentage. A signed sum of +1 that includes a −1 rises to +2 when that negative vote is neutralized. Report observed changes in both directions.
- Dividing by exposed days cannot isolate skill. The allocation illustration, per-session means and forward-return buckets answer different descriptive questions. Do not infer a trade count, expected profit or reliability from any review.
- Review arithmetic checked on synthetic inputs only. Both the 116-share example and the 113-share gap example agree with the recorded net results. No historical data was opened for this reconciliation.

#### Update at every gate

Record milestone, scope authorized, active writer, changed files, reviewed Git revision, exact checks and outcomes, failing example, accepted or rejected AI suggestion with rationale, data blocks opened, frozen configuration ID, unresolved risks and next single action. Keep the current summary short. Write before changing assistants or ending a session. Confirm the repository state before resuming.

---

## Part 8 Codex instructions

Source file `AGENTS.md`

### Five-Factor Replay · Codex instructions

#### Current authorization

The owner requested planning only. Until a later explicit build instruction, keep the project documentation-only. No code, package changes, generated project files, final market data inspection, external delegation, repository creation, pushes or submission. When the owner starts the build, follow the scope of that instruction. No artificial waits or scheduled pauses. Finish as soon as the required evidence passes.

#### Read before working

1. [Start here](#part-1-project-overview) and [checkpoint](#part-7-checkpoint-and-ai-log).
2. [Spec](#part-2-experiment-specification) and the current task in the [implementation plan](#part-3-implementation-plan).
3. [Tests and scorecard](#part-4-tests-and-judging-evidence), [workflow](#part-5-tools-and-review-workflow) and [submission constraints](#part-6-submission-checks) as needed.

#### Working agreement

- Prefer CMD in regular VS Code. Inspect Git status and preserve unrelated work. One active writer. A reviewer supplies findings only unless specifically assigned a file. Never assume an external AI is active.
- Explain the goal, why it matters and expected test before a milestone. After it, give Vansh paths, observed checks, risks and a concrete way to inspect the change. Advance on evidence within the approved scope. Stop on a pause request.
- Start with a failing focused test, confirm why it fails, implement the smallest readable change, then rerun it and the suite. Use typed boundaries, explicit units, deterministic local artifacts and one source of rules. Prefer clarity the owner can explain during a live change.
- Keep history, development, validation and final blocks separate. No result-driven tuning of the holdout. Record approved rules and diagnostics before validation. No post-validation tuning. Preserve the validation receipt and freeze before final access. Keep forward returns out of policy and execution. Preserve the first result. Use a separate reproduction path thereafter.
- Simulated trades only. Never touch a broker, credentials or real funds. No LLM inference in strategy logic. Never expose private tracking URLs, API keys or system logs.
- Update docs/HANDOFF.md at each gate or interruption with status, evidence, actual AI use and next action. Do not mark a test passed without output. Do not claim a recruiter score or convert planned coverage into earned points.
- Publishing and submission need owner authorization. Keep the verified release separate from interview experiments.

---

## Part 9 Claude Code instructions

Source file `CLAUDE.md`

### Claude Code · reviewer brief

Read [AGENTS.md](#part-8-codex-instructions) first. The initial request is planning only. Default to read-only review in the regular VS Code extension. No code changes, commands that modify state, repository actions or external sends without a specific assignment.

Use [current checkpoint](#part-7-checkpoint-and-ai-log), [rules](#part-2-experiment-specification) and [test cases](#part-4-tests-and-judging-evidence). Ask for the smallest sanitized excerpt needed. Never inspect sealed validation or final data, local credentials, provider logs or private tracking links. Do not start other agents.

#### Review priority

1. Trace exactly what was known at the close and when quantity became fixed.
2. Recompute the worksheet without calling the code being reviewed. Check gaps, stop ordering, duplicate sales, costs, daily equity, drawdown and empty results.
3. Verify that the report can be regenerated, the five comparisons differ by one vote and a junior engineer can explain the code.
4. Return severity, file and line, counterexample, expected versus actual behavior, proposed test and uncertainty. Label unverified hypotheses. If nothing is wrong, list what was checked and what remains untested.

If the owner explicitly hands you one implementation task, confirm the other writer has stopped, stay inside assigned files, follow the test-first loop and return a small diff summary. Never edit the frozen strategy based on final returns. Give Codex the evidence to record in the AI log. The editor label is insufficient to identify the underlying provider.
